"""Opt-in user preferences and short-lived follow-up state. No stored model outputs."""
import time
from typing import Literal
from uuid import uuid4

from pydantic import Field

from app.core.errors import Problem
from app.core.types import AnswerOut, Principal, Question, Schema, SearchIn, Slug
from app.db.access import check_key
from app.db.database import Database
from app.services.rag import RagService


class TurnIn(Schema):
    question: Question
    collection: Slug = "default"
    thread_id: Slug | None = None
    version: int = Field(0, ge=0)
    follow_up: bool = False


class TurnOut(Schema):
    thread_id: str
    version: int
    result: AnswerOut


class Preference(Schema):
    name: Literal["search_mode", "result_count"]
    value: Literal["lexical", "dense", "hybrid", "graph", "1", "3", "5", "10"]
    source: Slug
    ttl_days: int = Field(30, ge=1, le=90)


class Chat:
    def __init__(self, db: Database, service: RagService):
        self.db = db
        self.rag = service

    def remember(self, user: Principal, p: Preference):
        if (p.name == "result_count") != p.value.isdigit():
            raise Problem(422, "invalid_preference")
        with self.db.session(write=True) as s:
            check_key(s, user)
            s.execute("""INSERT INTO preferences(key_id,name,value,source,expires) VALUES(?,?,?,?,?)
                      ON CONFLICT(key_id,name) DO UPDATE SET value=excluded.value,
                      source=excluded.source,expires=excluded.expires""",
                      (user.key_id, p.name, p.value, p.source, time.time() + p.ttl_days*86400))

    def forget(self, user: Principal, thread_id: str | None):
        self.rag.cache.forget(user)
        with self.db.session(write=True) as s:
            check_key(s, user)
            if thread_id:
                s.execute("DELETE FROM threads WHERE key_id=? AND thread_id=?", (user.key_id, thread_id))
            else:
                s.execute("DELETE FROM preferences WHERE key_id=?", (user.key_id,))
                s.execute("DELETE FROM threads WHERE key_id=?", (user.key_id,))

    def reply(self, user: Principal, turn: TurnIn) -> TurnOut:
        if not turn.thread_id and (turn.version or turn.follow_up):
            raise Problem(422, "thread_required")
        tid = turn.thread_id or uuid4().hex
        with self.db.session() as s:
            check_key(s, user)
            prefs = {r["name"]: r["value"] for r in s.all(
                "SELECT name,value FROM preferences WHERE key_id=? AND expires>?", (user.key_id, time.time()))}
            prev = s.one("""SELECT * FROM threads WHERE thread_id=? AND key_id=? AND expires>?""",
                         (tid, user.key_id, time.time()))
        if turn.thread_id and (not prev or prev["collection"] != turn.collection):
            raise Problem(404, "thread_not_found")
        if prev and prev["version"] != turn.version:
            raise Problem(409, "thread_changed")
        text = turn.question
        if turn.follow_up:
            prior = prev["last_question"]
            text = prior + "\n" + text
            if len(text) > 1200:
                raise Problem(422, "conversation_context_too_long")
        query = SearchIn(question=text, collection=turn.collection,
                         mode=prefs.get("search_mode", "hybrid"), top_k=int(prefs.get("result_count", "5")))
        result = self.rag.answer(user, query)
        with self.db.session(write=True) as s:
            check_key(s, user)
            expires = time.time() + 1800
            if prev:
                changed = s.execute("""UPDATE threads SET version=version+1,last_question=?,expires=?
                     WHERE thread_id=? AND key_id=? AND version=? AND expires>?""",
                     (turn.question, expires, tid, user.key_id, turn.version, time.time())).rowcount
                if not changed:
                    raise Problem(409, "thread_changed")
            else:
                s.execute("INSERT INTO threads VALUES(?,?,?,?,?,?)",
                          (tid,user.key_id,1,turn.collection,turn.question,expires))
        return TurnOut(thread_id=tid, version=turn.version+1, result=result)

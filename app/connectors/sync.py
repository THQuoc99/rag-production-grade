"""Incremental source port and a durable at-least-once consumer."""
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Protocol, Literal

from pydantic import model_validator

from app.core.errors import Problem
from app.core.types import DocumentIn, Principal, Revision, Schema, Slug
from app.db.access import check_key
from app.db.database import Database
from app.db.documents import delete, enqueue


class Change(Schema):
    op: Literal["upsert", "delete"]
    document_id: Slug
    revision: Revision
    document: DocumentIn | None = None

    @model_validator(mode="after")
    def validate_payload(self):
        if self.op == "upsert":
            if self.document is None or self.document.revision != self.revision:
                raise ValueError("Upsert requires a matching revision")
        elif self.document is not None:
            raise ValueError("Do not attach text to a tombstone")
        return self


@dataclass(frozen=True)
class Event:
    cursor: str
    change: Change


class Source(Protocol):
    """Implement against a snapshot/delta API, transactional outbox or CDC log."""
    name: str

    def read_after(self, cursor: str | None) -> Iterable[Event]: ...


@dataclass
class JsonlLog:
    name: str
    path: Path

    def read_after(self, cursor):
        # The file must be append-only. Use a new connector name for a new source.
        with self.path.open(encoding="utf-8") as f:
            for seq, line in enumerate(f, 1):
                if seq > int(cursor or 0):
                    yield Event(str(seq), Change.model_validate_json(line))


def sync(db: Database, user: Principal, source: Source, limit: int = 100) -> int:
    """One writer per (tenant, source). Advance only after a durable enqueue/delete."""
    if user.role != "admin":
        raise Problem(403, "admin_required")
    key = (user.tenant, source.name)
    with db.session() as s:
        check_key(s, user)
        row = s.one("SELECT cursor_value FROM checkpoints WHERE tenant=? AND connector=?", key)
        cursor = row["cursor_value"] if row else None
    count = 0
    for event in source.read_after(cursor):
        if count >= limit:
            break
        change = event.change
        if change.op == "delete":
            delete(db, user, change.document_id, change.revision)
        else:
            doc = change.document
            if doc is None:
                raise Problem(422, "missing_payload")
            enqueue(db, user, change.document_id, doc, [doc.text])
        with db.session(write=True) as s:
            check_key(s, user)
            if cursor is None:
                written = s.execute("INSERT INTO checkpoints VALUES(?,?,?) ON CONFLICT DO NOTHING",
                                    (*key, event.cursor)).rowcount
            else:
                written = s.execute("""UPDATE checkpoints SET cursor_value=?
                    WHERE tenant=? AND connector=? AND cursor_value=?""",
                                    (event.cursor, *key, cursor)).rowcount
            if not written:
                raise Problem(409, "concurrent_sync")
        cursor = event.cursor
        count += 1
    return count

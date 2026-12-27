import hashlib
import json
import time
from uuid import uuid4

from app.core.errors import Problem
from app.core.types import DocumentOut, JobOut, Metadata, Principal
from app.db.rls import restrict
from app.db.access import check_key, permitted
from app.db.database import Database, Session

JOB_COLUMNS = "job_id,document_id,revision,state,attempts,error"
DOC_COLUMNS = "d.document_id,d.revision,d.title,d.collection,d.state,d.updated"


def _admin(s: Session, user: Principal):
    check_key(s, user)
    if user.role != "admin":
        raise Problem(403, "admin_required")


def _head(s: Session, tenant: str, doc: str):
    # Serialize the first insert as well as subsequent changes for a source.
    if s.pg:
        s.execute("SELECT pg_advisory_xact_lock(hashtextextended(?,0))", (tenant + "/" + doc,))
    return s.one("SELECT * FROM documents WHERE tenant=? AND document_id=?" + s.lock, (tenant, doc))


def _clear(s: Session, key: tuple[str, str]):
    s.execute("""UPDATE jobs SET state='superseded', payload=NULL,owner=NULL
                 WHERE tenant=? AND document_id=? AND state IN ('running','queued','failed')""", key)
    s.execute("DELETE FROM chunks WHERE tenant=? AND document_id=?", key)
    s.execute("DELETE FROM acl WHERE tenant=? AND document_id=?", key)


def enqueue(db: Database, user: Principal, doc: str, meta: Metadata, pages: list[str]) -> JobOut:
    if not any(p.strip() for p in pages):
        raise Problem(422, "empty_text_or_ocr_required")
    if sum(map(len, pages)) > 1_000_000 or len(pages) > 300 or any("\0" in p for p in pages):
        raise Problem(413, "document_limit")
    data = {"pages": pages, "meta": meta.model_dump(mode="json", exclude={"text"})}
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    key = (user.tenant, doc)
    with db.session(write=True) as s:
        _admin(s, user)
        row = _head(s, *key)
        if row and row["revision"] >= meta.revision:
            if row["revision"] != meta.revision or row["hash"] != digest or row["state"] == "deleted":
                raise Problem(409, "stale_or_conflicting_revision")
            job = s.one(f"SELECT {JOB_COLUMNS} FROM jobs WHERE tenant=? AND document_id=? AND revision=?",
                        (*key, meta.revision))
            return JobOut(**dict(job))
        # An accepted update invalidates old access immediately, even during indexing.
        if row:
            _clear(s, key)
        s.execute("""INSERT INTO documents(tenant,document_id,revision,title,collection,hash,state,updated)
                     VALUES(?,?,?,?,?,?,'queued',?) ON CONFLICT(tenant,document_id) DO UPDATE SET
                     revision=excluded.revision,title=excluded.title,collection=excluded.collection,
                     hash=excluded.hash,state=excluded.state,updated=excluded.updated""",
                  (*key, meta.revision, meta.title, meta.collection, digest, time.time()))
        s.execute("UPDATE documents SET valid_from=?,valid_to=? WHERE tenant=? AND document_id=?",
                  (data["meta"]["valid_from"], data["meta"]["valid_to"], *key))
        for group in meta.groups:
            s.execute("INSERT INTO acl VALUES(?,?,?)", (*key, group))
        job_id = uuid4().hex
        s.execute("""INSERT INTO jobs(job_id,tenant,document_id,revision,state,payload,wake_at)
                     VALUES(?,?,?,?,'queued',?,?)""", (job_id, *key, meta.revision, raw, time.time()))
        return JobOut(job_id=job_id, document_id=doc, revision=meta.revision,
                      state="queued", attempts=0, error=None)


def delete(db: Database, user: Principal, doc: str, revision: int):
    with db.session(write=True) as s:
        _admin(s, user)
        key = (user.tenant, doc)
        row = _head(s, *key)
        if row and row["revision"] == revision and row["state"] == "deleted":
            return
        if row and row["revision"] >= revision:
            raise Problem(409, "stale_or_conflicting_revision")
        if row:
            _clear(s, key)
        s.execute("""INSERT INTO documents(tenant,document_id,revision,title,collection,hash,state,updated)
                     VALUES(?,?,?,'','','','deleted',?) ON CONFLICT(tenant,document_id) DO UPDATE SET
                     revision=excluded.revision,title='',collection='',hash='',state='deleted',
                     updated=excluded.updated""", (*key, revision, time.time()))


def job_status(db: Database, user: Principal, job_id: str) -> JobOut:
    with db.session() as s:
        _admin(s, user)
        row = s.one(f"SELECT {JOB_COLUMNS} FROM jobs WHERE tenant=? AND job_id=?", (user.tenant, job_id))
        if not row:
            raise Problem(404, "job_not_found")
        return JobOut(**dict(row))


def list_docs(db: Database, user: Principal, collection: str, after: str, limit: int, as_of=None):
    where, args = permitted(user, collection, as_of)
    with db.session() as s:
        check_key(s, user)
        restrict(s, user)
        rows = s.all(f"""SELECT {DOC_COLUMNS} FROM documents d WHERE {where}
                         AND d.document_id>? ORDER BY d.document_id LIMIT ?""", [*args, after, limit])
    return [DocumentOut(**dict(row)) for row in rows]

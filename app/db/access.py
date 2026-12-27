"""Trust the server-side key mapping, never caller-supplied tenant or role."""
from datetime import UTC, datetime
import hashlib
import json
import secrets
from uuid import uuid4

from pydantic import TypeAdapter

from app.core.errors import Problem
from app.core.types import Principal, Role, Slug
from app.db.database import Database, Session

_SLUG = TypeAdapter(Slug)


def issue(db: Database, tenant: str, role: Role, groups: list[str]) -> tuple[str, str]:
    tenant = _SLUG.validate_python(tenant)
    if role not in ("admin", "reader") or len(groups) > 40:
        raise ValueError("Invalid key policy")
    canonical = sorted({_SLUG.validate_python(g) for g in groups})
    key_id = uuid4().hex
    token = "rag_" + secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode()).hexdigest()
    with db.session(write=True) as s:
        s.execute("""INSERT INTO api_keys(key_id,digest,tenant,permission,groups_json)
                     VALUES(?,?,?,?,?)""", (key_id, digest, tenant, role, json.dumps(canonical)))
    return key_id, token


def revoke(db: Database, key_id: str) -> bool:
    with db.session(write=True) as s:
        return bool(s.execute("UPDATE api_keys SET revoked=1 WHERE key_id=?", (key_id,)).rowcount)


def authenticate(db: Database, token: str) -> Principal:
    if not token.startswith("rag_") or len(token) > 128:
        raise Problem(401, "unauthorized")
    digest = hashlib.sha256(token.encode()).hexdigest()
    with db.session() as s:
        row = s.one("SELECT * FROM api_keys WHERE digest=? AND revoked=0", (digest,))
    if not row:
        raise Problem(401, "unauthorized")
    return Principal(row["key_id"], row["tenant"], row["permission"], tuple(json.loads(row["groups_json"])))


def check_key(s: Session, user: Principal):
    if not s.one("SELECT 1 FROM api_keys WHERE key_id=? AND tenant=? AND revoked=0",
                 (user.key_id, user.tenant)):
        raise Problem(401, "unauthorized")


def permitted(user: Principal, collection: str | None = None, as_of=None):
    """Shared SQL predicate for every retrieval branch. Alias d is always documents."""
    clauses = ["d.tenant=?", "d.state='ready'"]
    day = (as_of or datetime.now(UTC).date()).isoformat()
    clauses.extend(["(d.valid_from IS NULL OR d.valid_from<=?)", "(d.valid_to IS NULL OR d.valid_to>?)"])
    args = [user.tenant, day, day]
    if collection is not None:
        clauses.append("d.collection=?")
        args.append(collection)
    if user.role != "admin":
        lookup = "SELECT 1 FROM acl a WHERE a.tenant=d.tenant AND a.document_id=d.document_id"
        policy = "NOT EXISTS (" + lookup + ")"
        if user.groups:
            marks = ",".join("?" for _ in user.groups)
            policy += f" OR EXISTS ({lookup} AND a.group_name IN ({marks}))"
            args.extend(user.groups)
        clauses.append("(" + policy + ")")
    return " AND ".join(clauses), args

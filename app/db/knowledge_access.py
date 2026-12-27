"""Session-bound queries. Never accept the tenant or user from request data."""

import secrets
import time
from contextlib import contextmanager

from app.core.errors import Problem
from app.db.database import Database, Session
from app.db.knowledge import digest

TTL = 8 * 3600


def grants(s: Session, member) -> list[dict]:
    rows = s.all(
        """SELECT k.kb_id,k.name,g.can_read,g.can_manage,g.can_history
           FROM kb_grants g JOIN kbs k USING(tenant,kb_id)
           WHERE g.tenant=? AND g.user_id=? ORDER BY k.kb_id""",
        (member["tenant"], member["user_id"]),
    )
    result = {}
    for row in rows:
        kb = result.setdefault(
            row["kb_id"],
            {
                "kb_id": row["kb_id"],
                "name": row["name"],
                "can_read": True,
                "can_manage": bool(row["can_manage"]),
                "can_history": True,
                "groups": [],
            },
        )
    return list(result.values())


def profile(s: Session, member) -> dict:
    from app.db.knowledge_membership import permitted
    return {
        "can_manage_access": bool(permitted(s, member)),
        "user_id": member["user_id"],
        "admin": bool(member["admin"]),
        "csrf_token": member["csrf"],
        "kbs": grants(s, member),
    }


def login(db: Database, credential: str) -> tuple[str, dict]:
    with db.session(write=True) as s:
        key = digest(credential)
        if s.pg:
            s.execute("SELECT set_config('docs.login',?,true)", (key,))
        member = s.one(
            "SELECT tenant,user_id,admin FROM members WHERE credential_hash=? AND enabled=1", (key,)
        )
        if not member:
            raise Problem(401, "invalid_credentials")
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        s.execute(
            "INSERT INTO sessions VALUES (?,?,?,?,?)",
            (digest(token), member["tenant"], member["user_id"], csrf, int(time.time()) + TTL),
        )
        if s.pg:
            s.execute("SELECT set_config('docs.session',?,true)", (digest(token),))
        return token, profile(s, dict(member, csrf=csrf))


@contextmanager
def authorized(db: Database, token: str, *, write=False, csrf="", audit=False):
    if not token or len(token) != 43:
        raise Problem(401, "session_required")
    with db.session(write=write or audit) as s:
        key = digest(token)
        if s.pg:
            s.execute("SELECT set_config('docs.session',?,true)", (key,))
        member = s.one(
            """SELECT tenant,user_id,admin,csrf FROM sessions JOIN members USING(tenant,user_id)
               WHERE token_hash=? AND enabled=1 AND expires>?""",
            (key, int(time.time())),
        )
        if not member:
            raise Problem(401, "session_required")
        if write and not secrets.compare_digest(member["csrf"].encode(), csrf.encode()):
            raise Problem(403, "invalid_csrf")
        yield s, member


def domains(s: Session, member, kb: str, *, create: dict | None = None):
    scope = member["tenant"], member["user_id"], kb
    grant = s.one("SELECT can_manage FROM kb_grants WHERE tenant=? AND user_id=? AND kb_id=?", scope)
    if not grant or (create is not None and not grant["can_manage"]):
        raise Problem(403, "kb_forbidden")
    if create is None:
        return [
            dict(row)
            for row in s.all(
                "SELECT domain_id,name FROM domains WHERE tenant=? AND kb_id=? ORDER BY domain_id",
                (member["tenant"], kb),
            )
        ]
    inserted = s.execute(
        """INSERT INTO domains (tenant,kb_id,domain_id,name)
           SELECT tenant,kb_id,?,? FROM kb_grants
           WHERE tenant=? AND user_id=? AND kb_id=? AND can_manage=1
           ON CONFLICT (tenant,kb_id,domain_id) DO NOTHING""",
        (create["domain_id"], create["name"], *scope),
    )
    if not inserted.rowcount:
        raise Problem(409, "domain_conflict")
    return create

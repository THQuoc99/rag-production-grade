"""Persisted five-level policy resolution; mandatory inheritance cannot be weakened."""

import hashlib
import json
import time
from app.core.errors import Problem
from app.db.knowledge_membership import require as require_manager
from app.ingest.txt import manage, head
from app.ingest.quality import PolicyLayer


def lock_policy(s, tenant):
    if s.pg:
        s.execute("SELECT pg_advisory_xact_lock(hashtextextended(?,0))", ("review-policy:" + tenant,))


def effective(s, version):
    values = {
        "organization": "default",
        "workspace": "default",
        "kb": version["kb_id"],
        "type": version["kind"],
        "document": version["document_id"],
    }
    where = " OR ".join("(scope=? AND scope_id=?)" for _ in values)
    args = [version["tenant"]]
    for scope, key in values.items():
        args.extend((scope, key))
    rows = [
        dict(r) for r in s.all("SELECT * FROM review_policies WHERE tenant=? AND (" + where + ")", args)
    ]
    ordered = sorted(rows, key=lambda r: list(values).index(r["scope"]))
    token = hashlib.sha256(
        json.dumps(
            [
                "review-policy-v1",
                [(r["scope"], r["scope_id"], r["mode"], r["mandatory"], r["version"]) for r in ordered],
            ],
            separators=(",", ":"),
        ).encode()
    ).hexdigest()
    layers = [
        PolicyLayer(scope=r["scope"], mode=r["mode"], mandatory=bool(r["mandatory"])) for r in ordered
    ]
    return (
        token,
        layers,
        [{k: r[k] for k in ("scope", "scope_id", "mode", "mandatory", "version")} for r in ordered],
    )


def check_scope(s, member, scope, scope_id):
    if scope in {"organization", "workspace"}:
        require_manager(s, member)
        if scope_id != "default":
            raise Problem(422, "unknown_workspace")
        return None
    if scope == "type":
        require_manager(s, member)
        return None
    if scope == "kb":
        manage(s, member, scope_id)
        return scope_id
    if scope == "document":
        return head(s, member, scope_id)["kb_id"]
    raise Problem(422, "invalid_policy_scope")


def write(s, member, scope, scope_id, body):
    kb = check_scope(s, member, scope, scope_id)
    # Serialize against activation/approval across this tenant without changing unrelated policies.
    lock_policy(s, member["tenant"])
    row = s.one(
        "SELECT version FROM review_policies WHERE tenant=? AND scope=? AND scope_id=?",
        (member["tenant"], scope, scope_id),
    )
    current = row["version"] if row else 0
    if current != body.expected_version:
        raise Problem(409, "stale_policy")
    s.execute(
        """INSERT INTO review_policies VALUES (?,?,?,?,?,?,?,?,?)
        ON CONFLICT(tenant,scope,scope_id) DO UPDATE SET mode=excluded.mode,mandatory=excluded.mandatory,
        version=excluded.version,updated_by=excluded.updated_by,updated=excluded.updated""",
        (
            member["tenant"],
            scope,
            scope_id,
            kb,
            body.mode,
            int(body.mandatory),
            current + 1,
            member["user_id"],
            time.time(),
        ),
    )
    s.execute(
        "INSERT INTO review_policy_history VALUES (?,?,?,?,?,?,?,?,?,?)",
        (
            member["tenant"],
            scope,
            scope_id,
            kb,
            current + 1,
            body.mode,
            int(body.mandatory),
            member["user_id"],
            body.reason,
            time.time(),
        ),
    )
    return {
        "scope": scope,
        "scope_id": scope_id,
        "version": current + 1,
        "mode": body.mode,
        "mandatory": body.mandatory,
    }

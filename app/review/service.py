"""Immutable correction revisions and revision-bound approvals, in the existing SQL transaction."""

import copy
import hashlib
import json
import time
import unicodedata
from uuid import uuid4

from pydantic import ValidationError

from app.core.errors import Problem
from app.db.review import enabled
from app.ingest.canonical import CanonicalDocument
from app.ingest.quality import assess, decide_review
from app.ingest.text_decoding import MAX_TEXT
from app.ingest.txt import head
from app.review.policies import effective, lock_policy
from app.services.document_quality import load_snapshot

WHERE = "tenant=? AND kb_id=? AND document_id=? AND revision=?"


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def machine_hash(doc):
    return hashlib.sha256(doc.model_dump_json(exclude_none=True).encode()).hexdigest()


def audit(s, scope, actor, action, reason, revision=None, payload_hash=None):
    s.execute(
        "INSERT INTO review_audit VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            *scope,
            uuid4().hex,
            revision,
            actor,
            action,
            reason,
            payload_hash,
            time.time(),
        ),
    )


def version_for(s, member, doc, rev, *, lock=False):
    if not enabled(s, member["tenant"]):
        raise Problem(404, "review_not_enabled")
    h = head(s, member, doc, lock=lock)
    scope = (member["tenant"], h["kb_id"], doc, rev)
    v = s.one("SELECT * FROM doc_versions WHERE " + WHERE, scope)
    if not v:
        raise Problem(404, "version_not_found")
    state = s.one(
        "SELECT * FROM review_states WHERE " + WHERE + (s.lock if lock else ""), scope
    )
    if not state:
        raise Problem(409, "review_not_ready")
    return scope, v, dict(state), h


def payload_at(s, scope, revision):
    row = s.one(
        "SELECT payload_json,payload_hash FROM review_revisions WHERE "
        + WHERE
        + " AND content_revision=?",
        (*scope, revision),
    )
    if not row:
        raise Problem(503, "review_integrity_failed")
    try:
        payload = json.loads(row["payload_json"])
        if digest(payload) != row["payload_hash"]:
            raise ValueError("hash")
        return payload, row["payload_hash"]
    except (ValueError, TypeError):
        raise Problem(503, "review_integrity_failed") from None


def project(machine, payload):
    if payload.get("machine_hash") != machine_hash(machine):
        raise Problem(503, "review_integrity_failed")
    data = machine.model_dump()
    by_id = {b["block_id"]: b for b in data["blocks"]}
    order = payload["order"]
    if len(order) != len(by_id) or set(order) != set(by_id):
        raise Problem(503, "review_integrity_failed")
    from app.review.context import heading_paths

    paths = heading_paths(machine, payload["changes"])
    result = []
    for key in order:
        block = by_id[key]
        change = payload["changes"].get(key, {})
        if change.get("irrelevant"):
            continue
        if "text" in change:
            block["text"] = change["text"]
            if block.get("structure"):
                from app.ingest.txt_structure import structure as make_structure

                block["structure"] = make_structure(
                    block["text"], inferred=block["structure"]["inferred"]
                )
        block["heading_path"] = paths[key]
        block["reading_order"] = len(result)
        result.append(block)
    if sum(len(block["text"]) for block in result) > MAX_TEXT:
        raise Problem(422, "review_content_limit")
    data["blocks"] = result
    try:
        return CanonicalDocument.model_validate(data)
    except ValidationError:
        raise Problem(422, "invalid_review_content") from None


def report_for(s, v, scope, payload):
    machine = load_snapshot(s, v, scope)
    doc = project(machine, payload)
    machine_sources = {}
    for r in s.all(
        "SELECT source_id,source_text,locator_json FROM source_units WHERE " + WHERE,
        scope,
    ):
        try:
            machine_sources[r["source_id"]] = {
                "text": r["source_text"],
                "location": json.loads(r["locator_json"]),
            }
        except (ValueError, TypeError):
            raise Problem(503, "source_integrity_failed") from None
    base = assess(machine, sources=machine_sources)
    report = assess(doc)
    issues = [i.model_dump(mode="json") for i in report.issues]
    issues.extend(
        i.model_dump(mode="json") for i in base.issues if i.severity == "CRITICAL"
    )
    for issue in issues:
        issue["resolution_status"] = (
            "resolved" if issue["issue_id"] in payload["resolved"] else "unresolved"
        )
    return machine, doc, issues, report


def view(s, member, doc, rev, cursor=0, limit=10):
    scope, v, state, h = version_for(s, member, doc, rev)
    payload, phash = payload_at(s, scope, state["draft_revision"])
    machine, projected, issues, report = report_for(s, v, scope, payload)
    token, layers, policy = effective(s, v)
    decision = decide_review(report, layers)
    orig = {b.block_id: b for b in machine.blocks}
    edited = {b.block_id: b for b in projected.blocks}
    blocks = [
        {
            "block_id": key,
            "block_type": orig[key].block_type,
            "provenance": orig[key].provenance.model_dump(exclude_none=True),
            "machine_text": orig[key].text,
            "text": payload["changes"].get(key, {}).get("text", orig[key].text),
            "irrelevant": key not in edited,
            "source_refs": [
                r.model_dump(exclude_none=True) for r in orig[key].source_refs
            ],
            "heading_path": edited.get(key, orig[key]).heading_path,
            "reading_order": n,
        }
        for n, key in enumerate(payload["order"])
    ]
    active = s.one(
        "SELECT content_revision,policy_token,profile,chunk_count FROM review_index_heads WHERE "
        + WHERE,
        scope,
    )
    valid_active = bool(
        active and active["policy_token"] == token and not h["review_suspended"]
    )
    event = s.one(
        "SELECT state,error FROM review_events WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, state["approved_revision"] or 0, token),
    )
    status = state["review_status"]
    if status == "human_approved" and state["approved_policy_token"] != token:
        status = "invalidated"
    return {
        "document_id": doc,
        "filename": v["filename"],
        "text_encoding": dict(v).get("text_encoding"),
        "document_version": rev,
        "content_revision": state["draft_revision"],
        "revision_id": "content_" + phash[:32],
        "policy_token": token,
        "policy": policy,
        "review_mode": decision.mode,
        "mandatory_scopes": decision.mandatory_scopes,
        "review_status": status,
        "suspended": bool(h["review_suspended"]),
        "availability_status": (
            "suspended"
            if h["review_suspended"]
            else "ready" if valid_active else "not_ready"
        ),
        "indexing_status": event["state"] if event else None,
        "indexing_error": event["error"] if event else None,
        "approved_revision": state["approved_revision"],
        "active_content_revision": active["content_revision"] if valid_active else None,
        "issue_count": len(issues),
        "blocking_issues": sum(i["severity"] in {"ERROR", "CRITICAL"} for i in issues),
        "unresolved_issues": sum(
            i["resolution_status"] == "unresolved" and i["severity"] != "INFO"
            for i in issues
        ),
        "unverified_machine_checks": report.unverified_checks,
        "block_order": payload["order"],
        "block_count": len(blocks),
        "blocks": blocks[cursor : cursor + limit],
        "next_cursor": cursor + limit if cursor + limit < len(blocks) else None,
        "issues": issues[cursor : cursor + limit],
        "issues_next_cursor": cursor + limit if cursor + limit < len(issues) else None,
    }


def check_expected(state, expected):
    if state["draft_revision"] != expected:
        raise Problem(409, "stale_review_revision")


def append(s, scope, state, payload, actor, reason, action):
    if not reason.strip():
        raise Problem(422, "reason_required")
    revision = state["draft_revision"] + 1
    phash = digest(payload)
    s.execute(
        "INSERT INTO review_revisions VALUES (?,?,?,?,?,?,?,?,?,?)",
        (*scope, revision, encoded(payload), phash, actor, reason, time.time()),
    )
    changed = s.execute(
        "UPDATE review_states SET draft_revision=?,review_status='in_review',updated=? WHERE "
        + WHERE
        + " AND draft_revision=?",
        (revision, time.time(), *scope, state["draft_revision"]),
    )
    if changed.rowcount != 1:
        raise Problem(409, "stale_review_revision")
    audit(s, scope, actor, action, reason, revision, phash)
    return {
        "content_revision": revision,
        "revision_id": "content_" + phash[:32],
        "review_status": "in_review",
    }


def save(s, member, doc, rev, body):
    scope, v, state, _ = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    payload, _ = payload_at(s, scope, state["draft_revision"])
    machine = load_snapshot(s, v, scope)
    valid = {b.block_id for b in machine.blocks}
    if len({c.block_id for c in body.changes}) != len(body.changes):
        raise Problem(422, "duplicate_block_change")
    updated = copy.deepcopy(payload)
    for change in body.changes:
        if change.block_id not in valid:
            raise Problem(422, "unknown_block")
        if change.reset:
            updated["changes"].pop(change.block_id, None)
        else:
            item = {
                **updated["changes"].get(change.block_id, {}),
                "irrelevant": change.irrelevant,
                "reason": change.reason,
            }
            if change.text is not None:
                item["text"] = unicodedata.normalize(
                    "NFC", change.text.replace("\r\n", "\n").replace("\r", "\n")
                )
            updated["changes"][change.block_id] = item
    if body.order is not None:
        if len(body.order) != len(valid) or set(body.order) != valid:
            raise Problem(422, "invalid_reading_order")
        updated["order"] = body.order
    project(machine, updated)
    # A correction creates a new content revision and invalidates old issue acknowledgements.
    updated["resolved"] = {}
    return append(
        s, scope, state, updated, member["user_id"], body.reason, "correction"
    )


def resolve(s, member, doc, rev, body):
    scope, v, state, _ = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    payload, _ = payload_at(s, scope, state["draft_revision"])
    _, _, issues, _ = report_for(s, v, scope, payload)
    known = {i["issue_id"]: i for i in issues}
    for key in body.issue_ids:
        if key not in known:
            raise Problem(409, "stale_quality_issue")
        if known[key]["severity"] in {"ERROR", "CRITICAL"}:
            raise Problem(409, "blocking_issue_not_resolvable")
        payload["resolved"][key] = {
            "actor": member["user_id"],
            "reason": body.reason,
            "at": time.time(),
        }
    return append(s, scope, state, payload, member["user_id"], body.reason, "resolve")


def approve(s, member, doc, rev, body):
    scope, v, state, _h = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    lock_policy(s, member["tenant"])
    token, _, _ = effective(s, v)
    if token != body.policy_token:
        raise Problem(409, "stale_review_policy")
    payload, phash = payload_at(s, scope, state["draft_revision"])
    _, _, issues, _ = report_for(s, v, scope, payload)
    if any(i["severity"] in {"ERROR", "CRITICAL"} for i in issues):
        raise Problem(409, "blocking_quality_issues")
    if any(
        i["severity"] != "INFO" and i["resolution_status"] != "resolved" for i in issues
    ):
        raise Problem(409, "review_incomplete")
    if state["review_status"] == "rejected":
        raise Problem(409, "review_rejected")
    cr = state["draft_revision"]
    s.execute(
        "INSERT INTO review_approvals VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
        (*scope, cr, token, phash, member["user_id"], time.time()),
    )
    row = s.one(
        "SELECT event_id FROM review_events WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, cr, token),
    )
    event = row["event_id"] if row else "ri_" + uuid4().hex
    if not row:
        s.execute(
            """INSERT INTO review_events
            (tenant,kb_id,document_id,revision,event_id,content_revision,policy_token,state,owner,attempts,wake_at,error,created)
            VALUES (?,?,?,?,?,?,?,'queued',NULL,0,?,NULL,?)""",
            (*scope, event, cr, token, time.time(), time.time()),
        )
    s.execute(
        "UPDATE review_states SET approved_revision=?,approved_policy_token=?,review_status='human_approved',updated=? WHERE "
        + WHERE,
        (cr, token, time.time(), *scope),
    )
    audit(s, scope, member["user_id"], "approve", body.reason, cr, phash)
    return {
        "content_revision": cr,
        "review_status": "human_approved",
        "index_event_id": event,
    }


def reject(s, member, doc, rev, body):
    scope, _, state, _ = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    s.execute(
        "UPDATE review_states SET review_status='rejected',updated=? WHERE " + WHERE,
        (time.time(), *scope),
    )
    if state["approved_revision"] == state["draft_revision"]:
        s.execute(
            "UPDATE doc_heads SET review_suspended=1 WHERE tenant=? AND document_id=?",
            (scope[0], doc),
        )
    audit(s, scope, member["user_id"], "reject", body.reason, state["draft_revision"])
    return {"content_revision": state["draft_revision"], "review_status": "rejected"}


def suspend(s, member, doc, rev, body):
    scope, _, state, _ = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    s.execute(
        "UPDATE doc_heads SET review_suspended=? WHERE tenant=? AND document_id=?",
        (int(body.suspended), scope[0], doc),
    )
    if body.suspended:
        s.execute(
            """UPDATE review_events SET state='cancelled',owner=NULL,error='document_suspended'
            WHERE tenant=? AND document_id=? AND state IN ('queued','running')""",
            (scope[0], doc),
        )
    else:
        s.execute(
            """UPDATE review_events SET state='queued',owner=NULL,wake_at=?,error=NULL,attempts=0
            WHERE tenant=? AND document_id=? AND state='cancelled' AND error='document_suspended'""",
            (time.time(), scope[0], doc),
        )
    audit(
        s,
        scope,
        member["user_id"],
        "suspend" if body.suspended else "resume",
        body.reason,
        state["draft_revision"],
    )
    return {"suspended": body.suspended}


def retry(s, member, doc, rev, body):
    scope, v, state, h = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    token, _, _ = effective(s, v)
    if (
        h["review_suspended"]
        or state["review_status"] != "human_approved"
        or state["approved_policy_token"] != token
    ):
        raise Problem(409, "approval_required")
    row = s.one(
        "SELECT event_id,state FROM review_events WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, state["approved_revision"], token),
    )
    if not row or row["state"] not in {"failed", "cancelled"}:
        raise Problem(409, "retry_not_available")
    s.execute(
        "UPDATE review_events SET state='queued',owner=NULL,attempts=0,wake_at=?,error=NULL WHERE event_id=?",
        (time.time(), row["event_id"]),
    )
    audit(
        s,
        scope,
        member["user_id"],
        "retry_index",
        body.reason,
        state["approved_revision"],
    )
    return {"index_event_id": row["event_id"], "state": "queued"}


def reindex(s, member, doc, rev, body):
    scope, v, state, h = version_for(s, member, doc, rev, lock=True)
    check_expected(state, body.expected_revision)
    lock_policy(s, member["tenant"])
    token, _, _ = effective(s, v)
    if token != body.policy_token:
        raise Problem(409, "stale_review_policy")
    if (
        h["review_suspended"]
        or state["review_status"] != "human_approved"
        or state["approved_revision"] != state["draft_revision"]
        or state["approved_policy_token"] != token
    ):
        raise Problem(409, "approval_required")
    row = s.one(
        "SELECT event_id,state FROM review_events WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, state["approved_revision"], token),
    )
    if not row or row["state"] not in {"ready", "failed", "cancelled"}:
        raise Problem(409, "reindex_not_available")
    s.execute(
        "UPDATE review_events SET state='queued',owner=NULL,attempts=0,wake_at=?,error=NULL WHERE event_id=?",
        (time.time(), row["event_id"]),
    )
    audit(
        s,
        scope,
        member["user_id"],
        "reindex_approved",
        body.reason,
        state["approved_revision"],
    )
    return {"index_event_id": row["event_id"], "state": "queued"}


def perform(s, member, doc, rev, key, action, body):
    # Authorize even idempotent replays after permission revocation.
    _scope, _, _, _ = version_for(s, member, doc, rev, lock=False)
    if s.pg:
        s.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(?,0))",
            (encoded([member["tenant"], member["user_id"], key]),),
        )
    fingerprint = digest([doc, rev, action, body.model_dump(mode="json")])
    prior = s.one(
        "SELECT fingerprint,response_json FROM review_actions WHERE tenant=? AND user_id=? AND request_key=?",
        (member["tenant"], member["user_id"], key),
    )
    if prior:
        if prior["fingerprint"] != fingerprint:
            raise Problem(409, "idempotency_conflict")
        return json.loads(prior["response_json"])
    functions = {
        "save": save,
        "resolve": resolve,
        "approve": approve,
        "reject": reject,
        "suspend": suspend,
        "retry": retry,
        "reindex": reindex,
    }
    response = functions[action](s, member, doc, rev, body)
    s.execute(
        "INSERT INTO review_actions VALUES (?,?,?,?,?,?)",
        (
            member["tenant"],
            member["user_id"],
            key,
            fingerprint,
            encoded(response),
            time.time(),
        ),
    )
    return response

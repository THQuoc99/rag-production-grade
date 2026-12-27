"""Authorized callers load a revision-scoped snapshot; no original content is logged."""

import json
from pydantic import ValidationError
from app.core.errors import Problem
from app.db.canonical import installed
from app.ingest.canonical import CanonicalDocument
from app.ingest.quality import assess, decide_review


def load_snapshot(s, version, scope):
    if not installed(s):
        raise Problem(404, "canonical_not_found")
    row = s.one(
        "SELECT payload_json FROM canonical_documents WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
        scope,
    )
    if not row:
        raise Problem(404, "canonical_not_found")
    try:
        doc = CanonicalDocument.model_validate_json(row["payload_json"])
    except ValidationError:
        raise Problem(503, "canonical_integrity_failed") from None
    if (doc.tenant_id, doc.kb_id, doc.document_id, doc.document_version) != tuple(
        scope
    ) or doc.source_sha256 != version["sha256"]:
        raise Problem(503, "canonical_integrity_failed")
    return doc


def quality_report(s, version, scope, cursor=0, limit=50):
    doc = load_snapshot(s, version, scope)
    rows = s.all(
        "SELECT source_id,source_text,locator_json FROM source_units WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
        scope,
    )
    try:
        sources = {
            r["source_id"]: {"text": r["source_text"], "location": json.loads(r["locator_json"])}
            for r in rows
        }
    except (ValueError, TypeError):
        raise Problem(503, "source_integrity_failed") from None
    report = assess(doc, sources=sources)
    policy = decide_review(report)
    payload = report.model_dump(mode="json")
    count = len(payload["issues"])
    payload["issues"] = payload["issues"][cursor : cursor + limit]
    payload.update(
        issue_count=count,
        next_cursor=cursor + limit if cursor + limit < count else None,
        review_mode=policy.mode,
        review_decision=policy.decision,
        review_reasons=policy.reasons,
    )
    return payload

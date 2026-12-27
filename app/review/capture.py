"""Park extraction before embedding. Originals and machine sources remain immutable."""

import time

from app.ingest.derived_assets import insert as insert_derived
from app.ingest.derived_assets import put as put_derived
from app.ingest.document_formats import extension
from app.ingest.objects import verify
from app.review.service import audit, digest, encoded, machine_hash

WHERE = "tenant=? AND kb_id=? AND document_id=? AND revision=?"


def capture(worker, job, version, raw, canonical, derived=None):
    scope = (job["tenant"], job["kb_id"], job["document_id"], job["revision"])
    if not worker.renew(job):
        return
    key = (
        f"{worker.prefix}{scope[0]}/kb/{scope[1]}/documents/{scope[2]}/revisions/{scope[3]}/"
        f"{int(time.time())}_{job['owner']}."
        + extension(
            version["filename"],
            allow_legacy_doc=True,
            allow_images=canonical.source_format == "image",
        )
    )
    worker.store.put(worker.store.originals, key, raw)
    derived_key = None
    committed = False
    try:
        verify(worker.store, worker.store.originals, key, version)
        if derived:
            derived_key = put_derived(worker, scope, *derived)
        with worker.db.session(write=True) as s:
            if not worker._current(s, job):
                return
            s.execute(
                "INSERT INTO canonical_documents VALUES (?,?,?,?,?,?)",
                (
                    *scope,
                    canonical.schema_version,
                    canonical.model_dump_json(exclude_none=True),
                ),
            )
            if derived:
                insert_derived(s, worker, scope, derived[0], derived_key)
            for source in canonical.reader_payload()["sources"]:
                s.execute(
                    "INSERT INTO source_units VALUES (?,?,?,?,?,?,?)",
                    (
                        *scope,
                        source["source_id"],
                        source["text"],
                        encoded(source["locator"]),
                    ),
                )
            payload = {
                "machine_hash": machine_hash(canonical),
                "changes": {},
                "order": [b.block_id for b in canonical.blocks],
                "resolved": {},
            }
            phash = digest(payload)
            s.execute(
                "INSERT INTO review_revisions VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    *scope,
                    1,
                    encoded(payload),
                    phash,
                    "machine",
                    "machine_extraction",
                    time.time(),
                ),
            )
            s.execute(
                "INSERT INTO review_states VALUES (?,?,?,?,1,NULL,NULL,'needs_review',?)",
                (*scope, time.time()),
            )
            s.execute(
                "UPDATE doc_versions SET object_key=? WHERE " + WHERE, (key, *scope)
            )
            s.execute(
                "UPDATE jobs SET state='queued',owner=NULL,wake_at=?,error=NULL WHERE job_id=?",
                (time.time(), job["job_id"]),
            )
            audit(s, scope, "system", "extraction", "machine_extraction", 1, phash)
        committed = True
    finally:
        if committed:
            worker._discard(worker.store.quarantine, version["quarantine"])
        else:
            worker._discard(worker.store.originals, key)
            if derived_key:
                worker._discard(worker.store.originals, derived_key)


def axes(s, tenant, kb, doc, rev):
    from app.db.review import enabled

    if not enabled(s, tenant):
        return {}
    scope = tenant, kb, doc, rev
    state = s.one("SELECT * FROM review_states WHERE " + WHERE, scope)
    h = s.one(
        "SELECT review_suspended FROM doc_heads WHERE tenant=? AND document_id=?",
        (tenant, doc),
    )
    if not state:
        return {
            "processing_status": "extracting",
            "review_status": "not_started",
            "availability_status": "not_ready",
        }
    from app.review.policies import effective

    v = s.one("SELECT * FROM doc_versions WHERE " + WHERE, scope)
    token, _, _ = effective(s, v)
    pointer = s.one("SELECT * FROM review_index_heads WHERE " + WHERE, scope)
    current = bool(pointer and pointer["policy_token"] == token)
    suspended = bool(h and h["review_suspended"])
    event = s.one(
        "SELECT state,error FROM review_events WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, state["approved_revision"] or 0, token),
    )
    indexed_approved = (
        current and pointer["content_revision"] == state["approved_revision"]
    )
    stage = (
        "completed"
        if indexed_approved
        else (
            "indexing"
            if event and event["state"] in {"queued", "running"}
            else (
                "failed"
                if event and event["state"] == "failed"
                else "waiting_for_review"
            )
        )
    )
    review = state["review_status"]
    if review == "human_approved" and state["approved_policy_token"] != token:
        review = "invalidated"
    if state["draft_revision"] != state["approved_revision"] or review in {
        "needs_review",
        "in_review",
        "rejected",
        "invalidated",
    }:
        stage = "waiting_for_review"
    result = {
        "processing_status": stage,
        "review_status": review,
        "availability_status": (
            "suspended" if suspended else "ready" if current else "not_ready"
        ),
        "content_revision": state["draft_revision"],
        "active_content_revision": pointer["content_revision"] if current else None,
        "state": (
            "ready"
            if stage == "completed"
            else (
                "running"
                if stage == "indexing"
                else "failed" if stage == "failed" else "waiting_for_review"
            )
        ),
    }
    if current:
        result["report"] = {
            "reader": pointer["profile"].split("/approved-v1/", 1)[0],
            "format": v["filename"].rsplit(".", 1)[-1],
            "source_count": s.one(
                "SELECT count(*) n FROM review_sources WHERE "
                + WHERE
                + " AND content_revision=?",
                (*scope, pointer["content_revision"]),
            )["n"],
            "chunk_count": pointer["chunk_count"],
            "new_vectors": pointer["new_vectors"],
            "reused_vectors": pointer["reused_vectors"],
        }
    return result

"""Lease-fenced approved revision indexing. Reuses existing splitter, embedder and scoped cache."""

import json
import logging
import time
from uuid import uuid4

from app.core.errors import Problem, ProviderError
from app.core.text import normalize
from app.db.database import encode_vector
from app.db.review import installed
from app.ingest.document_pipeline import SPLITTER, chunks
from app.ingest.objects import verify
from app.providers.embeddings import unit
from app.review.policies import effective, lock_policy
from app.review.service import WHERE, audit, digest, payload_at, report_for
from app.services.document_quality import load_snapshot


def claim(w):
    with w.db.session(write=True) as s:
        if not installed(s):
            return None
        lock = " FOR UPDATE SKIP LOCKED" if s.pg else ""
        row = s.one(
            """SELECT * FROM review_events WHERE state IN ('queued','running')
            AND wake_at<=? ORDER BY wake_at,event_id LIMIT 1""" + lock,
            (time.time(),),
        )
        if not row:
            return None
        event = dict(row)
        event["owner"] = uuid4().hex
        event["attempts"] += 1
        s.execute(
            "UPDATE review_events SET state='running',owner=?,attempts=?,wake_at=? WHERE event_id=?",
            (
                event["owner"],
                event["attempts"],
                time.time() + w.cfg.lease_seconds,
                event["event_id"],
            ),
        )
        return event


def renew(w, event):
    with w.db.session(write=True) as s:
        now = time.time()
        return bool(
            s.execute(
                """UPDATE review_events SET wake_at=? WHERE event_id=? AND owner=?
                AND state='running' AND wake_at>?""",
                (now + w.cfg.lease_seconds, event["event_id"], event["owner"], now),
            ).rowcount
        )


def current(s, event):
    return s.one(
        """SELECT 1 FROM review_events WHERE event_id=? AND owner=? AND state='running' AND wake_at>?"""
        + s.lock,
        (event["event_id"], event["owner"], time.time()),
    )


def scope_of(event):
    return tuple(event[k] for k in ("tenant", "kb_id", "document_id", "revision"))


def approved_context(s, event, lock=False):
    scope = scope_of(event)
    h = s.one(
        "SELECT * FROM doc_heads WHERE tenant=? AND document_id=?"
        + (s.lock if lock else ""),
        (scope[0], scope[2]),
    )
    if not h or h["deleted"] or h["review_suspended"]:
        raise Problem(409, "document_unavailable")
    state = s.one("SELECT * FROM review_states WHERE " + WHERE, scope)
    v = s.one("SELECT * FROM doc_versions WHERE " + WHERE, scope)
    if lock:
        lock_policy(s, scope[0])
    if not state or not v:
        raise Problem(409, "review_revision_unavailable")
    token, _, _ = effective(s, v)
    if (
        state["approved_revision"] != event["content_revision"]
        or state["approved_policy_token"] != event["policy_token"]
        or token != event["policy_token"]
    ):
        raise Problem(409, "stale_approval")
    approval = s.one(
        "SELECT payload_hash FROM review_approvals WHERE "
        + WHERE
        + " AND content_revision=? AND policy_token=?",
        (*scope, event["content_revision"], token),
    )
    payload, phash = payload_at(s, scope, event["content_revision"])
    if not approval or approval["payload_hash"] != phash:
        raise Problem(409, "invalid_approval")
    return v, payload


def process(w, event):
    runtime = (
        getattr(w, "approved_runtime", None)
        if event["tenant"] in getattr(w, "approved_tenants", ())
        else None
    )
    if runtime:

        def guard():
            with w.db.session() as session:
                approved_context(session, event)
            return renew(w, event)

        with runtime.operation(guard):
            return _process(w, event)
    return _process(w, event)


def _process(w, event):
    scope = scope_of(event)
    cr = event["content_revision"]
    token = event["policy_token"]
    with w.db.session() as s:
        version, payload = approved_context(s, event)
        machine = load_snapshot(s, version, scope)
        _, doc, issues, _ = report_for(s, version, scope, payload)
        if any(i["severity"] in {"ERROR", "CRITICAL"} for i in issues):
            raise Problem(409, "blocking_quality_issues")
    if not renew(w, event):
        return
    verify(w.store, w.store.originals, version["object_key"], version)
    parsed = doc.reader_payload()
    machine_by = {b.block_id: b for b in machine.blocks}
    approved_by = {b.block_id: b for b in doc.blocks}
    sources = []
    for source in parsed["sources"]:
        block_id = source["source_id"]
        source["source_id"] = "rs_" + digest([*scope, cr, block_id])[:32]
        source["original_block_id"] = block_id
        sources.append(source)
    runtime = (
        getattr(w, "approved_runtime", None)
        if scope[0] in getattr(w, "approved_tenants", ())
        else None
    )
    embedder = runtime or w.embedder
    if doc.chunking_mode and not runtime:
        raise Problem(503, "token_chunking_runtime_required")
    dimensions = runtime.dimensions if runtime else 384
    if runtime:
        from app.ingest.approved_chunking import build_plan

        sources, parts, chunk_profile = build_plan(
            doc, (*scope, cr, token), runtime, getattr(w, "chunk_policy", None)
        )
        profile = (
            doc.reader_version + "/approved-v2/" + chunk_profile + "/" + runtime.profile
        )
    else:
        model = getattr(w.embedder, "profile", "hash-384-v1")
        profile = doc.reader_version + "/approved-v1/" + SPLITTER + "/" + model + "/384"
        parts = chunks(parsed, version["title"], (*scope, cr, token, profile))
    by_source = {r["source_id"]: r for r in sources}
    vectors = {}
    pending = {}
    with w.db.session() as s:
        for part in parts:
            key = part["input_sha"]
            if key in vectors or key in pending:
                continue
            cached = s.one(
                """SELECT vector_json FROM vector_reuse
                WHERE tenant=? AND kb_id=? AND document_id=? AND profile=? AND input_sha=?""",
                (*scope[:3], profile, key),
            )
            if cached:
                vectors[key] = unit(json.loads(cached["vector_json"]), dimensions)
            else:
                pending[key] = part["input"]
    new = {}
    items = list(pending.items())
    batches = []
    for item in items:
        if (
            not batches
            or len(batches[-1]) == 32
            or (
                runtime
                and sum(runtime.count(value) for _, value in [*batches[-1], item])
                > runtime.batch_tokens
            )
        ):
            batches.append([])
        batches[-1].append(item)
    for batch in batches:
        if not renew(w, event):
            return
        values = embedder.embed([v for _, v in batch])
        if len(values) != len(batch):
            raise Problem(422, "embedding_count_mismatch")
        for (key, _), value in zip(batch, values, strict=True):
            new[key] = vectors[key] = unit(value, dimensions)
    if not renew(w, event):
        return
    with w.db.session(write=True) as s:
        current_version, current_payload = approved_context(s, event, lock=True)
        _, _, issues, _ = report_for(s, current_version, scope, current_payload)
        if any(i["severity"] in {"ERROR", "CRITICAL"} for i in issues):
            raise Problem(409, "blocking_quality_issues")
        if not current(s, event):
            return
        previous = s.one(
            """SELECT v.valid_from FROM doc_versions v JOIN review_index_heads i
            USING(tenant,kb_id,document_id,revision) WHERE v.tenant=? AND v.kb_id=? AND v.document_id=?
            AND v.revision<? ORDER BY v.revision DESC LIMIT 1""",
            (*scope[:3], scope[3]),
        )
        if previous and version["valid_from"] < previous["valid_from"]:
            raise Problem(409, "schedule_conflict")
        for source in sources:
            s.execute(
                "INSERT INTO review_sources VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                (
                    *scope,
                    cr,
                    source["source_id"],
                    source["original_block_id"],
                    source["text"],
                    json.dumps(source["locator"]),
                ),
            )
        cast = "CAST(? AS vector)" if s.pg else "?"
        for position, part in enumerate(parts):
            source = by_source[part["source_id"]]
            if source["text"][part["start"] : part["end"]] != part["text"]:
                raise Problem(422, "invalid_offsets")
            original = machine_by[source["original_block_id"]]
            loc = part["locator"]
            changed = (
                any(
                    approved_by[key].text != machine_by[key].text
                    or approved_by[key].heading_path != machine_by[key].heading_path
                    for key in source["original_block_ids"]
                )
                if runtime
                else source["text"] != original.text
                or part["locator"].get("section_path", []) != original.heading_path
            )
            if changed and loc["kind"] == "line":
                loc.update(
                    line_start=original.source_refs[0].location.line_start,
                    line_end=original.source_refs[0].location.line_end,
                )
            loc.update(
                content_revision=cr,
                original_block_id=original.block_id,
                source_layer="approved_correction" if changed else "approved_machine",
                original_source_ref=original.source_refs[0].model_dump(
                    exclude_none=True
                ),
            )
            s.execute(
                "INSERT INTO review_chunks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
                + cast
                + ",?) ON CONFLICT DO NOTHING",
                (
                    *scope,
                    cr,
                    token,
                    profile,
                    position,
                    part["chunk_id"],
                    source["source_id"],
                    part["start"],
                    part["end"],
                    part["text"],
                    normalize(part.get("sparse_text", part["input"])),
                    encode_vector(vectors[part["input_sha"]], s.pg),
                    json.dumps(loc, ensure_ascii=False),
                ),
            )
        count = s.one(
            "SELECT count(*) n FROM review_chunks WHERE "
            + WHERE
            + " AND content_revision=? AND policy_token=? AND profile=?",
            (*scope, cr, token, profile),
        )["n"]
        if count != len(parts):
            raise Problem(422, "index_count_mismatch")
        from app.review.index_validation import validate_staging

        validate_staging(
            s, scope, cr, token, profile, sources, parts, vectors, dimensions
        )
        for key, value in new.items():
            s.execute(
                "INSERT INTO vector_reuse VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                (*scope[:3], profile, key, json.dumps(value)),
            )
        s.execute(
            """INSERT INTO review_index_heads VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(tenant,kb_id,document_id,revision) DO UPDATE SET content_revision=excluded.content_revision,
            policy_token=excluded.policy_token,profile=excluded.profile,dimensions=excluded.dimensions,
            chunk_count=excluded.chunk_count,new_vectors=excluded.new_vectors,reused_vectors=excluded.reused_vectors,
            activated=excluded.activated""",
            (
                *scope,
                cr,
                token,
                profile,
                dimensions,
                len(parts),
                len(new),
                len(parts) - len(new),
                time.time(),
            ),
        )
        s.execute(
            "UPDATE doc_versions SET valid_to=? WHERE tenant=? AND kb_id=? AND document_id=? "
            "AND revision<? AND (valid_to IS NULL OR valid_to>?)",
            (version["valid_from"], *scope[:3], scope[3], version["valid_from"]),
        )
        s.execute(
            "UPDATE review_events SET state='ready',owner=NULL,error=NULL WHERE event_id=?",
            (event["event_id"],),
        )
        s.execute(
            "UPDATE jobs SET state='ready',error=NULL,owner=NULL WHERE "
            + WHERE
            + " AND operation='index' AND state!='superseded'",
            scope,
        )
        audit(
            s,
            scope,
            "system",
            "index_activation",
            "approved_revision",
            cr,
            payload_at(s, scope, cr)[1],
        )


def fail(w, event, error, retry=False):
    with w.db.session(write=True) as s:
        if not current(s, event):
            return
        again = retry and event["attempts"] < w.cfg.attempts
        state = (
            "queued"
            if again
            else (
                "cancelled"
                if error
                in {
                    "document_unavailable",
                    "stale_approval",
                    "review_revision_unavailable",
                }
                else "failed"
            )
        )
        s.execute(
            "UPDATE review_events SET state=?,owner=NULL,error=?,wake_at=? WHERE event_id=?",
            (state, error, time.time() + 2 ** event["attempts"], event["event_id"]),
        )


def once(w):
    event = claim(w)
    if not event:
        return False
    try:
        if event["attempts"] > w.cfg.attempts:
            fail(w, event, "lease_expired")
        else:
            process(w, event)
    except Problem as error:
        fail(w, event, error.code, isinstance(error, ProviderError) and error.retryable)
    except Exception as error:  # noqa: BLE001
        logging.getLogger("rag.worker").error(
            "review_index_failed event=%s type=%s",
            event["event_id"],
            type(error).__name__,
        )
        fail(w, event, "review_index_failed", True)
    return True

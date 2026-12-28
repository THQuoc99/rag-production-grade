"""Accept an IT upload, persisting the staging object before its SQL receipt."""

import hashlib
import json
import time
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

from pydantic import Field, field_validator, model_validator

from app.core.errors import Problem, ProviderError
from app.core.types import Revision, Schema, Slug
from app.db.ingestion import storage_prefix
from app.ingest.objects import MAX_BYTES, ObjectStore, verify
from app.ingest.text_decoding import TextEncoding, decode_text


def today() -> str:
    return datetime.now(timezone(timedelta(hours=7))).date().isoformat()


class TxtMetadata(Schema):
    title: str = Field(min_length=1, max_length=240)
    domain_id: Slug
    kind: Slug
    groups: list[Slug] = Field(default_factory=list, max_length=40)
    valid_from: date
    valid_to: date | None = None
    reason: str | None = Field(default=None, min_length=1, max_length=512)
    base_revision: Revision | None = None
    text_encoding: TextEncoding = "auto"

    @field_validator("groups")
    @classmethod
    def unique_groups(cls, groups):
        return sorted(set(groups))

    @model_validator(mode="after")
    def dates(self):
        if self.valid_to and self.valid_from >= self.valid_to:
            raise ValueError("invalid range")
        return self


def validate_text(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise Problem(413, "file_too_large")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise Problem(415, "invalid_utf8") from None
    if len(text) > 1_000_000:
        raise Problem(413, "too_many_characters")
    if not text.strip():
        raise Problem(422, "empty_file")
    if data.startswith((b"%PDF-", b"PK\x03\x04", b"MZ\x90")) or any(
        ord(c) < 32 and c not in "\n\r\t" for c in text
    ):
        raise Problem(415, "invalid_txt")
    return text


def manage(s, member, kb):
    if not s.one(
        """SELECT 1 FROM kb_grants
                    WHERE tenant=? AND user_id=? AND kb_id=? AND can_manage=1""",
        (member["tenant"], member["user_id"], kb),
    ):
        raise Problem(403, "kb_forbidden")


def head(s, member, doc, *, lock=False):
    row = s.one(
        """SELECT * FROM doc_heads WHERE tenant=? AND document_id=? AND deleted=0"""
        + (s.lock if lock else ""),
        (member["tenant"], doc),
    )
    if not row:
        raise Problem(404, "document_not_found")
    manage(s, member, row["kb_id"])
    return row


def receipt(row):
    return {k: row[k] for k in ("document_id", "revision", "job_id", "state")}


def supersede(s, tenant, doc):
    s.execute(
        """UPDATE jobs SET state='superseded',owner=NULL
                 WHERE tenant=? AND document_id=? AND state IN ('queued','running')""",
        (tenant, doc),
    )


def accept(
    session,
    store: ObjectStore,
    *,
    kb,
    doc,
    request_key,
    meta,
    filename,
    data,
    allow_images=False,
):
    if (doc is None) != (meta.base_revision is None):
        raise Problem(422, "invalid_base_revision")
    from app.db.document_formats import installed
    from app.ingest.document_formats import IMAGE_MIMES, MIMES, envelope

    ext = envelope(
        filename, data, encoding=meta.text_encoding, allow_images=allow_images
    )
    resolved_encoding = (
        decode_text(data, meta.text_encoding, markdown=ext == "md").encoding
        if ext in {"txt", "md"}
        else None
    )
    business = meta.model_dump(mode="json", exclude={"text_encoding"})
    if resolved_encoding and resolved_encoding != "utf-8":
        business["text_encoding"] = resolved_encoding
    checksum = hashlib.sha256(data).hexdigest()
    fingerprint = hashlib.sha256(
        json.dumps([doc, filename, checksum, business], sort_keys=True).encode()
    ).hexdigest()

    def prepare(s, member, *, lock):
        tenant = member["tenant"]
        if ext in IMAGE_MIMES:
            from app.db.review import enabled

            if not enabled(s, tenant):
                raise Problem(409, "ocr_review_required")
        current = head(s, member, doc, lock=lock) if doc else None
        scope = current["kb_id"] if current else kb
        manage(s, member, scope)
        ids = (tenant, scope, member["user_id"], request_key)
        if lock and s.pg:
            s.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(?,0))",
                (json.dumps(ids),),
            )
        prior = s.one(
            """SELECT * FROM jobs WHERE tenant=? AND kb_id=? AND user_id=? AND request_key=?""",
            ids,
        )
        if prior:
            if prior["fingerprint"] != fingerprint:
                raise Problem(409, "idempotency_conflict")
            head(s, member, prior["document_id"])
            return scope, receipt(prior)
        if current and current["revision"] != meta.base_revision:
            raise Problem(409, "stale_revision")
        if not s.one(
            "SELECT 1 FROM domains WHERE tenant=? AND kb_id=? AND domain_id=?",
            (tenant, scope, meta.domain_id),
        ):
            raise Problem(404, "domain_not_found")
        from app.ingest.orchestration import check_quota

        check_quota(s, tenant, scope, len(data), is_new_doc=(doc is None))
        return scope, None

    with session() as (s, member):
        scope, prior = prepare(s, member, lock=False)
        if prior:
            return prior
        tenant, user = member["tenant"], member["user_id"]
        if ext != "txt" and not installed(s):
            raise Problem(503, "formats_migration_required")
        from app.db.native_text import installed as native_installed

        native = native_installed(s)
        if resolved_encoding and resolved_encoding != "utf-8" and not native:
            raise Problem(503, "native_text_migration_required")
        prefix = storage_prefix(s, store)
    document = doc or "doc_" + uuid4().hex
    rev = (meta.base_revision or 0) + 1
    job = "job_" + uuid4().hex
    stage = f"{prefix}{tenant}/kb/{scope}/staging/{int(time.time())}_{job}.{ext}"
    committed = False
    try:
        store.put(store.quarantine, stage, data)
        verify(
            store,
            store.quarantine,
            stage,
            {
                "size_bytes": len(data),
                "sha256": checksum,
                "storage_profile_id": store.profile,
                "bucket": store.originals,
            },
        )
        with session() as (s, member):
            scope, prior = prepare(s, member, lock=True)
            if prior:
                return prior
            if doc:
                s.execute(
                    "UPDATE doc_heads SET revision=? WHERE tenant=? AND document_id=?",
                    (rev, tenant, doc),
                )
                supersede(s, tenant, doc)
            else:
                s.execute(
                    "INSERT INTO doc_heads (tenant,kb_id,document_id,revision,deleted) VALUES (?,?,?,?,0)",
                    (tenant, scope, document, rev),
                )
            ids = tenant, scope, document, rev
            columns = (
                "tenant,kb_id,document_id,revision,domain_id,title,kind,groups_json,valid_from,valid_to,"
                "reason,filename,size_bytes,sha256,storage_profile_id,bucket,quarantine,media_type"
            )
            values = [
                *ids,
                meta.domain_id,
                meta.title,
                meta.kind,
                json.dumps(meta.groups),
                meta.valid_from.isoformat(),
                meta.valid_to.isoformat() if meta.valid_to else None,
                meta.reason,
                filename,
                len(data),
                checksum,
                store.profile,
                store.originals,
                stage,
                (MIMES | IMAGE_MIMES)[ext],
            ]
            if native:
                columns += ",text_encoding"
                values.append(resolved_encoding)
            s.execute(
                "INSERT INTO doc_versions ("
                + columns
                + ") VALUES ("
                + ",".join("?" for _ in values)
                + ")",
                values,
            )
            now = time.time()
            s.execute(
                """INSERT INTO jobs
                (tenant,kb_id,document_id,revision,job_id,operation,user_id,request_key,fingerprint,state,wake_at,created)
                VALUES (?,?,?,?,?,'index',?,?,?,'queued',?,?)""",
                (*ids, job, user, request_key, fingerprint, now, now),
            )
            from app.ingest.orchestration import ensure_checkpoint

            ensure_checkpoint(
                s,
                {
                    "tenant": tenant,
                    "kb_id": scope,
                    "document_id": document,
                    "revision": rev,
                    "job_id": job,
                },
                stage="queued",
                started_at=now,
            )
        committed = True
        return {
            "document_id": document,
            "revision": rev,
            "job_id": job,
            "state": "queued",
        }
    finally:
        if not committed:
            try:
                store.delete(store.quarantine, stage)
            except ProviderError:
                pass  # The orphan sweep retries after storage recovery.


def remove(s, member, doc):
    current = head(s, member, doc, lock=True)
    tenant = member["tenant"]
    s.execute(
        "UPDATE doc_heads SET deleted=1 WHERE tenant=? AND document_id=?", (tenant, doc)
    )
    supersede(s, tenant, doc)
    job = "job_" + uuid4().hex
    now = time.time()
    s.execute(
        """INSERT INTO jobs
        (tenant,kb_id,document_id,revision,job_id,operation,user_id,request_key,fingerprint,state,wake_at,created)
        VALUES (?,?,?,?,?,'purge',?,?, 'purge','queued',?,?)""",
        (
            tenant,
            current["kb_id"],
            doc,
            current["revision"],
            job,
            member["user_id"],
            "purge:" + job,
            now,
            now,
        ),
    )
    return {"job_id": job, "state": "queued"}

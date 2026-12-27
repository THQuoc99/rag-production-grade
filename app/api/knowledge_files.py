"""IT-only document routes for the separate Documents factory."""

import json
import time
from typing import Annotated, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from pydantic import Field, ValidationError

from app.core.errors import Problem
from app.core.types import Schema, Slug
from app.db.document_formats import evidence
from app.ingest.canonical import CanonicalDocument
from app.ingest.document_errors import diagnostics
from app.ingest.objects import MAX_BYTES, verify
from app.ingest.quality import QualityPageResult
from app.ingest.txt import TxtMetadata, accept, head, manage, receipt, remove, today
from app.observability.runtime import request_id


class Filters(Schema):
    q: str = Field(default="", max_length=240)
    domain: Slug | None = None
    kind: Slug | None = None
    format: Literal["txt", "md", "pdf", "docx"] | None = None
    state: (
        Literal["queued", "running", "ready", "failed", "waiting_for_review"] | None
    ) = None
    visibility: Literal["draft", "internal"] | None = None
    cursor: Slug | None = None
    limit: int = Field(default=30, ge=1, le=100)


class Page(Schema):
    cursor: int = Field(default=0, ge=0, le=3000)
    limit: int = Field(default=50, ge=1, le=100)


class QualityPage(Schema):
    cursor: int = Field(default=0, ge=0, le=30000)
    limit: int = Field(default=50, ge=1, le=100)


class Receipt(Schema):
    job_id: Slug
    document_id: Slug
    revision: int
    state: str


async def exact_form(request: Request):
    form = await request.form()
    if sorted(key for key, _ in form.multi_items()) != ["file", "metadata"]:
        raise Problem(422, "invalid_form")


def upload(
    request: Request,
    file: Annotated[UploadFile, File()],
    metadata: Annotated[str, Form()],
    idempotency_key: Annotated[Slug, Header()],
    _: Annotated[None, Depends(exact_form)],
):
    from app.ingest.document_formats import envelope

    raw = file.file.read(MAX_BYTES + 1)
    try:
        meta = TxtMetadata.model_validate_json(metadata)
    except ValidationError:
        raise Problem(422, "invalid_metadata") from None
    allow_images = getattr(request.app.state, "ocr_development", False)
    envelope(
        file.filename,
        raw,
        file.content_type or "",
        encoding=meta.text_encoding,
        allow_images=allow_images,
    )
    return {
        "request_key": idempotency_key,
        "meta": meta,
        "filename": file.filename,
        "data": raw,
        "allow_images": allow_images,
    }


def describe(row, now):
    groups = json.loads(row["groups_json"])
    active = (
        row["state"] == "ready"
        and row["valid_from"] <= now
        and (not row["valid_to"] or now < row["valid_to"])
    )
    return {
        **receipt(row),
        **{
            k: row[k]
            for k in (
                "title",
                "domain_id",
                "kind",
                "filename",
                "size_bytes",
                "sha256",
                "valid_from",
                "valid_to",
                "reason",
                "user_id",
                "created",
            )
        },
        "text_encoding": dict(row).get("text_encoding"),
        "groups": groups,
        "visibility": "internal",
        "format": row["filename"].rsplit(".", 1)[-1].lower(),
        "effective": bool(active),
    }


def describe_current(s, row, now):
    from app.db.review import enabled
    from app.review.capture import axes
    from app.review.search import ready_pointer

    item = describe(row, now)
    if not enabled(s, row["tenant"]):
        return item
    item.update(
        axes(s, row["tenant"], row["kb_id"], row["document_id"], row["revision"])
    )
    item["effective"] = (
        item.get("availability_status") == "ready"
        and row["valid_from"] <= now
        and (not row["valid_to"] or now < row["valid_to"])
    )
    candidates = s.all(
        """SELECT * FROM doc_versions WHERE tenant=? AND kb_id=? AND document_id=?
        AND valid_from<=? AND (valid_to IS NULL OR valid_to>?) ORDER BY revision DESC""",
        (row["tenant"], row["kb_id"], row["document_id"], now, now),
    )
    item["active_revision"] = None
    for version in candidates:
        try:
            ready_pointer(s, version)
            item["active_revision"] = version["revision"]
            break
        except Problem as error:
            if error.code != "version_not_approved":
                raise
    return item


JOIN = """ FROM doc_versions v JOIN jobs j USING(tenant,kb_id,document_id,revision)
           JOIN doc_heads h USING(tenant,kb_id,document_id)
           WHERE j.operation='index' AND h.deleted=0 AND v.tenant=? """
FIELDS = "SELECT v.*,j.user_id,j.created,j.job_id,j.state"


def router(session, store):
    routes = APIRouter(prefix="/v1")

    @routes.get("/document-capabilities")
    def document_capabilities(request: Request):
        from app.db.canonical import installed
        from app.ingest.document_processors import capabilities

        with session(request) as (s, member):
            from app.db.native_text import installed as native_installed
            from app.db.review import enabled as review_enabled

            reviewing = review_enabled(s, member["tenant"])
            result = dict(
                capabilities(installed(s), native_installed(s)),
                review_enabled=reviewing,
            )
            if getattr(request.app.state, "ocr_development", False) and reviewing:
                from app.ingest.document_formats import IMAGE_MIMES
                from app.ingest.image_ocr import model_paths

                model_paths()
                result["formats"] += [
                    {"extension": ext, "mime_type": mime}
                    for ext, mime in IMAGE_MIMES.items()
                ]
                result["ocr_development_only"] = True
            return result

    @routes.post("/kbs/{kb}/documents", status_code=202, response_model=Receipt)
    def create(request: Request, kb: Slug, body: Annotated[dict, Depends(upload)]):
        return accept(lambda: session(request), store, kb=kb, doc=None, **body)

    @routes.post("/documents/{doc}/versions", status_code=202, response_model=Receipt)
    def revise(request: Request, doc: Slug, body: Annotated[dict, Depends(upload)]):
        return accept(lambda: session(request), store, kb=None, doc=doc, **body)

    @routes.get("/jobs/{job}")
    def status(request: Request, job: Slug):
        with session(request) as (s, member):
            row = s.one(
                """SELECT j.* FROM jobs j JOIN doc_heads h USING(tenant,kb_id,document_id)
                       WHERE j.tenant=? AND job_id=? AND (h.deleted=0 OR operation='purge')""",
                (member["tenant"], job),
            )
            if not row:
                raise Problem(404, "job_not_found")
            manage(s, member, row["kb_id"])
            from app.db.document_formats import installed

            report = (
                s.one(
                    "SELECT reader,format,source_count,chunk_count,new_vectors,reused_vectors FROM ingestion_reports WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
                    (row["tenant"], row["kb_id"], row["document_id"], row["revision"]),
                )
                if installed(s)
                else None
            )
            from app.review.capture import axes

            review = axes(
                s, member["tenant"], row["kb_id"], row["document_id"], row["revision"]
            )
            return {
                "report": dict(report) if report else None,
                "error_info": diagnostics(row["error"]),
                **receipt(row),
                "attempts": row["attempts"],
                "error": row["error"],
                "operation": row["operation"],
                **(review if row["operation"] == "index" else {}),
            }

    @routes.get("/kbs/{kb}/documents")
    def listing(request: Request, kb: Slug, filters: Annotated[Filters, Query()]):
        with session(request) as (s, member):
            manage(s, member, kb)
            now = today()
            sql = (
                FIELDS
                + """,(SELECT MAX(a.revision) FROM doc_versions a WHERE a.tenant=v.tenant
                  AND a.document_id=v.document_id AND a.kb_id=v.kb_id AND a.object_key IS NOT NULL
                  AND a.valid_from<=? AND (a.valid_to IS NULL OR a.valid_to>?))
                  AS active_revision"""
                + JOIN
                + " AND v.kb_id=? AND v.revision=h.revision"
            )
            from app.db.review import enabled

            strict = enabled(s, member["tenant"])
            params = [now, now, member["tenant"], kb]
            for column, op, value in (
                ("v.domain_id", "=", filters.domain),
                ("v.kind", "=", filters.kind),
                ("j.state", "=", filters.state if not strict else None),
                ("v.document_id", ">", filters.cursor),
            ):
                if value:
                    sql += f" AND {column}{op}?"
                    params.append(value)
            if filters.format:
                sql += " AND lower(v.filename) LIKE ?"
                params.append("%." + filters.format)
            if filters.visibility == "draft":
                sql += " AND 1=0"
            if filters.q:
                sql += " AND lower(v.title) LIKE lower(?) ESCAPE '!'"
                params.append(
                    "%"
                    + filters.q.replace("!", "!!").replace("%", "!%").replace("_", "!_")
                    + "%"
                )
            if strict and filters.state:
                from app.review.capture import axes

                items = []
                scan_cursor = filters.cursor or ""
                # Bound work even when a selective status filter has no matches.
                # A continuation may have an empty page, but never skips an unexamined document.
                for _ in range(4):
                    batch = s.all(
                        sql + " AND v.document_id>? ORDER BY v.document_id LIMIT 50",
                        (*params, scan_cursor),
                    )
                    for row in batch:
                        scan_cursor = row["document_id"]
                        workflow = axes(
                            s,
                            row["tenant"],
                            row["kb_id"],
                            row["document_id"],
                            row["revision"],
                        )
                        if workflow.get("state", row["state"]) == filters.state:
                            items.append(describe_current(s, row, now))
                            if len(items) > filters.limit:
                                return {
                                    "items": items[: filters.limit],
                                    "next_cursor": items[filters.limit - 1][
                                        "document_id"
                                    ],
                                }
                    if len(batch) < 50:
                        return {"items": items, "next_cursor": None}
                return {"items": items, "next_cursor": scan_cursor}
            rows = s.all(
                sql + " ORDER BY v.document_id LIMIT ?", (*params, filters.limit + 1)
            )
            items = [
                {
                    **describe(r, now),
                    "active_revision": r["active_revision"],
                    **describe_current(s, r, now),
                }
                for r in rows[: filters.limit]
            ]
            return {
                "items": items,
                "next_cursor": (
                    items[-1]["document_id"] if len(rows) > filters.limit else None
                ),
            }

    @routes.get("/documents/{doc}/versions")
    def versions(request: Request, doc: Slug):
        with session(request) as (s, member):
            head(s, member, doc)
            rows = s.all(
                FIELDS + JOIN + " AND v.document_id=? ORDER BY v.revision DESC",
                (member["tenant"], doc),
            )
            return [describe_current(s, r, today()) for r in rows]

    def original(s, member, doc, rev):
        h = head(s, member, doc)
        row = s.one(
            """SELECT * FROM doc_versions WHERE tenant=? AND kb_id=? AND document_id=?
                     AND revision=? AND object_key IS NOT NULL""",
            (member["tenant"], h["kb_id"], doc, rev),
        )
        if not row:
            raise Problem(404, "version_not_found")
        return row

    @routes.get("/documents/{doc}/versions/{rev}/image-frames/{frame}")
    @routes.get("/documents/{doc}/versions/{rev}/pdf-pages/{frame}")
    def image_frame(request: Request, doc: Slug, rev: int, frame: int):
        import base64

        if not getattr(request.app.state, "ocr_development", False):
            raise Problem(404, "image_preview_disabled")
        from app.ingest.document_formats import IMAGE_MIMES
        from app.ingest.parser_process import parse_isolated

        pdf = "/pdf-pages/" in request.url.path

        with session(request) as (s, member):
            v = original(s, member, doc, rev)
            manage(s, member, v["kb_id"])
            if v["media_type"] not in (
                {"application/pdf"} if pdf else set(IMAGE_MIMES.values())
            ):
                raise Problem(415, "not_an_image")
            raw = verify(store, store.originals, v["object_key"], v)
        result = parse_isolated(
            v["filename"],
            raw,
            **({"pdf_page": frame} if pdf else {"image_frame": frame}),
        )
        with session(request) as (s, member):
            current = original(s, member, doc, rev)
            manage(s, member, current["kb_id"])
            if current["sha256"] != v["sha256"]:
                raise Problem(409, "source_changed")
        return Response(
            base64.b64decode(result["content_base64"], validate=True),
            media_type="image/png",
            headers={
                "Cache-Control": "private, no-store",
            },
        )

    @routes.get("/documents/{doc}/versions/{rev}/preview")
    def preview(request: Request, doc: Slug, rev: int, page: Annotated[Page, Query()]):
        with session(request) as (s, member):
            v = original(s, member, doc, rev)
            from app.db.review import enabled

            if enabled(s, member["tenant"]):
                from app.review.search import ready_pointer

                try:
                    pointer = ready_pointer(s, v)
                except Problem as error:
                    if error.code != "version_not_approved":
                        raise
                    return {
                        "items": [],
                        "warnings": ["awaiting_approved_index"],
                        "next_cursor": None,
                    }
                rows = s.all(
                    """SELECT chunk_id,start_pos,end_pos,body,locator_json FROM review_chunks
                    WHERE tenant=? AND kb_id=? AND document_id=? AND revision=? AND content_revision=?
                    AND policy_token=? AND profile=? AND position>=? ORDER BY position LIMIT ?""",
                    (
                        member["tenant"],
                        v["kb_id"],
                        doc,
                        rev,
                        pointer["content_revision"],
                        pointer["policy_token"],
                        pointer["profile"],
                        page.cursor,
                        page.limit + 1,
                    ),
                )
                return {
                    "items": [
                        {k: r[k] for k in ("chunk_id", "start_pos", "end_pos", "body")}
                        | {"locator": json.loads(r["locator_json"])}
                        for r in rows[: page.limit]
                    ],
                    "warnings": [],
                    "next_cursor": (
                        page.cursor + page.limit if len(rows) > page.limit else None
                    ),
                }
            rows = s.all(
                """SELECT chunk_id,start_pos,end_pos,body FROM doc_chunks WHERE tenant=? AND kb_id=?
                          AND document_id=? AND revision=? AND position>=? ORDER BY position LIMIT ?""",
                (member["tenant"], v["kb_id"], doc, rev, page.cursor, page.limit + 1),
            )
            return {
                "items": [
                    dict(r, locator=evidence(s, r["chunk_id"]))
                    for r in rows[: page.limit]
                ],
                "warnings": [],
                "next_cursor": (
                    page.cursor + page.limit if len(rows) > page.limit else None
                ),
            }

    @routes.get("/documents/{doc}/versions/{rev}/canonical")
    def canonical_document(
        request: Request, doc: Slug, rev: int, page: Annotated[Page, Query()]
    ):
        from app.db.canonical import installed

        with session(request) as (s, member):
            version = original(s, member, doc, rev)
            if not installed(s):
                raise Problem(404, "canonical_not_found")
            row = s.one(
                "SELECT payload_json FROM canonical_documents WHERE tenant=? AND kb_id=? AND document_id=? AND revision=?",
                (member["tenant"], version["kb_id"], doc, rev),
            )
            if not row:
                raise Problem(404, "canonical_not_found")
            try:
                document = CanonicalDocument.model_validate_json(row["payload_json"])
            except ValidationError:
                raise Problem(503, "canonical_integrity_failed") from None
            if (
                document.tenant_id,
                document.kb_id,
                document.document_id,
                document.document_version,
            ) != (
                member["tenant"],
                version["kb_id"],
                doc,
                rev,
            ):
                raise Problem(503, "canonical_integrity_failed")
            result = document.model_dump(mode="json")
            result["block_count"] = len(document.blocks)
            result["blocks"] = result["blocks"][page.cursor : page.cursor + page.limit]
            result["next_cursor"] = (
                page.cursor + page.limit
                if page.cursor + page.limit < len(document.blocks)
                else None
            )
            return result

    @routes.get(
        "/documents/{doc}/versions/{rev}/quality-report",
        response_model=QualityPageResult,
    )
    def quality_report(
        request: Request, doc: Slug, rev: int, page: Annotated[QualityPage, Query()]
    ):
        from app.services.document_quality import quality_report as build_report

        with session(request) as (s, member):
            version = original(s, member, doc, rev)
            return build_report(
                s,
                version,
                (member["tenant"], version["kb_id"], doc, rev),
                page.cursor,
                page.limit,
            )

    @routes.get(
        "/documents/{doc}/versions/{rev}/sources/{source_id}/image-frames/{frame}"
    )
    def picture_frame(
        request: Request, doc: Slug, rev: int, source_id: Slug, frame: int
    ):
        import base64

        from app.ingest.parser_process import parse_isolated
        from app.services.document_sources import canonical_source, declared_asset

        if not getattr(request.app.state, "ocr_development", False):
            raise Problem(404, "image_preview_disabled")
        if not 1 <= frame <= 8:
            raise Problem(422, "invalid_image_frame")
        with session(request) as (s, member):
            version = original(s, member, doc, rev)
            manage(s, member, version["kb_id"])
            scope = (member["tenant"], version["kb_id"], doc, rev)
            document, block = canonical_source(s, version, scope, source_id)
            reference = block.source_refs[0]
            location = reference.location
            if location.kind != "docx_image_region":
                raise Problem(415, "source_not_a_picture")
            if frame != location.frame:
                raise Problem(404, "picture_frame_not_found")
            asset = declared_asset(s, version, scope, document, reference.asset_id)
        raw = verify(store, asset["bucket"], asset["object_key"], asset)
        result = parse_isolated(
            "source.docx", raw, docx_picture=location.model_dump(exclude_none=True)
        )
        with session(request, audit=True) as (s, member):
            current = original(s, member, doc, rev)
            manage(s, member, current["kb_id"])
            if (member["tenant"], current["kb_id"], doc, rev) != scope:
                raise Problem(409, "source_changed")
            _, current_block = canonical_source(s, current, scope, source_id)
            current_asset = declared_asset(
                s, current, scope, document, current_block.source_refs[0].asset_id
            )
            if (
                current_block != block
                or current_asset["object_key"] != asset["object_key"]
                or current_asset["sha256"] != asset["sha256"]
            ):
                raise Problem(409, "source_changed")
            s.execute(
                "INSERT INTO file_audit VALUES (?,?,?,?,?,?,?)",
                (*scope, member["user_id"], request_id.get(), time.time()),
            )
        return Response(
            base64.b64decode(result["content_base64"], validate=True),
            media_type="image/png",
            headers={
                "Cache-Control": "private, no-store",
            },
        )

    @routes.get("/documents/{doc}/versions/{rev}/sources/{source_id}")
    def source(request: Request, doc: Slug, rev: int, source_id: Slug):
        with session(request) as (s, member):
            version = original(s, member, doc, rev)
            from app.db.document_formats import installed

            if not installed(s):
                raise Problem(404, "source_not_found")
            row = s.one(
                "SELECT source_text,locator_json FROM source_units WHERE tenant=? AND kb_id=? AND document_id=? AND revision=? AND source_id=?",
                (member["tenant"], version["kb_id"], doc, rev, source_id),
            )
            if not row:
                from app.db.review import enabled

                if enabled(s, member["tenant"]):
                    row = s.one(
                        """SELECT source_text,locator_json FROM review_sources WHERE tenant=? AND kb_id=?
                        AND document_id=? AND revision=? AND source_id=?""",
                        (member["tenant"], version["kb_id"], doc, rev, source_id),
                    )
            if not row:
                raise Problem(404, "source_not_found")
            asset_id = None
            from app.db.canonical import installed as canonical_installed

            if canonical_installed(s):
                canonical_row = s.one(
                    "SELECT payload_json FROM canonical_documents WHERE tenant=? AND kb_id=? "
                    "AND document_id=? AND revision=?",
                    (member["tenant"], version["kb_id"], doc, rev),
                )
                if canonical_row:
                    try:
                        canonical = CanonicalDocument.model_validate_json(
                            canonical_row["payload_json"]
                        )
                        block = next(
                            item
                            for item in canonical.blocks
                            if item.block_id == source_id
                        )
                        asset_id = block.source_refs[0].asset_id
                    except (ValidationError, StopIteration):
                        raise Problem(503, "canonical_integrity_failed") from None
            return {
                "source_id": source_id,
                "asset_id": asset_id,
                "source_text": row["source_text"],
                "locator": json.loads(row["locator_json"]),
            }

    @routes.get(
        "/documents/{doc}/versions/{rev}/assets/{asset_id}/file",
        response_class=StreamingResponse,
    )
    def source_asset(request: Request, doc: Slug, rev: int, asset_id: str):
        from app.db.canonical import installed as canonical_installed

        with session(request) as (s, member):
            version = original(s, member, doc, rev)
            if not canonical_installed(s):
                raise Problem(404, "source_asset_not_found")
            row = s.one(
                "SELECT payload_json FROM canonical_documents WHERE tenant=? AND kb_id=? "
                "AND document_id=? AND revision=?",
                (member["tenant"], version["kb_id"], doc, rev),
            )
            if not row:
                raise Problem(404, "source_asset_not_found")
            try:
                canonical = CanonicalDocument.model_validate_json(row["payload_json"])
            except ValidationError:
                raise Problem(503, "canonical_integrity_failed") from None
            if (
                canonical.tenant_id,
                canonical.kb_id,
                canonical.document_id,
                canonical.document_version,
            ) != (
                member["tenant"],
                version["kb_id"],
                doc,
                rev,
            ):
                raise Problem(503, "canonical_integrity_failed")
            if asset_id == canonical.original_asset_id:
                asset = dict(version)
                key = version["object_key"]
                bucket = version["bucket"]
                filename = version["filename"]
                media_type = version["media_type"]
            else:
                declared = next(
                    (
                        item
                        for item in canonical.derived_assets
                        if item.asset_id == asset_id
                    ),
                    None,
                )
                stored = s.one(
                    "SELECT * FROM document_assets WHERE tenant=? AND kb_id=? AND document_id=? "
                    "AND revision=? AND asset_id=?",
                    (member["tenant"], version["kb_id"], doc, rev, asset_id),
                )
                if not declared or not stored:
                    raise Problem(404, "source_asset_not_found")
                if (
                    stored["role"] != declared.role
                    or stored["format"] != declared.format
                    or stored["sha256"] != declared.sha256
                    or stored["size_bytes"] != declared.size_bytes
                    or stored["conversion_profile"] != declared.conversion_profile
                ):
                    raise Problem(503, "source_asset_integrity_failed")
                asset = dict(stored)
                key = stored["object_key"]
                bucket = stored["bucket"]
                filename = doc + "-derived.docx"
                media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        raw = verify(store, bucket, key, asset)
        with session(request, audit=True) as (s, member):
            current = original(s, member, doc, rev)
            if current["object_key"] != version["object_key"]:
                raise Problem(409, "version_changed")
            s.execute(
                "INSERT INTO file_audit VALUES (?,?,?,?,?,?,?)",
                (
                    member["tenant"],
                    version["kb_id"],
                    doc,
                    rev,
                    member["user_id"],
                    request_id.get(),
                    time.time(),
                ),
            )
        return StreamingResponse(
            (raw[i : i + 65536] for i in range(0, len(raw), 65536)),
            media_type=media_type,
            headers={
                "Content-Length": str(len(raw)),
                "Content-Disposition": "attachment; filename*=UTF-8''"
                + quote(filename, safe=""),
            },
        )

    @routes.get(
        "/documents/{doc}/versions/{rev}/file", response_class=StreamingResponse
    )
    def download(request: Request, doc: Slug, rev: int):
        with session(request) as (s, member):
            v = original(s, member, doc, rev)
        raw = verify(store, v["bucket"], v["object_key"], v)
        with session(request, audit=True) as (s, member):
            current = original(s, member, doc, rev)
            if current["object_key"] != v["object_key"]:
                raise Problem(409, "version_changed")
            s.execute(
                "INSERT INTO file_audit VALUES (?,?,?,?,?,?,?)",
                (
                    member["tenant"],
                    v["kb_id"],
                    doc,
                    rev,
                    member["user_id"],
                    request_id.get(),
                    time.time(),
                ),
            )
        media_type = v["media_type"]
        if media_type.startswith("text/"):
            media_type += "; charset=" + (dict(v).get("text_encoding") or "utf-8")
        return StreamingResponse(
            (raw[i : i + 65536] for i in range(0, len(raw), 65536)),
            media_type=v["media_type"],
            headers={
                "Content-Type": media_type,
                "Content-Length": str(len(raw)),
                "Content-Disposition": "attachment; filename*=UTF-8''"
                + quote(v["filename"], safe=""),
            },
        )

    @routes.delete("/documents/{doc}", status_code=202)
    def delete(request: Request, doc: Slug):
        with session(request) as (s, member):
            return remove(s, member, doc)

    return routes

"""Atomic structural ingestion using the existing queue and immutable object store."""

import hashlib
import json
import time

from pydantic import ValidationError

from app.core.errors import Problem
from app.core.text import normalize
from app.db.database import encode_vector
from app.ingest.chunking import split_pages
from app.ingest.derived_assets import (
    insert as insert_derived,
)
from app.ingest.derived_assets import (
    put as put_derived,
)
from app.ingest.derived_assets import (
    unpack as unpack_derived,
)
from app.ingest.document_formats import READER_VERSION, extension
from app.ingest.objects import verify
from app.ingest.parser_process import parse_isolated
from app.ingest.txt import today
from app.providers.embeddings import unit

SCOPE = "tenant=? AND kb_id=? AND document_id=?"
VERSION = SCOPE + " AND revision=?"
SPLITTER = "structure-900-v1"


def chunks(parsed, title, scope):
    result = []
    for source in parsed["sources"]:
        path = source["path"]
        if (
            source["kind"]
            in {
                "table_row",
                "code",
                "list",
                "blockquote",
                "math",
                "front_matter",
                "footnote",
            }
            and len(source["text"]) > 900
        ):
            raise Problem(422, "structural_block_limit")
        context = " > ".join([title, *path])
        if len(context) > 4096:
            raise Problem(422, "heading_context_limit")
        for part in split_pages(
            [source["text"]],
            "/".join(map(str, scope)) + "/" + source["source_id"],
            900,
            0,
        ):
            locator = dict(
                source["locator"],
                source_id=source["source_id"],
                section_path=path,
                start=part.start,
                end=part.end,
                kind=source["locator"]["kind"],
                block_kind=source["kind"],
            )
            if locator["kind"] == "line":
                base = source["locator"]["line_start"]
                locator["line_start"] = base + source["text"][: part.start].count("\n")
                locator["line_end"] = locator["line_start"] + part.text.count("\n")
                if "header_line" in source["locator"]:
                    locator["line_start"] = source["locator"]["line_start"]
                    locator["line_end"] = source["locator"]["line_end"]
            identity = "/".join(map(str, scope)) + "/" + part.chunk_id
            item = {
                "chunk_id": hashlib.sha256(identity.encode()).hexdigest()[:32],
                "source_id": source["source_id"],
                "start": part.start,
                "end": part.end,
                "text": part.text,
                "locator": locator,
                "input": context + "\n" + part.text,
            }
            item["input_sha"] = hashlib.sha256(item["input"].encode()).hexdigest()
            parent = json.dumps(path or [source["source_id"]], ensure_ascii=False)
            item["parent_id"] = hashlib.sha256(
                ("/".join(map(str, scope[:3])) + parent).encode()
            ).hexdigest()[:32]
            result.append(item)
    if not 0 < len(result) <= 3000:
        raise Problem(422, "invalid_chunk_count")
    return result


class DocumentPipeline:
    def __init__(self, worker):
        self.w = worker
        self.db = worker.db
        self.model = getattr(worker.embedder, "profile", "hash-384-v1")
        self.profile = READER_VERSION + "/" + SPLITTER + "/" + self.model + "/384"

    def index(self, job):
        w = self.w
        scope = (job["tenant"], job["kb_id"], job["document_id"], job["revision"])
        with self.db.session() as s:
            version = s.one("SELECT * FROM doc_versions WHERE " + VERSION, scope)
        if not version or not w.renew(job):
            return
        raw = verify(w.store, w.store.quarantine, version["quarantine"], version)
        from app.db.review import enabled as review_enabled

        visual = bool(
            getattr(w, "visual_provider", None) is not None
            and version["filename"].lower().endswith((".png", ".jpg", ".jpeg"))
        )
        if visual:
            if scope[0] not in w.visual_tenants:
                raise Problem(403, "external_vision_not_allowed")
            with self.db.session() as s:
                if not review_enabled(s, scope[0]):
                    raise Problem(409, "visual_review_required")
        from app.ingest.orchestration import update_checkpoint

        if not update_checkpoint(self.db, job, stage="inspecting"):
            self._raise_if_cancelled(job)
            return
        use_pdf_ocr = bool(
            getattr(w, "ocr_development", False)
            and version["filename"].lower().endswith(".pdf")
        )
        ocr_prof = (
            getattr(w, "ocr_profile", "latin")
            if getattr(w, "ocr_development", False)
            else "latin"
        )
        if use_pdf_ocr:
            parsed = self._extract_pdf_with_checkpoints(
                job, version, raw, ocr_prof
            )
            if parsed is None:
                self._raise_if_cancelled(job)
                return
        else:
            parsed = parse_isolated(
                version["filename"],
                raw,
                lambda: w.renew(job),
                encoding=dict(version).get("text_encoding") or "auto",
                ocr_profile=ocr_prof,
                pdf_ocr=False,
                docx_ocr=bool(
                    getattr(w, "ocr_development", False)
                    and version["filename"].lower().endswith((".docx", ".doc"))
                ),
                visual_image=visual,
            )
        if visual:
            if not w.renew(job):
                return
            from app.ingest.image_vision import describe

            parsed = describe(parsed, w.visual_provider)
            if not w.renew(job):
                return
        self.profile = parsed["reader"] + "/" + SPLITTER + "/" + self.model + "/384"
        from app.ingest.canonical import from_extraction

        try:
            canonical = from_extraction(parsed, version, scope)
            token_runtime = bool(
                getattr(w, "approved_runtime", None) is not None
                and scope[0] in getattr(w, "approved_tenants", ())
            )
            if token_runtime:
                canonical = type(canonical).model_validate(
                    dict(canonical.model_dump(), chunking_mode="token-aware-v1")
                )
        except ValidationError:
            raise Problem(422, "invalid_canonical_source") from None
        derived = unpack_derived(parsed, canonical)
        with self.db.session() as s:
            requires_review = review_enabled(s, scope[0])
        if token_runtime and not requires_review:
            raise Problem(409, "token_chunking_review_required")
        if canonical.pending_visual and not requires_review:
            raise Problem(409, "visual_review_required")
        if (
            any(b.provenance.method == "vlm" for b in canonical.blocks)
            and not requires_review
        ):
            raise Problem(409, "visual_review_required")
        if (
            any(b.provenance.method == "ocr" for b in canonical.blocks)
            and not requires_review
        ):
            raise Problem(409, "ocr_review_required")
        if requires_review:
            if not update_checkpoint(self.db, job, stage="waiting_for_review"):
                self._raise_if_cancelled(job)
                return
            from app.review.capture import capture

            return capture(w, job, version, raw, canonical, derived)
        parsed = canonical.reader_payload()
        if not update_checkpoint(self.db, job, stage="chunking"):
            self._raise_if_cancelled(job)
            return
        parts = chunks(parsed, version["title"], scope)
        if not update_checkpoint(
            self.db, job, stage="embedding", total_units=len(parts), completed_units=0
        ):
            self._raise_if_cancelled(job)
            return
        vectors = {}
        pending = {}
        with self.db.session() as s:
            for part in parts:
                key = part["input_sha"]
                if key in vectors or key in pending:
                    continue
                row = s.one(
                    """SELECT vector_json FROM vector_reuse
                    WHERE tenant=? AND kb_id=? AND document_id=? AND profile=? AND input_sha=?""",
                    (*scope[:3], self.profile, key),
                )
                if row:
                    vectors[key] = unit(json.loads(row["vector_json"]), 384)
                else:
                    pending[key] = part["input"]
        new_vectors = {}
        items = list(pending.items())
        for offset in range(0, len(items), 32):
            if not w.renew(job):
                return
            batch = items[offset : offset + 32]
            encoded = w.embedder.embed([text for _, text in batch])
            if len(encoded) != len(batch):
                raise Problem(422, "embedding_count_mismatch")
            for (key, _), vector in zip(batch, encoded, strict=True):
                vectors[key] = new_vectors[key] = unit(vector, 384)
            if not update_checkpoint(
                self.db,
                job,
                stage="embedding",
                total_units=len(parts),
                completed_units=min(len(parts), (offset + len(batch))),
            ):
                self._raise_if_cancelled(job)
                return
        if not w.renew(job) or not update_checkpoint(self.db, job, stage="indexing"):
            self._raise_if_cancelled(job)
            return
        key = (
            f"{w.prefix}{scope[0]}/kb/{scope[1]}/documents/{scope[2]}/revisions/{scope[3]}/"
            f"{int(time.time())}_{job['owner']}."
            + extension(version["filename"], allow_legacy_doc=True)
        )
        derived_key = None
        w.store.put(w.store.originals, key, raw)
        try:
            verify(w.store, w.store.originals, key, version)
            if derived:
                derived_key = put_derived(w, scope, *derived)
            ready = self.promote(
                job,
                version,
                key,
                parsed,
                parts,
                vectors,
                new_vectors,
                canonical,
                derived,
                derived_key,
            )
        except Exception:
            w._discard(w.store.originals, key)
            if derived_key:
                w._discard(w.store.originals, derived_key)
            raise
        if ready:
            w._discard(w.store.quarantine, version["quarantine"])
        else:
            w._discard(w.store.originals, key)
            if derived_key:
                w._discard(w.store.originals, derived_key)

    def _raise_if_cancelled(self, job):
        from app.ingest.orchestration import is_cancelled

        with self.db.session() as s:
            if is_cancelled(s, job["job_id"]):
                raise Problem(409, "cancelled_by_user")

    def _extract_pdf_with_checkpoints(self, job, version, raw, ocr_profile):
        from app.db.orchestration import installed as orch_installed
        from app.ingest.orchestration import (
            init_page_checkpoints,
            load_page_checkpoints,
            save_page_batch_result,
            update_checkpoint,
        )
        from app.ingest.pdf_ocr import MAX_OCR_PAGES, merge_ocr_batches

        with self.db.session() as s:
            has_orch = orch_installed(s)
        if not has_orch:
            return parse_isolated(
                version["filename"],
                raw,
                lambda: self.w.renew(job),
                encoding="auto",
                ocr_profile=ocr_profile,
                pdf_ocr=True,
            )
        inspected, page_rows = load_page_checkpoints(self.db, job)
        if inspected is None:
            inspected = parse_isolated(
                version["filename"],
                raw,
                lambda: self.w.renew(job),
                encoding="auto",
                ocr_profile=ocr_profile,
                pdf_ocr_inspect=True,
            )
            if not inspected.get("needs_ocr"):
                return inspected["native_result"]
            init_page_checkpoints(
                self.db, job, inspected["candidate_pages"], inspected=inspected
            )
            inspected, page_rows = load_page_checkpoints(self.db, job)
        if not inspected.get("needs_ocr"):
            return inspected["native_result"]
        pending_pages = [
            page
            for page in inspected["candidate_pages"]
            if page_rows.get(page, {}).get("status") != "completed"
        ]
        if not update_checkpoint(
            self.db,
            job,
            stage="extracting_pages",
            total_units=len(inspected["candidate_pages"]),
            completed_units=len(inspected["candidate_pages"]) - len(pending_pages),
        ):
            return None
        idx = 0
        batch_size = MAX_OCR_PAGES
        while idx < len(pending_pages):
            batch = pending_pages[idx : idx + batch_size]
            try:
                batch_result = parse_isolated(
                    version["filename"],
                    raw,
                    lambda: self.w.renew(job),
                    encoding="auto",
                    ocr_profile=ocr_profile,
                    pdf_ocr_pages=batch,
                )
            except Problem as error:
                if error.code == "pdf_render_pixel_limit" and len(batch) > 1:
                    batch_size = max(1, len(batch) // 2)
                    continue
                save_page_batch_result(self.db, job, batch, error=error.code)
                raise
            if not save_page_batch_result(self.db, job, batch, batch_result):
                return None
            idx += len(batch)
            batch_size = MAX_OCR_PAGES
        _, final_rows = load_page_checkpoints(self.db, job)
        batch_results = [
            json.loads(final_rows[p]["source_json"])
            for p in inspected["candidate_pages"]
            if final_rows.get(p, {}).get("source_json")
        ]
        return merge_ocr_batches(inspected, batch_results)

    def promote(
        self,
        job,
        version,
        key,
        parsed,
        parts,
        vectors,
        new_vectors,
        canonical,
        derived=None,
        derived_key=None,
    ):
        scope = (job["tenant"], job["kb_id"], job["document_id"], job["revision"])
        with self.db.session(write=True) as s:
            if not self.w._current(s, job):
                return False
            previous = s.one(
                "SELECT valid_from FROM doc_versions WHERE "
                + SCOPE
                + " AND object_key IS NOT NULL ORDER BY revision DESC LIMIT 1",
                scope[:3],
            )
            if previous and (
                previous["valid_from"] > today()
                or version["valid_from"] < previous["valid_from"]
            ):
                raise Problem(409, "schedule_conflict")
            from app.db.canonical import installed

            if installed(s):
                s.execute(
                    "INSERT INTO canonical_documents VALUES (?,?,?,?,?,?)",
                    (
                        *scope,
                        canonical.schema_version,
                        canonical.model_dump_json(exclude_none=True),
                    ),
                )
            if derived:
                insert_derived(s, self.w, scope, derived[0], derived_key)
            sources = {x["source_id"]: x for x in parsed["sources"]}
            for source in sources.values():
                s.execute(
                    "INSERT INTO source_units VALUES (?,?,?,?,?,?,?)",
                    (
                        *scope,
                        source["source_id"],
                        source["text"],
                        json.dumps(source["locator"], ensure_ascii=False),
                    ),
                )
            cast = "CAST(? AS vector)" if s.pg else "?"
            for index, part in enumerate(parts):
                if (
                    sources[part["source_id"]]["text"][part["start"] : part["end"]]
                    != part["text"]
                ):
                    raise Problem(422, "invalid_offsets")
                s.execute(
                    "INSERT INTO doc_chunks VALUES (?,?,?,?,?,?,?,?,?,?,?,"
                    + cast
                    + ")",
                    (
                        *scope,
                        index,
                        part["chunk_id"],
                        part["start"],
                        part["end"],
                        part["text"],
                        normalize(part["input"]),
                        self.model,
                        encode_vector(vectors[part["input_sha"]], s.pg),
                    ),
                )
                s.execute(
                    "INSERT INTO chunk_evidence VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        part["chunk_id"],
                        *scope,
                        part["source_id"],
                        json.dumps(part["locator"], ensure_ascii=False),
                        part["parent_id"],
                        part["input_sha"],
                    ),
                )
            for digest, vector in new_vectors.items():
                s.execute(
                    "INSERT INTO vector_reuse VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                    (*scope[:3], self.profile, digest, json.dumps(vector)),
                )
            s.execute(
                "INSERT INTO ingestion_reports VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    *scope,
                    parsed["reader"],
                    parsed["format"],
                    len(sources),
                    len(parts),
                    len(new_vectors),
                    len(parts) - len(new_vectors),
                ),
            )
            s.execute(
                "UPDATE doc_versions SET valid_to=? WHERE "
                + SCOPE
                + " AND object_key IS NOT NULL AND (valid_to IS NULL OR valid_to>?)",
                (version["valid_from"], *scope[:3], version["valid_from"]),
            )
            s.execute(
                "UPDATE doc_versions SET object_key=? WHERE " + VERSION, (key, *scope)
            )
            self.w._finish(s, job)
            return True

"""Q-026 synthetic image upload, real OCR child, review gate and source retrieval."""

import hashlib
import json
import time
import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path

import httpx

from app.knowledge import create_app
from tests.integration.test_review import ReviewWorkflow


class ImageWorkflow(ReviewWorkflow):
    async def test_pdf_pending_visual_blocks_approval_after_correction(self):
        await self.development()
        from PIL import Image, ImageDraw
        from tests.document_fixtures import image_pdf

        stream = BytesIO()
        image = Image.new("RGB", (300, 200), "white")
        ImageDraw.Draw(image).ellipse((40, 40, 180, 180), fill="blue")
        image.save(stream, format="PNG")
        response = await self.upload("pending.pdf", image_pdf(stream.getvalue(), "NATIVE 123"),
                                     "pending-visual", mime="application/pdf")
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        self.assertEqual(canonical.json()["pending_visual"][0]["state"], "waiting_for_vlm")
        report = await self.review(path)
        self.assertTrue(any(i["issue_type"] == "visual_processing_pending" for i in report["issues"]))
        block = report["blocks"][0]
        changed = await self.command(path, "save", {
            "expected_revision": report["content_revision"],
            "changes": [{"block_id": block["block_id"], "text": "Corrected native 123", "reason": "Fix native text"}],
            "reason": "Check pending visual survives correction",
        }, "pending-edit")
        self.assertEqual(changed.status_code, 200, changed.text)
        after = await self.review(path)
        self.assertGreater(after["blocking_issues"], 0)
        rejected = await self.command(path, "approve", {
            "expected_revision": after["content_revision"], "policy_token": after["policy_token"],
            "confirmed": True, "reason": "Attempt before visual processing",
        }, "pending-approve")
        self.assertEqual(rejected.status_code, 409, rejected.text)
        with self.owner.session() as session:
            self.assertEqual(session.one("SELECT count(*) n FROM doc_chunks WHERE tenant=?", (self.a,))["n"], 0)

    # Do not inherit the parent acceptance suite: this class has its own focused loader below.
    async def test_pdf_ocr_budget_reports_actionable_job_failure(self):
        await self.development()
        from pypdf import PdfReader, PdfWriter

        from tests.document_fixtures import image_pdf

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires generated synthetic OCR fixture")
        page = PdfReader(BytesIO(image_pdf(fixture.read_bytes())))
        writer = PdfWriter()
        for _ in range(9):
            writer.append(page)
        output = BytesIO()
        writer.write(output)
        response = await self.upload(
            "nine-scanned-pages.pdf",
            output.getvalue(),
            "ocr-page-budget",
            mime="application/pdf",
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        receipt = response.json()
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(state["state"], "failed", state)
        self.assertEqual(state["error_info"]["code"], "pdf_ocr_page_limit")
        self.assertIn("8 trang cần OCR", state["error_info"]["remediation"])
        path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)

    async def test_uint16_png_has_normalized_sources_and_review_before_index(self):
        await self.uint16_workflow("PNG", 1)

    async def test_uint16_tiff_big_endian_white_zero_keeps_both_frames(self):
        await self.uint16_workflow("TIFF", 2)

    async def uint16_workflow(self, format, frames):
        await self.development()
        from PIL import Image

        from tests.document_fixtures import uint16_image

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic OCR fixture")
        tiff = format == "TIFF"
        raw = uint16_image(
            fixture.read_bytes(),
            format=format,
            frames=frames,
            big_endian=tiff,
            white_zero=tiff,
        )
        if tiff:
            self.assertEqual(raw[:2], b"MM")
        extension = "tiff" if tiff else "png"
        response = await self.upload(
            "uint16." + extension, raw, "uint16-source", mime="image/" + extension
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        state = await self.client.get("/v1/jobs/" + response.json()["job_id"])
        self.assertEqual(result.status_code, 200, result.text + state.text)
        canonical = result.json()
        self.assertEqual(canonical["reader_version"], "documents-image-ocr-v3")
        self.assertEqual(canonical["source_sha256"], hashlib.sha256(raw).hexdigest())
        locations = [b["source_refs"][0]["location"] for b in canonical["blocks"]]
        self.assertEqual({loc["frame"] for loc in locations}, set(range(1, frames + 1)))
        for loc in locations:
            self.assertEqual(
                loc["pixel_normalization"]["profile"], "uint16-full-range-v1"
            )
            self.assertEqual(
                loc["pixel_normalization"]["photometric"],
                "white-is-zero" if tiff else "black-is-zero",
            )
            if tiff:
                self.assertEqual(loc["pixel_normalization"]["source_mode"], "I;16B")
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        for frame in range(1, frames + 1):
            preview = await self.client.get(path + f"/image-frames/{frame}")
            self.assertEqual(preview.status_code, 200)
            with (
                Image.open(fixture) as original,
                original.convert("L") as gray,
                gray.convert("RGB") as expected,
                Image.open(BytesIO(preview.content)) as actual,
            ):
                expected.thumbnail((1600, 1600))
                self.assertEqual(actual.size, expected.size)
                self.assertEqual(actual.tobytes(), expected.tobytes())
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        self.assertIn(
            "image_bit_depth_normalized", {i["issue_type"] for i in report["issues"]}
        )
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertFalse(pending.json()["hits"], pending.text)
        await self.login("it", self.b)
        self.assertEqual(
            (await self.client.get(path + "/image-frames/1")).status_code, 404
        )
        await self.login("it")
        await self.approved(path, "uint16-source-checked")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = next(h for h in search.json()["hits"] if "INV-125" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertIn("uint16-full-range-v1", citation.text)
        self.uint16_raw = raw
        self.uint16_extension = extension
        self.uint16_evidence = {
            "canonical": canonical,
            "review": report,
            "search": search.json(),
            "citation": citation.json(),
            "preview_matches_original_gray": True,
            "original_preserved": True,
            "model": "actual Q-026 bounded child",
            "transport": "ASGI / temporary SQLite / in-memory storage",
        }

    async def test_invisible_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow()

    async def test_alpha_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("alpha")

    async def test_white_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("white")

    async def test_near_white_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("nearwhite")

    async def test_optional_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("optional")

    async def test_covered_pdf_text_never_enters_review_index_or_citation(self):
        from app.core.errors import Problem
        from app.ingest.ocr_profile import vi_paths

        try:
            vi_paths()
        except Problem:
            self.skipTest("requires approved Q-030 model/dictionary")
        self.worker.ocr_profile = "vi"
        await self.hidden_pdf_workflow("occlusion")

    async def test_raster_covered_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("image_occlusion")

    async def test_cropped_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("crop")

    async def test_clipped_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("clip")

    async def test_edge_spill_pdf_text_never_enters_review_index_or_citation(self):
        await self.hidden_pdf_workflow("edge")

    async def test_clipped_only_pdf_fails_before_canonical_or_index(self):
        await self.development()
        from tests.document_fixtures import clipped_text_pdf

        raw = clipped_text_pdf("HIDDEN-CANARY-999")
        response = await self.upload(
            "clipped.pdf", raw, "clip-negative", mime="application/pdf"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        job = (await self.client.get("/v1/jobs/" + response.json()["job_id"])).json()
        self.assertEqual(job["state"], "failed", job)
        self.assertEqual(job["error_info"]["code"], "ocr_no_text", job)
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)
        self.assertEqual((await self.client.get(path + "/review")).status_code, 409)
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "HIDDEN-CANARY-999"}
        )
        self.assertEqual(search.status_code, 200, search.text)
        self.assertFalse(search.json()["hits"], search.text)

    async def test_duplicate_pdf_text_is_single_after_review_and_citation(self):
        await self.development()
        from tests.document_fixtures import duplicate_text_pdf

        raw = duplicate_text_pdf("VISIBLE 777.")
        response = await self.upload(
            "overprint.pdf", raw, "duplicate-position", mime="application/pdf"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        self.assertEqual(
            [b["text"] for b in canonical.json()["blocks"]], ["VISIBLE 777."]
        )
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "VISIBLE 777"}
        )
        self.assertFalse(pending.json()["hits"], pending.text)
        await self.approved(path, "duplicate-position-reviewed")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "VISIBLE 777"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = next(h for h in search.json()["hits"] if "VISIBLE" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertEqual(citation.json()["text"], "VISIBLE 777.")

    async def hidden_pdf_workflow(self, visibility=None):
        await self.development()
        from PIL import Image

        from tests.document_fixtures import (
            clipped_text_pdf,
            cropped_pdf,
            edge_spill_pdf,
            invisible_text_pdf,
        )

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires generated synthetic OCR fixture")
        if visibility == "crop":
            raw = cropped_pdf(
                "HIDDEN-CANARY-999", 700, image_bytes=fixture.read_bytes()
            )
        elif visibility == "clip":
            raw = clipped_text_pdf(
                "HIDDEN-CANARY-999", image_bytes=fixture.read_bytes()
            )
        elif visibility == "edge":
            raw = edge_spill_pdf("HIDDEN-CANARY-999", image_bytes=fixture.read_bytes())
        else:
            raw = invisible_text_pdf(
                fixture.read_bytes(), nested=True, visibility=visibility
            )
        response = await self.upload(
            "invisible.pdf", raw, "invisible-layer-review", mime="application/pdf"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertNotIn("HIDDEN-CANARY-999", result.text)
        self.assertIn("INV-125", result.text)
        self.assertTrue(
            all(b["provenance"]["method"] == "ocr" for b in result.json()["blocks"])
        )
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        self.assertNotIn("HIDDEN-CANARY-999", json.dumps(report))
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertFalse(pending.json()["hits"], pending.text)
        preview = await self.client.get(path + "/pdf-pages/1")
        self.assertEqual(preview.status_code, 200)
        # Actual pixels above the invoice prove the canary at PDF y=750 is hidden.
        with (
            Image.open(BytesIO(preview.content)) as image,
            image.convert("RGB") as rgb,
        ):
            if visibility == "edge":
                with (
                    rgb.crop((0, 0, 500, 150)) as left,
                    rgb.crop((500, 0, rgb.width, 150)) as right,
                ):
                    self.assertEqual(left.getextrema(), ((255, 255),) * 3)
                    self.assertNotEqual(right.getextrema(), ((255, 255),) * 3)
            else:
                with rgb.crop((0, 0, rgb.width, 150)) as top:
                    self.assertEqual(top.getextrema(), ((255, 255),) * 3)
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        await self.approved(path, "invisible-layer-source-reviewed")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        self.assertNotIn("HIDDEN-CANARY-999", search.text)
        hit = next(h for h in search.json()["hits"] if "INV-125" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertNotIn("HIDDEN-CANARY-999", citation.text)
        self.assertIn("INV-125", citation.text)
        self.pdf_visibility_evidence = {
            "visibility": visibility or "render-mode-3",
            "canonical": result.json(),
            "review": report,
            "search": search.json(),
            "citation": citation.json(),
            "preview_top_is_white": visibility != "edge",
            "preview_text_clipped_at_page_edge": visibility == "edge",
            "original_sha256": hashlib.sha256(raw).hexdigest(),
            "data": "synthetic only",
            "model": "actual approved OCR in bounded child",
            "transport": "ASGI / temporary SQLite / in-memory store",
        }

    async def test_image_sweep_only_removes_expired_generated_orphans(self):
        prefix = self.worker.prefix + self.a + "/kb/shared/"
        for ext in ("png", "jpg", "jpeg", "tif", "tiff", "webp"):
            expired = prefix + "staging/1000000000_job_" + "a" * 32 + "." + ext
            original = (
                prefix
                + "documents/doc_"
                + "b" * 32
                + "/revisions/1/1000000000_"
                + "c" * 32
                + "."
                + ext
            )
            fresh = (
                prefix
                + "staging/"
                + str(int(time.time()))
                + "_job_"
                + "d" * 32
                + "."
                + ext
            )
            unrelated = prefix + "manual/1000000000_saved." + ext
            for bucket, key in (
                (self.store.quarantine, expired),
                (self.store.originals, original),
                (self.store.quarantine, fresh),
                (self.store.originals, unrelated),
            ):
                self.store.put(bucket, key, b"synthetic orphan marker")
            self.worker.sweep()
            self.assertNotIn((self.store.quarantine, expired), self.store.data)
            self.assertNotIn((self.store.originals, original), self.store.data)
            self.assertIn((self.store.quarantine, fresh), self.store.data)
            self.assertIn((self.store.originals, unrelated), self.store.data)

    async def development(self):
        if find_spec("rapidocr") is None or find_spec("PIL") is None:
            self.skipTest("requires optional Q-026 OCR dependencies")
        from app.core.errors import Problem
        from app.ingest.image_ocr import model_paths

        try:
            model_paths()
        except Problem:
            self.skipTest("requires approved local OCR models")
        await self.client.aclose()
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=create_app(self.api, store=self.store, ocr_development=True)
            ),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        self.worker.ocr_development = True
        await self.login("it")

    async def test_image_upload_requires_review_and_preserves_original(self):
        fixture = (
            Path(__file__).resolve().parents[2]
            / "artifacts/T-013/runtime/synthetic-ocr.png"
        )
        if not fixture.is_file():
            self.skipTest("requires generated Q-026 synthetic image and models")
        raw = fixture.read_bytes()
        denied = await self.upload(
            "invoice.png", raw, "image-disabled", mime="image/png"
        )
        self.assertEqual(denied.status_code, 415, denied.text)
        await self.development()
        caps = await self.client.get("/v1/document-capabilities")
        self.assertEqual(caps.status_code, 200, caps.text)
        self.assertIn("png", [item["extension"] for item in caps.json()["formats"]])
        response = await self.upload(
            "invoice.png", raw, "image-review", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical_response = await self.client.get(path + "/canonical")
        self.assertEqual(canonical_response.status_code, 200, canonical_response.text)
        canonical = canonical_response.json()
        self.assertEqual(canonical["source_format"], "image")
        self.assertEqual(canonical["source_sha256"], hashlib.sha256(raw).hexdigest())
        original = await self.client.get(path + "/file")
        self.assertEqual(original.content, raw)
        preview = await self.client.get(path + "/image-frames/1")
        self.assertEqual(
            preview.status_code,
            200,
            preview.text[:100] if preview.status_code != 200 else "",
        )
        self.assertEqual(preview.headers["content-type"], "image/png")
        self.assertTrue(preview.content.startswith(b"\x89PNG"))
        self.assertEqual(preview.headers["x-content-type-options"], "nosniff")
        self.assertEqual(
            (await self.client.get(path + "/image-frames/9")).status_code, 422
        )
        self.assertEqual(
            (await self.client.get(path + "/image-frames/2")).status_code, 404
        )
        self.assertIn("no-store", preview.headers["cache-control"])
        await self.login("it", self.b)
        self.assertEqual(
            (await self.client.get(path + "/image-frames/1")).status_code, 404
        )
        await self.login("it")
        for block in canonical["blocks"]:
            self.assertEqual(block["provenance"]["method"], "ocr")
            self.assertEqual(len(block["provenance"]["model_hashes"]), 3)
            location = block["source_refs"][0]["location"]
            self.assertEqual(location["kind"], "image_region")
            self.assertEqual(location["coordinate_space"], "exif_oriented_pixels")
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertFalse(pending.json()["hits"], pending.text)
        await self.approved(path, "image-source-reviewed")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        self.assertIn(
            (await self.client.get(path + "/image-frames/1")).status_code, {403, 404}
        )
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = search.json()["hits"][0]
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertIn("INV-125", citation.json()["text"])
        self.image_evidence = {
            "canonical": canonical,
            "review": report,
            "search": search.json(),
            "citation": citation.json(),
            "original_verified": True,
            "transport": "ASGI",
            "storage": "SQLite/in-memory",
        }
        await self.login("it")
        from tests.integration.test_txt import META

        revision = await self.client.post(
            "/v1/documents/" + response.json()["document_id"] + "/versions",
            headers={**self.csrf, "Idempotency-Key": "failed-image-revision"},
            files={"file": ("broken.png", b"\x89PNG\r\n\x1a\ncorrupt", "image/png")},
            data={
                "metadata": json.dumps(
                    dict(
                        META,
                        domain_id="policy",
                        base_revision=1,
                        reason="Synthetic corrupt revision",
                    )
                )
            },
        )
        self.assertEqual(revision.status_code, 202, revision.text)
        self.assertTrue(self.worker.once())
        self.assertEqual(
            (await self.client.get("/v1/jobs/" + revision.json()["job_id"])).json()[
                "state"
            ],
            "failed",
        )
        await self.login("reader")
        retained = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(retained.status_code, 200, retained.text)
        self.assertEqual(retained.json()["text"], citation.json()["text"])
        self.image_evidence["failed_revision_preserves_active_citation"] = True
        await self.login("it")
        with self.owner.session(write=True) as s:
            s.execute(
                "DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,)
            )
        self.assertIn(
            (await self.client.get(path + "/image-frames/1")).status_code, {403, 404}
        )

    async def test_codecs_and_tiff_frames_use_real_ocr(self):
        await self.development()
        from PIL import Image

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires generated synthetic OCR fixture")
        with Image.open(fixture) as image:
            for ext, codec, mime in (
                ("jpg", "JPEG", "image/jpeg"),
                ("webp", "WEBP", "image/webp"),
                ("tiff", "TIFF", "image/tiff"),
            ):
                with self.subTest(codec=codec):
                    out = BytesIO()
                    image.save(
                        out,
                        format=codec,
                        **(
                            {"save_all": True, "append_images": [image.copy()]}
                            if codec == "TIFF"
                            else {}
                        ),
                    )
                    response = await self.upload(
                        "invoice." + ext, out.getvalue(), "codec-" + ext, mime=mime
                    )
                    self.assertEqual(response.status_code, 202, response.text)
                    self.assertTrue(self.worker.once())
                    path = (
                        "/v1/documents/"
                        + response.json()["document_id"]
                        + "/versions/1"
                    )
                    result = await self.client.get(path + "/canonical?limit=100")
                    state = await self.client.get(
                        "/v1/jobs/" + response.json()["job_id"]
                    )
                    self.assertEqual(result.status_code, 200, result.text + state.text)
                    blocks = result.json()["blocks"]
                    self.assertIn("INV-125", " ".join(b["text"] for b in blocks))
                    frames = {b["source_refs"][0]["location"]["frame"] for b in blocks}
                    self.assertEqual(frames, {1, 2} if codec == "TIFF" else {1})
                    if codec == "TIFF":
                        self.assertEqual(
                            (
                                await self.client.get(path + "/image-frames/2")
                            ).status_code,
                            200,
                        )

    async def test_invalid_image_never_gets_canonical_or_indexed(self):
        await self.development()
        for raw, mime, expected in (
            (b"bad", "image/png", 415),
            (b"\x89PNG\r\n\x1a\ncorrupt", "text/plain", 415),
        ):
            response = await self.upload(
                "bad.png", raw, "invalid-" + mime.replace("/", "-"), mime=mime
            )
            self.assertEqual(response.status_code, expected, response.text)
        response = await self.upload(
            "bad.png", b"\x89PNG\r\n\x1a\ncorrupt", "corrupt-child", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)
        report = (await self.client.get("/v1/jobs/" + response.json()["job_id"])).json()
        self.assertEqual(report["state"], "failed", report)

    async def test_pdf_hybrid_review_preview_and_citation(self):
        await self.development()
        from tests.document_fixtures import image_pdf

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic OCR fixture")
        raw = image_pdf(fixture.read_bytes(), "NATIVE-777 retained text.")
        response = await self.upload(
            "mixed.pdf", raw, "mixed-review", mime="application/pdf"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        self.assertEqual(result.status_code, 200, result.text)
        blocks = result.json()["blocks"]
        self.assertEqual({b["provenance"]["method"] for b in blocks}, {"native", "ocr"})
        self.assertEqual((await self.review(path))["review_status"], "needs_review")
        preview = await self.client.get(path + "/pdf-pages/1")
        self.assertEqual(
            preview.status_code,
            200,
            preview.text[:100] if preview.status_code != 200 else "",
        )
        self.assertTrue(preview.content.startswith(b"\x89PNG"))
        self.assertEqual(preview.headers["x-content-type-options"], "nosniff")
        self.assertEqual(
            (await self.client.get(path + "/image-frames/1")).status_code, 415
        )
        await self.login("it", self.b)
        self.assertEqual(
            (await self.client.get(path + "/pdf-pages/1")).status_code, 404
        )
        await self.login("it")
        await self.approved(path, "mixed-approve")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        self.assertIn(
            (await self.client.get(path + "/pdf-pages/1")).status_code, {403, 404}
        )
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = next(h for h in search.json()["hits"] if "INV-125" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.pdf_evidence = {
            "canonical": result.json(),
            "search": search.json(),
            "citation": citation.json(),
            "original_verified": (await self.client.get(path + "/file")).content == raw,
        }


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        [
            ImageWorkflow(name)
            for name in loader.getTestCaseNames(ImageWorkflow)
            if name in ImageWorkflow.__dict__
        ]
    )

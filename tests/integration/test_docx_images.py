"""Real DOCX embedded picture OCR, package sources and review workflow (synthetic only)."""

import hashlib
import os
import unittest
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from tests.document_fixtures import picture_docx
from tests.integration.test_image_workflow import ImageWorkflow

MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class DocxImages(ImageWorkflow):
    async def test_embedded_uint16_png_keeps_normalization_through_citation(self):
        from tests.document_fixtures import uint16_image

        await self.development()
        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic OCR fixture")
        raw = picture_docx(uint16_image(fixture.read_bytes()))
        response = await self.upload("uint16.docx", raw, "uint16-picture", mime=MIME)
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        state = await self.client.get("/v1/jobs/" + response.json()["job_id"])
        self.assertEqual(result.status_code, 200, result.text + state.text)
        images = [
            b for b in result.json()["blocks"] if b["provenance"]["method"] == "ocr"
        ]
        self.assertTrue(images)
        for block in images:
            self.assertEqual(
                block["source_refs"][0]["location"]["pixel_normalization"]["profile"],
                "uint16-full-range-v1",
            )
        route = path + "/sources/" + images[0]["block_id"] + "/image-frames/1"
        preview = await self.client.get(route)
        self.assertEqual(
            preview.status_code,
            200,
            preview.text[:100] if preview.status_code != 200 else "",
        )
        self.assertTrue(preview.content.startswith(b"\x89PNG"))
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        self.assertIn(
            "image_bit_depth_normalized", {i["issue_type"] for i in report["issues"]}
        )
        await self.approved(path, "uint16-picture-reviewed")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        hit = next(h for h in search.json()["hits"] if "INV-125" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertIn("uint16-full-range-v1", citation.text)
        self.uint16_raw = raw
        self.uint16_extension = "docx"
        self.uint16_evidence = {
            "canonical": result.json(),
            "review": report,
            "search": search.json(),
            "citation": citation.json(),
            "original_preserved": True,
            "model": "actual Q-026 bounded child",
            "transport": "ASGI / temporary SQLite / in-memory storage",
        }

    async def test_rotated_picture_uses_actual_ocr_polygons_in_picture_coordinates(
        self,
    ):
        await self.development()
        from app.ingest.docx_images import A, W
        from app.ingest.docx_package import load

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic image")
        document = load(picture_docx(fixture.read_bytes()))
        next(document.element.iter(W + "drawing")).find(".//" + A + "xfrm").set(
            "rot", "2700000"
        )
        output = BytesIO()
        document.save(output)
        response = await self.upload(
            "rotated.docx", output.getvalue(), "rotated-picture", mime=MIME
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        state = await self.client.get("/v1/jobs/" + response.json()["job_id"])
        self.assertEqual(result.status_code, 200, result.text + state.text)
        blocks = [
            block
            for block in result.json()["blocks"]
            if block["provenance"]["method"] == "ocr"
        ]
        self.assertTrue(blocks)
        self.assertIn("INV-125", " ".join(block["text"] for block in blocks))
        for block in blocks:
            location = block["source_refs"][0]["location"]
            self.assertEqual(location["picture"]["rotation_degrees"], 45)
            self.assertEqual(location["picture"]["profile"], "docx-picture-raster-v2")
            self.assertGreater(location["height"], 180)
            for x, y in location["polygon"]:
                self.assertTrue(
                    0 <= x <= location["width"] and 0 <= y <= location["height"]
                )
        self.rotated_picture_evidence = result.json()

    async def test_converted_doc_picture_preview_resolves_declared_derived_asset(self):
        from app.ingest.doc_converter import APPROVED_IMAGE_ID

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            self.skipTest("requires explicitly pinned Q-028 converter")
        fixture = Path("artifacts/T-012/docx-pictures/synthetic-picture.doc")
        if not fixture.is_file():
            self.skipTest("requires generated original synthetic DOC picture")
        await self.development()
        path, document = await self.assert_doc_converter_worker_capture(
            fixture.read_bytes()
        )
        images = [
            block
            for block in document["blocks"]
            if block["provenance"]["method"] == "ocr"
        ]
        self.assertTrue(images)
        asset = document["derived_assets"][0]
        for block in images:
            self.assertEqual(block["source_refs"][0]["asset_id"], asset["asset_id"])
        route = path + "/sources/" + images[0]["block_id"] + "/image-frames/1"
        preview = await self.client.get(route)
        self.assertEqual(
            preview.status_code,
            200,
            preview.text[:100] if preview.status_code != 200 else "",
        )
        with self.owner.session(write=True) as session:
            session.execute(
                "UPDATE document_assets SET sha256=? WHERE tenant=? AND asset_id=?",
                ("0" * 64, self.a, asset["asset_id"]),
            )
        denied = await self.client.get(route)
        self.assertEqual(denied.status_code, 503, denied.text)
        with self.owner.session(write=True) as session:
            session.execute(
                "UPDATE document_assets SET sha256=? WHERE tenant=? AND asset_id=?",
                (asset["sha256"], self.a, asset["asset_id"]),
            )
        await self.approved(path, "doc-picture-approve")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        self.derived_picture_evidence = {
            "canonical": document,
            "search": search.json(),
            "manifest_tamper_denied": True,
        }

    async def test_cropped_out_text_never_enters_canonical_review_or_citation(self):
        await self.development()
        from docx.oxml import OxmlElement
        from PIL import Image, ImageDraw, ImageFont

        from app.ingest.docx_images import PIC, W
        from app.ingest.docx_package import load

        font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 36)
        with Image.new("RGB", (1150, 180), "white") as image, BytesIO() as encoded:
            draw = ImageDraw.Draw(image)
            draw.text((25, 20), "VISIBLE INV-125", font=font, fill="black")
            draw.text((25, 100), "HIDDEN SECRET-999", font=font, fill="black")
            image.save(encoded, format="PNG")
            document = load(picture_docx(encoded.getvalue()))
        drawing = next(document.element.iter(W + "drawing"))
        crop = OxmlElement("a:srcRect")
        crop.set("b", "50000")
        drawing.find(".//" + PIC + "blipFill").insert(1, crop)
        output = BytesIO()
        document.save(output)
        response = await self.upload(
            "cropped.docx", output.getvalue(), "cropped-picture", mime=MIME
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertNotIn("SECRET-999", result.text)
        self.assertNotIn("HIDDEN", result.text)
        blocks = [
            b for b in result.json()["blocks"] if b["provenance"]["method"] == "ocr"
        ]
        self.assertIn("INV-125", " ".join(b["text"] for b in blocks))
        location = blocks[0]["source_refs"][0]["location"]
        self.assertEqual(location["picture"]["crop_box"], [0, 0, 1150, 90])
        self.assertEqual(location["height"], 90)
        report = await self.client.get(path + "/review")
        self.assertNotIn("SECRET-999", report.text)
        await self.approved(path, "cropped-approve")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        for hit in search.json()["hits"]:
            citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
            self.assertEqual(citation.status_code, 200, citation.text)
            self.assertNotIn("SECRET-999", citation.text)
        self.cropped_picture_evidence = result.json()

    async def test_table_header_and_note_pictures_keep_part_context_and_visibility(
        self,
    ):
        await self.development()
        from docx import Document
        from docx.enum.section import WD_SECTION
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.opc.packuri import PackURI
        from docx.opc.part import Part
        from docx.oxml import OxmlElement, parse_xml

        from app.ingest.docx_images import A, R, W

        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic image")
        image = fixture.read_bytes()
        document = Document()
        body = document.add_paragraph("Native body 125.")
        cell = document.add_table(rows=1, cols=1).cell(0, 0).paragraphs[0]
        cell.add_run("Cell-before")
        cell.add_run().add_picture(BytesIO(image))
        cell.add_run("Cell-after")
        header = document.sections[0].header.paragraphs[0]
        header.add_run().add_picture(BytesIO(image))
        first = document.sections[0].first_page_header.paragraphs[0]
        first.add_run("HiddenFirst999")
        first.add_run().add_picture(BytesIO(image))
        document.sections[0].different_first_page_header_footer = False
        reference = OxmlElement("w:footnoteReference")
        reference.set(W + "id", "1")
        body.add_run()._r.append(reference)
        xml = '<w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:footnote w:id="1"><w:p><w:r><w:t>Note native.</w:t></w:r></w:p></w:footnote></w:footnotes>'
        root = parse_xml(xml)
        drawing = next(cell._p.iter(W + "drawing"))
        copied = deepcopy(drawing.getparent())
        target_image = document.part.rels[
            drawing.find(".//" + A + "blip").get(R + "embed")
        ].target_part
        note_part = Part(
            PackURI("/word/footnotes.xml"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml",
            b"",
            document.part.package,
        )
        key = note_part.relate_to(target_image, RT.IMAGE)
        copied.find(".//" + A + "blip").set(R + "embed", key)
        root.find(".//" + W + "p").append(copied)
        from lxml.etree import tostring

        note_part._blob = tostring(root)
        document.part.relate_to(note_part, RT.FOOTNOTES)
        document.add_section(WD_SECTION.NEW_PAGE)
        document.add_paragraph("Second section.")
        output = BytesIO()
        document.save(output)
        response = await self.upload(
            "contexts.docx", output.getvalue(), "docx-contexts", mime=MIME
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical?limit=100")
        state = await self.client.get("/v1/jobs/" + response.json()["job_id"])
        self.assertEqual(result.status_code, 200, result.text + state.text)
        blocks = result.json()["blocks"]
        before = next(
            i for i, block in enumerate(blocks) if "Cell-before" in block["text"]
        )
        picture = next(
            i
            for i, block in enumerate(blocks)
            if block["provenance"]["method"] == "ocr"
            and block["source_refs"][0]["location"]["role"] == "body"
        )
        after = next(
            i for i, block in enumerate(blocks) if "Cell-after" in block["text"]
        )
        self.assertLess(before, picture)
        self.assertLess(picture, after)
        self.assertNotIn("HiddenFirst999", " ".join(block["text"] for block in blocks))
        pictures = [block for block in blocks if block["provenance"]["method"] == "ocr"]
        self.assertEqual(
            {block["source_refs"][0]["location"]["role"] for block in pictures},
            {"body", "header", "footnote"},
        )
        for block in pictures:
            location = block["source_refs"][0]["location"]
            if location["role"] == "body":
                self.assertEqual(
                    (location["table"], location["row"], location["column"]), (1, 1, 1)
                )
            elif location["role"] == "header":
                self.assertEqual(
                    {ref["section"] for ref in location["section_refs"]}, {1, 2}
                )
            else:
                self.assertEqual(location["note_id"], "1")
            preview = await self.client.get(
                path + "/sources/" + block["block_id"] + "/image-frames/1"
            )
            self.assertEqual(
                preview.status_code,
                200,
                preview.text[:100] if preview.status_code != 200 else "",
            )
        self.docx_context_evidence = result.json()

    async def test_inline_picture_keeps_native_order_package_source_and_review(self):
        await self.development()
        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires approved generated synthetic image")
        raw = picture_docx(fixture.read_bytes())
        response = await self.upload("picture.docx", raw, "docx-picture", mime=MIME)
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        result = await self.client.get(path + "/canonical?limit=100")
        state = await self.client.get("/v1/jobs/" + response.json()["job_id"])
        self.assertEqual(result.status_code, 200, result.text + state.text)
        document = result.json()
        blocks = document["blocks"]
        self.assertEqual(blocks[0]["text"], "Native-before")
        self.assertEqual(blocks[-1]["text"], "Native-after")
        images = [b for b in blocks if b["provenance"]["method"] == "ocr"]
        self.assertIn("INV-125", " ".join(b["text"] for b in images))
        region = images[0]
        location = region["source_refs"][0]["location"]
        self.assertEqual(location["kind"], "docx_image_region")
        self.assertEqual(location["part"], "word/document.xml")
        self.assertEqual(location["coordinate_space"], "docx_picture_pixels")
        self.assertIsNone(location["page"])
        self.assertEqual(
            location["picture"]["image_sha256"],
            hashlib.sha256(fixture.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            region["source_refs"][0]["asset_id"], document["original_asset_id"]
        )
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        preview_path = path + "/sources/" + region["block_id"] + "/image-frames/1"
        preview = await self.client.get(preview_path)
        self.assertEqual(
            preview.status_code,
            200,
            preview.text[:100] if preview.status_code != 200 else "",
        )
        self.assertTrue(preview.content.startswith(b"\x89PNG"))
        self.assertIn("no-store", preview.headers["cache-control"])
        self.assertEqual(preview.headers["x-content-type-options"], "nosniff")
        self.assertEqual(
            (await self.client.get(preview_path[:-1] + "0")).status_code, 422
        )
        self.assertEqual(
            (await self.client.get(preview_path[:-1] + "2")).status_code, 404
        )
        self.assertEqual((await self.review(path))["review_status"], "needs_review")
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(preview_path)).status_code, 404)
        await self.login("it")
        await self.approved(path, "docx-picture-approve")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        self.assertIn((await self.client.get(preview_path)).status_code, {403, 404})
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "INV-125"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = next(h for h in search.json()["hits"] if "INV-125" in h["text"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.docx_picture_evidence = {
            "canonical": document,
            "search": search.json(),
            "citation": citation.json(),
            "original_verified": True,
        }
        await self.login("it")
        from app.ingest.parser_process import parse_isolated

        def render_then_revoke(*args, **kwargs):
            result = parse_isolated(*args, **kwargs)
            with self.owner.session(write=True) as session:
                session.execute(
                    "DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,)
                )
            return result

        with patch(
            "app.ingest.parser_process.parse_isolated", side_effect=render_then_revoke
        ):
            revoked = await self.client.get(preview_path)
        self.assertIn(revoked.status_code, {403, 404}, revoked.text)
        self.docx_picture_evidence["revoked_during_render_denied"] = True


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        [
            DocxImages(name)
            for name in loader.getTestCaseNames(DocxImages)
            if name in DocxImages.__dict__
        ]
    )

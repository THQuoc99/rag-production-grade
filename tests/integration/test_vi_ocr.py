"""Actual Q-030 child, synthetic data, API review/index/source boundaries."""

import json
import unittest
from pathlib import Path

from tests.integration.test_image_workflow import ImageWorkflow
from tests.integration.test_review import ReviewWorkflow


class VietnameseOCR(ReviewWorkflow):
    async def test_vi_image_pdf_docx_require_review_and_keep_profile_identity(self):
        await ImageWorkflow.development(self)
        from app.core.errors import Problem
        from app.ingest.ocr_profile import VI_FILES, vi_paths
        from tests.document_fixtures import image_pdf, picture_docx

        try:
            vi_paths()
        except Problem:
            self.skipTest("requires approved Q-030 model and dictionary")
        self.worker.ocr_profile = "vi"
        raw_image = Path("artifacts/T-013/runtime/synthetic-ocr.png").read_bytes()
        evidence = []
        for filename, raw, mime in (
            ("vi.png", raw_image, "image/png"),
            (
                "vi.pdf",
                image_pdf(raw_image, "NATIVE-777 retained text."),
                "application/pdf",
            ),
            (
                "vi.docx",
                picture_docx(raw_image),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ),
        ):
            with self.subTest(filename=filename):
                await self.login("it")
                uploaded = await self.upload(
                    filename, raw, "q030-" + filename, mime=mime
                )
                self.assertEqual(uploaded.status_code, 202, uploaded.text)
                self.assertTrue(self.worker.once())
                path = "/v1/documents/" + uploaded.json()["document_id"] + "/versions/1"
                response = await self.client.get(path + "/canonical")
                self.assertEqual(response.status_code, 200, response.text)
                canonical = response.json()
                self.assertTrue(canonical["reader_version"].endswith("-vi1"))
                ocr = [
                    b for b in canonical["blocks"] if b["provenance"]["method"] == "ocr"
                ]
                text = " ".join(b["text"] for b in ocr)
                self.assertIn("Tài liệu doanh nghiệp 125 triệu đồng.", text)
                for block in ocr:
                    provenance = block["provenance"]
                    self.assertEqual(
                        provenance["reader_version"], canonical["reader_version"]
                    )
                    self.assertEqual(len(provenance["model_hashes"]), 4)
                    for name, (_, expected) in VI_FILES.items():
                        self.assertEqual(provenance["model_hashes"][name], expected)
                    self.assertNotIn(
                        "latin_PP-OCRv5_rec_mobile", provenance["model_hashes"]
                    )
                report = await self.review(path)
                self.assertEqual(report["review_status"], "needs_review")
                # Unique term keeps prior approved documents from masking this gate.
                search = await self.client.post(
                    "/v1/search", headers=self.csrf, json={"question": "doanh nghiệp"}
                )
                self.assertFalse(
                    any(
                        h["document_id"] == uploaded.json()["document_id"]
                        for h in search.json()["hits"]
                    )
                )
                await self.login("it", self.b)
                self.assertEqual(
                    (await self.client.get(path + "/canonical")).status_code, 404
                )
                await self.login("it")
                await self.approved(path, "q030-source-reviewed-" + filename)
                self.assertTrue(self.worker.once())
                await self.login("reader")
                search = await self.client.post(
                    "/v1/search", headers=self.csrf, json={"question": "doanh nghiệp"}
                )
                hit = next(
                    h
                    for h in search.json()["hits"]
                    if h["document_id"] == uploaded.json()["document_id"]
                    and "doanh nghiệp" in h["text"]
                )
                citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
                self.assertEqual(citation.status_code, 200, citation.text)
                self.assertIn("Tài liệu doanh nghiệp", citation.json()["text"])
                evidence.append(
                    {
                        "filename": filename,
                        "canonical": canonical,
                        "review_status": report["review_status"],
                        "citation": citation.json(),
                        "cross_tenant_denied": True,
                        "pending_not_searchable": True,
                    }
                )
        output = Path("artifacts/T-013/vietnamese-runtime")
        output.mkdir(parents=True, exist_ok=True)
        (output / "api-workflow.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        [
            VietnameseOCR(
                "test_vi_image_pdf_docx_require_review_and_keep_profile_identity"
            )
        ]
    )

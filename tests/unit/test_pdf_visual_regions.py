import hashlib
import unittest
from unittest.mock import MagicMock, patch
from io import BytesIO

from PIL import Image, ImageDraw

from app.ingest.image_ocr import create_engine
from app.core.errors import Problem
from app.ingest.pdf_visual_regions import inspect_regions
from tests.document_fixtures import image_pdf, pdf


class PDFVisualRegions(unittest.TestCase):
    def test_pending_visual_survives_canonical_and_blocks_approval(self):
        from app.ingest.parser_process import parse_isolated
        from app.ingest.canonical import CanonicalDocument, from_extraction
        from app.ingest.quality import assess, decide_review

        stream = BytesIO()
        image = Image.new("RGB", (300, 200), "white")
        ImageDraw.Draw(image).ellipse((40, 40, 180, 180), fill="blue")
        image.save(stream, format="PNG")
        raw = image_pdf(stream.getvalue(), "NATIVE 123")
        parsed = parse_isolated("visual.pdf", raw, pdf_ocr=True)
        self.assertEqual(parsed["pending_visual"][0]["page"], 1)
        canonical = from_extraction(parsed, {"sha256": hashlib.sha256(raw).hexdigest(), "title": "Visual"}, ("t", "k", "doc", 1))
        restored = CanonicalDocument.model_validate_json(canonical.model_dump_json())
        report = assess(restored)
        self.assertIn("visual_processing_pending", [issue.issue_type for issue in report.issues])
        self.assertEqual(decide_review(report).decision, "blocked")
        from app.ingest.document_pipeline import DocumentPipeline
        worker = MagicMock()
        worker.embedder.profile = "test"
        version = {"sha256": hashlib.sha256(raw).hexdigest(), "title": "Visual",
                   "quarantine": "fake", "filename": "visual.pdf"}
        worker.db.session.return_value.__enter__.return_value.one.return_value = version
        with patch("app.ingest.document_pipeline.verify", return_value=raw), \
             patch("app.ingest.document_pipeline.parse_isolated", return_value=parsed), \
             patch("app.ingest.document_pipeline.unpack_derived", return_value=[]), \
             patch("app.db.review.enabled", return_value=False), \
             patch("app.ingest.document_pipeline.chunks", side_effect=AssertionError("must not index")):
            with self.assertRaises(Problem) as caught:
                DocumentPipeline(worker).index({"tenant": "t", "kb_id": "k", "document_id": "doc", "revision": 1})
        self.assertEqual(caught.exception.code, "visual_review_required")

    def test_unverified_rotated_coordinates_fail_before_ocr(self):
        stream = BytesIO()
        Image.new("RGB", (300, 200), "white").save(stream, format="PNG")
        with self.assertRaises(Problem) as caught:
            inspect_regions(image_pdf(stream.getvalue(), rotation=90), None)
        self.assertEqual(caught.exception.code, "pdf_visual_transform_unverified")

    def test_plain_text_has_no_visual_work(self):
        class NoEngine:
            def __getattr__(self, name):
                raise AssertionError("plain text must not call OCR")
        self.assertEqual(inspect_regions(pdf(["NATIVE 123"]), NoEngine()), [])

    def test_image_is_bound_to_original_page_and_hash(self):
        stream = BytesIO()
        Image.new("RGB", (300, 200), "white").save(stream, format="PNG")
        raw = image_pdf(stream.getvalue(), "NATIVE 123")
        regions = inspect_regions(raw, create_engine())
        self.assertEqual(len(regions), 1)
        self.assertEqual(regions[0]["source_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(regions[0]["page"], 1)
        self.assertEqual(regions[0]["state"], "waiting_for_vlm")
        self.assertEqual(regions[0]["texts"], [])

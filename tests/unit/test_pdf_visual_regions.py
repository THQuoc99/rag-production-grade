import hashlib
import unittest
from io import BytesIO

from PIL import Image

from app.ingest.image_ocr import create_engine
from app.core.errors import Problem
from app.ingest.pdf_visual_regions import inspect_regions
from tests.document_fixtures import image_pdf, pdf


class PDFVisualRegions(unittest.TestCase):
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

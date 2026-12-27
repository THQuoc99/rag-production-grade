import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

AVAILABLE = all(find_spec(name) is not None for name in ("numpy", "PIL", "rapidocr", "onnxruntime"))
if AVAILABLE:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

from app.ingest.image_ocr import create_engine
from app.ingest.visual_routing import route_image


@unittest.skipUnless(AVAILABLE, "requires optional Q-026 OCR dependencies")
class VisualRouting(unittest.TestCase):
    def setUp(self):
        from app.ingest.image_ocr import MODELS
        root = Path(__file__).resolve().parents[2] / "models/ocr"
        if not all((root / (name + ".onnx")).is_file() for name, _ in MODELS):
            self.skipTest("requires approved local OCR models")

    def test_reuses_detection_and_matches_existing_coordinates(self):
        image = Image.new("RGB", (800, 360), "white")
        font = None
        for name in ("arial.ttf", "DejaVuSans.ttf"):
            try:
                font = ImageFont.truetype(name, 36)
                break
            except OSError:
                continue
        if font is None:
            self.skipTest("requires Arial or DejaVu Sans for synthetic text")
        ImageDraw.Draw(image).text(
            (35, 100), "INVOICE 125 TOTAL 48000", fill="black",
            font=font,
        )
        pixels = np.asarray(image)
        engine = create_engine()
        expected = engine(pixels)
        with patch.object(engine, "detect_and_crop", wraps=engine.detect_and_crop) as detect:
            actual = route_image(engine, pixels)
        self.assertEqual(detect.call_count, 1)
        self.assertEqual(actual.state, "ocr_ready")
        self.assertEqual(list(actual.ocr.txts), list(expected.txts))
        np.testing.assert_allclose(actual.ocr.boxes, expected.boxes)
        self.assertIn("125", " ".join(actual.ocr.txts))

    def test_empty_detection_waits_for_vlm_without_recognizing(self):
        engine = create_engine()
        with patch.object(engine, "recognize_txt", side_effect=AssertionError("unneeded recognition")):
            result = route_image(engine, np.full((320, 640, 3), 255, dtype=np.uint8))
        self.assertEqual(result.state, "waiting_for_vlm")
        self.assertIsNone(result.ocr)
        self.assertEqual(result.reason, "no_text_detected")

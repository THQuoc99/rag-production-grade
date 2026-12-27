import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.ingest.image_ocr import create_engine
from app.ingest.visual_routing import route_image


class VisualRouting(unittest.TestCase):
    def test_reuses_detection_and_matches_existing_coordinates(self):
        image = Image.new("RGB", (800, 360), "white")
        ImageDraw.Draw(image).text(
            (35, 100), "INVOICE 125 TOTAL 48000", fill="black",
            font=ImageFont.truetype("arial.ttf", 36),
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

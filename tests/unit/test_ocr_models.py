import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.core.errors import Problem
from app.ingest.image_ocr import model_paths


class ModelIntegrity(unittest.TestCase):
    def test_missing_and_modified_models_fail_before_inference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            models = root / "models/ocr"
            models.mkdir(parents=True)
            approved = hashlib.sha256(b"approved synthetic test bytes").hexdigest()
            with patch(
                "app.ingest.image_ocr.__file__", str(root / "app/ingest/image_ocr.py")
            ), patch("app.ingest.image_ocr.MODELS", (("fixture", approved),)):
                with self.assertRaises(Problem) as error:
                    model_paths()
                self.assertEqual(error.exception.code, "ocr_model_unavailable")
                (models / "fixture.onnx").write_bytes(b"wrong bytes")
                with self.assertRaises(Problem) as error:
                    model_paths()
                self.assertEqual(error.exception.code, "ocr_model_mismatch")
                (models / "fixture.onnx").write_bytes(b"approved synthetic test bytes")
                self.assertEqual(model_paths(), [str(models / "fixture.onnx")])

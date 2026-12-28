"""Source-bound visual draft assembly, without model access or optional codecs."""

import base64
import hashlib
import unittest
from unittest.mock import Mock

from app.core.errors import Problem
from app.ingest.image_vision import describe
from app.ingest.visual_description import ImageDescription, VisualDescriptionDraft


class VisualAssembly(unittest.TestCase):
    def prepared(self):
        png = b"normalized synthetic PNG fixture"
        digest = hashlib.sha256(png).hexdigest()
        return {
            "sources": [{"source_id": "ocr-1", "text": "Keep OCR 40"}],
            "visual_image": {
                "content_base64": base64.b64encode(png).decode(),
                "sha256": digest,
                "location": {"kind": "image_region", "frame": 1},
            },
        }

    def test_visual_keeps_ocr_and_uncertainties_out_of_indexable_text(self):
        parsed = self.prepared()
        digest = parsed["visual_image"]["sha256"]
        provider = Mock()
        provider.describe.return_value = VisualDescriptionDraft(
            provider="gemini",
            model="gemini-test",
            source_sha256=digest,
            image_sha256=digest,
            result=ImageDescription(
                description="Blue circle",
                observations=["White background"],
                uncertainties=["Unknown material"],
            ),
        )
        result = describe(parsed, provider)
        self.assertEqual(result["sources"][0]["text"], "Keep OCR 40")
        visual = result["sources"][-1]
        self.assertIn("White background", visual["text"])
        self.assertNotIn("Unknown material", visual["text"])
        self.assertEqual(
            visual["provenance"]["visual"]["uncertainties"], ["Unknown material"]
        )
        self.assertEqual(visual["provenance"]["method"], "vlm")

    def test_hash_mismatch_never_sends_image(self):
        parsed = self.prepared()
        parsed["visual_image"]["sha256"] = "0" * 64
        provider = Mock()
        with self.assertRaises(Problem):
            describe(parsed, provider)
        provider.describe.assert_not_called()

    def test_output_from_other_image_is_rejected(self):
        provider = Mock()
        provider.describe.return_value = VisualDescriptionDraft(
            provider="gemini",
            model="gemini-test",
            source_sha256="0" * 64,
            image_sha256="0" * 64,
            result=ImageDescription(
                description="Wrong image", observations=[], uncertainties=[]
            ),
        )
        with self.assertRaises(Problem):
            describe(self.prepared(), provider)

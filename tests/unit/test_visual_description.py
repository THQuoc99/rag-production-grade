import unittest

from pydantic import ValidationError

from app.ingest.visual_description import ImageDescription, VisualDescriptionDraft


class DescriptionReview(unittest.TestCase):
    def draft(self, **updates):
        return VisualDescriptionDraft.model_validate({
            "source_sha256": "a"*64, "image_sha256": "b"*64,
            "result": {"description": "A blue enclosure.", "observations": ["Blue surface"], "uncertainties": []},
        } | updates)

    def test_empty_uncertainties_never_auto_approve(self):
        draft = self.draft()
        self.assertEqual(draft.review_status, "needs_review")
        self.assertFalse(draft.verified)

    def test_model_cannot_claim_approval_or_verified_status(self):
        for payload in ({"verified": True}, {"review_status": "approved"}, {"source_sha256": "invalid"}):
            with self.subTest(payload=payload), self.assertRaises(ValidationError):
                self.draft(**payload)

    def test_invalid_or_excessive_model_output_rejected(self):
        for result in (
            {"description": " ", "observations": [], "uncertainties": []},
            {"description": "Blue", "observations": ["x"]*17, "uncertainties": []},
            {"description": "Blue", "observations": [], "uncertainties": [], "verified": True},
        ):
            with self.subTest(result=result), self.assertRaises(ValidationError):
                ImageDescription.model_validate(result)

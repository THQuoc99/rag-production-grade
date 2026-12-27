import json
import tempfile
import unittest
from pathlib import Path

from scripts.describe_vlm_synthetic import collect_draft


class DescriptionOutput(unittest.TestCase):
    def check(self, report, content, *, filename="description-123-stdout.txt"):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / filename
            path.write_text(content, encoding="utf-8")
            return collect_draft(report, path, source_sha256="a"*64, image_sha256="b"*64)

    @property
    def valid(self):
        return json.dumps({"description": "A blue surface.", "observations": [], "uncertainties": []})

    def test_success_is_only_an_unverified_draft(self):
        draft = self.check({"label": "description-123", "native_launcher_exit": 0, "stop_reason": None}, self.valid)
        self.assertEqual(draft.review_status, "needs_review")
        self.assertFalse(draft.verified)

    def test_killed_or_failed_run_cannot_use_even_valid_output(self):
        for code, stop in ((0, "host_memory_floor"), (1, None), (0, "wall_timeout")):
            with self.subTest(code=code, stop=stop):
                self.assertIsNone(self.check({"label": "description-123", "native_launcher_exit": code, "stop_reason": stop}, self.valid))

    def test_old_run_output_is_rejected(self):
        with self.assertRaises(ValueError):
            self.check({"label": "description-999", "native_launcher_exit": 0, "stop_reason": None}, self.valid)

    def test_bad_json_or_model_approval_field_is_rejected(self):
        for raw in ("not JSON", self.valid[:-1] + ',"verified":true}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.check({"label": "description-123", "native_launcher_exit": 0, "stop_reason": None}, raw)

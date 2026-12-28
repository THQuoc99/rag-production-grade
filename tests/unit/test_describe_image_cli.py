import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.core.errors import Problem
from scripts import describe_image


class BackendSelection(unittest.TestCase):
    def test_local_selection_never_constructs_gemini(self):
        with (
            patch(
                "sys.argv",
                ["describe_image", "fake.png", "--synthetic", "--provider", "local"],
            ),
            patch.object(
                describe_image,
                "Settings",
                return_value=SimpleNamespace(vlm_backend="gemini"),
            ),
            patch.object(
                describe_image,
                "GeminiVision",
                side_effect=AssertionError("external fallback"),
            ),
            patch.object(
                describe_image.subprocess,
                "run",
                return_value=SimpleNamespace(returncode=0),
            ) as run,
        ):
            with self.assertRaises(SystemExit) as result:
                describe_image.main()
            self.assertEqual(result.exception.code, 0)
            self.assertIn("scripts.describe_vlm_synthetic", run.call_args.args[0])

    def test_gemini_requires_explicit_external_flag(self):
        with (
            patch("sys.argv", ["describe_image", "fake.png", "--synthetic"]),
            patch.object(
                describe_image,
                "Settings",
                return_value=SimpleNamespace(vlm_backend="gemini"),
            ),
            patch.object(
                describe_image,
                "GeminiVision",
                side_effect=AssertionError("unexpected request"),
            ),
        ):
            with self.assertRaises(Problem) as result:
                describe_image.main()
            self.assertEqual(result.exception.code, "external_vision_not_allowed")

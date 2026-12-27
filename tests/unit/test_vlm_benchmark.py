"""Synthetic benchmark bookkeeping; never loads the model or native runtime."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import benchmark_vlm_synthetic as benchmark


class VlmBenchmarkBookkeepingTests(unittest.TestCase):
    def test_rejected_admissions_keep_each_run_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with (
                patch.object(benchmark, "OUTPUT", output),
                patch.object(benchmark, "APPROVED", {}),
                patch.object(
                    benchmark,
                    "memory",
                    return_value={
                        "available_physical": 512 * 1024**2,
                        "available_commit": 4 * 1024**3,
                    },
                ),
                patch.object(
                    benchmark.subprocess,
                    "run",
                    return_value=Mock(stdout="4096\n"),
                ),
                patch.object(benchmark, "run") as model_run,
                patch.object(benchmark.time, "time_ns", side_effect=[12345, 12346]),
            ):
                for _ in range(2):
                    with self.assertRaisesRegex(SystemExit, "admission limits unmet"):
                        benchmark.main()

            model_run.assert_not_called()
            for run_id in (12345, 12346):
                admission = json.loads(
                    (output / f"chart-smoke-{run_id}-admission.json").read_text(
                        encoding="utf-8"
                    )
                )
                self.assertFalse(admission["admitted"])
                self.assertEqual(admission["run_id"], f"chart-smoke-{run_id}")

    def run_scoring_fixture(self, observed, **settings):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / "devices-stdout.txt").write_text(
                "Vulkan1: NVIDIA synthetic\n", encoding="utf-8"
            )
            (output / "chart-smoke-stdout.txt").write_text(
                '{"title":"stale","unit":"Units","bars":[],"uncertainties":[]}',
                encoding="utf-8",
            )
            image = output / "chart.png"
            image.write_bytes(b"synthetic chart bytes")
            schema = output / "schema.json"
            schema.write_text("{}", encoding="utf-8")
            expected = {
                "title": "Sales by team",
                "unit": "Units",
                "bars": {"A": 40, "B": 65, "C": 25},
            }
            label = "chart-smoke-12345"

            def fake_run(_args, actual_label, timeout):
                self.assertEqual(actual_label, label)
                self.assertEqual(timeout, 120)
                if settings.get("image_tokens") == 1024:
                    self.assertEqual(_args[_args.index("--image-min-tokens") + 1], "1024")
                    self.assertEqual(_args[_args.index("--image-max-tokens") + 1], "1024")
                (output / (actual_label + "-stdout.txt")).write_text(
                    json.dumps(observed),
                    encoding="utf-8",
                )
                return {
                    "label": actual_label,
                    "native_launcher_exit": 0,
                    "stop_reason": None,
                }

            with (
                patch.object(benchmark, "OUTPUT", output),
                patch.object(benchmark, "APPROVED", {}),
                patch.object(
                    benchmark,
                    "memory",
                    return_value={
                        "available_physical": 2 * 1024**3,
                        "available_commit": 4 * 1024**3,
                    },
                ),
                patch.object(
                    benchmark.subprocess,
                    "run",
                    return_value=Mock(stdout="4096\n"),
                ),
                patch.object(
                    benchmark,
                    "make_fixture",
                    return_value=(image, schema, expected),
                ),
                patch.object(benchmark, "run", side_effect=fake_run),
                patch.object(benchmark.time, "time_ns", return_value=12345),
            ):
                try:
                    benchmark.main(**settings)
                    exit_code = 0
                except SystemExit as error:
                    exit_code = error.code

            report = json.loads(
                (output / (label + "-benchmark.json")).read_text(encoding="utf-8")
            )
            return exit_code, report

    def test_scores_only_output_from_current_labeled_run(self):
        exit_code, report = self.run_scoring_fixture(
            {
                "title": "Sales by team",
                "unit": "Units",
                "bars": [
                    {"label": "A", "value": 40},
                    {"label": "B", "value": 65},
                    {"label": "C", "value": 25},
                ],
                "uncertainties": [],
            }
        )
        self.assertEqual(exit_code, 0)
        self.assertTrue(report["numeric_exact"])
        self.assertTrue(report["title_exact"])
        self.assertTrue(report["unit_exact"])
        self.assertEqual(report["label"], "chart-smoke-12345")

    def test_1024_budget_is_forwarded_to_both_image_flags(self):
        code, report = self.run_scoring_fixture({
            "title": "Sales by team", "unit": "Units",
            "bars": [{"label": key, "value": value} for key, value in (("A", 40), ("B", 65), ("C", 25))],
            "uncertainties": [],
        }, image_tokens=1024)
        self.assertEqual(code, 0)
        self.assertEqual(report["admission"]["image_tokens"], 1024)

    def test_wrong_title_unit_or_uncertainty_does_not_pass_grounding(self):
        correct = {
            "title": "Sales by team",
            "unit": "Units",
            "bars": [
                {"label": "A", "value": 40},
                {"label": "B", "value": 65},
                {"label": "C", "value": 25},
            ],
            "uncertainties": [],
        }
        for field, bad_value in (
            ("title", "Other chart"),
            ("unit", "Dollars"),
            ("uncertainties", ["The value for C may be wrong"]),
        ):
            with self.subTest(field=field):
                exit_code, report = self.run_scoring_fixture(
                    correct | {field: bad_value}
                )
                self.assertTrue(report["numeric_exact"])
                self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()

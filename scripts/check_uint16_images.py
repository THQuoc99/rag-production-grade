"""Synthetic 16-bit image decoder/OCR/review evidence with approved local models."""

import json
import os
import unittest
from pathlib import Path

from tests.integration.test_docx_images import DocxImages
from tests.integration.test_image_workflow import ImageWorkflow


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN; requires isolated SQLite")
    output = Path("artifacts/T-013/uint16-images")
    output.mkdir(parents=True, exist_ok=True)
    cases = [
        ImageWorkflow("test_uint16_png_has_normalized_sources_and_review_before_index"),
        ImageWorkflow("test_uint16_tiff_big_endian_white_zero_keeps_both_frames"),
        DocxImages("test_embedded_uint16_png_keeps_normalization_through_citation"),
    ]
    suite = unittest.TestSuite(
        [
            unittest.defaultTestLoader.loadTestsFromNames(
                [
                    "tests.unit.test_image_decode",
                    "tests.unit.test_source_regions",
                    "tests.unit.test_docx_images",
                ]
            ),
            *cases,
        ]
    )
    with (output / "green.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    for case in cases:
        if hasattr(case, "uint16_evidence"):
            extension = case.uint16_extension
            (output / (extension + "-workflow.json")).write_text(
                json.dumps(case.uint16_evidence, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            (output / ("synthetic-uint16." + extension)).write_bytes(case.uint16_raw)
    summary = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "synthetic_only": True,
        "model": "actual approved Q-026 OCR in bounded child",
        "transport": "ASGI / temporary SQLite / in-memory storage",
        "production": False,
    }
    (output / "result.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

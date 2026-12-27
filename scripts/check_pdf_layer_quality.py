"""Real local OCR/review evidence for untrusted PDF layers, synthetic data only."""

import json
import os
import unittest
from pathlib import Path

from tests.integration.test_image_workflow import ImageWorkflow


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN; requires isolated SQLite")
    output = Path("artifacts/T-013/pdf-layer-quality")
    output.mkdir(parents=True, exist_ok=True)
    names = [
        "test_invisible_pdf_text_never_enters_review_index_or_citation",
        "test_alpha_pdf_text_never_enters_review_index_or_citation",
        "test_white_pdf_text_never_enters_review_index_or_citation",
        "test_optional_pdf_text_never_enters_review_index_or_citation",
    ]
    cases = [ImageWorkflow(name) for name in names]
    suite = unittest.TestSuite(
        [
            unittest.defaultTestLoader.loadTestsFromNames(
                [
                    "tests.unit.test_pdf_ocr",
                    "tests.unit.test_source_regions",
                    "tests.unit.test_pdf_text_trust",
                ]
            ),
            *cases,
        ]
    )
    with (output / "green.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    for case in cases:
        if hasattr(case, "pdf_visibility_evidence"):
            evidence = case.pdf_visibility_evidence
            (output / (evidence["visibility"] + "-workflow.json")).write_text(
                json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8"
            )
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

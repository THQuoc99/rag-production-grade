"""Real synthetic OCR/review regression with retained evidence, no real data."""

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
        raise SystemExit(
            "Evidence requires isolated SQLite, unset TEST_DOCUMENTS_*_DSN"
        )
    output = Path("artifacts/T-013/image-workflow")
    output.mkdir(parents=True, exist_ok=True)
    cases = [
        ImageWorkflow(name)
        for name in unittest.defaultTestLoader.getTestCaseNames(ImageWorkflow)
        if name in ImageWorkflow.__dict__
    ]
    with (output / "integration.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(
            unittest.TestSuite(cases)
        )
    evidence = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "data": "synthetic only",
        "transport": "ASGI",
        "database": "temporary SQLite",
        "store": "in memory",
        "model": "real approved RapidOCR/ONNX CPU child",
        "production": False,
    }
    for case in cases:
        for key in ("image_evidence", "pdf_evidence"):
            if hasattr(case, key):
                (output / (key + ".json")).write_text(
                    json.dumps(getattr(case, key), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
    (output / "integration-result.json").write_text(
        json.dumps(evidence, indent=2), encoding="utf-8"
    )
    print(json.dumps(evidence), flush=True)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

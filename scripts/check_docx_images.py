"""Retain real synthetic DOCX/DOC picture extraction, review and source evidence."""

import json
import os
import unittest
from pathlib import Path

from tests.integration.test_docx_images import DocxImages
from tests.unit.test_docx_images import DocxPictures


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Use isolated SQLite; unset TEST_DOCUMENTS_*_DSN")
    output = Path("artifacts/T-012/docx-pictures")
    output.mkdir(parents=True, exist_ok=True)
    cases = [
        DocxImages(name)
        for name in unittest.defaultTestLoader.getTestCaseNames(DocxImages)
        if name in DocxImages.__dict__
    ]
    suite = unittest.TestSuite(
        [*cases, unittest.defaultTestLoader.loadTestsFromTestCase(DocxPictures)]
    )
    with (output / "green.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    for case in cases:
        for key in (
            "docx_picture_evidence",
            "docx_context_evidence",
            "cropped_picture_evidence",
            "derived_picture_evidence",
            "rotated_picture_evidence",
        ):
            if hasattr(case, key):
                (output / (key + ".json")).write_text(
                    json.dumps(getattr(case, key), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
    record = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "synthetic_only": True,
        "ocr": "actual bounded child with approved Q-026 weights",
        "converter": "actual pinned Q-028 container when enabled",
        "transport": "ASGI",
        "database": "temporary SQLite",
        "storage": "in memory",
        "production": False,
    }
    (output / "result.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)
    if not result.wasSuccessful() or result.skipped:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

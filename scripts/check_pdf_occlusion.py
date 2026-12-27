"""Bounded synthetic PDF occlusion/source/review evidence, no external data."""

import contextlib
import hashlib
import json
import os
import time
import unittest
from pathlib import Path

from tests.integration.test_image_workflow import ImageWorkflow

FILES = (
    "app/ingest/pdf_text_trust.py",
    "app/ingest/pdf_content.py",
    "app/ingest/pdf_ocr.py",
    "app/ingest/ocr_profile.py",
    "tests/document_fixtures.py",
    "tests/unit/test_pdf_text_trust.py",
    "tests/unit/test_pdf_ocr.py",
    "tests/integration/test_image_workflow.py",
    "scripts/check_pdf_occlusion.py",
)


def fingerprint():
    return {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES}


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN; requires isolated SQLite")
    output = Path("artifacts/T-013/pdf-occlusion")
    output.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    case = ImageWorkflow("test_covered_pdf_text_never_enters_review_index_or_citation")
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(
        [
            loader.loadTestsFromNames(
                [
                    "tests.unit.test_pdf_text_trust",
                    "tests.unit.test_pdf_ocr",
                    "tests.unit.test_source_regions",
                    "tests.unit.test_ocr_profile",
                    "tests.integration.test_vi_ocr",
                ]
            ),
            case,
        ]
    )
    started = time.monotonic()
    with (output / "green.log").open("w", encoding="utf-8") as log, (
        output / "stderr.log"
    ).open("w", encoding="utf-8") as errors, contextlib.redirect_stderr(errors):
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    if hasattr(case, "pdf_visibility_evidence"):
        (output / "workflow.json").write_text(
            json.dumps(case.pdf_visibility_evidence, ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
        )
    report = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "seconds": time.monotonic() - started,
        "source_unchanged": before == fingerprint(),
        "source": before,
        "data": "synthetic / ASGI / temporary SQLite / in-memory store",
        "model": "actual approved Latin and Vietnamese OCR in bounded child",
        "production": False,
    }
    (output / "targeted-result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "source"}), flush=True)
    if not result.wasSuccessful() or result.skipped or not report["source_unchanged"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

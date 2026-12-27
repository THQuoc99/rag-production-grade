"""Retained Q-030 functional evidence; no external data or production services."""

import hashlib
import json
import os
import time
import unittest
from pathlib import Path

from tests.integration import test_vi_ocr
from tests.unit import test_ocr_models, test_ocr_profile

FILES = (
    "app/ingest/ocr_profile.py",
    "app/ingest/image_ocr.py",
    "app/ingest/document_parser.py",
    "app/ingest/parser_process.py",
    "app/ingest/pdf_ocr.py",
    "app/ingest/docx_images.py",
    "app/ingest/txt_worker.py",
    "app/ingest/document_pipeline.py",
    "scripts/install_vi_ocr_models.py",
    "scripts/inspect_vi_ocr_models.py",
    "scripts/benchmark_vi_ocr.py",
    "scripts/check_vi_ocr.py",
    "tests/unit/test_ocr_profile.py",
    "tests/integration/test_vi_ocr.py",
)


def fingerprint():
    return {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES}


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN: isolated SQLite only")
    output = Path("artifacts/T-013/vietnamese-runtime")
    output.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(
        loader.loadTestsFromModule(m)
        for m in (test_ocr_models, test_ocr_profile, test_vi_ocr)
    )
    started = time.monotonic()
    with (output / "targeted.log").open("w", encoding="utf-8") as log:
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    report = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "seconds": time.monotonic() - started,
        "source_unchanged": before == fingerprint(),
        "source": before,
        "scope": "synthetic ASGI/SQLite/in-memory, real Q-030 child; no production acceptance",
    }
    (output / "targeted-result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: v for k, v in report.items() if k != "source"}), flush=True)
    if not result.wasSuccessful() or result.skipped or not report["source_unchanged"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

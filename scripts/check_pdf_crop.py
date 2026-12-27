"""Unique evidence runs for T-013 cropped PDF routing, using synthetic inputs."""

import argparse
import contextlib
import hashlib
import json
import os
import time
import unittest
from datetime import UTC, datetime
from pathlib import Path

SOURCE = (
    "app/ingest/document_formats.py",
    "app/ingest/pdf_content.py",
    "app/ingest/pdf_text_trust.py",
    "app/ingest/pdf_overlap.py",
    "app/ingest/pdf_ocr.py",
    "tests/document_fixtures.py",
    "tests/unit/test_pdf_text_trust.py",
    "tests/unit/test_pdf_ocr.py",
    "tests/integration/test_image_workflow.py",
    "scripts/check_pdf_crop.py",
)
CROP_CASE = "tests.integration.test_image_workflow.ImageWorkflow"
UNIT = ("tests.unit.test_pdf_text_trust", "tests.unit.test_pdf_ocr.NativeRouting")
TARGET = (
    "tests.unit.test_pdf_text_trust",
    "tests.unit.test_pdf_ocr",
    CROP_CASE + ".test_cropped_pdf_text_never_enters_review_index_or_citation",
    CROP_CASE + ".test_clipped_only_pdf_fails_before_canonical_or_index",
    CROP_CASE + ".test_clipped_pdf_text_never_enters_review_index_or_citation",
    CROP_CASE + ".test_edge_spill_pdf_text_never_enters_review_index_or_citation",
    CROP_CASE + ".test_duplicate_pdf_text_is_single_after_review_and_citation",
)


def fingerprint():
    return {
        name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in SOURCE
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--full", action="store_true", help="run full backend regression"
    )
    mode_group.add_argument(
        "--unit", action="store_true", help="run lightweight trust and native tests"
    )
    mode_group.add_argument(
        "--without-converter",
        action="store_true",
        help="run backend regression while explicitly skipping pinned DOC cases",
    )
    args = parser.parse_args()
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN; requires isolated SQLite")
    if args.full:
        from app.ingest.doc_converter import APPROVED_IMAGE_ID

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            raise SystemExit(
                "Set the exact approved Q-028 converter image for full run"
            )
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    mode = (
        "full"
        if args.full
        else (
            "backend-no-converter"
            if args.without_converter
            else "unit" if args.unit else "targeted"
        )
    )
    output = Path("artifacts/T-013/pdf-crop") / (mode + "-" + run_id)
    output.mkdir(parents=True, exist_ok=False)
    before = fingerprint()
    if args.full or args.without_converter:
        suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    else:
        suite = unittest.defaultTestLoader.loadTestsFromNames(
            UNIT if args.unit else TARGET
        )
    started = time.monotonic()
    with (
        (output / "tests.log").open("w", encoding="utf-8") as log,
        (output / "stderr.log").open("w", encoding="utf-8") as errors,
        (output / "stdout.log").open("w", encoding="utf-8") as console,
        contextlib.redirect_stderr(errors),
        contextlib.redirect_stdout(console),
    ):
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    report = {
        "scope": mode,
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "skip_reasons": sorted({reason for _, reason in result.skipped}),
        "seconds": round(time.monotonic() - started, 3),
        "source_unchanged": before == fingerprint(),
        "source": before,
        "converter_image": (
            os.environ.get("RAG_DOC_CONVERTER_IMAGE") if args.full else None
        ),
        "data": "synthetic / isolated SQLite / in-memory object store",
        "production": False,
    }
    (output / "result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {"path": str(output), **{k: v for k, v in report.items() if k != "source"}}
        )
    )
    if not result.wasSuccessful() or not report["source_unchanged"]:
        raise SystemExit(1)
    if args.without_converter:
        allowed_skips = {
            "requires disposable PostgreSQL test DSNs",
            "requires the explicitly pinned synthetic DOC sandbox",
            "requires pinned synthetic DOC sandbox",
            "requires explicitly pinned Q-028 converter",
        }
        if not result.skipped or not set(report["skip_reasons"]) <= allowed_skips:
            raise SystemExit(1)
    elif len(result.skipped) != (1 if args.full else 0):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

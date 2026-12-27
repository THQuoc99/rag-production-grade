"""Full backend regression checkpoint for the T-013 PDF geometry change."""

import contextlib
import hashlib
import json
import os
import time
import unittest
from pathlib import Path

from scripts.check_pdf_geometry import FILES

OUTPUT = Path("artifacts/T-013/pdf-geometry")
SOURCE = FILES + ("scripts/check_pdf_geometry_full.py",)


def fingerprint():
    return {
        name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in SOURCE
    }


def main():
    if any(
        name.startswith("TEST_DOCUMENTS_") and name.endswith("DSN")
        for name in os.environ
    ):
        raise SystemExit("Unset TEST_DOCUMENTS_*_DSN; requires isolated SQLite")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
    started = time.monotonic()
    with (OUTPUT / "full.log").open("w", encoding="utf-8") as log, (
        OUTPUT / "full-stderr.log"
    ).open("w", encoding="utf-8") as errors, (OUTPUT / "full-stdout.log").open(
        "w", encoding="utf-8"
    ) as console, contextlib.redirect_stderr(
        errors
    ), contextlib.redirect_stdout(
        console
    ):
        result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    report = {
        "tests": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skips": len(result.skipped),
        "skip_reasons": sorted({reason for _, reason in result.skipped}),
        "seconds": time.monotonic() - started,
        "source_unchanged": before == fingerprint(),
        "source_files": len(before),
        "source": before,
        "python_exit_code": 0 if result.wasSuccessful() else 1,
    }
    (OUTPUT / "full-result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in report.items() if key != "source"}))
    if not result.wasSuccessful() or len(result.skipped) != 1:
        raise SystemExit(1)
    if not report["source_unchanged"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

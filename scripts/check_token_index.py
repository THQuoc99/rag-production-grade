"""Explicit Gemini Embedding trial on committed synthetic fixtures and disposable storage."""

import argparse
import json
import time
import unittest
from pathlib import Path

from app.core.config import Settings
from app.providers.gemini_embedding import GeminiEmbedding
from tests.integration.test_token_index import TokenIndex


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", required=True)
    parser.add_argument("--allow-external", action="store_true", required=True)
    parser.parse_args()
    settings = Settings()
    runtime = GeminiEmbedding(
        settings.gemini_api_key, keys=settings.gemini_api_keys, allow_external=True
    )

    class LiveTokenIndex(TokenIndex):
        async def configure_runtime(self, selected=None):
            await super().configure_runtime(runtime)

    suite = unittest.TestSuite(
        [LiveTokenIndex("test_new_profile_approval_budget_context_and_legacy_coexist")]
    )
    start = time.monotonic()
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    report = {
        "synthetic_only": True,
        "model": runtime.model,
        "profile": runtime.profile,
        "dimensions": runtime.dimensions,
        "elapsed_seconds": round(time.monotonic() - start, 3),
        "logical_api_calls": runtime.calls,
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "passed": result.wasSuccessful() and not result.skipped,
        "limits": [
            "SQLite/memory store",
            "API reviewer simulation",
            "not enterprise corpus or production acceptance",
        ],
    }
    folder = Path("artifacts/T-015/gemini-embedding")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / (str(time.time_ns()) + "-summary.json")
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print("Local report:", target)
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()

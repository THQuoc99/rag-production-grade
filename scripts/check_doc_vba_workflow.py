"""Real synthetic converter/worker/review test; ASGI, SQLite, in-memory storage."""

import json
import os
import unittest

from app.ingest.doc_converter import APPROVED_IMAGE_ID
from scripts.research_doc_vba_fixture import ROOT
from tests.integration.test_review import ReviewWorkflow


def main():
    previous = os.environ.get("RAG_DOC_CONVERTER_IMAGE")
    os.environ["RAG_DOC_CONVERTER_IMAGE"] = APPROVED_IMAGE_ID
    case = ReviewWorkflow("test_doc_vba_canary_requires_review_before_retrieval")
    suite = unittest.TestSuite(
        [
            case,
            ReviewWorkflow("test_doc_converter_runs_through_worker_and_review_capture"),
        ]
    )
    try:
        with (ROOT / "workflow.log").open("w", encoding="utf-8") as log:
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    finally:
        if previous is None:
            os.environ.pop("RAG_DOC_CONVERTER_IMAGE", None)
        else:
            os.environ["RAG_DOC_CONVERTER_IMAGE"] = previous
    report = {
        "tests": result.testsRun,
        "skipped": len(result.skipped),
        "passed": result.wasSuccessful() and not result.skipped,
    }
    (ROOT / "workflow-result.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))
    if not report["passed"]:
        print((ROOT / "workflow.log").read_text(encoding="utf-8")[-3500:])
        raise SystemExit(1)
    (ROOT / "workflow.json").write_text(
        json.dumps(case.vba_evidence, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

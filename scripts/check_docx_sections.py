"""Record the real ASGI Documents flow using only isolated SQLite and synthetic DOCX."""

import json
import os
import unittest
from datetime import UTC, datetime
from pathlib import Path

from tests.integration.test_review import ReviewWorkflow


def main():
    if any(
        name in os.environ
        for name in (
            "TEST_DOCUMENTS_OWNER_DSN",
            "TEST_DOCUMENTS_API_DSN",
            "TEST_DOCUMENTS_WORKER_DSN",
        )
    ):
        raise SystemExit(
            "This evidence harness requires isolated SQLite; unset TEST_DOCUMENTS_*_DSN"
        )
    records = []

    class Capture(ReviewWorkflow):
        async def asyncSetUp(self):
            await super().asyncSetUp()

            async def record(response):
                path = response.request.url.path
                if not any(
                    part in path
                    for part in (
                        "/canonical",
                        "/review",
                        "/sources/",
                        "/search",
                        "/citations/",
                    )
                ):
                    return
                await response.aread()
                records.append(
                    {
                        "method": response.request.method,
                        "path": path,
                        "status": response.status_code,
                        "response": response.json(),
                    }
                )

            self.client.event_hooks["response"].append(record)

    suite = unittest.TestSuite(
        [Capture("test_rich_docx_preserves_source_roles_through_review_and_search")]
    )
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    output = Path("artifacts/T-012/api.documents.docx/sections-http.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "captured_at": datetime.now(UTC).isoformat(),
                "transport": "httpx ASGI, isolated SQLite, in-memory object store",
                "synthetic_only": True,
                "ok": result.wasSuccessful(),
                "requests": records,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"Recorded {len(records)} synthetic API responses in {output}")


if __name__ == "__main__":
    main()

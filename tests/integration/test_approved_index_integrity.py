"""Activation must validate both vector and sparse content, not just row counts."""

import unittest

from tests.integration.test_review import ReviewWorkflow


class ApprovedIndexIntegrity(ReviewWorkflow):
    async def test_corrupt_staging_never_replaces_valid_active_revision(self):
        if self.owner.pg:
            self.skipTest(
                "SQLite fault injection trigger; PG activation tested separately"
            )
        path, receipt = await self.captured(
            b"Alpha policy remains valid for 48 hours.", "integrity-original"
        )
        old = await self.approved(path, "integrity-old")
        self.assertTrue(self.worker.once())
        report = await self.review(path)
        block = report["blocks"][0]
        changed = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "text": "Beta policy changes to 72 hours.",
                        "reason": "Checked approved correction",
                    }
                ],
                "reason": "Synthetic replacement",
            },
            "integrity-edit",
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        await self.approved(path, "integrity-new")
        with self.owner.session(write=True) as session:
            session.execute(
                "CREATE TRIGGER corrupt_staging AFTER INSERT ON review_chunks BEGIN UPDATE review_chunks SET terms='corrupt sparse payload' WHERE chunk_id=NEW.chunk_id; END"
            )
        self.assertTrue(self.worker.once())
        with self.owner.session() as session:
            pointer = session.one(
                "SELECT content_revision FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            event = session.one(
                "SELECT state,error FROM review_events WHERE tenant=? AND document_id=? ORDER BY content_revision DESC LIMIT 1",
                (self.a, receipt["document_id"]),
            )
            self.assertEqual(event["error"], "index_integrity_mismatch", dict(event))
            self.assertEqual(pointer["content_revision"], old["content_revision"])
            failed_chunks = session.one(
                "SELECT count(*) n FROM review_chunks WHERE tenant=? AND document_id=? AND content_revision<>?",
                (self.a, receipt["document_id"], old["content_revision"]),
            )
            self.assertEqual(
                failed_chunks["n"], 0, "Failed staging transaction must be rolled back"
            )
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Alpha policy"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        self.assertTrue(all("Alpha" in hit["text"] for hit in search.json()["hits"]))


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        ApprovedIndexIntegrity(name)
        for name in loader.getTestCaseNames(ApprovedIndexIntegrity)
        if name in ApprovedIndexIntegrity.__dict__
    )

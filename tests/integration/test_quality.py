"""Quality endpoint acceptance on existing native ingestion and real stored snapshots."""

import json
from tests.integration.test_native_text import NativeFixture


class QualityReports(NativeFixture):
    async def test_quality_report_is_revision_bound_and_never_claims_accuracy(self):
        path = await self.finish(await self.upload("amount.txt", "Thanh toán 15.000.000 VNĐ.".encode()))
        response = await self.client.get(path + "/quality-report?limit=1")
        self.assertEqual(response.status_code, 200, response.text)
        report = response.json()
        self.assertEqual(report["document_version"], 1)
        self.assertEqual(report["decision"], "NEEDS_REVIEW")
        self.assertEqual(report["review_decision"], "needs_review")
        self.assertIn("original_content_coverage", report["unverified_checks"])
        self.assertNotIn("score", report)
        self.assertNotIn("object_key", response.text)
        self.assertEqual(len(report["issues"]), 1)
        self.assertGreater(report["issue_count"], 1)
        self.assertEqual(report["next_cursor"], 1)
        next_page = (await self.client.get(path + "/quality-report?cursor=1&limit=1")).json()
        self.assertEqual(report["revision_id"], next_page["revision_id"])
        self.assertNotEqual(report["issues"][0]["issue_id"], next_page["issues"][0]["issue_id"])
        for item in report["issues"] + next_page["issues"]:
            self.assertEqual(item["revision_id"], report["revision_id"])
            self.assertTrue(item["block_id"])
            self.assertTrue(item["source_refs"])
            self.assertEqual(item["resolution_status"], "unresolved")

    async def test_missing_source_is_blocking_and_snapshot_is_not_rewritten(self):
        path = await self.finish(await self.upload("valid.txt", b"Source text."))
        doc = path.split("/")[3]
        with self.owner.session(write=True) as s:
            before = s.one("SELECT payload_json FROM canonical_documents WHERE document_id=?", (doc,))[
                "payload_json"
            ]
            s.execute("DELETE FROM source_units WHERE document_id=?", (doc,))
        response = await self.client.get(path + "/quality-report")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["decision"], "FAILED")
        self.assertTrue(
            any(
                i["issue_type"] == "source_missing" and i["severity"] == "CRITICAL"
                for i in response.json()["issues"]
            )
        )
        with self.owner.session() as s:
            self.assertEqual(
                s.one("SELECT payload_json FROM canonical_documents WHERE document_id=?", (doc,))[
                    "payload_json"
                ],
                before,
            )

    async def test_permission_revocation_tenant_and_invalid_snapshot(self):
        path = await self.finish(await self.upload("private.txt", b"PRIVATE_QUALITY_TEXT"))
        await self.login("reader")
        self.assertEqual((await self.client.get(path + "/quality-report")).status_code, 403)
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(path + "/quality-report")).status_code, 404)
        await self.login("it")
        doc = path.split("/")[3]
        with self.owner.session(write=True) as s:
            row = s.one("SELECT payload_json FROM canonical_documents WHERE document_id=?", (doc,))
            payload = json.loads(row["payload_json"])
            payload["source_sha256"] = "0" * 64
            s.execute(
                "UPDATE canonical_documents SET payload_json=? WHERE document_id=?",
                (json.dumps(payload), doc),
            )
        error = await self.client.get(path + "/quality-report")
        self.assertEqual(error.status_code, 503, error.text)
        self.assertEqual(error.json(), {"error": "canonical_integrity_failed"})
        self.assertNotIn("PRIVATE_QUALITY_TEXT", error.text)
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,))
        self.assertEqual((await self.client.get(path + "/quality-report")).status_code, 403)

    async def test_unknown_query_and_large_page_rejected(self):
        path = await self.finish(await self.upload("q.txt", b"Known source."))
        for query in ("limit=101", "cursor=-1", "approve=true"):
            response = await self.client.get(path + "/quality-report?" + query)
            self.assertEqual(response.status_code, 422, response.text)

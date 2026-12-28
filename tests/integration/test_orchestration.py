"""Integration tests for T-016 durable orchestration, page checkpoints, cancel/retry, quotas, and bulk actions."""

import json
from unittest.mock import patch

from app.core.errors import Problem
from app.db.orchestration import migrate as migrate_orchestration
from app.ingest.txt_worker import TxtWorker
from tests.document_fixtures import pdf
from tests.integration.test_review import ReviewWorkflow


class OrchestrationTests(ReviewWorkflow):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        migrate_orchestration(self.owner)

    async def test_page_level_pdf_ocr_checkpoint_resume_and_retry(self):
        raw = pdf([f"Page {i}" for i in range(1, 11)])
        res = await self.upload("long-scan.pdf", raw, "ocr-10p", mime="application/pdf")
        self.assertEqual(res.status_code, 202, res.text)
        receipt = res.json()
        job_id = receipt["job_id"]
        doc_id = receipt["document_id"]

        worker = TxtWorker(self.owner, self.store, ocr_development=True)
        calls = []

        def fake_parse(filename, data, renew=lambda: True, **kwargs):
            if kwargs.get("pdf_ocr_inspect"):
                return {
                    "needs_ocr": True,
                    "reader": "documents-pdf-hybrid-v10",
                    "format": "pdf",
                    "provenance": {
                        "method": "native",
                        "engine": "pypdf",
                        "engine_version": "6.0.0",
                        "reader_version": "documents-pdf-hybrid-v10",
                    },
                    "native_sources": [],
                    "candidate_pages": list(range(1, 11)),
                }
            pages = kwargs.get("pdf_ocr_pages")
            if pages:
                calls.append(list(pages))
                if 9 in pages and len(calls) == 2:
                    raise Problem(503, "ocr_transient_error")
                return {
                    "sources": [
                        {
                            "source_id": f"page-{p}-ocr-1",
                            "path": [],
                            "kind": "paragraph",
                            "text": f"OCR text for page {p}",
                            "locator": {
                                "kind": "pdf_region",
                                "page": p,
                                "width": 200,
                                "height": 100,
                                "polygon": [[10, 10], [190, 10], [190, 90], [10, 90]],
                                "coordinate_space": "pdf_render_pixels",
                                "alpha_background": "white",
                                "pdf_transform": [[0, 100], [200, 100], [0, 0]],
                            },
                            "provenance": {
                                "method": "ocr",
                                "engine": "rapidocr",
                                "engine_version": "1.0",
                                "reader_version": "documents-pdf-hybrid-v10",
                                "model_hashes": {"det": "0" * 64},
                            },
                        }
                        for p in pages
                    ],
                    "routing": [{"page": p, "route": "ocr"} for p in pages],
                }
            raise AssertionError(f"Unexpected parse mode: {kwargs}")

        with patch("app.ingest.document_pipeline.parse_isolated", side_effect=fake_parse):
            self.assertTrue(worker.once())

        # Batch 1 (pages 1..8) succeeded and checkpointed; Batch 2 (pages 9..10) failed.
        self.assertEqual(calls, [[1, 2, 3, 4, 5, 6, 7, 8], [9, 10]])
        detail = await self.client.get(f"/v1/jobs/{job_id}")
        self.assertEqual(detail.status_code, 200)
        body = detail.json()
        self.assertEqual(body["state"], "failed")
        self.assertEqual(
            body["pages"], {"total": 10, "completed": 8, "failed": 2, "pending": 0}
        )
        self.assertTrue(body["can_retry"])

        # Retry with resume=True: only pages 9..10 should run!
        retry_res = await self.client.post(
            f"/v1/jobs/{job_id}/retry", json={"resume": True}, headers=self.csrf
        )
        self.assertEqual(retry_res.status_code, 202, retry_res.text)
        self.assertEqual(retry_res.json()["state"], "queued")

        with patch("app.ingest.document_pipeline.parse_isolated", side_effect=fake_parse):
            self.assertTrue(worker.once())

        self.assertEqual(calls, [[1, 2, 3, 4, 5, 6, 7, 8], [9, 10], [9, 10]])
        after = await self.client.get(f"/v1/jobs/{job_id}")
        self.assertEqual(after.status_code, 200)
        self.assertEqual(after.json()["processing_status"], "waiting_for_review")
        self.assertEqual(
            after.json()["pages"],
            {"total": 10, "completed": 10, "failed": 0, "pending": 0},
        )

        # Verify all 10 pages merged into review canonical in order.
        rev = await self.client.get(f"/v1/documents/{doc_id}/versions/1/review")
        self.assertEqual(rev.status_code, 200)
        rev_data = rev.json()
        blocks = (rev_data.get("snapshot") or rev_data)["blocks"]
        self.assertEqual(len(blocks), 10)
        self.assertEqual(
            [b["text"] for b in blocks],
            [f"OCR text for page {p}" for p in range(1, 11)],
        )

    async def test_cancel_queued_job_fences_worker_and_allows_retry(self):
        res = await self.upload("note.txt", b"Hello cancel test", "cancel-1")
        self.assertEqual(res.status_code, 202)
        job_id = res.json()["job_id"]

        cancel_res = await self.client.post(
            f"/v1/jobs/{job_id}/cancel", headers=self.csrf
        )
        self.assertEqual(cancel_res.status_code, 200, cancel_res.text)
        self.assertEqual(cancel_res.json()["state"], "cancelled")
        self.assertTrue(cancel_res.json()["can_retry"])

        # Worker should not process cancelled job.
        self.assertFalse(self.worker.once())

        # Retry puts it back into queued and worker finishes it to waiting_for_review.
        retry_res = await self.client.post(
            f"/v1/jobs/{job_id}/retry", json={"resume": True}, headers=self.csrf
        )
        self.assertEqual(retry_res.status_code, 202)
        self.assertTrue(self.worker.once())

        done = await self.client.get(f"/v1/jobs/{job_id}")
        self.assertEqual(done.json()["processing_status"], "waiting_for_review")

    async def test_quotas_bulk_actions_and_rbac_isolation(self):
        # IT manager sets strict quota: max 1 active job, max 2 documents.
        q_put = await self.client.put(
            "/v1/kbs/shared/quotas",
            json={"max_active_jobs": 1, "max_documents": 2, "max_total_bytes": 1024 * 1024},
            headers=self.csrf,
        )
        self.assertEqual(q_put.status_code, 200, q_put.text)

        r1 = await self.upload("a.txt", b"Alpha doc", "quota-1")
        self.assertEqual(r1.status_code, 202)
        doc_id = r1.json()["document_id"]

        # Second upload while r1 is still queued hits concurrency_limit_exceeded (429).
        over = await self.upload("b.txt", b"Beta doc", "quota-2")
        self.assertEqual(over.status_code, 429, over.text)

        # List jobs for KB.
        jobs_list = await self.client.get("/v1/kbs/shared/jobs")
        self.assertEqual(jobs_list.status_code, 200)
        self.assertEqual(len(jobs_list.json()["items"]), 1)

        # Bulk cancel + missing doc error reporting.
        bulk_cancel = await self.client.post(
            "/v1/kbs/shared/documents/bulk",
            json={"action": "cancel", "document_ids": [doc_id, "missing_doc"]},
            headers=self.csrf,
        )
        self.assertEqual(bulk_cancel.status_code, 200, bulk_cancel.text)
        res_map = {r["document_id"]: r for r in bulk_cancel.json()["results"]}
        self.assertEqual(res_map[doc_id]["status"], "ok")
        self.assertEqual(res_map[doc_id]["state"], "cancelled")
        self.assertEqual(res_map["missing_doc"]["status"], "error")
        self.assertEqual(res_map["missing_doc"]["code"], "document_not_found")

        # Reader role in same tenant is forbidden (403), cross-tenant sees only its own KB.
        await self.login("reader", self.a)
        reader_q = await self.client.get("/v1/kbs/shared/quotas")
        self.assertEqual(reader_q.status_code, 403)
        reader_jobs = await self.client.get("/v1/kbs/shared/jobs")
        self.assertEqual(reader_jobs.status_code, 403)

        await self.login("it", self.b)
        other_q = await self.client.get("/v1/kbs/shared/quotas")
        self.assertEqual(other_q.status_code, 200)
        self.assertNotEqual(other_q.json()["limits"]["max_active_jobs"], 1)
        other_jobs = await self.client.get("/v1/kbs/shared/jobs")
        self.assertEqual(other_jobs.status_code, 200)
        self.assertEqual(other_jobs.json()["items"], [])

    async def test_cancel_running_job_mid_flight_transitions_to_cancelled_and_retries(self):
        raw = pdf([f"Page {i}" for i in range(1, 11)])
        res = await self.upload("mid-cancel.pdf", raw, "mid-cancel-1", mime="application/pdf")
        self.assertEqual(res.status_code, 202)
        job_id = res.json()["job_id"]
        worker = TxtWorker(self.owner, self.store, ocr_development=True)

        def fake_parse(filename, data, renew=lambda: True, **kwargs):
            if kwargs.get("pdf_ocr_inspect"):
                return {
                    "needs_ocr": True,
                    "reader": "documents-pdf-hybrid-v10",
                    "format": "pdf",
                    "provenance": {
                        "method": "native",
                        "engine": "pypdf",
                        "engine_version": "6.0.0",
                        "reader_version": "documents-pdf-hybrid-v10",
                    },
                    "native_sources": [],
                    "candidate_pages": list(range(1, 11)),
                }
            pages = kwargs.get("pdf_ocr_pages")
            if pages:
                # Simulate user calling cancel while job is running between batches.
                with self.owner.session(write=True) as s:
                    s.execute(
                        "UPDATE job_checkpoints SET cancel_requested=1, stage='cancelling' WHERE job_id=?",
                        (job_id,),
                    )
                return {
                    "sources": [
                        {
                            "source_id": f"page-{p}-ocr-1",
                            "path": [],
                            "kind": "paragraph",
                            "text": f"OCR text for page {p}",
                            "locator": {
                                "kind": "pdf_region",
                                "page": p,
                                "width": 200,
                                "height": 100,
                                "polygon": [[10, 10], [190, 10], [190, 90], [10, 90]],
                                "coordinate_space": "pdf_render_pixels",
                                "alpha_background": "white",
                                "pdf_transform": [[0, 100], [200, 100], [0, 0]],
                            },
                            "provenance": {
                                "method": "ocr",
                                "engine": "rapidocr",
                                "engine_version": "1.0",
                                "reader_version": "documents-pdf-hybrid-v10",
                                "model_hashes": {"det": "0" * 64},
                            },
                        }
                        for p in pages
                    ],
                    "routing": [{"page": p, "route": "ocr"} for p in pages],
                }
            raise AssertionError(f"Unexpected parse mode: {kwargs}")

        with patch("app.ingest.document_pipeline.parse_isolated", side_effect=fake_parse):
            self.assertTrue(worker.once())

        with self.owner.session() as s:
            row = s.one("SELECT state, error, owner FROM jobs WHERE job_id=?", (job_id,))
            self.assertEqual(row["state"], "failed")
            self.assertEqual(row["error"], "cancelled_by_user")
            self.assertIsNone(row["owner"])

        detail = await self.client.get(f"/v1/jobs/{job_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["state"], "cancelled")
        self.assertFalse(detail.json()["can_cancel"])
        self.assertTrue(detail.json()["can_retry"])

        retry_res = await self.client.post(
            f"/v1/jobs/{job_id}/retry", json={"resume": True}, headers=self.csrf
        )
        self.assertEqual(retry_res.status_code, 202)

    async def test_sweep_preserves_quarantine_for_cancelled_and_checkpointed_jobs_over_24h(self):
        import time

        res = await self.upload("keep.txt", b"Keep me", "sweep-keep-1")
        self.assertEqual(res.status_code, 202)
        job_id = res.json()["job_id"]
        doc_id = res.json()["document_id"]

        await self.client.post(f"/v1/jobs/{job_id}/cancel", headers=self.csrf)
        old_ts = int(time.time()) - 90000
        old_key = f"{self.worker.prefix}{self.a}/kb/shared/staging/{old_ts}_{job_id}.txt"
        with self.owner.session(write=True) as s:
            old = s.one(
                "SELECT quarantine FROM doc_versions WHERE tenant=? AND document_id=? AND revision=1",
                (self.a, doc_id),
            )["quarantine"]
            self.store.data[self.store.quarantine, old_key] = self.store.data.pop(
                (self.store.quarantine, old)
            )
            s.execute(
                "UPDATE doc_versions SET quarantine=? WHERE tenant=? AND document_id=? AND revision=1",
                (old_key, self.a, doc_id),
            )
        self.worker.sweep()
        self.assertIn((self.store.quarantine, old_key), self.store.data)

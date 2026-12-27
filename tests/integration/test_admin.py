"""Integration tests for T-005: Admin overview, evaluations, deduplication, and RBAC."""

import json
import tempfile
import unittest
from pathlib import Path

import httpx

from app.db.ingestion import migrate
from app.db.knowledge import database, provision
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from tests.integration.test_txt import SAMPLE, Store


class AdminMetrics(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = database(f"sqlite:///{root / 'docs.db'}")
        migrate(self.db)
        self.store = Store()
        with self.db.session(write=True) as s:
            self.admin_key = provision(s, "t1", "admin1", admin=True)
            self.it_key = provision(s, "t1", "it1", admin=False)
            self.other_admin_key = provision(s, "t2", "admin2", admin=True)

            s.execute("INSERT INTO kbs VALUES ('t1','k02','Support')")
            s.execute("INSERT INTO kbs VALUES ('t2','k02','Other')")
            s.execute("INSERT INTO domains VALUES ('t1','k02','returns','Returns')")
            s.execute("INSERT INTO kb_grants VALUES ('t1','it1','k02',1,1,1)")
            s.execute("INSERT INTO kb_groups VALUES ('t1','it1','k02','sales')")
            s.execute("INSERT INTO sites VALUES ('t1','may-an',1)")
            s.execute("INSERT INTO site_kbs VALUES ('t1','may-an','k02')")

        self.app = create_app(self.db, store=self.store)
        self.worker = TxtWorker(self.db, self.store)

    async def asyncTearDown(self):
        self.tmp.cleanup()

    async def _login(self, client: httpx.AsyncClient, credential: str) -> str:
        r = await client.post(
            "/v1/session",
            json={"credential": credential},
            headers={"X-Requested-With": "documents"},
        )
        self.assertEqual(r.status_code, 200)
        return r.json()["csrf_token"]

    async def test_admin_rbac_unmeasured_dedup_and_evaluations(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as admin, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as it, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as other_admin, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as guest:
            # Guest blocked (401), non-admin IT blocked (403) (T24).
            self.assertEqual((await guest.get("/v1/admin/overview")).status_code, 401)
            self.assertEqual((await guest.get("/v1/admin/evaluations")).status_code, 401)

            it_csrf = await self._login(it, self.it_key)
            self.assertEqual((await it.get("/v1/admin/overview")).status_code, 403)
            self.assertEqual((await it.get("/v1/admin/evaluations")).status_code, 403)

            await self._login(admin, self.admin_key)
            await self._login(other_admin, self.other_admin_key)

            # Empty set shows "Chưa đo" and None rate, never fake 0% (AC2).
            empty = (await admin.get("/v1/admin/overview")).json()
            self.assertEqual(empty["measurement_status"], "Chưa đo")
            self.assertEqual(empty["total_queries"], 0)
            self.assertIsNone(empty["insufficient_rate"])
            self.assertEqual(empty["timezone"], "UTC+7")
            self.assertEqual((await admin.get("/v1/admin/evaluations")).json()["measurement_status"], "Chưa đo")

            # Upload, index, publish TXT.
            up = await it.post(
                "/v1/kbs/k02/documents",
                headers={"X-CSRF-Token": it_csrf, "Idempotency-Key": "adm-1"},
                files={"file": ("doi-ao.txt", SAMPLE, "text/plain")},
                data={
                    "metadata": json.dumps(
                        {
                            "title": "Đổi áo",
                            "domain_id": "returns",
                            "kind": "policy",
                            "groups": ["sales"],
                            "valid_from": "2026-12-01",
                        }
                    )
                },
            )
            self.assertEqual(up.status_code, 202)
            doc_id = up.json()["document_id"]
            self.assertTrue(self.worker.once())
            pub = await it.put(
                f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                headers={"X-CSRF-Token": it_csrf},
                json={"display_title": "Đổi áo", "confirmed": True},
            )
            self.assertEqual(pub.status_code, 200)

            # Public queries: 1 answered, 1 partial, 1 insufficient.
            await guest.post("/v1/public/may-an/chat", json={"question": "Khi xưởng thêu sai mẫu, khách gửi ảnh?"})
            await guest.post(
                "/v1/public/may-an/chat",
                json={"question": "Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu và phí đổi bao nhiêu?"},
            )
            await guest.post("/v1/public/may-an/chat", json={"question": "Địa chỉ kho ở đâu?"})

            # Duplicate X-Request-ID does not double-count, and 5xx is separated.
            with self.db.session(write=True) as s:
                s.execute(
                    "INSERT INTO query_events VALUES ('req-dup','t1','k02','public','answered',200,'2026-12-24',1000) ON CONFLICT (request_id) DO NOTHING"
                )
                s.execute(
                    "INSERT INTO query_events VALUES ('req-dup','t1','k02','public','answered',200,'2026-12-24',1000) ON CONFLICT (request_id) DO NOTHING"
                )
                s.execute(
                    "INSERT INTO query_events VALUES ('req-500','t1','k02','public','error',503,'2026-12-24',1001)"
                )
                s.execute(
                    "INSERT INTO evaluation_runs VALUES ('eval-1','t1','k02','extract-v1','sales',10,0.9,1002)"
                )

            ov = (await admin.get("/v1/admin/overview?kb_id=k02&channel=public")).json()
            self.assertEqual(ov["measurement_status"], "measured")
            self.assertEqual(ov["total_queries"], 4)
            self.assertEqual(sum(d["guest"] for d in ov["daily"]),4)
            self.assertEqual(sum(d["staff"] for d in ov["daily"]),0)
            self.assertEqual(ov["answered"], 2)
            self.assertEqual(ov["partial"], 1)
            self.assertEqual(ov["insufficient_evidence"], 1)
            self.assertEqual(ov["insufficient_rate"], 0.25)
            self.assertEqual(ov["system_errors"], 1)

            # Tenant isolation: other_admin in t2 does not see t1 events or evals (T24).
            other_ov = (await other_admin.get("/v1/admin/overview")).json()
            self.assertEqual(other_ov["measurement_status"], "Chưa đo")
            self.assertEqual(other_ov["total_queries"], 0)
            self.assertEqual((await other_admin.get("/v1/admin/evaluations")).json()["items"], [])

            ev = (await admin.get("/v1/admin/evaluations?kb_id=k02")).json()
            self.assertEqual(ev["measurement_status"], "measured")
            self.assertEqual(ev["items"][0]["run_id"], "eval-1")
            self.assertEqual(ev["items"][0]["score"], 0.9)
            with self.db.session(write=True) as s:
                s.execute("INSERT INTO query_events VALUES ('daily-internal','t1','k02','internal','answered',200,'2026-12-23',1003)")
            trend=(await admin.get("/v1/admin/overview?channel=internal&from_date=2026-12-23&to_date=2026-12-23")).json()
            self.assertEqual(trend["daily"],[{"day":"2026-12-23","guest":0,"staff":1}])
            self.assertEqual((await other_admin.get("/v1/admin/overview")).json()["daily"],[])


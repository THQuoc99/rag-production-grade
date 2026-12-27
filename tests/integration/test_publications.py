"""Integration tests for T-004: publication, internal search, public chat, and revocation."""

import json
import os
import tempfile
import unittest
from pathlib import Path

import httpx

from app.db.ingestion import migrate
from app.db.knowledge import database, provision
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from tests.integration.test_txt import Store

SAMPLE = "Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng.".encode("utf-8")


class Publications(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db = database(f"sqlite:///{root / 'docs.db'}")
        migrate(self.db)
        self.store = Store()
        with self.db.session(write=True) as s:
            self.it_key = provision(s, "t1", "it1")
            self.sales_key = provision(s, "t1", "sales1")
            self.ops_key = provision(s, "t1", "ops1")
            self.hist_key = provision(s, "t1", "hist1")
            self.other_key = provision(s, "t2", "it2")

            s.execute("INSERT INTO kbs VALUES ('t1','k02','Support')")
            s.execute("INSERT INTO kbs VALUES ('t2','k02','Other Support')")
            s.execute("INSERT INTO domains VALUES ('t1','k02','returns','Returns')")
            s.execute("INSERT INTO domains VALUES ('t2','k02','returns','Returns')")

            s.execute("INSERT INTO kb_grants VALUES ('t1','it1','k02',1,1,1)")
            s.execute("INSERT INTO kb_grants VALUES ('t1','sales1','k02',1,0,0)")
            s.execute("INSERT INTO kb_grants VALUES ('t1','ops1','k02',1,0,0)")
            s.execute("INSERT INTO kb_grants VALUES ('t1','hist1','k02',1,0,1)")
            s.execute("INSERT INTO kb_grants VALUES ('t2','it2','k02',1,1,1)")

            s.execute("INSERT INTO kb_groups VALUES ('t1','it1','k02','sales')")
            s.execute("INSERT INTO kb_groups VALUES ('t1','sales1','k02','sales')")
            s.execute("INSERT INTO kb_groups VALUES ('t1','ops1','k02','ops')")
            s.execute("INSERT INTO kb_groups VALUES ('t1','hist1','k02','sales')")

            s.execute("INSERT INTO sites VALUES ('t1','may-an',1)")
            s.execute("INSERT INTO site_kbs VALUES ('t1','may-an','k02')")
            s.execute("INSERT INTO sites VALUES ('t2','other-site',1)")
            s.execute("INSERT INTO site_kbs VALUES ('t2','other-site','k02')")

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

    async def _upload_and_index(
        self, client: httpx.AsyncClient, csrf: str, *, valid_from="2026-12-01", valid_to=None, groups=None
    ) -> str:
        meta = {
            "title": "Đổi áo thêu",
            "domain_id": "returns",
            "kind": "policy",
            "groups": ["sales"] if groups is None else groups,
            "valid_from": valid_from,
        }
        if valid_to:
            meta["valid_to"] = valid_to
        r = await client.post(
            "/v1/kbs/k02/documents",
            headers={"X-CSRF-Token": csrf, "Idempotency-Key": f"k-{os.urandom(4).hex()}"},
            files={"file": ("doi-ao.txt", SAMPLE, "text/plain")},
            data={"metadata": json.dumps(meta)},
        )
        self.assertEqual(r.status_code, 202)
        doc_id = r.json()["document_id"]
        self.assertTrue(self.worker.once())
        return doc_id

    async def test_t01_internal_search_publish_partial_and_revocation(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as it, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as sales, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as ops, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as guest:
            it_csrf = await self._login(it, self.it_key)
            sales_csrf = await self._login(sales, self.sales_key)
            ops_csrf = await self._login(ops, self.ops_key)

            doc_id = await self._upload_and_index(it, it_csrf)

            # Before publish: guest cannot see it.
            pre_chat = await guest.post(
                "/v1/public/may-an/chat",
                json={"question": "Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu?"},
            )
            self.assertEqual(pre_chat.status_code, 200)
            self.assertEqual(pre_chat.json()["status"], "insufficient_evidence")
            self.assertEqual(pre_chat.json()["citations"], [])

            # Internal employee in 'sales' searches with & without diacritics (T01).
            for q in (
                "Thêu sai mẫu, gửi ảnh trong bao lâu?",
                "Theu sai mau gui anh trong bao lau",
            ):
                sr = await sales.post(
                    "/v1/search",
                    headers={"X-CSRF-Token": sales_csrf},
                    json={"question": q, "kb_ids": ["k02"], "domain_ids": ["returns"], "top_k": 5},
                )
                self.assertEqual(sr.status_code, 200)
                hits = sr.json()["hits"]
                self.assertEqual(len(hits), 1)
                self.assertEqual(hits[0]["locator"]["start"], 0)
                self.assertEqual(hits[0]["locator"]["end"], 71)
                self.assertIn("48 giờ", hits[0]["text"])

            chunk_id = hits[0]["chunk_id"]
            cite = await sales.get(f"/v1/citations/{chunk_id}")
            self.assertEqual(cite.status_code, 200)
            self.assertEqual(cite.json()["locator"]["end"], 71)

            # Q-017: KB membership grants read access regardless of legacy group.
            ops_sr = await ops.post(
                "/v1/search",
                headers={"X-CSRF-Token": ops_csrf},
                json={"question": "48 giờ", "kb_ids": ["k02"]},
            )
            self.assertEqual(ops_sr.status_code, 200)
            self.assertTrue(ops_sr.json()["hits"])
            self.assertEqual((await ops.get(f"/v1/citations/{chunk_id}")).status_code, 200)

            # Confirmation required and cross-tenant site rejected (T15).
            bad_pub = await it.put(
                f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                headers={"X-CSRF-Token": it_csrf},
                json={"display_title": "Chính sách đổi áo", "confirmed": False},
            )
            self.assertEqual(bad_pub.status_code, 422)
            wrong_site = await it.put(
                f"/v1/documents/{doc_id}/versions/1/publications/other-site",
                headers={"X-CSRF-Token": it_csrf},
                json={"display_title": "Chính sách đổi áo", "confirmed": True},
            )
            self.assertEqual(wrong_site.status_code, 404)

            # Publish to may-an.
            pub = await it.put(
                f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                headers={"X-CSRF-Token": it_csrf},
                json={"display_title": "Chính sách đổi áo", "confirmed": True},
            )
            self.assertEqual(pub.status_code, 200)
            self.assertEqual(pub.json()["state"], "published")

            # Extra fields in public chat rejected (T15).
            forged = await guest.post(
                "/v1/public/may-an/chat",
                json={"question": "48 giờ", "tenant": "t2", "kb_id": "k02"},
            )
            self.assertEqual(forged.status_code, 422)

            # Partial answer when question asks for ungrounded fee (T22).
            partial = await guest.post(
                "/v1/public/may-an/chat",
                json={"question": "Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu và phí đổi bao nhiêu?"},
            )
            self.assertEqual(partial.status_code, 200)
            pdata = partial.json()
            self.assertEqual(pdata["status"], "partial")
            self.assertIn("48 giờ", pdata["answer"])
            self.assertEqual(len(pdata["citations"]), 1)
            ref = pdata["citations"][0]["ref"]
            self.assertNotIn(doc_id, json.dumps(pdata))
            self.assertNotIn("k02", json.dumps(pdata))

            # Open public citation on may-an; blocked on other-site.
            self.assertEqual((await guest.get(f"/v1/public/may-an/citations/{ref}")).status_code, 200)
            self.assertEqual((await guest.get(f"/v1/public/other-site/citations/{ref}")).status_code, 404)

            # In-flight revocation during generation blocks answer & citations (T16).
            def revoke_mid_flight():
                with self.db.session(write=True) as s:
                    s.execute(
                        "UPDATE publications SET revoked_at=1 WHERE tenant='t1' AND slug='may-an' AND document_id=?",
                        (doc_id,),
                    )

            self.app.state.before_public_commit = revoke_mid_flight
            try:
                revoked_chat = await guest.post(
                    "/v1/public/may-an/chat",
                    json={"question": "Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu?"},
                )
                self.assertEqual(revoked_chat.status_code, 200)
                self.assertEqual(revoked_chat.json()["status"], "insufficient_evidence")
                self.assertEqual(revoked_chat.json()["citations"], [])
            finally:
                self.app.state.before_public_commit = None

            # Old citation ref is now blocked (T16).
            self.assertEqual((await guest.get(f"/v1/public/may-an/citations/{ref}")).status_code, 404)

    async def test_effective_dates_history_and_unpublish(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as it, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as sales, httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="https://kb.test"
        ) as hist:
            it_csrf = await self._login(it, self.it_key)
            sales_csrf = await self._login(sales, self.sales_key)
            hist_csrf = await self._login(hist, self.hist_key)

            doc_id = await self._upload_and_index(
                it, it_csrf, valid_from="2026-12-10", valid_to="2026-12-26"
            )

            # Q-017: history is a basic membership right.
            denied = await sales.post(
                "/v1/search",
                headers={"X-CSRF-Token": sales_csrf},
                json={"question": "48 giờ", "kb_ids": ["k02"], "as_of": "2026-12-15"},
            )
            self.assertEqual(denied.status_code, 200)

            # With history grant: before valid_from -> 0, at valid_from -> 1, at valid_to -> 0 (T10).
            for d, expected in (("2026-12-09", 0), ("2026-12-10", 1), ("2026-12-26", 0)):
                r = await hist.post(
                    "/v1/search",
                    headers={"X-CSRF-Token": hist_csrf},
                    json={"question": "48 giờ", "kb_ids": ["k02"], "as_of": d},
                )
                self.assertEqual(r.status_code, 200)
                self.assertEqual(len(r.json()["hits"]), expected)

            # Publish and unpublish via DELETE endpoint.
            pub = await it.put(
                f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                headers={"X-CSRF-Token": it_csrf},
                json={"display_title": "Đổi áo", "confirmed": True},
            )
            self.assertEqual(pub.status_code, 200)
            unpub = await it.delete(
                f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                headers={"X-CSRF-Token": it_csrf},
            )
            self.assertEqual(unpub.status_code, 204)
            self.assertEqual(
                (
                    await it.delete(
                        f"/v1/documents/{doc_id}/versions/1/publications/may-an",
                        headers={"X-CSRF-Token": it_csrf},
                    )
                ).status_code,
                404,
            )

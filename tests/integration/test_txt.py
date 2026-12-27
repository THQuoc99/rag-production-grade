import asyncio
import json
import os
from unittest.mock import patch
from urllib.parse import urlsplit

import httpx

from app.core.errors import ProviderError
from app.db import ingestion
from app.db.knowledge import database
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from tests.integration.test_knowledge import DOMAIN, DOMAINS, KnowledgeFixture

SAMPLE = "Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng.".encode()
META = {
    "title": "Đổi áo thêu",
    "domain_id": "returns",
    "kind": "policy",
    "groups": ["sales"],
    "valid_from": "2026-12-01",
}
UPLOAD = "/v1/kbs/shared/documents"


class Store:
    profile = "test"
    quarantine = "quarantine"
    originals = "originals"

    def __init__(self):
        self.data = {}

    def check(self):
        pass

    def put(self, bucket, key, data):
        assert (bucket, key) not in self.data
        self.data[bucket, key] = data

    def stream(self, bucket, key):
        yield self.data[bucket, key]

    def size(self, bucket, key):
        return len(self.data[bucket, key])

    def keys(self, bucket, prefix):
        return [k for b, k in self.data if b == bucket and k.startswith(prefix)]

    def delete(self, bucket, key):
        self.data.pop((bucket, key), None)


class Txt(KnowledgeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        for name in ("app.api.knowledge_files.today", "app.ingest.txt_worker.today"):
            self.enterContext(patch(name, return_value="2026-12-24"))
        ingestion.migrate(self.owner)
        ingestion.migrate(self.owner)
        self.store = Store()
        worker_db = self.owner
        if self.owner.pg:
            url = os.environ["TEST_DOCUMENTS_WORKER_DSN"]
            if urlsplit(url).path != "/documents_test":
                raise ValueError("test DB required")
            worker_db = database(url)
        self.worker = TxtWorker(worker_db, self.store)
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(self.api, store=self.store)),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        await self.login("it")
        r = await self.client.post(DOMAINS, json=dict(DOMAIN, domain_id="returns"), headers=self.csrf)
        self.assertEqual(r.status_code, 201)

    async def upload(
        self, key="one", data=SAMPLE, meta=META, doc=None, name="doi-ao.txt", mime="text/plain"
    ):
        return await self.client.post(
            UPLOAD if not doc else f"/v1/documents/{doc}/versions",
            headers={**self.csrf, "Idempotency-Key": key},
            data={"metadata": json.dumps(meta)},
            files={"file": (name, data, mime)},
        )

    async def test_roundtrip(self):
        r = await self.upload()
        self.assertEqual(r.status_code, 202, r.text)
        task = r.json()
        self.assertEqual(task["state"], "queued")
        self.assertEqual(task["revision"], 1)
        doc = task["document_id"]
        url = f"/v1/documents/{doc}/versions"
        job = "/v1/jobs/" + task["job_id"]
        self.assertEqual((await self.client.get(url + "/1/file")).status_code, 404)
        self.assertTrue(self.worker.once())
        self.assertEqual((await self.client.get(job)).json()["state"], "ready")
        rows = (await self.client.get(url + "/1/preview")).json()["items"]
        self.assertEqual(
            [(r["start_pos"], r["end_pos"], r["body"]) for r in rows], [(0, 71, SAMPLE.decode())]
        )
        self.assertEqual((await self.client.get(url + "/1/file")).content, SAMPLE)
        self.assertEqual(len(self.store.data), 1)
        self.assertEqual(
            (await self.client.get(UPLOAD + "?domain=returns&format=txt")).json()["items"][0][
                "document_id"
            ],
            doc,
        )
        self.assertNotIn("object_key", (await self.client.get(url)).text)
        with self.owner.session() as s:
            self.assertIsNotNone(s.one("SELECT 1 FROM file_audit WHERE document_id=?", (doc,)))
        for user, tenant in (("it", self.b), ("reader", self.a), ("admin", self.a)):
            await self.login(user, tenant)
            for path in (url, url + "/1/file", url + "/1/preview", job):
                self.assertIn((await self.client.get(path)).status_code, (403, 404))
            self.assertIn(
                (await self.client.delete(url[:-9], headers=self.csrf)).status_code, (403, 404)
            )

    async def test_replay_concurrent_writers(self):
        a, b = await asyncio.gather(
            self.upload(), self.upload(meta=dict(META, groups=["sales", "sales"]))
        )
        self.assertEqual((a.status_code, b.status_code), (202, 202))
        self.assertEqual(a.json(), b.json())
        self.assertEqual(len(self.store.data), 1)
        self.assertEqual((await self.upload(data=b"changed")).status_code, 409)
        self.assertEqual((await self.upload(meta=dict(META, title="changed"))).status_code, 409)
        task = a.json()
        stale = self.worker.claim()
        new = dict(META, base_revision=1)
        a, b = await asyncio.gather(
            *(self.upload(k, doc=task["document_id"], meta=new) for k in ("two", "three"))
        )
        self.assertEqual(sorted([a.status_code, b.status_code]), [202, 409])
        self.worker.index(stale)
        self.assertTrue(self.worker.once())
        with self.owner.session() as s:
            self.assertEqual(
                [
                    r["revision"]
                    for r in s.all(
                        "SELECT revision FROM doc_chunks WHERE document_id=?", (task["document_id"],)
                    )
                ],
                [2],
            )

    async def test_failed_replacement_and_integrity(self):
        task = (await self.upload()).json()
        self.worker.once()
        doc = task["document_id"]
        url = f"/v1/documents/{doc}/versions"
        second = await self.upload("new", data=b"new", doc=doc, meta=dict(META, base_revision=1))
        self.assertEqual(second.status_code, 202)
        key = next(k for k in self.store.data if k[0] == "quarantine")
        self.store.data[key] = b"bad"
        self.worker.once()
        rows = (await self.client.get(url)).json()
        self.assertEqual([r["state"] for r in rows], ["failed", "ready"])
        self.assertEqual((await self.client.get(UPLOAD)).json()["items"][0]["active_revision"], 1)
        self.assertEqual((await self.client.get(url + "/1/file")).content, SAMPLE)
        self.assertEqual(len(self.store.data), 1)
        original = next(iter(self.store.data))
        self.store.data[original] = b"!" * len(SAMPLE)
        self.assertEqual((await self.client.get(url + "/1/file")).status_code, 503)

    async def test_lease_and_delete_in_flight(self):
        task = (await self.upload()).json()
        old = self.worker.claim()
        with self.owner.session(write=True) as s:
            s.execute("UPDATE jobs SET wake_at=0 WHERE job_id=?", (old["job_id"],))
        self.assertFalse(self.worker.renew(old))
        replacement = self.worker.claim()
        self.assertNotEqual(old["owner"], replacement["owner"])
        self.worker.index(old)
        self.worker.index(replacement)
        self.assertEqual(len(self.store.data), 1)
        doc = task["document_id"]
        url = f"/v1/documents/{doc}"
        await self.upload("two", doc=doc, meta=dict(META, base_revision=1))
        old = self.worker.claim()
        deletion = await self.client.delete(url, headers=self.csrf)
        self.assertEqual(deletion.status_code, 202)
        self.assertEqual((await self.client.get(url + "/versions/1/file")).status_code, 404)
        self.worker.index(old)
        self.worker.once()
        self.assertEqual((await self.client.get(url + "/versions")).status_code, 404)
        self.assertEqual(self.store.data, {})
        with self.owner.session() as s:
            self.assertFalse(s.one("SELECT 1 FROM doc_chunks WHERE document_id=?", (doc,)))

    async def test_rollback_and_revocation_during_storage(self):
        import sqlite3

        from app.db.database import Session

        original = Session.execute

        def break_insert(session, sql, params=()):
            if "INSERT INTO jobs" in sql:
                raise sqlite3.OperationalError("simulated rollback")
            return original(session, sql, params)

        with patch.object(Session, "execute", break_insert):
            self.assertEqual((await self.upload()).status_code, 503)
        with self.owner.session() as s:
            self.assertFalse(s.one("SELECT 1 FROM doc_heads WHERE tenant=?", (self.a,)))
        self.assertEqual(self.store.data, {})
        task = (await self.upload()).json()
        self.worker.once()
        stream = self.store.stream

        def revoke(bucket, key):
            yield from stream(bucket, key)
            with self.owner.session(write=True) as s:
                s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,))

        with patch.object(self.store, "stream", revoke):
            url = "/v1/documents/" + task["document_id"] + "/versions/1/file"
            result = await self.client.get(url)
            self.assertIn(result.status_code, (403, 404))
            self.assertNotIn(SAMPLE, result.content)

    async def test_retry_budget_and_orphans(self):
        task = (await self.upload()).json()
        with patch.object(self.store, "put", side_effect=ProviderError("offline")):
            for n in (1, 2, 3):
                with self.owner.session(write=True) as s:
                    s.execute("UPDATE jobs SET wake_at=0 WHERE job_id=?", (task["job_id"],))
                self.assertTrue(self.worker.once())
                job = (await self.client.get("/v1/jobs/" + task["job_id"])).json()
                self.assertEqual(job["attempts"], n)
                self.assertEqual(job["state"], "failed" if n == 3 else "queued")
        self.assertEqual(self.store.data, {})
        unrelated = self.worker.prefix + "elsewhere/1000000000_saved.txt"
        orphan = self.worker.prefix + "a/kb/k/staging/1000000000_job_" + "0" * 32 + ".txt"
        self.store.put("quarantine", orphan, b"orphan")
        self.store.put("originals", unrelated, b"untouched")
        self.worker.sweep()
        self.assertNotIn(("quarantine", orphan), self.store.data)
        self.assertIn(("originals", unrelated), self.store.data)

    async def test_version_history_without_group_layer(self):
        task = (await self.upload(meta=dict(META, groups=[]))).json()
        self.worker.once()
        self.assertEqual((await self.client.get(UPLOAD + "?visibility=draft")).json()["items"], [])
        internal = (await self.client.get(UPLOAD)).json()["items"][0]
        self.assertEqual(internal["active_revision"],1)
        self.assertEqual(internal["visibility"],"internal")
        doc = task["document_id"]
        body = ("Tệp mới\r\n" + "á" * 1300).encode()
        new = await self.upload("v2", data=body, meta=dict(META, base_revision=1), doc=doc)
        self.assertEqual(new.status_code, 202)
        self.worker.once()
        path = f"/v1/documents/{doc}/versions"
        self.assertEqual((await self.client.get(path + "/1/file")).content, SAMPLE)
        self.assertEqual((await self.client.get(path + "/2/file")).content, body)
        self.assertEqual((await self.client.get(UPLOAD)).json()["items"][0]["active_revision"], 2)
        items = (await self.client.get(path + "/2/preview")).json()["items"]
        self.assertGreater(len(items), 1)
        for item in items:
            self.assertEqual(item["body"], body.decode()[item["start_pos"] : item["end_pos"]])

    async def test_reject_before_enqueue(self):
        for kw, expected in (
            ({"data": b""}, 422),
            ({"data": b"\xff"}, 415),
            ({"data": b"bad\0"}, 415),
            ({"mime": "image/png"}, 415),
            ({"name": "../file.txt"}, 415),
            ({"name": "bad.pdf"}, 415),
            ({"data": b"a" * 1000001}, 413),
            ({"meta": dict(META, tenant="other")}, 422),
            ({"data": b"a" * (7 * 1024**2)}, 413),
        ):
            self.assertEqual((await self.upload(**kw)).status_code, expected)
        with patch.object(self.store, "put", side_effect=ProviderError("object_unavailable")):
            self.assertEqual((await self.upload()).status_code, 503)
        await self.login("reader")
        self.assertEqual((await self.upload()).status_code, 403)
        self.assertEqual(self.store.data, {})
        with self.owner.session() as s:
            self.assertFalse(s.one("SELECT 1 FROM jobs WHERE tenant=?", (self.a,)))

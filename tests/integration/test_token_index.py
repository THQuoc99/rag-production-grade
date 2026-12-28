"""Approved token profile coexistence using a deterministic mocked Gemini contract."""

import json
import unittest

import httpx
from pydantic import SecretStr

from app.ingest.approved_chunking import ChunkPolicy
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from app.providers.embeddings import FeatureHash
from app.providers.gemini_embedding import GeminiEmbedding
from tests.integration.test_review import ReviewWorkflow


class TokenIndex(ReviewWorkflow):
    async def configure_runtime(self, runtime=None):
        self.embedding_requests = []

        def handler(request):
            if request.method == "GET":
                return httpx.Response(
                    200,
                    json={
                        "name": "models/gemini-embedding-2",
                        "version": "2",
                        "inputTokenLimit": 8192,
                    },
                )
            body = json.loads(request.content)
            if request.url.path.endswith(":countTokens"):
                text = body["contents"][0]["parts"][0]["text"]
                if text.startswith("task: search result | query: ") and getattr(
                    self, "revoke_on_query", False
                ):
                    with self.owner.session(write=True) as session:
                        session.execute(
                            "DELETE FROM kb_grants WHERE tenant=? AND user_id='reader'",
                            (self.a,),
                        )
                return httpx.Response(200, json={"totalTokens": len(text.encode()) + 2})
            texts = [item["content"]["parts"][0]["text"] for item in body["requests"]]
            if getattr(self, "fail_next_embed", False):
                self.fail_next_embed = False
                return httpx.Response(503)
            self.embedding_requests.extend(texts)
            self.assertTrue(
                all(item["outputDimensionality"] == 768 for item in body["requests"])
            )
            self.assertTrue(all("taskType" not in item for item in body["requests"]))
            return httpx.Response(
                200,
                json={
                    "embeddings": [
                        {"values": vector} for vector in FeatureHash(768).embed(texts)
                    ],
                    "usageMetadata": {
                        "promptTokenCount": sum(
                            len(text.encode()) + 2 for text in texts
                        )
                    },
                },
            )

        self.runtime = runtime or GeminiEmbedding(
            SecretStr("fake"),
            allow_external=True,
            transport=httpx.MockTransport(handler),
            max_calls=4096,
        )
        self.policy = ChunkPolicy(
            target_tokens=96,
            max_tokens=128,
            parent_tokens=384,
            overlap_tokens=12,
            atomic_tokens=384,
        )
        self.worker = TxtWorker(
            self.worker.db,
            self.store,
            approved_runtime=self.runtime,
            approved_tenants=(self.a,),
            chunk_policy=self.policy,
        )
        await self.client.aclose()
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=create_app(
                    self.api, store=self.store, approved_runtimes={self.a: self.runtime}
                )
            ),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        await self.login("it")

    async def test_new_profile_approval_budget_context_and_legacy_coexist(self):
        legacy_path, legacy_receipt = await self.captured(
            b"Legacy policy allows returns within 48 hours.", "token-legacy"
        )
        await self.approved(legacy_path, "token-legacy-approve")
        self.assertTrue(self.worker.once())
        await self.configure_runtime()
        content = "# Alpha policy\n\n" + "\n\n".join(
            f"Policy line {i}: synthetic returns follow the approved enterprise policy."
            for i in range(12)
        )
        response = await self.upload(
            "tokens.md", content.encode(), "token-new", mime="text/markdown"
        )
        self.assertEqual(response.status_code, 202, response.text)
        receipt = response.json()
        path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
        self.worker.once()
        self.assertEqual(self.embedding_requests, [])
        self.assertEqual(
            self.runtime.calls,
            0,
            "Unapproved content must not reach countTokens either",
        )
        await self.approved(path, "token-new-approve")
        self.assertTrue(self.worker.once())
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(state["state"], "ready", state)
        with self.owner.session() as session:
            pointer = session.one(
                "SELECT * FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertEqual(pointer["dimensions"], 768)
            self.assertIn("/approved-v2/", pointer["profile"])
            old = session.one(
                "SELECT dimensions,profile FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, legacy_receipt["document_id"]),
            )
            self.assertEqual(old["dimensions"], 384)
            self.assertIn("/approved-v1/", old["profile"])
            rows = session.all(
                "SELECT locator_json FROM review_chunks WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertTrue(
                all(
                    json.loads(row["locator_json"])["token_count"] <= 128
                    for row in rows
                )
            )
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "policy returns"}
        )
        self.assertEqual(search.status_code, 200, search.text)
        hits = search.json()["hits"]
        self.assertTrue(
            any(hit["document_id"] == receipt["document_id"] for hit in hits),
            search.text,
        )
        self.assertTrue(any("parent_context" in hit for hit in hits), search.text)
        parents = [
            hit["parent_context"]["parent_chunk_id"]
            for hit in hits
            if "parent_context" in hit
        ]
        self.assertEqual(len(parents), len(set(parents)))
        for hit in hits:
            self.assertEqual(
                (await self.client.get("/v1/citations/" + hit["chunk_id"])).status_code,
                200,
            )

    async def test_correction_reuses_unchanged_embeddings_and_rechecks_query_access(
        self,
    ):
        await self.configure_runtime()
        content = b"# Alpha\n\nAlpha rules remain valid.\n\n# Beta\n\nBeta delivery takes 48 hours."
        response = await self.upload(
            "cache.md", content, "token-cache", mime="text/markdown"
        )
        self.assertEqual(response.status_code, 202, response.text)
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        self.worker.once()
        await self.approved(path, "cache-old")
        self.worker.once()
        before = len(self.embedding_requests)
        report = await self.review(path)
        block = next(block for block in report["blocks"] if "48 hours" in block["text"])
        edited = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "text": "Beta delivery takes 72 hours.",
                        "reason": "Confirmed approved correction",
                    }
                ],
                "reason": "Synthetic cache case",
            },
            "cache-edit",
        )
        self.assertEqual(edited.status_code, 200, edited.text)
        await self.approved(path, "cache-new")
        self.worker.once()
        after = self.embedding_requests[before:]
        self.assertEqual(len(after), 1, after)
        self.assertIn("72 hours", after[0])
        with self.owner.session() as session:
            pointer = session.one(
                "SELECT new_vectors,reused_vectors FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, response.json()["document_id"]),
            )
            self.assertEqual(pointer["new_vectors"], 1)
            self.assertGreater(pointer["reused_vectors"], 0)
        await self.login("reader")
        self.revoke_on_query = True
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Beta delivery"}
        )
        if self.owner.pg:
            # RLS also hides review_tenants after the last grant is revoked.
            self.assertEqual(search.status_code, 409, search.text)
            self.assertEqual(search.json(), {"error": "review_not_enabled"})
        else:
            self.assertEqual(search.status_code, 200, search.text)
            self.assertEqual(search.json()["hits"], [], search.text)

    async def test_reindex_configuration_switch_is_atomic_and_idempotent(self):
        await self.configure_runtime()
        path, receipt = await self.captured(
            b"Synthetic policy applies to all returns within 48 hours.",
            "rebuild-original",
        )
        await self.approved(path, "rebuild-approve")
        self.worker.once()
        with self.owner.session() as session:
            old = dict(
                session.one(
                    "SELECT * FROM review_index_heads WHERE tenant=? AND document_id=?",
                    (self.a, receipt["document_id"]),
                )
            )
        report = await self.review(path)
        body = {
            "expected_revision": report["content_revision"],
            "policy_token": report["policy_token"],
            "confirmed": True,
            "reason": "Use revised token policy",
        }
        queued = await self.command(path, "reindex", body, "rebuild-request")
        self.assertEqual(queued.status_code, 200, queued.text)
        replay = await self.command(path, "reindex", body, "rebuild-request")
        self.assertEqual(replay.json(), queued.json())
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["availability_status"], "ready", status)
        self.assertEqual(status["processing_status"], "indexing", status)
        with self.owner.session() as session:
            active = session.one(
                "SELECT profile FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertEqual(active["profile"], old["profile"])
        self.worker.chunk_policy = ChunkPolicy(
            target_tokens=80,
            max_tokens=112,
            parent_tokens=320,
            overlap_tokens=8,
            atomic_tokens=320,
        )
        self.worker.once()
        with self.owner.session() as session:
            active = session.one(
                "SELECT profile FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertNotEqual(active["profile"], old["profile"])
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["processing_status"], "completed", status)

    async def test_failed_reindex_keeps_active_then_explicit_retry_succeeds(self):
        await self.configure_runtime()
        path, receipt = await self.captured(
            b"Synthetic warranty policy remains valid for 48 hours.", "retry-original"
        )
        await self.approved(path, "retry-approve")
        self.worker.once()
        with self.owner.session() as session:
            old = dict(
                session.one(
                    "SELECT * FROM review_index_heads WHERE tenant=? AND document_id=?",
                    (self.a, receipt["document_id"]),
                )
            )
            old_ids = [
                row["chunk_id"]
                for row in session.all(
                    "SELECT chunk_id FROM review_chunks WHERE tenant=? AND document_id=? AND profile=?",
                    (self.a, receipt["document_id"], old["profile"]),
                )
            ]
        report = await self.review(path)
        denied = await self.command(
            path,
            "reindex",
            {
                "expected_revision": report["content_revision"],
                "policy_token": "0" * 64,
                "confirmed": True,
                "reason": "Invalid policy token",
            },
            "retry-invalid-token",
        )
        self.assertEqual(denied.status_code, 409, denied.text)
        queued = await self.command(
            path,
            "reindex",
            {
                "expected_revision": report["content_revision"],
                "policy_token": report["policy_token"],
                "confirmed": True,
                "reason": "Switch token policy",
            },
            "retry-queue",
        )
        self.assertEqual(queued.status_code, 200, queued.text)
        self.worker.chunk_policy = ChunkPolicy(
            target_tokens=80,
            max_tokens=112,
            parent_tokens=320,
            overlap_tokens=8,
            atomic_tokens=320,
        )
        self.fail_next_embed = True
        self.worker.once()
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["processing_status"], "failed", status)
        self.assertEqual(status["availability_status"], "ready", status)
        with self.owner.session() as session:
            active = session.one(
                "SELECT profile FROM review_index_heads WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertEqual(active["profile"], old["profile"])
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "warranty policy"}
        )
        self.assertEqual(search.status_code, 200, search.text)
        self.assertTrue(search.json()["hits"], search.text)
        retry = await self.command(
            path,
            "retry",
            {
                "expected_revision": report["content_revision"],
                "reason": "Provider recovered; retry build",
            },
            "retry-build",
        )
        self.assertEqual(retry.status_code, 200, retry.text)
        self.worker.once()
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["processing_status"], "completed", status)
        for chunk_id in old_ids:
            self.assertEqual(
                (await self.client.get("/v1/citations/" + chunk_id)).status_code, 404
            )

    async def test_reindex_rejects_unapproved_reader_and_cross_tenant(self):
        await self.configure_runtime()
        path, _ = await self.captured(b"Approved synthetic policy.", "auth-reindex")
        report = await self.review(path)
        body = {
            "expected_revision": report["content_revision"],
            "policy_token": report["policy_token"],
            "confirmed": True,
            "reason": "Synthetic authorization test",
        }
        denied = await self.command(path, "reindex", body, "unapproved-reindex")
        self.assertEqual(denied.status_code, 409, denied.text)
        await self.approved(path, "auth-approve")
        self.worker.once()
        await self.login("reader")
        denied = await self.command(path, "reindex", body, "reader-reindex")
        self.assertEqual(denied.status_code, 403, denied.text)
        await self.login("it", self.b)
        denied = await self.command(path, "reindex", body, "other-tenant-reindex")
        self.assertEqual(denied.status_code, 404, denied.text)

    async def test_public_answer_parent_quote_is_backed_by_current_citation(self):
        await self.configure_runtime()
        content = b"# Warranty\n\nWarranty policy requires the original invoice.\n\nReturns must be requested within 48 hours.\n\nPackaging must remain intact."
        response = await self.upload(
            "public-parent.md", content, "public-parent-upload", mime="text/markdown"
        )
        self.assertEqual(response.status_code, 202, response.text)
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        self.worker.once()
        await self.approved(path, "public-parent-approve")
        self.worker.once()
        published = await self.client.put(
            path + "/publications/" + self.a,
            headers=self.csrf,
            json={"display_title": "Synthetic warranty", "confirmed": True},
        )
        self.assertEqual(published.status_code, 200, published.text)
        chat = await self.client.post(
            "/v1/public/" + self.a + "/chat",
            json={"question": "Warranty policy returns invoice"},
        )
        self.assertEqual(chat.status_code, 200, chat.text)
        self.assertTrue(chat.json()["citations"], chat.text)
        cited = chat.json()["citations"][0]
        self.assertEqual(cited.get("context_level"), "parent", chat.text)
        source = await self.client.get(
            "/v1/public/" + self.a + "/citations/" + cited["ref"]
        )
        self.assertEqual(source.status_code, 200, source.text)
        self.assertEqual(source.json()["quote"], cited["quote"])
        self.assertTrue(source.json()["source_refs"])
        self.assertIn(cited["quote"], chat.json()["answer"])


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        TokenIndex(name)
        for name in loader.getTestCaseNames(TokenIndex)
        if name in TokenIndex.__dict__
    )

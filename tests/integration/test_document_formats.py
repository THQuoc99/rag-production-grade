import hashlib
import json
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED

import httpx

from app.db.document_formats import migrate
from app.knowledge import create_app
from app.ingest.txt_worker import TxtWorker
from app.providers.embeddings import FeatureHash
from tests.document_fixtures import pdf, docx_table, pdf_table
from tests.integration.test_knowledge import KnowledgeFixture, DOMAINS, DOMAIN
from tests.integration.test_txt import Store, META, SAMPLE

UPLOAD = "/v1/kbs/shared/documents"


class DocumentFormats(KnowledgeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        migrate(self.owner)
        migrate(self.owner)
        self.store = Store()
        self.worker = TxtWorker(self.owner, self.store)
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(self.api, store=self.store)),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        await self.login("it")
        r = await self.client.post(DOMAINS, json=dict(DOMAIN, domain_id="returns"), headers=self.csrf)
        self.assertEqual(r.status_code, 201)
        for target in (
            "app.ingest.document_pipeline.today",
            "app.retrieval.knowledge_search.today",
            "app.api.knowledge_files.today",
        ):
            self.enterContext(patch(target, return_value="2026-12-24"))

    async def upload(self, name, raw, key="upload", meta=None, doc=None, mime=None):
        from app.ingest.document_formats import MIMES

        return await self.client.post(
            UPLOAD if not doc else "/v1/documents/" + doc + "/versions",
            headers={**self.csrf, "Idempotency-Key": key},
            files={"file": (name, raw, mime or MIMES[name.rsplit(".", 1)[-1]])},
            data={"metadata": json.dumps(meta or META)},
        )

    async def ready(self, name, raw, key="upload", meta=None, doc=None):
        r = await self.upload(name, raw, key, meta, doc)
        self.assertEqual(r.status_code, 202, r.text)
        self.assertTrue(self.worker.once())
        job = (await self.client.get("/v1/jobs/" + r.json()["job_id"])).json()
        self.assertEqual(job["state"], "ready", job)
        return r.json(), job

    async def test_four_formats_roundtrip_sources_and_filter(self):
        values = [
            ("plain.txt", b"\xef\xbb\xbf" + SAMPLE, "line"),
            (
                "guide.md",
                b"# Ao theu\n\nReturns within 48 hours.\n\n# Ao tron\n\nReturns within 72 hours.",
                "line",
            ),
            ("sizes.docx", docx_table(), "paragraph"),
            (
                "policy.pdf",
                pdf(["Ao theu\nReturns within 48 hours.", "Ao tron\nReturns within 72 hours."]),
                "page",
            ),
        ]
        for index, (name, raw, kind) in enumerate(values):
            receipt, job = await self.ready(name, raw, "format-" + str(index))
            self.assertTrue(job["report"]["chunk_count"] > 0)
            doc = receipt["document_id"]
            base = "/v1/documents/" + doc + "/versions/1"
            downloaded = await self.client.get(base + "/file")
            self.assertEqual(downloaded.content, raw)
            self.assertEqual(
                hashlib.sha256(downloaded.content).hexdigest(), hashlib.sha256(raw).hexdigest()
            )
            self.assertIn(
                name.rsplit(".", 1)[-1],
                (await self.client.get(UPLOAD + "?format=" + name.rsplit(".", 1)[-1])).text,
            )
            preview = (await self.client.get(base + "/preview")).json()
            self.assertTrue(preview["items"])
            for item in preview["items"]:
                loc = item["locator"]
                source = await self.client.get(base + "/sources/" + loc["source_id"])
                self.assertEqual(source.status_code, 200, source.text)
                self.assertEqual(source.json()["source_text"][loc["start"] : loc["end"]], item["body"])
            if name.endswith(".docx"):
                rows = [x for x in preview["items"] if x["locator"]["kind"] == "table"]
                self.assertEqual(len(rows), 2)
                self.assertIn("Rong (cm)", rows[0]["body"])
                self.assertIn("MX-17", rows[0]["body"])
                self.assertNotIn("MX-71", rows[0]["body"])
                self.assertEqual(rows[0]["locator"]["row"], 2)
            if name.endswith(".pdf"):
                self.assertEqual([x["locator"]["page"] for x in preview["items"]], [1, 2])

    async def test_pdf_table_rows_keep_headers_and_units(self):
        receipt, _ = await self.ready("table.pdf", pdf_table(), "table")
        items = (
            await self.client.get("/v1/documents/" + receipt["document_id"] + "/versions/1/preview")
        ).json()["items"]
        self.assertEqual(len(items), 2)
        self.assertIn("Rong (cm)", items[0]["body"])
        self.assertIn("MX-17", items[0]["body"])
        self.assertNotIn("MX-71", items[0]["body"])
        self.assertEqual(items[0]["locator"]["page"], 1)
        self.assertEqual(items[0]["locator"]["row"], 2)

    async def test_ocr_mixed_blank_encrypted_and_corrupt(self):
        cases = [
            ("image.pdf", pdf([""], images=[1]), "ocr_required:page=1"),
            ("mixed.pdf", pdf(["Visible text.", ""], images=[2]), "ocr_required:page=2"),
            ("locked.pdf", pdf(["Secret."], encrypted=True), "encrypted_pdf"),
            ("broken.pdf", b"%PDF-1.7 broken", "invalid_pdf"),
        ]
        for index, (name, raw, expected) in enumerate(cases):
            r = await self.upload(name, raw, "bad-" + str(index))
            self.assertEqual(r.status_code, 202, r.text)
            self.worker.once()
            job = (await self.client.get("/v1/jobs/" + r.json()["job_id"])).json()
            self.assertEqual(job["state"], "failed", job)
            self.assertEqual(job["attempts"], 1)
            self.assertEqual(job["error"], expected)
            self.assertTrue(job["error_info"]["remediation"])
            if expected.startswith("ocr_required"):
                self.assertEqual(job["error_info"]["pages"], [int(expected[-1])])
            self.assertEqual(
                (
                    await self.client.get(
                        "/v1/documents/" + r.json()["document_id"] + "/versions/1/preview"
                    )
                ).status_code,
                404,
            )
        receipt, _ = await self.ready(
            "blank-page.pdf", pdf(["Page one text.", "", "Page three text."]), "blank"
        )
        items = (
            await self.client.get("/v1/documents/" + receipt["document_id"] + "/versions/1/preview")
        ).json()["items"]
        self.assertEqual([x["locator"]["page"] for x in items], [1, 3])

    async def test_mime_signature_limits_and_unsafe_docx(self):
        self.assertEqual((await self.upload("x.pdf", b"plain", mime="application/pdf")).status_code, 415)
        self.assertEqual((await self.upload("x.pdf", pdf(["Text"]), mime="text/plain")).status_code, 415)
        self.assertEqual((await self.upload("x.md", b"\xff")).status_code, 415)
        self.assertEqual((await self.upload("x.txt", b"x" * (6 * 1024**2 + 1))).status_code, 413)
        for name, extra in [
            ("macro.docx", ("word/vbaProject.bin", b"bad")),
            ("path.docx", ("../evil", b"bad")),
            ("bomb.docx", ("big.bin", b"x" * (33 * 1024**2))),
        ]:
            original = docx_table()
            buffer = BytesIO()
            with ZipFile(BytesIO(original)) as source, ZipFile(buffer, "w", ZIP_DEFLATED) as target:
                for item in source.infolist():
                    target.writestr(item.filename, source.read(item))
                target.writestr(*extra)
            r = await self.upload(name, buffer.getvalue(), name)
            self.assertEqual(r.status_code, 202, r.text)
            self.worker.once()
            job = (await self.client.get("/v1/jobs/" + r.json()["job_id"])).json()
            self.assertEqual(job["state"], "failed", job)
            self.assertEqual(job["attempts"], 1)

    async def test_reuse_97_of_100_and_title_changes(self):
        class Counting:
            profile = "hash-384-v1"

            def __init__(self):
                self.count = 0

            def embed(self, texts):
                self.count += len(texts)
                return FeatureHash(384).embed(texts)

        counter = Counting()
        self.worker.embedder = counter
        paragraphs = [f"Policy {n}: return within {n+10} days." for n in range(100)]
        r, job = await self.ready("reuse.txt", "\n\n".join(paragraphs).encode(), "v1")
        self.assertEqual(counter.count, 100)
        for n in [12, 50, 87]:
            paragraphs[n] += " Updated."
        r2, job = await self.ready(
            "reuse.txt",
            "\n\n".join(paragraphs).encode(),
            "v2",
            dict(META, base_revision=1, reason="Three changes"),
            r["document_id"],
        )
        self.assertEqual(counter.count, 103)
        self.assertEqual(job["report"]["new_vectors"], 3)
        self.assertEqual(job["report"]["reused_vectors"], 97)
        await self.ready(
            "reuse.txt",
            "\n\n".join(paragraphs).encode(),
            "v3",
            dict(META, base_revision=2, title="New title"),
            r["document_id"],
        )
        self.assertEqual(counter.count, 203)

    async def test_effective_history_and_no_public_fallback(self):
        first, _ = await self.ready(
            "policy.txt", b"Returns within 48 hours.", "v1", dict(META, valid_from="2026-01-01")
        )
        doc = first["document_id"]
        r = await self.client.put(
            "/v1/documents/" + doc + "/versions/1/publications/" + self.a,
            headers=self.csrf,
            json={"display_title": "Returns", "confirmed": True},
        )
        self.assertEqual(r.status_code, 200, r.text)
        await self.ready(
            "policy.md",
            b"# Returns\n\nReturns within 72 hours.",
            "v2",
            dict(META, base_revision=1, valid_from="2027-01-01"),
            doc,
        )
        await self.login("reader")
        for day, quote in [("2026-12-30", "48"), ("2027-01-01", "72")]:
            result = await self.client.post(
                "/v1/search", headers=self.csrf, json={"question": "Returns", "as_of": day}
            )
            self.assertEqual(result.status_code, 200, result.text)
            hit = result.json()["hits"][0]
            self.assertIn(quote, hit["text"])
            citation = await self.client.get("/v1/citations/" + hit["chunk_id"] + "?as_of=" + day)
            self.assertEqual(citation.status_code, 200, citation.text)
        with patch("app.retrieval.knowledge_search.today", return_value="2027-01-01"):
            guest = await self.client.post(
                "/v1/public/" + self.a + "/chat", json={"question": "Returns"}
            )
            self.assertEqual(guest.json()["citations"], [])
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='reader'", (self.a,))
        self.assertEqual(
            (
                await self.client.get("/v1/citations/" + hit["chunk_id"] + "?as_of=2027-01-01")
            ).status_code,
            404,
        )

    async def test_failed_revision_preserves_original_idempotency_and_purge(self):
        first, _ = await self.ready(
            "old.txt", b"Returns in 48 hours.", "first", dict(META, valid_from="2026-01-01")
        )
        doc = first["document_id"]
        bad = await self.upload(
            "bad.pdf", pdf([""], images=[1]), "bad", dict(META, base_revision=1), doc
        )
        self.assertEqual(bad.status_code, 202)
        self.worker.once()
        self.assertEqual(
            (await self.client.get("/v1/jobs/" + bad.json()["job_id"])).json()["state"], "failed"
        )
        listing = (await self.client.get(UPLOAD)).json()["items"][0]
        self.assertEqual(listing["active_revision"], 1)
        self.assertEqual(
            (await self.client.get("/v1/documents/" + doc + "/versions/1/file")).content,
            b"Returns in 48 hours.",
        )
        repeat = await self.upload(
            "bad.pdf", pdf([""], images=[1]), "bad", dict(META, base_revision=1), doc
        )
        self.assertEqual(repeat.status_code, 202, repeat.text)
        self.assertEqual(repeat.json()["job_id"], bad.json()["job_id"])
        conflict = await self.upload(
            "bad.pdf", pdf([""], images=[1]), "bad", dict(META, base_revision=1, title="Changed"), doc
        )
        self.assertEqual(conflict.status_code, 409)
        deletion = await self.client.delete("/v1/documents/" + doc, headers=self.csrf)
        self.assertEqual(deletion.status_code, 202)
        self.worker.once()
        self.assertEqual(
            (await self.client.get("/v1/documents/" + doc + "/versions/1/file")).status_code, 404
        )
        with self.owner.session() as s:
            for table in ("vector_reuse", "source_units", "doc_chunks", "ingestion_reports"):
                self.assertEqual(
                    s.one(
                        "SELECT count(*) n FROM " + table + " WHERE tenant=? AND document_id=?",
                        (self.a, doc),
                    )["n"],
                    0,
                )

    async def test_stale_worker_cannot_publish_or_cache(self):
        import time

        r = await self.upload("stage.md", b"# Policy\n\nNever publish a deleted document.", "fenced")
        self.assertEqual(r.status_code, 202)
        job = self.worker.claim()
        owner = self.owner
        tenant = self.a

        class DeletedDuringEmbedding:
            profile = "hash-384-v1"

            def embed(self, texts):
                with owner.session(write=True) as s:
                    s.execute(
                        "UPDATE doc_heads SET deleted=1 WHERE tenant=? AND document_id=?",
                        (tenant, job["document_id"]),
                    )
                    s.execute(
                        "UPDATE jobs SET state='superseded',owner=NULL WHERE job_id=?", (job["job_id"],)
                    )
                return FeatureHash(384).embed(texts)

        self.worker.embedder = DeletedDuringEmbedding()
        self.worker.index(job)
        with self.owner.session() as s:
            self.assertEqual(
                s.one("SELECT count(*) n FROM doc_chunks WHERE tenant=?", (tenant,))["n"], 0
            )
            self.assertEqual(
                s.one("SELECT count(*) n FROM vector_reuse WHERE tenant=?", (tenant,))["n"], 0
            )
        with patch("app.ingest.txt_worker.time.time", return_value=time.time() + 86401):
            self.worker.sweep()
        self.assertFalse(self.store.data)

    async def test_reordered_pdf_reuses_vectors_and_updates_page_locators(self):
        pages = ["Product A\nReturns in 48 hours.", "Product B\nReturns in 72 hours."]
        first, _ = await self.ready("order.pdf", pdf(pages), "order-1")
        second, job = await self.ready(
            "order.pdf",
            pdf(list(reversed(pages))),
            "order-2",
            dict(META, base_revision=1),
            first["document_id"],
        )
        self.assertEqual(job["report"]["new_vectors"], 0)
        self.assertEqual(job["report"]["reused_vectors"], 2)
        items = (
            await self.client.get("/v1/documents/" + first["document_id"] + "/versions/2/preview")
        ).json()["items"]
        self.assertIn("Product B", items[0]["body"])
        self.assertEqual(items[0]["locator"]["page"], 1)

    async def test_changed_heading_reembeds_only_its_section(self):
        body = lambda title: (
            "# "
            + title
            + "\n\n"
            + "\n\n".join("Rule A " + str(n) for n in range(20))
            + "\n\n# Stable\n\n"
            + "\n\n".join("Rule B " + str(n) for n in range(80))
        ).encode()
        first, _ = await self.ready("headings.md", body("Original"), "head-1")
        second, job = await self.ready(
            "headings.md", body("Changed"), "head-2", dict(META, base_revision=1), first["document_id"]
        )
        self.assertEqual(job["report"]["new_vectors"], 20)
        self.assertEqual(job["report"]["reused_vectors"], 80)

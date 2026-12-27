"""Public-boundary acceptance for normalized native text ingestion."""

import json
import httpx

from app.db.native_text import migrate
from app.db.canonical import migrate as migrate_canonical
from tests.document_fixtures import pdf
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from tests.integration.test_knowledge import KnowledgeFixture, DOMAINS, DOMAIN
from tests.integration.test_txt import Store, META


class NativeFixture(KnowledgeFixture):
    native = True

    async def asyncSetUp(self):
        await super().asyncSetUp()
        (migrate if self.native else migrate_canonical)(self.owner)
        self.store = Store()
        worker_db = self.owner
        if self.owner.pg:
            import os
            from app.db.knowledge import database

            worker_db = database(os.environ["TEST_DOCUMENTS_WORKER_DSN"])
        self.worker = TxtWorker(worker_db, self.store)
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(self.api, store=self.store)),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        await self.login("it")
        self.assertEqual(
            (await self.client.post(DOMAINS, json=DOMAIN, headers=self.csrf)).status_code, 201
        )

    async def upload(self, name, raw, key="upload", meta=None, mime="text/plain"):
        return await self.client.post(
            "/v1/kbs/shared/documents",
            headers={**self.csrf, "Idempotency-Key": key},
            files={"file": (name, raw, mime)},
            data={"metadata": json.dumps(dict(META, domain_id=DOMAIN["domain_id"], **(meta or {})))},
        )

    async def finish(self, response):
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        receipt = response.json()
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(state["state"], "ready", state)
        return "/v1/documents/" + receipt["document_id"] + "/versions/1"


class NativeText(NativeFixture):
    async def test_markdown_ast_preserves_structures_and_escaped_cells(self):
        raw = b"""---
tenant: untrusted
---
# Sizes

- Parent
  - Child
- Next

| Code | Note |
|---|---|
| MX-17 | A \\| B |

> Quoted policy.

```python
print("DATA ONLY")
```

See note[^one] and $x$.

[^one]: Important footnote.

[^unused]: Keep this too.

[ref]: https://invalid.example/not-fetched

$$
x=1
$$
"""
        response = await self.upload("policy.md", raw, mime="text/markdown")
        path = await self.finish(response)
        canonical = (await self.client.get(path + "/canonical")).json()
        blocks = canonical["blocks"]
        kinds = {item["block_type"] for item in blocks}
        self.assertTrue(
            {"front_matter", "list", "table_row", "blockquote", "code", "footnote", "math"}.issubset(
                kinds
            ),
            kinds,
        )
        joined = "\n".join(item["text"] for item in blocks)
        for value in [
            "tenant: untrusted",
            "  - Child",
            "MX-17",
            "A \\| B",
            "Important footnote",
            "Keep this too",
            "invalid.example",
            "print",
            "x=1",
        ]:
            self.assertIn(value, joined)
        row = next(item for item in blocks if item["block_type"] == "table_row")
        self.assertEqual(row["source_refs"][0]["location"]["columns"], ["Code", "Note"])
        preview = (await self.client.get(path + "/preview")).json()
        for hit in preview["items"]:
            loc = hit["locator"]
            source = (await self.client.get(path + "/sources/" + loc["source_id"])).json()
            self.assertEqual(source["source_text"][loc["start"] : loc["end"]], hit["body"])
        self.assertEqual((await self.client.get(path + "/file")).content, raw)

    async def test_utf16_bom_preserves_original_and_canonical_unicode(self):
        raw = "Chính sách đổi trả.\r\nGiữ dấu tiếng Việt.".encode("utf-16")
        response = await self.upload("vietnamese.txt", raw)
        path = await self.finish(response)
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        self.assertEqual(canonical.json()["text_encoding"], "utf-16le")
        self.assertEqual(
            canonical.json()["blocks"][0]["text"], "Chính sách đổi trả.\nGiữ dấu tiếng Việt."
        )
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Chính sách đổi trả", "mode": "lexical"}
        )
        self.assertEqual(search.status_code, 200, search.text)
        hit = search.json()["hits"][0]
        self.assertIn("Giữ dấu tiếng Việt.", hit["text"])
        citation_path = "/v1/citations/" + hit["chunk_id"]
        citation = await self.client.get(citation_path)
        self.assertEqual(citation.status_code, 200, citation.text)
        unpublished = await self.client.post(
            "/v1/public/" + self.a + "/chat", json={"question": "Chính sách đổi trả"}
        )
        self.assertEqual(unpublished.status_code, 200, unpublished.text)
        self.assertEqual(unpublished.json()["citations"], [])
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='reader'", (self.a,))
        self.assertEqual((await self.client.get(citation_path)).status_code, 404)

    async def test_explicit_encodings_nfc_lf_and_download_charset(self):
        # CP1258 uses decomposed tone marks; expected NFC text is a literal independent oracle.
        samples = [
            ("utf-8", b"\xef\xbb\xbf" + "Chính sách\rGiữ dấu.".encode(), "Chính sách\nGiữ dấu."),
            ("utf-16le", "Chính sách\r\nGiữ dấu.".encode("utf-16-le"), "Chính sách\nGiữ dấu."),
            (
                "utf-16be",
                b"\xfe\xff" + "Chính sách\r\nGiữ dấu.".encode("utf-16-be"),
                "Chính sách\nGiữ dấu.",
            ),
            ("windows-1258", "Gia\u0309m gia\u0301 a\u0301o".encode("cp1258"), "Giảm giá áo"),
        ]
        for index, (encoding, raw, expected) in enumerate(samples):
            with self.subTest(encoding=encoding):
                path = await self.finish(
                    await self.upload("source.txt", raw, str(index), {"text_encoding": encoding})
                )
                canonical = (await self.client.get(path + "/canonical")).json()
                self.assertEqual(canonical["text_encoding"], encoding)
                self.assertEqual(canonical["blocks"][0]["text"], expected)
                original = await self.client.get(path + "/file")
                self.assertEqual(original.content, raw)
                self.assertIn("charset=" + encoding, original.headers["content-type"])
                detail = (await self.client.get(path.rsplit("/versions/", 1)[0] + "/versions")).json()
                self.assertEqual(detail[0]["text_encoding"], encoding)

    async def test_invalid_encoding_is_rejected_before_staging(self):
        for index, (name, raw, encoding, code) in enumerate(
            [
                ("bad.txt", b"\xff\xfe\x00\x00x", "auto", "unsupported_text_encoding"),
                ("bad.txt", b"\xfe\xff\x00a", "utf-16le", "encoding_bom_mismatch"),
                ("bad.txt", b"\x00\xd8", "utf-16le", "invalid_text_encoding"),
                ("bad.txt", b"a\x00b\x00", "auto", "ambiguous_text_encoding"),
                ("bad.txt", b"a\xff", "auto", "invalid_utf8"),
                ("bad.txt", b"a\x81", "windows-1258", "invalid_text_encoding"),
                ("bad.txt", b"a\x01", "utf-8", "invalid_text"),
                ("bad.md", "Text".encode("utf-16"), "auto", "markdown_requires_utf8"),
                ("bad.pdf", pdf(["Valid"]), "utf-8", "encoding_not_applicable"),
                ("bad.txt", b"abc", "latin-1", "invalid_metadata"),
            ]
        ):
            with self.subTest(code=code):
                mime = (
                    "application/pdf"
                    if name.endswith("pdf")
                    else ("text/markdown" if name.endswith("md") else "text/plain")
                )
                response = await self.upload(name, raw, str(index), {"text_encoding": encoding}, mime)
                self.assertIn(response.status_code, (415, 422), response.text)
                self.assertEqual(response.json(), {"error": code})
                self.assertFalse(self.store.data)

    async def test_html_and_remote_images_remain_data_and_large_blocks_fail_atomically(self):
        raw = b"<script>window.evil=1</script>\n\n![Remote](https://invalid.example/a.png)\n"
        path = await self.finish(await self.upload("data.md", raw, mime="text/markdown"))
        body = (await self.client.get(path + "/canonical")).json()
        self.assertEqual({b["block_type"] for b in body["blocks"]}, {"html", "image"})
        self.assertIn("<script>", body["blocks"][0]["text"])
        response = await self.upload("large.md", b"- " + b"x" * 901, "large", mime="text/markdown")
        self.assertEqual(response.status_code, 202)
        self.worker.once()
        result = (await self.client.get("/v1/jobs/" + response.json()["job_id"])).json()
        self.assertEqual(result["state"], "failed", result)
        self.assertIn("structural_block_limit", result["error"])
        bad = "/v1/documents/" + response.json()["document_id"] + "/versions/1/canonical"
        self.assertEqual((await self.client.get(bad)).status_code, 404)

    async def test_source_offsets_normalized_and_native_access_revocation(self):
        raw = "Chi\u0301nh sa\u0301ch\r\n\r\nGiữ dấu 🧵.".encode()
        path = await self.finish(await self.upload("accent.txt", raw))
        canonical = (await self.client.get(path + "/canonical")).json()
        self.assertEqual(canonical["blocks"][0]["text"], "Chính sách")
        preview = (await self.client.get(path + "/preview")).json()
        for item in preview["items"]:
            loc = item["locator"]
            src = (await self.client.get(path + "/sources/" + loc["source_id"])).json()
            self.assertEqual(src["source_text"][loc["start"] : loc["end"]], item["body"])
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)
        await self.login("it")
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,))
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 403)


class NativeMigration(NativeFixture):
    native = False

    async def test_additive_migration_legacy_receipt_and_snapshot_unchanged(self):
        # Pre-upgrade fingerprint literal uses the old metadata contract without the new default.
        import hashlib

        old_business = dict(
            META, domain_id=DOMAIN["domain_id"], valid_to=None, reason=None, base_revision=None
        )
        raw = b"Legacy UTF8 policy."
        expected = hashlib.sha256(
            json.dumps(
                [None, "old.txt", hashlib.sha256(raw).hexdigest(), old_business], sort_keys=True
            ).encode()
        ).hexdigest()
        first = await self.upload("old.txt", raw, "old")
        path = await self.finish(first)
        with self.owner.session() as s:
            job = dict(s.one("SELECT * FROM jobs WHERE job_id=?", (first.json()["job_id"],)))
            self.assertEqual(job["fingerprint"], expected)
            before = dict(
                s.one(
                    "SELECT * FROM canonical_documents WHERE document_id=?",
                    (first.json()["document_id"],),
                )
            )
        caps = (await self.client.get("/v1/document-capabilities")).json()
        self.assertEqual(caps["text_encodings"], ["utf-8"])
        count = len(self.store.data)
        denied = await self.upload("wide.txt", "Wide".encode("utf-16"), "new")
        self.assertEqual(denied.status_code, 503, denied.text)
        self.assertEqual(len(self.store.data), count)
        migrate(self.owner)
        migrate(self.owner)
        with self.owner.session() as s:
            self.assertEqual(
                dict(
                    s.one(
                        "SELECT * FROM canonical_documents WHERE document_id=?",
                        (first.json()["document_id"],),
                    )
                ),
                before,
            )
            version = s.one(
                "SELECT text_encoding FROM doc_versions WHERE document_id=?",
                (first.json()["document_id"],),
            )
            self.assertIsNone(version["text_encoding"])
        for encoding in (None, "auto", "utf-8"):
            response = await self.upload(
                "old.txt", raw, "old", {} if encoding is None else {"text_encoding": encoding}
            )
            self.assertEqual(response.status_code, 202, response.text)
            self.assertEqual(response.json(), first.json() | {"state": "ready"})
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        different = await self.upload("old.txt", raw, "old", {"text_encoding": "windows-1258"})
        self.assertEqual(different.status_code, 409)
        caps = (await self.client.get("/v1/document-capabilities")).json()
        self.assertIn("windows-1258", caps["text_encodings"])

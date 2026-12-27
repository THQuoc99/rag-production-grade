import base64
import hashlib
import io
import json
from unittest.mock import patch

import httpx
from docx import Document
from docx.oxml import parse_xml

from app.db.canonical import migrate
from app.db.document_formats import migrate as migrate_formats
from app.ingest.document_formats import MIMES
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from tests.document_fixtures import docx_table, pdf
from tests.integration.test_knowledge import DOMAIN, DOMAINS, KnowledgeFixture
from tests.integration.test_txt import META, Store


class CanonicalDocuments(KnowledgeFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        migrate_formats(self.owner)
        self.store = Store()
        self.worker = TxtWorker(self.owner, self.store)
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=create_app(self.api, store=self.store)),
            base_url="https://kb.test",
        )
        self.addAsyncCleanup(self.client.aclose)
        await self.login("it")
        self.assertEqual(
            (
                await self.client.post(DOMAINS, json=DOMAIN, headers=self.csrf)
            ).status_code,
            201,
        )

    async def upload(self, name, raw, request="new", doc=None):
        meta = dict(META, domain_id=DOMAIN["domain_id"])
        if doc:
            meta.update(base_revision=1, reason="Second version")
        result = await self.client.post(
            (
                "/v1/kbs/shared/documents"
                if not doc
                else "/v1/documents/" + doc + "/versions"
            ),
            headers={**self.csrf, "Idempotency-Key": request},
            files={"file": (name, raw, MIMES[name.rsplit(".", 1)[-1]])},
            data={"metadata": json.dumps(meta)},
        )
        self.assertEqual(result.status_code, 202, result.text)
        self.worker.once()
        state = (await self.client.get("/v1/jobs/" + result.json()["job_id"])).json()
        self.assertEqual(state["state"], "ready", state)
        return result.json()["document_id"]

    async def test_snapshot_roundtrip_all_formats_pagination_and_purge(self):
        migrate(self.owner)
        migrate(self.owner)
        for index, (name, raw) in enumerate(
            [
                ("policy.txt", b"First.\n\nSecond."),
                ("policy.md", b"## First\n\nOne.\n\n## Next\n\nTwo."),
                ("table.docx", docx_table()),
                ("pages.pdf", pdf(["First.", "Second."])),
            ]
        ):
            doc = await self.upload(name, raw, str(index))
            path = "/v1/documents/" + doc + "/versions/1/canonical"
            result = await self.client.get(path + "?cursor=0&limit=1")
            self.assertEqual(result.status_code, 200, result.text)
            body = result.json()
            self.assertEqual(
                (
                    body["source_format"],
                    body["document_version"],
                    body["review_status"],
                ),
                (name.rsplit(".", 1)[-1], 1, "not_started"),
            )
            self.assertEqual(len(body["blocks"]), 1)
            self.assertGreater(body["block_count"], 1)
            self.assertEqual(body["next_cursor"], 1)
            next_page = await self.client.get(path + "?cursor=1&limit=1")
            self.assertEqual(next_page.json()["blocks"][0]["reading_order"], 1)
            self.assertNotIn("object_key", result.text)
            self.assertNotIn("bbox", result.text)
            deleted = await self.client.delete(
                "/v1/documents/" + doc, headers=self.csrf
            )
            self.assertEqual(deleted.status_code, 202)
            self.worker.once()
            self.assertEqual((await self.client.get(path)).status_code, 404)
        with self.owner.session() as s:
            self.assertEqual(
                s.one("SELECT count(*) n FROM canonical_documents")["n"], 0
            )

    async def test_additive_asset_migration_upgrades_and_repeats(self):
        with self.owner.session(write=True) as s:
            s.execute("DROP TABLE document_assets")
        migrate_formats(self.owner)
        migrate_formats(self.owner)
        with self.owner.session() as s:
            self.assertTrue(
                s.one("SELECT 1 FROM sqlite_master WHERE name='document_assets'")
            )

    async def test_docx_formula_projection_reaches_authorized_canonical_source(self):
        migrate(self.owner)
        doc = Document()
        paragraph = doc.add_paragraph()
        paragraph._p.append(
            parse_xml(
                '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                "<m:f><m:num><m:r><m:t>125</m:t></m:r></m:num>"
                "<m:den><m:r><m:t>5</m:t></m:r></m:den></m:f></m:oMath>"
            )
        )
        output = io.BytesIO()
        doc.save(output)
        document_id = await self.upload(
            "formula.docx", output.getvalue(), "math-source"
        )
        result = await self.client.get(
            "/v1/documents/" + document_id + "/versions/1/canonical"
        )
        self.assertEqual(result.status_code, 200, result.text)
        block = result.json()["blocks"][0]
        self.assertEqual(block["block_type"], "math")
        self.assertEqual(block["text"], "(125)/(5)")
        self.assertEqual(
            block["source_refs"][0]["location"]["formulas"][0]["projection"],
            "omml-linear-v2",
        )

    async def test_docx_header_section_refs_reach_canonical_source(self):
        from docx.enum.section import WD_SECTION

        migrate(self.owner)
        doc = Document()
        first_section = doc.sections[0]
        first_section.header.paragraphs[0].text = "First section header"
        first_section.different_first_page_header_footer = True
        first_section.first_page_header.paragraphs[0].text = "First page header"
        second = doc.add_section(WD_SECTION.NEW_PAGE)
        second.header.is_linked_to_previous = False
        second.header.paragraphs[0].text = "Second section header"
        output = io.BytesIO()
        doc.save(output)

        document_id = await self.upload(
            "section-headers.docx", output.getvalue(), "section-header-source"
        )
        response = await self.client.get(
            "/v1/documents/" + document_id + "/versions/1/canonical"
        )
        self.assertEqual(response.status_code, 200, response.text)
        by_text = {block["text"]: block for block in response.json()["blocks"]}
        self.assertEqual(
            by_text["First section header"]["source_refs"][0]["location"][
                "section_refs"
            ],
            [
                {
                    "section": 1,
                    "variant": "default",
                    "enabled_by_settings": True,
                    "inherited_from_section": None,
                }
            ],
        )
        self.assertEqual(
            by_text["First page header"]["source_refs"][0]["location"]["section_refs"],
            [
                {
                    "section": 1,
                    "variant": "first",
                    "enabled_by_settings": True,
                    "inherited_from_section": None,
                },
                {
                    "section": 2,
                    "variant": "first",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
            ],
        )
        self.assertEqual(
            by_text["Second section header"]["source_refs"][0]["location"][
                "section_refs"
            ],
            [
                {
                    "section": 2,
                    "variant": "default",
                    "enabled_by_settings": True,
                    "inherited_from_section": None,
                }
            ],
        )

    async def test_old_revision_not_backfilled_and_new_snapshot_preserves_old_file(
        self,
    ):
        caps = (await self.client.get("/v1/document-capabilities")).json()
        self.assertIsNone(caps["canonical_schema"])
        doc = await self.upload("old.txt", b"Old version.")
        path = "/v1/documents/" + doc + "/versions/"
        self.assertEqual((await self.client.get(path + "1/canonical")).status_code, 404)
        migrate(self.owner)
        migrate(self.owner)
        self.assertEqual(
            (await self.client.get("/v1/document-capabilities")).json()[
                "canonical_schema"
            ],
            "1.0",
        )
        await self.upload("new.md", b"# New\n\nNew content.", "revision", doc)
        self.assertEqual((await self.client.get(path + "1/canonical")).status_code, 404)
        self.assertEqual((await self.client.get(path + "2/canonical")).status_code, 200)
        self.assertEqual(
            (await self.client.get(path + "1/file")).content, b"Old version."
        )

    async def test_invalid_snapshot_returns_safe_error(self):
        migrate(self.owner)
        doc = await self.upload("policy.txt", b"Valid source.")
        with self.owner.session(write=True) as s:
            s.execute(
                "UPDATE canonical_documents SET payload_json=? WHERE document_id=?",
                ('{"private_source":"DO_NOT_EXPOSE"}', doc),
            )
        response = await self.client.get(
            "/v1/documents/" + doc + "/versions/1/canonical"
        )
        self.assertEqual(response.status_code, 503, response.text)
        self.assertEqual(response.json(), {"error": "canonical_integrity_failed"})
        self.assertNotIn("DO_NOT_EXPOSE", response.text)

    async def test_converted_asset_is_stored_separately_and_served_by_source_id(self):
        migrate(self.owner)
        original = docx_table()
        derived = docx_table()
        from app.ingest.document_formats import extract

        parsed = extract("converted.docx", derived)
        parsed["provenance"] = {
            "method": "converted",
            "engine": "LibreOffice",
            "engine_version": "LibreOffice 26.8.3.1 680(Build:1)",
            "reader_version": parsed["reader"],
        }
        parsed["conversion"] = {
            "profile": "uno-word97-docx-v1",
            "output_sha256": hashlib.sha256(derived).hexdigest(),
            "output_bytes": len(derived),
            "warnings": ["conversion_requires_source_comparison"],
        }
        parsed["derived_content_base64"] = base64.b64encode(derived).decode("ascii")
        with patch("app.ingest.document_pipeline.parse_isolated", return_value=parsed):
            doc = await self.upload("source.docx", original, "derived-source")
        base = "/v1/documents/" + doc + "/versions/1"
        canonical_response = await self.client.get(
            base + "/canonical?cursor=0&limit=100"
        )
        self.assertEqual(canonical_response.status_code, 200, canonical_response.text)
        canonical = canonical_response.json()
        derived_asset = canonical["derived_assets"][0]
        block = canonical["blocks"][0]
        self.assertNotEqual(canonical["original_asset_id"], derived_asset["asset_id"])
        self.assertEqual(block["source_refs"][0]["asset_id"], derived_asset["asset_id"])
        source = await self.client.get(base + "/sources/" + block["block_id"])
        self.assertEqual(source.status_code, 200, source.text)
        self.assertEqual(source.json()["asset_id"], derived_asset["asset_id"])
        saved = await self.client.get(
            base + "/assets/" + derived_asset["asset_id"] + "/file"
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.content, derived)
        self.assertEqual((await self.client.get(base + "/file")).content, original)
        await self.login("reader")
        self.assertEqual(
            (
                await self.client.get(
                    base + "/assets/" + derived_asset["asset_id"] + "/file"
                )
            ).status_code,
            403,
        )
        await self.login("it", self.b)
        self.assertEqual(
            (
                await self.client.get(
                    base + "/assets/" + derived_asset["asset_id"] + "/file"
                )
            ).status_code,
            404,
        )
        await self.login("it")
        with self.owner.session() as s:
            asset = s.one(
                "SELECT sha256,size_bytes,format,object_key FROM document_assets WHERE document_id=?",
                (doc,),
            )
            self.assertEqual(
                (asset["sha256"], asset["size_bytes"], asset["format"]),
                (hashlib.sha256(derived).hexdigest(), len(derived), "docx"),
            )
            derived_key = asset["object_key"]
        self.assertIn((self.store.originals, derived_key), self.store.data)
        deleted = await self.client.delete("/v1/documents/" + doc, headers=self.csrf)
        self.assertEqual(deleted.status_code, 202)
        self.assertTrue(self.worker.once())
        self.assertNotIn((self.store.originals, derived_key), self.store.data)

    async def test_snapshot_access_requires_current_management_scope(self):
        migrate(self.owner)
        doc = await self.upload("secret.txt", b"Confidential policy.")
        path = "/v1/documents/" + doc + "/versions/1/canonical"
        await self.login("reader")
        self.assertEqual((await self.client.get(path)).status_code, 403)
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(path)).status_code, 404)
        await self.login("it")
        with self.owner.session(write=True) as s:
            s.execute(
                "DELETE FROM kb_grants WHERE tenant=? AND user_id='it'", (self.a,)
            )
        self.assertEqual((await self.client.get(path)).status_code, 403)
        await self.client.delete("/v1/session", headers=self.csrf)
        self.assertEqual(
            (await self.client.get("/v1/document-capabilities")).status_code, 401
        )
        self.assertEqual((await self.client.get(path)).status_code, 401)

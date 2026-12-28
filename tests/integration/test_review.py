"""Acceptance for approved-only Documents workflow, without touching API1."""

import hashlib
import os
from pathlib import Path

from tests.integration.test_native_text import NativeFixture


class ReviewWorkflow(NativeFixture):
    async def test_hidden_math_stays_out_of_review_index_and_citations(self):
        from io import BytesIO

        from docx import Document
        from docx.oxml import parse_xml

        doc = Document()
        paragraph = doc.add_paragraph("Invoice ")
        paragraph._p.append(
            parse_xml(
                '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                "<m:r><m:t>125+48</m:t></m:r>"
                '<m:phant><m:phantPr><m:show m:val="0"/></m:phantPr>'
                "<m:e><m:r><m:t>999HiddenValue</m:t></m:r></m:e></m:phant></m:oMath>"
            )
        )
        raw = BytesIO()
        doc.save(raw)
        response = await self.upload(
            "phantom.docx",
            raw.getvalue(),
            "phantom-math",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        payload = canonical.json()
        self.assertEqual(
            payload["reader_version"], "documents-docx-structure-v10/docx1.2.0"
        )
        self.assertEqual(
            [block["text"] for block in payload["blocks"]], ["Invoice 125+48"]
        )
        self.assertNotIn("999HiddenValue", canonical.text)
        block = payload["blocks"][0]
        self.assertEqual(
            block["source_refs"][0]["location"]["formulas"][0]["projection"],
            "omml-linear-v2",
        )
        source = await self.client.get(path + "/sources/" + block["block_id"])
        self.assertEqual(source.status_code, 200, source.text)
        self.assertEqual(source.json()["source_text"], "Invoice 125+48")
        self.assertEqual(
            (await self.client.get(path + "/file")).content, raw.getvalue()
        )
        self.assertNotIn("999HiddenValue", str(await self.review(path)))
        await self.approved(path, "phantom-approve")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Invoice"}
        )
        self.assertEqual(search.status_code, 200, search.text)
        hits = search.json()["hits"]
        self.assertTrue(hits, search.text)
        self.assertNotIn("999HiddenValue", search.text)
        for hit in hits:
            citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
            self.assertEqual(citation.status_code, 200, citation.text)
            self.assertEqual(citation.json()["text"], "Invoice 125+48")

    async def test_doc_converter_timeout_removes_started_sandbox(self):
        import asyncio
        from unittest.mock import patch
        from uuid import uuid4

        from app.core.errors import Problem
        from app.ingest.doc_converter import APPROVED_IMAGE_ID, convert

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            self.skipTest("requires the explicitly pinned synthetic DOC sandbox")

        fixture = (
            Path(__file__).resolve().parents[2]
            / "artifacts/T-012/api.documents.doc-converter/synthetic-original.doc"
        )
        if not fixture.is_file():
            self.skipTest("run scripts.check_doc_converter to create the synthetic DOC")
        name = "doc-convert-" + uuid4().hex
        with (
            patch.dict(os.environ, {"RAG_DOC_CONVERTER_CONTAINER": name}),
            patch("app.ingest.doc_converter.CONVERTER_TIMEOUT", 0.75),
            self.assertRaises(Problem) as caught,
        ):
            convert(fixture.read_bytes())

        self.assertEqual(caught.exception.code, "converter_timeout")
        process = await asyncio.create_subprocess_exec(
            "docker",
            "ps",
            "-a",
            "--format",
            "{{.Names}}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=5)
        self.assertEqual(process.returncode, 0, stdout.decode("utf-8", "replace"))
        self.assertNotIn(name, stdout.decode("utf-8").splitlines())

    async def test_password_doc_fails_closed_and_removes_container(self):
        import asyncio
        from unittest.mock import patch
        from uuid import uuid4

        from app.core.errors import Problem
        from app.ingest.doc_converter import APPROVED_IMAGE_ID, convert

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            self.skipTest("requires the explicitly pinned synthetic DOC sandbox")

        fixture = (
            Path(__file__).resolve().parents[2]
            / "artifacts/T-012/api.documents.doc-converter/synthetic-password.doc"
        )
        if not fixture.is_file():
            self.skipTest("run scripts.check_doc_converter to create the password DOC")
        name = "doc-convert-" + uuid4().hex
        with (
            patch.dict(os.environ, {"RAG_DOC_CONVERTER_CONTAINER": name}),
            self.assertRaises(Problem) as caught,
        ):
            await asyncio.to_thread(convert, fixture.read_bytes())

        self.assertEqual(caught.exception.code, "converter_failed")
        process = await asyncio.create_subprocess_exec(
            "docker",
            "ps",
            "-a",
            "--format",
            "{{.Names}}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(process.communicate(), timeout=5)
        self.assertEqual(process.returncode, 0, stdout.decode("utf-8", "replace"))
        self.assertNotIn(name, stdout.decode("utf-8").splitlines())

    async def test_doc_converter_runs_through_worker_and_review_capture(self):
        from app.ingest.doc_converter import APPROVED_IMAGE_ID

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            self.skipTest("requires the explicitly pinned synthetic DOC sandbox")

        fixture = (
            Path(__file__).resolve().parents[2]
            / "artifacts/T-012/api.documents.doc-converter/synthetic-original.doc"
        )
        if not fixture.is_file():
            self.skipTest("run scripts.check_doc_converter to create the synthetic DOC")
        original = fixture.read_bytes()
        await self.assert_doc_converter_worker_capture(original)

    async def assert_doc_converter_worker_capture(self, original):
        from tests.document_fixtures import docx_table

        denied = await self.upload(
            "source.doc",
            original,
            "doc-upload-stays-disabled",
            mime="application/msword",
        )
        self.assertEqual(denied.status_code, 415, denied.text)

        response = await self.upload(
            "staging.docx",
            docx_table(),
            "converter-worker-synthetic",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(response.status_code, 202, response.text)
        receipt = response.json()
        with self.owner.session() as session:
            version = session.one(
                "SELECT quarantine FROM doc_versions WHERE document_id=? AND revision=1",
                (receipt["document_id"],),
            )
        self.assertIsNotNone(version)
        self.store.delete(self.store.quarantine, version["quarantine"])
        self.store.put(self.store.quarantine, version["quarantine"], original)
        with self.owner.session(write=True) as session:
            session.execute(
                """UPDATE doc_versions SET filename=?,size_bytes=?,sha256=?,media_type=?
                WHERE document_id=? AND revision=1""",
                (
                    "source.doc",
                    len(original),
                    hashlib.sha256(original).hexdigest(),
                    "application/msword",
                    receipt["document_id"],
                ),
            )

        self.assertTrue(self.worker.once())
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(state["processing_status"], "waiting_for_review", state)
        path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
        snapshot_response = await self.client.get(path + "/canonical")
        self.assertEqual(snapshot_response.status_code, 200, snapshot_response.text)
        snapshot = snapshot_response.json()
        self.assertEqual(snapshot["original_format"], "doc")
        self.assertEqual((await self.client.get(path + "/file")).content, original)

        asset = snapshot["derived_assets"][0]
        block = snapshot["blocks"][0]
        self.assertEqual(block["source_refs"][0]["asset_id"], asset["asset_id"])
        downloaded = await self.client.get(
            path + "/assets/" + asset["asset_id"] + "/file"
        )
        self.assertEqual(downloaded.status_code, 200, downloaded.text)
        self.assertTrue(downloaded.content.startswith(b"PK\x03\x04"))
        self.assertEqual(
            hashlib.sha256(downloaded.content).hexdigest(), asset["sha256"]
        )
        report = await self.client.get(path + "/review")
        self.assertEqual(report.status_code, 200, report.text)
        self.assertEqual(report.json()["review_status"], "needs_review")
        with self.owner.session() as session:
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM doc_chunks WHERE document_id=?",
                    (receipt["document_id"],),
                )["n"],
                0,
            )

        return path, snapshot

    async def test_doc_vba_canary_requires_review_before_retrieval(self):
        import json
        from io import BytesIO
        from zipfile import ZipFile

        from app.ingest.doc_converter import APPROVED_IMAGE_ID

        if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
            self.skipTest("requires pinned synthetic DOC sandbox")
        root = (
            Path(__file__).resolve().parents[2]
            / "artifacts/T-012/api.documents.doc-converter/vba-policy"
        )
        if not (root / "synthetic-autoopen.doc").is_file():
            self.skipTest("run scripts.check_doc_vba first")
        original = (root / "synthetic-autoopen.doc").read_bytes()
        generation = json.loads(
            (root / "canary-generation.json").read_text(encoding="utf-8")
        )
        self.assertEqual(
            hashlib.sha256(original).hexdigest(), generation["source_sha256"]
        )
        path, snapshot = await self.assert_doc_converter_worker_capture(original)
        text = "\n".join(b["text"] for b in snapshot["blocks"])
        self.assertTrue(text.strip())
        self.assertNotIn("AutoOpen", text)
        self.assertNotIn("VBA_RAN", text)
        asset = snapshot["derived_assets"][0]
        derived = await self.client.get(path + "/assets/" + asset["asset_id"] + "/file")
        with ZipFile(BytesIO(derived.content)) as package:
            self.assertFalse(
                any("vbaproject" in name.lower() for name in package.namelist())
            )
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": text}
        )
        self.assertEqual(pending.status_code, 200, pending.text)
        self.assertFalse(pending.json()["hits"], pending.text)
        approval = await self.approved(path, "vba-source-compared")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": text}
        )
        self.assertEqual(search.status_code, 200, search.text)
        self.assertTrue(search.json()["hits"], search.text)
        hit = search.json()["hits"][0]
        self.assertEqual(hit["text"], text)
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertEqual(citation.json()["text"], text)
        self.vba_evidence = {
            "storage": "SQLite/in-memory ObjectStore",
            "transport": "ASGI",
            "source_sha256": hashlib.sha256(original).hexdigest(),
            "derived_asset": asset,
            "canonical": snapshot,
            "pending_search": pending.json(),
            "approval": approval,
            "approved_search": search.json(),
            "citation": citation.json(),
            "public_doc_upload_rejected": True,
            "real_parser_converter_worker": True,
        }

    async def test_converted_asset_survives_review_capture(self):
        import base64
        import hashlib
        from unittest.mock import patch

        from app.ingest.document_formats import extract
        from tests.document_fixtures import docx_table

        original = docx_table()
        derived = docx_table()
        parsed = extract("converted.docx", derived)
        parsed["original_format"] = "doc"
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
            response = await self.upload(
                "source.docx",
                original,
                "converted-review",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
            self.assertEqual(response.status_code, 202, response.text)
            self.assertTrue(self.worker.once())
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        snapshot = (await self.client.get(path + "/canonical")).json()
        self.assertEqual(snapshot["original_format"], "doc")
        asset = snapshot["derived_assets"][0]
        source_id = snapshot["blocks"][0]["block_id"]
        source = await self.client.get(path + "/sources/" + source_id)
        self.assertEqual(source.json()["asset_id"], asset["asset_id"])
        downloaded = await self.client.get(
            path + "/assets/" + asset["asset_id"] + "/file"
        )
        self.assertEqual(downloaded.status_code, 200, downloaded.text)
        self.assertEqual(downloaded.content, derived)
        self.assertEqual((await self.client.get(path + "/file")).content, original)
        report = await self.client.get(path + "/review")
        self.assertEqual(report.status_code, 200, report.text)
        self.assertEqual(report.json()["review_status"], "needs_review")

    async def test_docx_ambiguous_source_fails_without_index_or_file_exposure(self):
        from io import BytesIO

        from docx import Document
        from docx.oxml import OxmlElement, parse_xml
        from docx.oxml.ns import qn

        content_part = OxmlElement("w:contentPart")
        content_part.set(qn("r:id"), "rIdSynthetic")
        hidden_text = OxmlElement("w:vanish")
        web_hidden = OxmlElement("w:webHidden")

        for index, (element, expected) in enumerate(
            (
                (OxmlElement("w:moveTo"), "unresolved_docx_revision"),
                (OxmlElement("w:sym"), "unsupported_docx_symbol"),
                (content_part, "unsupported_docx_content"),
                (hidden_text, "unsupported_docx_hidden_text"),
                (web_hidden, "unsupported_docx_web_hidden"),
                (
                    parse_xml(
                        '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"/>'
                    ),
                    "unsupported_docx_alternate",
                ),
            )
        ):
            doc = Document()
            paragraph = doc.add_paragraph("Must not become searchable 975")
            if element is content_part:
                doc.element.body.insert(0, element)
            elif element in {hidden_text, web_hidden}:
                paragraph.add_run("HIDDEN-CANARY-999")._r.get_or_add_rPr().append(
                    element
                )
            else:
                paragraph.add_run()._r.append(element)
            buffer = BytesIO()
            doc.save(buffer)
            raw = buffer.getvalue()
            response = await self.upload(
                "ambiguous.docx",
                raw,
                "ambiguous-" + str(index),
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
            self.assertEqual(response.status_code, 202, response.text)
            self.worker.once()
            receipt = response.json()
            state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
            self.assertEqual(state["state"], "failed", state)
            self.assertEqual(state["error_info"]["code"], expected, state)
            self.assertTrue(state["error_info"]["remediation"])
            path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
            # Existing rejected-input policy discards quarantine; no unsafe file route is added.
            self.assertEqual((await self.client.get(path + "/file")).status_code, 404)
            review = await self.client.get(path + "/review")
            self.assertEqual(review.status_code, 409, review.text)
            self.assertEqual(review.json()["error"], "review_not_ready")
        results = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "975"}
        )
        self.assertEqual(results.status_code, 200, results.text)
        self.assertEqual(results.json()["hits"], [])

    async def test_docx_hyphenated_identifier_survives_review_and_index(self):
        from io import BytesIO

        from docx import Document
        from docx.oxml import OxmlElement

        doc = Document()
        paragraph = doc.add_paragraph("Invoice INV")
        paragraph.add_run()._r.append(OxmlElement("w:noBreakHyphen"))
        paragraph.add_run("125 has a 48 hour payment term.")
        buffer = BytesIO()
        doc.save(buffer)
        response = await self.upload(
            "identifier.docx",
            buffer.getvalue(),
            "hyphenated",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        report = await self.review(path)
        self.assertIn("INV\u2011125", str(report))
        self.assertEqual(
            (await self.client.get(path + "/file")).content, buffer.getvalue()
        )
        await self.approved(path, "approve-identifier")
        self.assertTrue(self.worker.once())
        results = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Invoice"}
        )
        self.assertEqual(results.status_code, 200, results.text)
        self.assertTrue(results.json()["hits"], results.text)
        self.assertIn("INV\u2011125", str(results.json()))

    async def asyncSetUp(self):
        await super().asyncSetUp()
        from app.db.review import enable, migrate

        migrate(self.owner)
        enable(self.owner, self.a)
        if self.owner.pg:
            import os

            from app.db.knowledge import database
            from app.ingest.txt_worker import TxtWorker

            self.worker = TxtWorker(
                database(os.environ["TEST_DOCUMENTS_WORKER_DSN"]), self.store
            )

    async def captured(self, text=b"Confidential policy 48 hours.", key="one"):
        response = await self.upload("policy.txt", text, key)
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        receipt = response.json()
        return "/v1/documents/" + receipt["document_id"] + "/versions/1", receipt

    async def test_unapproved_extraction_waits_without_embedding_or_active_chunks(self):
        path, receipt = await self.captured()
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(state.get("processing_status"), "waiting_for_review", state)
        self.assertIsNone(state["report"])
        with self.owner.session() as s:
            self.assertEqual(
                s.one("SELECT count(*) n FROM doc_chunks WHERE tenant=?", (self.a,))[
                    "n"
                ],
                0,
            )
            self.assertIsNone(
                s.one("SELECT owner FROM jobs WHERE job_id=?", (receipt["job_id"],))[
                    "owner"
                ]
            )
        self.assertFalse(
            self.worker.once(), "waiting review must not be repeatedly claimed"
        )
        report = await self.client.get(path + "/review")
        self.assertEqual(report.status_code, 200, report.text)
        self.assertEqual(report.json()["review_status"], "needs_review")
        self.assertEqual(
            (await self.client.get(path + "/file")).content,
            b"Confidential policy 48 hours.",
        )
        await self.login("reader")
        results = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Confidential"}
        )
        self.assertEqual(results.json()["hits"], [])

    async def review(self, path):
        response = await self.client.get(path + "/review?limit=100")
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    async def reviewed(self, path, key="resolve"):
        report = await self.review(path)
        ids = [
            i["issue_id"]
            for i in report["issues"]
            if i["severity"] not in {"ERROR", "CRITICAL"}
        ]
        response = await self.client.post(
            path + "/review/resolve",
            headers={**self.csrf, "Idempotency-Key": key},
            json={
                "expected_revision": report["content_revision"],
                "issue_ids": ids,
                "reason": "Compared with original",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        return await self.review(path)

    async def approved(self, path, key="approve"):
        report = await self.reviewed(path, key + "-resolve")
        response = await self.client.post(
            path + "/review/approve",
            headers={**self.csrf, "Idempotency-Key": key},
            json={
                "expected_revision": report["content_revision"],
                "policy_token": report["policy_token"],
                "confirmed": True,
                "reason": "Reviewed original and all corrections",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    async def command(self, path, action, body, key="request"):
        response = await self.client.request(
            "PATCH" if action == "save" else "POST",
            path + "/review" + ("" if action == "save" else "/" + action),
            headers={**self.csrf, "Idempotency-Key": key},
            json=body,
        )
        return response

    async def test_approval_requires_explicit_review_and_current_revision(self):
        path, _ = await self.captured()
        report = await self.review(path)
        body = {
            "expected_revision": 1,
            "policy_token": report["policy_token"],
            "confirmed": True,
            "reason": "Checked source",
        }
        denied = await self.command(path, "approve", body)
        self.assertEqual(denied.status_code, 409, denied.text)
        self.assertEqual(denied.json()["error"], "review_incomplete")
        await self.reviewed(path)
        denied = await self.command(path, "approve", body, "stale")
        self.assertEqual(denied.status_code, 409, denied.text)
        self.assertEqual(denied.json()["error"], "stale_review_revision")
        body["expected_revision"] = 2
        body["reason"] = "   "
        self.assertEqual(
            (await self.command(path, "approve", body, "blank")).status_code, 422
        )

    async def test_save_idempotency_and_authorization_are_not_bypassed(self):
        path, _ = await self.captured()
        report = await self.review(path)
        body = {
            "expected_revision": 1,
            "changes": [
                {
                    "block_id": report["blocks"][0]["block_id"],
                    "text": "Changed content",
                    "reason": "Correction",
                }
            ],
            "reason": "Correction",
        }
        first = await self.command(path, "save", body)
        self.assertEqual(first.status_code, 200, first.text)
        replay = await self.command(path, "save", body)
        self.assertEqual(replay.json(), first.json())
        conflict = await self.command(
            path, "save", dict(body, reason="Another correction")
        )
        self.assertEqual(conflict.status_code, 409, conflict.text)
        await self.login("reader")
        self.assertEqual((await self.client.get(path + "/review")).status_code, 403)
        self.assertEqual((await self.command(path, "save", body)).status_code, 403)
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(path + "/review")).status_code, 404)

    async def test_missing_source_is_not_resolvable_or_indexable(self):
        path, _ = await self.captured()
        await self.approved(path)
        with self.owner.session(write=True) as s:
            s.execute("DELETE FROM source_units WHERE tenant=?", (self.a,))
        report = await self.review(path)
        hard = [i["issue_id"] for i in report["issues"] if i["severity"] == "CRITICAL"]
        self.assertTrue(hard, report)
        response = await self.command(
            path,
            "resolve",
            {
                "expected_revision": report["content_revision"],
                "issue_ids": hard,
                "reason": "Cannot bypass original",
            },
            "hard",
        )
        self.assertEqual(response.status_code, 409, response.text)
        self.assertTrue(self.worker.once())
        with self.owner.session() as s:
            self.assertEqual(
                s.one("SELECT count(*) n FROM review_chunks WHERE tenant=?", (self.a,))[
                    "n"
                ],
                0,
            )
            self.assertEqual(
                s.one("SELECT error FROM review_events WHERE tenant=?", (self.a,))[
                    "error"
                ],
                "blocking_quality_issues",
            )

    async def test_policy_change_invalidates_approval_and_existing_citation(self):
        path, _ = await self.captured()
        await self.approved(path)
        self.worker.once()
        await self.login("reader")
        result = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Confidential policy"}
        )
        chunk = result.json()["hits"][0]["chunk_id"]
        await self.login("it")
        report = await self.review(path)
        response = await self.client.put(
            "/v1/review-policies/document/" + report["document_id"],
            headers=self.csrf,
            json={
                "expected_version": 0,
                "mode": "mandatory",
                "mandatory": True,
                "reason": "Legal review required",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        stale = await self.command(
            path,
            "approve",
            {
                "expected_revision": report["content_revision"],
                "policy_token": report["policy_token"],
                "confirmed": True,
                "reason": "Checked source",
            },
            "old-policy",
        )
        self.assertEqual(stale.status_code, 409, stale.text)
        await self.login("reader")
        self.assertEqual(
            (await self.client.get("/v1/citations/" + chunk)).status_code, 404
        )
        self.assertEqual(
            (
                await self.client.post(
                    "/v1/search",
                    headers=self.csrf,
                    json={"question": "Confidential policy"},
                )
            ).json()["hits"],
            [],
        )
        with self.owner.session() as s:
            self.assertEqual(
                s.one(
                    "SELECT reason FROM review_policy_history WHERE tenant=?", (self.a,)
                )["reason"],
                "Legal review required",
            )

    async def test_suspend_resume_preserves_approval_event_and_blocks_search(self):
        path, _ = await self.captured()
        approval = await self.approved(path)
        body = {
            "expected_revision": approval["content_revision"],
            "reason": "Temporary suspension",
            "suspended": True,
        }
        self.assertEqual(
            (await self.command(path, "suspend", body, "suspend")).status_code, 200
        )
        self.assertFalse(self.worker.once())
        self.assertEqual((await self.review(path))["availability_status"], "suspended")
        self.assertEqual(
            (
                await self.command(
                    path, "suspend", dict(body, suspended=False), "resume"
                )
            ).status_code,
            200,
        )
        self.assertTrue(self.worker.once())
        self.assertEqual((await self.review(path))["availability_status"], "ready")
        self.assertEqual(
            (await self.command(path, "suspend", body, "suspend-again")).status_code,
            200,
        )
        await self.login("reader")
        self.assertEqual(
            (
                await self.client.post(
                    "/v1/search",
                    headers=self.csrf,
                    json={"question": "Confidential policy"},
                )
            ).json()["hits"],
            [],
        )

    async def test_publication_is_pinned_and_correction_requires_republication(self):
        path, _ = await self.captured()
        publication = path + "/publications/" + self.a
        public = "/v1/public/" + self.a
        request = {"display_title": "Published policy", "confirmed": True}
        self.assertEqual(
            (
                await self.client.put(publication, headers=self.csrf, json=request)
            ).status_code,
            404,
        )
        await self.approved(path)
        self.worker.once()
        response = await self.client.put(publication, headers=self.csrf, json=request)
        self.assertEqual(response.status_code, 200, response.text)
        chat = await self.client.post(
            public + "/chat", json={"question": "Confidential policy"}
        )
        self.assertEqual(chat.status_code, 200, chat.text)
        self.assertTrue(chat.json()["citations"], chat.text)
        old = chat.json()["citations"][0]["ref"]
        report = await self.review(path)
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": report["blocks"][0]["block_id"],
                        "text": "Confidential policy 96 hours.",
                        "reason": "Changed policy",
                    }
                ],
                "reason": "Update policy",
            },
            "update",
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            (await self.client.get(public + "/citations/" + old)).status_code, 200
        )
        await self.approved(path, "approve-correction")
        self.worker.once()
        self.assertEqual(
            (await self.client.get(public + "/citations/" + old)).status_code, 404
        )
        self.assertFalse(
            (
                await self.client.post(
                    public + "/chat", json={"question": "Confidential policy"}
                )
            ).json()["citations"]
        )
        self.assertEqual(
            (
                await self.client.put(publication, headers=self.csrf, json=request)
            ).status_code,
            200,
        )
        chat = await self.client.post(
            public + "/chat", json={"question": "Confidential policy"}
        )
        self.assertIn("96 hours", chat.json()["citations"][0]["quote"])

    async def test_inventory_does_not_claim_pending_version_is_active(self):
        path, _receipt = await self.captured()
        listing = await self.client.get("/v1/kbs/shared/documents")
        self.assertEqual(listing.status_code, 200, listing.text)
        item = listing.json()["items"][0]
        self.assertIsNone(item["active_revision"], item)
        self.assertFalse(item["effective"])
        self.assertEqual(
            (await self.client.get("/v1/kbs/shared/documents?state=ready")).json()[
                "items"
            ],
            [],
        )
        self.assertEqual(
            len(
                (
                    await self.client.get(
                        "/v1/kbs/shared/documents?state=waiting_for_review"
                    )
                ).json()["items"]
            ),
            1,
        )
        self.assertEqual(item["state"], "waiting_for_review")
        self.assertEqual((await self.client.get(path + "/preview")).json()["items"], [])
        await self.approved(path)
        self.worker.once()
        item = (await self.client.get("/v1/kbs/shared/documents")).json()["items"][0]
        self.assertEqual(item["active_revision"], 1, item)
        preview = (await self.client.get(path + "/preview")).json()
        self.assertTrue(preview["items"], preview)

    async def test_large_correction_has_bounded_review_limit(self):
        path, _ = await self.captured()
        report = await self.review(path)
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": 1,
                "changes": [
                    {
                        "block_id": report["blocks"][0]["block_id"],
                        "text": "word " * 1100,
                        "reason": "Preserve full text",
                    }
                ],
                "reason": "Preserve full text",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            (
                await self.client.post(
                    "/v1/search", headers=self.csrf, json={"question": "word " * 1100}
                )
            ).status_code,
            413,
        )

    async def test_failed_correction_keeps_old_active_and_retry_reuses_machine(self):
        from unittest.mock import patch

        from app.core.errors import ProviderError

        path, receipt = await self.captured()
        await self.approved(path)
        self.worker.once()
        report = await self.review(path)
        old = report["active_content_revision"]
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": report["blocks"][0]["block_id"],
                        "text": "Changed policy 120 hours.",
                        "reason": "Updated extracted wording",
                    }
                ],
                "reason": "Updated extracted wording",
            },
            "edit-next",
        )
        self.assertEqual(response.status_code, 200, response.text)
        await self.approved(path, "approve-next")
        with patch.object(
            self.worker.embedder,
            "embed",
            side_effect=ProviderError("embed_offline", False),
        ):
            self.assertTrue(self.worker.once())
        report = await self.review(path)
        self.assertEqual(report["indexing_status"], "failed", report)
        self.assertEqual(report["active_content_revision"], old, report)
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["processing_status"], "failed", status)
        self.assertEqual(status["availability_status"], "ready", status)
        body = {
            "expected_revision": report["content_revision"],
            "reason": "Provider recovered",
        }
        response = await self.command(path, "retry", body, "retry-once")
        self.assertEqual(response.status_code, 200, response.text)
        replay = await self.command(path, "retry", body, "retry-once")
        self.assertEqual(replay.json(), response.json())
        self.assertTrue(self.worker.once())
        report = await self.review(path)
        self.assertEqual(report["active_content_revision"], report["approved_revision"])
        with self.owner.session() as s:
            self.assertEqual(
                s.one(
                    "SELECT count(*) n FROM canonical_documents WHERE tenant=?",
                    (self.a,),
                )["n"],
                1,
            )
        await self.login("reader")
        result = (
            await self.client.post(
                "/v1/search", headers=self.csrf, json={"question": "Changed policy"}
            )
        ).json()
        self.assertIn("120 hours", result["hits"][0]["text"])

    async def test_mandatory_ancestor_cannot_be_weakened_by_document_policy(self):
        from app.db.knowledge_membership import provision_manager

        with self.owner.session(write=True) as s:
            provision_manager(s, self.a, "it")
        await self.login("it")
        path, _ = await self.captured()
        response = await self.client.put(
            "/v1/review-policies/organization/default",
            headers=self.csrf,
            json={
                "expected_version": 0,
                "mode": "mandatory",
                "mandatory": True,
                "reason": "Enterprise requirement",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        doc = (await self.review(path))["document_id"]
        response = await self.client.put(
            "/v1/review-policies/document/" + doc,
            headers=self.csrf,
            json={
                "expected_version": 0,
                "mode": "automatic",
                "mandatory": False,
                "reason": "Local preference",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        report = await self.review(path)
        self.assertEqual(report["review_mode"], "mandatory", report)
        self.assertIn("organization", report["mandatory_scopes"])
        self.assertFalse(self.worker.once())

    async def test_rich_docx_preserves_source_roles_through_review_and_search(self):
        from io import BytesIO

        from docx import Document
        from docx.enum.section import WD_SECTION

        from tests.document_fixtures import docx_table

        doc = Document(BytesIO(docx_table()))
        doc.sections[0].header.paragraphs[0].text = "ConfidentialHeader 125 million"
        doc.sections[0].footer.paragraphs[0].text = "CompanyFooter"
        doc.sections[0].first_page_header.paragraphs[0].text = "DisabledFirstHeader"
        doc.sections[0].even_page_footer.paragraphs[0].text = "DisabledEvenFooter"
        from tests.unit.test_docx_fields import simple

        simple(doc.sections[0].footer.paragraphs[0], "PAGE", "1")
        doc.tables[0].cell(1, 0).merge(doc.tables[0].cell(1, 1))
        doc.add_paragraph("Escalate to IT", style="List Number")
        doc.add_section(WD_SECTION.NEW_PAGE)
        doc.add_paragraph("SecondSectionBody")
        stream = BytesIO()
        doc.save(stream)
        raw = stream.getvalue()
        response = await self.upload(
            "rich.docx",
            raw,
            "rich",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        body = canonical.json()
        self.assertEqual(
            body["reader_version"], "documents-docx-structure-v10/docx1.2.0"
        )
        self.assertNotIn("DisabledFirstHeader", str(body))
        self.assertNotIn("DisabledEvenFooter", str(body))
        header = next(
            block
            for block in body["blocks"]
            if block["text"] == "ConfidentialHeader 125 million"
        )
        expected_refs = [
            {"section": 1, "variant": "default", "enabled_by_settings": True},
            {
                "section": 2,
                "variant": "default",
                "enabled_by_settings": True,
                "inherited_from_section": 1,
            },
        ]
        self.assertEqual(
            header["source_refs"][0]["location"]["section_refs"],
            [
                dict(ref, inherited_from_section=ref.get("inherited_from_section"))
                for ref in expected_refs
            ],
        )
        self.assertTrue(
            any(
                b["source_refs"][0]["location"].get("role") == "header"
                for b in body["blocks"]
            )
        )
        self.assertEqual((await self.client.get(path + "/file")).content, raw)
        heading = next(b for b in body["blocks"] if b["block_type"] == "heading")
        edit = await self.command(
            path,
            "save",
            {
                "expected_revision": 1,
                "changes": [
                    {
                        "block_id": heading["block_id"],
                        "text": "Public section",
                        "reason": "Correct heading context",
                    }
                ],
                "reason": "Correct heading context",
            },
            "rich-heading",
        )
        self.assertEqual(edit.status_code, 200, edit.text)
        report = await self.review(path)
        self.assertTrue(
            any(i["issue_type"] == "cached_office_field" for i in report["issues"]),
            report,
        )
        await self.approved(path, "rich-approve")
        self.worker.once()
        await self.login("reader")
        response = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "ConfidentialHeader"}
        )
        self.assertEqual(response.status_code, 200, response.text)
        hit = next(
            h for h in response.json()["hits"] if "ConfidentialHeader" in h["text"]
        )
        self.assertEqual(hit["locator"]["role"], "header")
        self.assertEqual(hit["locator"]["part"], "word/header1.xml")
        self.assertEqual(hit["locator"]["section_refs"], expected_refs)
        self.assertNotIn("page", hit["locator"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertEqual(citation.json()["text"], hit["text"])
        table_search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "MX-71"}
        )
        row = next(h for h in table_search.json()["hits"] if "MX-71" in h["text"])
        self.assertEqual(row["locator"]["section_path"], ["Public section"])
        self.assertEqual(row["locator"]["source_layer"], "approved_correction")

    async def test_irrelevant_block_keeps_correction_until_explicit_reset(self):
        response = await self.upload(
            "two.md",
            b"# Heading\n\nOriginal paragraph.\n\nSecond paragraph.\n",
            "two-blocks",
            mime="text/markdown",
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        report = await self.review(path)
        self.assertGreater(len(report["blocks"]), 1)
        block = report["blocks"][-1]
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "text": "Corrected paragraph.",
                        "reason": "Corrected source",
                    }
                ],
                "reason": "Corrected source",
            },
            "edit-kept",
        )
        self.assertEqual(response.status_code, 200, response.text)
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": 2,
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "irrelevant": True,
                        "reason": "Irrelevant appendix",
                    }
                ],
                "reason": "Irrelevant appendix",
            },
            "mark",
        )
        self.assertEqual(response.status_code, 200, response.text)
        hidden = next(
            b
            for b in (await self.review(path))["blocks"]
            if b["block_id"] == block["block_id"]
        )
        self.assertTrue(hidden["irrelevant"])
        self.assertEqual(hidden["text"], "Corrected paragraph.")
        response = await self.command(
            path,
            "save",
            {
                "expected_revision": 3,
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "reset": True,
                        "reason": "Restore original source",
                    }
                ],
                "reason": "Restore original source",
            },
            "reset",
        )
        self.assertEqual(response.status_code, 200, response.text)
        restored = next(
            b
            for b in (await self.review(path))["blocks"]
            if b["block_id"] == block["block_id"]
        )
        self.assertFalse(restored["irrelevant"])
        self.assertEqual(restored["text"], block["machine_text"])

    async def test_delete_while_waiting_review_never_activates_and_purges_content(self):
        path, receipt = await self.captured()
        await self.approved(path)
        docpath = "/v1/documents/" + receipt["document_id"]
        response = await self.client.delete(docpath, headers=self.csrf)
        self.assertEqual(response.status_code, 202, response.text)
        for _ in range(4):
            if not self.worker.once():
                break
        self.assertEqual((await self.client.get(path + "/review")).status_code, 404)
        with self.owner.session() as s:
            for table in (
                "canonical_documents",
                "source_units",
                "review_revisions",
                "review_approvals",
                "review_events",
                "review_chunks",
                "review_index_heads",
            ):
                self.assertEqual(
                    s.one(
                        "SELECT count(*) n FROM " + table + " WHERE tenant=?", (self.a,)
                    )["n"],
                    0,
                    table,
                )
            self.assertTrue(
                s.one("SELECT 1 FROM review_audit WHERE tenant=?", (self.a,))
            )

    async def test_stale_lease_cannot_activate_vectors(self):
        import time
        from unittest.mock import patch

        from app.providers.embeddings import FeatureHash

        path, _ = await self.captured()
        await self.approved(path)

        def expired(values):
            with self.owner.session(write=True) as s:
                s.execute(
                    "UPDATE review_events SET wake_at=? WHERE tenant=?",
                    (time.time() - 1, self.a),
                )
            return FeatureHash(384).embed(values)

        with patch.object(self.worker.embedder, "embed", side_effect=expired):
            self.assertTrue(self.worker.once())
        with self.owner.session() as s:
            self.assertEqual(
                s.one(
                    "SELECT count(*) n FROM review_index_heads WHERE tenant=?",
                    (self.a,),
                )["n"],
                0,
            )
        self.assertTrue(self.worker.once())
        self.assertEqual((await self.review(path))["availability_status"], "ready")

    async def test_approved_event_indexes_corrected_revision_and_machine_is_immutable(
        self,
    ):
        path, receipt = await self.captured()
        before = (await self.client.get(path + "/canonical")).json()
        report = await self.review(path)
        block = report["blocks"][0]["block_id"]
        response = await self.client.patch(
            path + "/review",
            headers={**self.csrf, "Idempotency-Key": "edit"},
            json={
                "expected_revision": 1,
                "changes": [
                    {
                        "block_id": block,
                        "text": "Corrected policy 72 hours.",
                        "reason": "Compared source",
                    }
                ],
                "reason": "Correct extraction",
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual((await self.client.get(path + "/canonical")).json(), before)
        approval = await self.approved(path)
        self.assertTrue(
            self.worker.once(), "a durable approval event should resume indexing"
        )
        status = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(status["availability_status"], "ready", status)
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Corrected policy"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        hit = search.json()["hits"][0]
        self.assertEqual(hit["text"], "Corrected policy 72 hours.")
        self.assertEqual(hit["content_revision"], approval["content_revision"])
        citation = await self.client.get("/v1/citations/" + hit["chunk_id"])
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertEqual(citation.json()["text"], hit["text"])

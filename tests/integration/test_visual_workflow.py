"""Synthetic API/worker/OCR-child/review/index acceptance. Gemini is mocked by default."""

import hashlib
import json
import unittest
from io import BytesIO

import httpx
from pydantic import SecretStr

from app.ingest.txt_worker import TxtWorker
from app.providers.gemini_vision import GeminiVision
from tests.integration.test_image_workflow import ImageWorkflow


class VisualWorkflow(ImageWorkflow):
    async def setup_visual(self, provider=None):
        await self.development()
        from PIL import Image, ImageDraw

        output = BytesIO()
        with Image.new("RGB", (240, 180), "white") as image:
            ImageDraw.Draw(image).ellipse((50, 20, 190, 160), fill="blue")
            image.save(output, format="PNG")
        self.visual_raw = output.getvalue()
        self.vision_calls = []

        def handler(request):
            self.vision_calls.append(request)
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "description": "Blue circle. Incorrect hidden product label WRONG_VISUAL_999.",
                                                "observations": ["Blue on white"],
                                                "uncertainties": [
                                                    "No scale is visible"
                                                ],
                                            }
                                        )
                                    }
                                ]
                            },
                        }
                    ]
                },
            )

        provider = provider or GeminiVision(
            "gemini-test", SecretStr("fake-key"), transport=httpx.MockTransport(handler)
        )
        self.worker = TxtWorker(
            self.worker.db,
            self.store,
            ocr_development=True,
            visual_provider=provider,
            visual_tenants=(self.a,),
        )

    async def visual_flow(self, provider=None):
        await self.setup_visual(provider)
        response = await self.upload(
            "visual.png", self.visual_raw, "visual-upload", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.assertTrue(self.worker.once())
        receipt = response.json()
        path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        state = (await self.client.get("/v1/jobs/" + receipt["job_id"])).json()
        self.assertEqual(canonical.status_code, 200, canonical.text + str(state))
        machine = canonical.json()
        self.assertEqual(
            machine["source_sha256"], hashlib.sha256(self.visual_raw).hexdigest()
        )
        block = next(b for b in machine["blocks"] if b["provenance"]["method"] == "vlm")
        self.assertEqual(block["source_refs"][0]["location"]["frame"], 1)
        self.assertEqual(
            (await self.client.get(path + "/file")).content, self.visual_raw
        )
        self.assertEqual(
            (await self.client.get(path + "/image-frames/1")).status_code, 200
        )
        report = await self.review(path)
        self.assertEqual(report["review_status"], "needs_review")
        self.assertTrue(
            any(
                i["issue_type"] == "visual_description_unverified"
                for i in report["issues"]
            )
        )
        pending = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "Blue circle"}
        )
        self.assertFalse(pending.json()["hits"], pending.text)
        denied = await self.command(
            path,
            "approve",
            {
                "expected_revision": report["content_revision"],
                "policy_token": report["policy_token"],
                "confirmed": True,
                "reason": "Try without reviewing",
            },
            "visual-early-approve",
        )
        self.assertEqual(denied.status_code, 409, denied.text)
        await self.login("it", self.b)
        self.assertEqual((await self.client.get(path + "/review")).status_code, 404)
        await self.login("it")
        edited = await self.command(
            path,
            "save",
            {
                "expected_revision": report["content_revision"],
                "changes": [
                    {
                        "block_id": block["block_id"],
                        "text": "Blue circle on white background. VISUAL_CHECKED_123",
                        "reason": "Synthetic reviewer removed ungrounded claims",
                    }
                ],
                "reason": "Compared with original synthetic image",
            },
            "visual-edit",
        )
        self.assertEqual(edited.status_code, 200, edited.text)
        await self.approved(path, "visual-approved")
        self.assertTrue(self.worker.once())
        await self.login("reader")
        search = await self.client.post(
            "/v1/search", headers=self.csrf, json={"question": "VISUAL_CHECKED_123"}
        )
        self.assertTrue(search.json()["hits"], search.text)
        self.assertNotIn("WRONG_VISUAL_999", search.text)
        citation = await self.client.get(
            "/v1/citations/" + search.json()["hits"][0]["chunk_id"]
        )
        self.assertEqual(citation.status_code, 200, citation.text)
        self.assertIn("VISUAL_CHECKED_123", citation.text)
        self.assertNotIn("WRONG_VISUAL_999", citation.text)
        self.visual_evidence = {
            "canonical": machine,
            "review": report,
            "search": search.json(),
            "citation": citation.json(),
            "scope": "synthetic API reviewer simulation; not human acceptance",
        }

    async def test_visual_to_review_correction_approval_and_citation(self):
        await self.visual_flow()
        self.assertEqual(len(self.vision_calls), 1)

    async def test_other_tenant_never_sends_image(self):
        await self.setup_visual()
        self.worker.visual_tenants = frozenset((self.b,))
        response = await self.upload(
            "denied.png", self.visual_raw, "visual-denied", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        self.assertEqual(self.vision_calls, [])
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)

    async def test_text_image_keeps_ocr_and_visual_sources(self):
        from pathlib import Path

        await self.setup_visual()
        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires existing synthetic OCR fixture")
        response = await self.upload(
            "with-text.png", fixture.read_bytes(), "visual-text", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        path = "/v1/documents/" + response.json()["document_id"] + "/versions/1"
        canonical = await self.client.get(path + "/canonical")
        self.assertEqual(canonical.status_code, 200, canonical.text)
        self.assertEqual(
            {b["provenance"]["method"] for b in canonical.json()["blocks"]},
            {"ocr", "vlm"},
        )
        self.assertEqual(len(self.vision_calls), 1)

    async def test_provider_failure_never_creates_review_or_index(self):
        provider = GeminiVision(
            "gemini-test",
            SecretStr("fake"),
            transport=httpx.MockTransport(lambda _: httpx.Response(429)),
        )
        await self.setup_visual(provider)
        response = await self.upload(
            "rate-limit.png", self.visual_raw, "visual-rate-limit", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        receipt = response.json()
        path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
        self.assertEqual((await self.client.get(path + "/canonical")).status_code, 404)
        with self.owner.session() as session:
            row = session.one(
                "SELECT quarantine FROM doc_versions WHERE tenant=? AND document_id=?",
                (self.a, receipt["document_id"]),
            )
            self.assertEqual(
                self.store.data[(self.store.quarantine, row["quarantine"])],
                self.visual_raw,
            )
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM review_states WHERE tenant=?", (self.a,)
                )["n"],
                0,
            )
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM doc_chunks WHERE tenant=?", (self.a,)
                )["n"],
                0,
            )

    async def test_review_disabled_never_sends_image(self):
        await self.setup_visual()
        response = await self.upload(
            "no-review.png", self.visual_raw, "visual-no-review", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        with self.owner.session(write=True) as session:
            session.execute("DELETE FROM review_tenants WHERE tenant=?", (self.a,))
        self.worker.once()
        self.assertEqual(self.vision_calls, [])

    async def test_review_disabled_during_inference_never_bypasses_approval(self):
        def handler(request):
            with self.owner.session(write=True) as session:
                session.execute("DELETE FROM review_tenants WHERE tenant=?", (self.a,))
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {
                                "parts": [
                                    {
                                        "text": json.dumps(
                                            {
                                                "description": "Blue circle",
                                                "observations": [],
                                                "uncertainties": [],
                                            }
                                        )
                                    }
                                ]
                            },
                        }
                    ]
                },
            )

        provider = GeminiVision(
            "gemini-test", SecretStr("fake"), transport=httpx.MockTransport(handler)
        )
        await self.setup_visual(provider)
        response = await self.upload(
            "review-race.png", self.visual_raw, "visual-review-race", mime="image/png"
        )
        self.assertEqual(response.status_code, 202, response.text)
        self.worker.once()
        job = (await self.client.get("/v1/jobs/" + response.json()["job_id"])).json()
        self.assertEqual(job["error"], "visual_review_required", job)
        with self.owner.session() as session:
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM doc_chunks WHERE tenant=?", (self.a,)
                )["n"],
                0,
            )


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(
        VisualWorkflow(name)
        for name in loader.getTestCaseNames(VisualWorkflow)
        if name in VisualWorkflow.__dict__
    )

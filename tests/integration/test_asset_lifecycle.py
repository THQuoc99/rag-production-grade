"""Purge/retry/orphan invariants using parser stubs, synthetic bytes and the real queue."""

import base64
import hashlib
import json
import time
from unittest.mock import patch

from app.core.errors import ProviderError
from app.db.review import enable, migrate
from app.ingest.document_formats import MIMES, extract
from app.ingest.txt_worker import TxtWorker
from tests.document_fixtures import docx_table
from tests.integration.test_native_text import NativeFixture


class AssetLifecycle(NativeFixture):
    async def test_profile_mismatch_rejects_before_any_storage_deletion(self):
        doc, _, assets = await self.converted_versions()
        job = await self.delete(doc)
        with self.owner.session(write=True) as session:
            session.execute(
                "UPDATE document_assets SET storage_profile_id=? WHERE tenant=? AND asset_id=?",
                ("other-profile", self.a, assets[1]["asset_id"]),
            )
        before = {
            key: hashlib.sha256(value).hexdigest()
            for key, value in self.store.data.items()
        }
        self.assertTrue(self.worker.once())
        self.assertEqual(
            {
                key: hashlib.sha256(value).hexdigest()
                for key, value in self.store.data.items()
            },
            before,
        )
        state = (await self.client.get("/v1/jobs/" + job)).json()
        self.assertEqual(state["state"], "failed")
        with self.owner.session() as session:
            self.assertEqual(
                session.one("SELECT error FROM jobs WHERE job_id=?", (job,))["error"],
                "storage_profile_mismatch",
            )
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM document_assets WHERE tenant=? AND document_id=?",
                    (self.a, doc),
                )["n"],
                2,
            )

    async def asyncSetUp(self):
        await super().asyncSetUp()
        migrate(self.owner)
        enable(self.owner, self.a)

    async def converted_versions(self):
        doc = None
        for revision in (1, 2):
            original = docx_table()
            derived = docx_table()
            parsed = extract("derived.docx", derived)
            parsed["original_format"] = "doc"
            parsed["provenance"].update(
                method="converted", engine="synthetic-parser-stub"
            )
            parsed["conversion"] = {
                "profile": "synthetic-lifecycle-fixture",
                "output_sha256": hashlib.sha256(derived).hexdigest(),
                "output_bytes": len(derived),
                "warnings": ["source_comparison_required"],
            }
            parsed["derived_content_base64"] = base64.b64encode(derived).decode("ascii")
            meta = {
                "title": "Synthetic lifecycle",
                "domain_id": "policy",
                "kind": "policy",
                "groups": [],
                "valid_from": "2026-12-01",
            }
            if doc:
                meta.update(base_revision=1, reason="Synthetic second revision")
            route = (
                "/v1/documents/" + doc + "/versions"
                if doc
                else "/v1/kbs/shared/documents"
            )
            response = await self.client.post(
                route,
                headers={**self.csrf, "Idempotency-Key": "lifecycle-" + str(revision)},
                files={"file": ("source.docx", original, MIMES["docx"])},
                data={"metadata": json.dumps(meta)},
            )
            self.assertEqual(response.status_code, 202, response.text)
            doc = response.json()["document_id"]
            with patch(
                "app.ingest.document_pipeline.parse_isolated", return_value=parsed
            ):
                self.assertTrue(self.worker.once())
            state = (
                await self.client.get("/v1/jobs/" + response.json()["job_id"])
            ).json()
            self.assertEqual(state["processing_status"], "waiting_for_review", state)
        with self.owner.session() as session:
            versions = [
                dict(row)
                for row in session.all(
                    "SELECT * FROM doc_versions WHERE tenant=? AND document_id=? ORDER BY revision",
                    (self.a, doc),
                )
            ]
            assets = [
                dict(row)
                for row in session.all(
                    "SELECT * FROM document_assets WHERE tenant=? AND document_id=? ORDER BY revision",
                    (self.a, doc),
                )
            ]
        self.assertEqual(len(versions), 2)
        self.assertEqual(len(assets), 2)
        return doc, versions, assets

    def assert_removed(self, doc, versions, assets):
        for row in (*versions, *assets):
            self.assertNotIn((row["bucket"], row["object_key"]), set(self.store.data))
        with self.owner.session() as session:
            for table in (
                "doc_versions",
                "document_assets",
                "canonical_documents",
                "review_revisions",
            ):
                self.assertEqual(
                    session.one(
                        "SELECT count(*) n FROM "
                        + table
                        + " WHERE tenant=? AND document_id=?",
                        (self.a, doc),
                    )["n"],
                    0,
                    table,
                )

    async def delete(self, doc):
        response = await self.client.delete("/v1/documents/" + doc, headers=self.csrf)
        self.assertEqual(response.status_code, 202, response.text)
        return response.json()["job_id"]

    async def test_purge_removes_all_revision_assets_and_preserves_other_document(self):
        doc, versions, assets = await self.converted_versions()
        control = await self.upload(
            "control.txt", b"Keep this other document.", "keep-control"
        )
        self.assertEqual(control.status_code, 202, control.text)
        self.assertTrue(self.worker.once())
        control_path = (
            "/v1/documents/" + control.json()["document_id"] + "/versions/1/file"
        )
        job = await self.delete(doc)
        self.assertEqual(
            (
                await self.client.get("/v1/documents/" + doc + "/versions/1/file")
            ).status_code,
            404,
        )
        self.assertTrue(self.worker.once())
        self.assertEqual(
            (await self.client.get("/v1/jobs/" + job)).json()["state"], "ready"
        )
        self.assert_removed(doc, versions, assets)
        self.assertEqual(
            (await self.client.get(control_path)).content, b"Keep this other document."
        )

    async def test_storage_failure_keeps_manifest_and_new_worker_retries_purge(self):
        doc, versions, assets = await self.converted_versions()
        job = await self.delete(doc)
        delete = self.store.delete
        failed = False

        def fail_once(bucket, key):
            nonlocal failed
            if key == assets[1]["object_key"] and not failed:
                failed = True
                raise ProviderError("storage_unavailable", True)
            delete(bucket, key)

        with patch.object(self.store, "delete", side_effect=fail_once):
            self.assertTrue(self.worker.once())
        self.assertTrue(failed)
        state = (await self.client.get("/v1/jobs/" + job)).json()
        self.assertEqual(state["state"], "queued", state)
        with self.owner.session(write=True) as session:
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM document_assets WHERE tenant=? AND document_id=?",
                    (self.a, doc),
                )["n"],
                2,
            )
            self.assertEqual(
                session.one(
                    "SELECT count(*) n FROM doc_versions WHERE tenant=? AND document_id=?",
                    (self.a, doc),
                )["n"],
                2,
            )
            session.execute("UPDATE jobs SET wake_at=0 WHERE job_id=?", (job,))
        replacement = TxtWorker(self.worker.db, self.store)
        self.assertTrue(replacement.once())
        self.assertEqual(
            (await self.client.get("/v1/jobs/" + job)).json()["state"], "ready"
        )
        self.assert_removed(doc, versions, assets)
        self.assertFalse(replacement.once())

    async def test_stale_purge_owner_cannot_delete_objects(self):
        doc, versions, assets = await self.converted_versions()
        await self.delete(doc)
        stale = self.worker.claim()
        self.assertEqual(stale["operation"], "purge")
        with self.owner.session(write=True) as session:
            session.execute(
                "UPDATE jobs SET wake_at=0 WHERE job_id=?", (stale["job_id"],)
            )
        current = self.worker.claim()
        self.assertNotEqual(current["owner"], stale["owner"])
        before = dict(self.store.data)
        self.worker.index(stale)
        self.assertEqual(
            {
                key: hashlib.sha256(value).hexdigest()
                for key, value in self.store.data.items()
            },
            {key: hashlib.sha256(value).hexdigest() for key, value in before.items()},
        )
        self.worker.index(current)
        self.assert_removed(doc, versions, assets)

    async def test_lease_loss_during_quarantine_delete_stops_before_original(self):
        doc, versions, assets = await self.converted_versions()
        await self.delete(doc)
        stale = self.worker.claim()
        real_delete = self.store.delete
        lost = False

        def lose_lease(bucket, key):
            nonlocal lost
            real_delete(bucket, key)
            if bucket == self.store.quarantine and not lost:
                lost = True
                with self.owner.session(write=True) as session:
                    session.execute(
                        "UPDATE jobs SET wake_at=0 WHERE job_id=?", (stale["job_id"],)
                    )

        with patch.object(self.store, "delete", side_effect=lose_lease):
            self.worker.index(stale)
        self.assertTrue(lost)
        for version in versions:
            self.assertIn(
                (version["bucket"], version["object_key"]), set(self.store.data)
            )
        current = self.worker.claim()
        self.worker.index(current)
        self.assert_removed(doc, versions, assets)

    async def test_sweep_recognizes_internal_doc_without_removing_live_or_unrelated(
        self,
    ):
        doc, versions, _ = await self.converted_versions()
        version = versions[0]
        raw = self.store.data[version["bucket"], version["object_key"]]
        stem = (
            self.worker.prefix
            + self.a
            + "/kb/shared/documents/"
            + doc
            + "/revisions/1/"
        )
        live = stem + "1000000000_" + "a" * 32 + ".doc"
        self.store.put(self.store.originals, live, raw)
        self.store.delete(version["bucket"], version["object_key"])
        with self.owner.session(write=True) as session:
            session.execute(
                "UPDATE doc_versions SET object_key=? WHERE tenant=? AND document_id=? AND revision=1",
                (live, self.a, doc),
            )
        orphan = stem + "1000000000_" + "b" * 32 + ".doc"
        staged = (
            self.worker.prefix
            + self.a
            + "/kb/shared/staging/1000000000_job_"
            + "c" * 32
            + ".doc"
        )
        fresh = stem + str(int(time.time())) + "_" + "d" * 32 + ".doc"
        unrelated = self.worker.prefix + "unrelated/1000000000_saved.doc"
        for bucket, key in (
            (self.store.originals, orphan),
            (self.store.quarantine, staged),
            (self.store.originals, fresh),
            (self.store.originals, unrelated),
        ):
            self.store.put(bucket, key, b"synthetic orphan marker")
        self.worker.sweep()
        self.assertNotIn((self.store.originals, orphan), set(self.store.data))
        self.assertNotIn((self.store.quarantine, staged), set(self.store.data))
        for key in (live, fresh, unrelated):
            self.assertIn((self.store.originals, key), set(self.store.data))

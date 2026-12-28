"""Lease-fenced TXT ingestion. Uses the SQL queue loop from API 1.0 in a separate DB."""

import os
import re
import time
from threading import Event

from app.core.errors import Problem, ProviderError
from app.core.text import normalize
from app.db.database import encode_vector
from app.db.ingestion import check, storage_prefix
from app.db.knowledge import database
from app.ingest.chunking import split_pages
from app.ingest.objects import ObjectStore, verify
from app.ingest.txt import today, validate_text
from app.ingest.worker import Worker
from app.providers.embeddings import FeatureHash, unit

SCOPE = "tenant=? AND kb_id=? AND document_id=?"
VERSION = SCOPE + " AND revision=?"


def ids(job):
    return job["tenant"], job["kb_id"], job["document_id"], job["revision"]


class TxtWorker(Worker):
    def __init__(
        self,
        db,
        store: ObjectStore,
        *,
        ocr_development=False,
        ocr_profile="latin",
        visual_provider=None,
        visual_tenants=(),
        approved_runtime=None,
        approved_tenants=(),
        chunk_policy=None,
    ):
        from app.core.errors import Problem
        from app.ingest.ocr_profile import validate

        validate(ocr_profile)
        if ocr_profile != "latin" and not ocr_development:
            raise Problem(503, "ocr_profile_requires_development")
        self.ocr_profile = ocr_profile
        if visual_provider is not None and (not ocr_development or not visual_tenants):
            raise Problem(503, "visual_explicit_development_scope_required")
        self.visual_provider = visual_provider
        self.visual_tenants = frozenset(visual_tenants)
        if approved_runtime is not None and not approved_tenants:
            raise Problem(503, "approved_runtime_scope_required")
        self.approved_runtime = approved_runtime
        self.approved_tenants = frozenset(approved_tenants)
        self.chunk_policy = chunk_policy
        check(db, worker=True)
        super().__init__(db, FeatureHash(384))
        self.store = store
        self.ocr_development = ocr_development
        with db.session() as s:
            self.prefix = storage_prefix(s, store)
        self.next_sweep = time.monotonic() + 60

    def once(self):
        if time.monotonic() >= self.next_sweep:
            self.next_sweep = time.monotonic() + 600
            self.sweep()
        from app.review.indexing import once as review_once

        if review_once(self):
            return True
        return super().once()

    def claim(self):
        from app.db.review import installed

        with self.db.session(write=True) as s:
            if installed(s):
                from uuid import uuid4

                now = time.time()
                lock = " FOR UPDATE OF j SKIP LOCKED" if s.pg else ""
                row = s.one(
                    """SELECT j.* FROM jobs j WHERE state IN ('queued','running') AND wake_at<=?
                    AND (operation='purge' OR NOT EXISTS(SELECT 1 FROM review_states r
                      WHERE (r.tenant,r.kb_id,r.document_id,r.revision)=(j.tenant,j.kb_id,j.document_id,j.revision)))
                    ORDER BY wake_at,job_id LIMIT 1"""
                    + lock,
                    (now,),
                )
                if not row:
                    return None
                job = dict(row)
                job["owner"] = uuid4().hex
                job["attempts"] += 1
                s.execute(
                    "UPDATE jobs SET owner=?,state='running',attempts=?,wake_at=? WHERE job_id=?",
                    (
                        job["owner"],
                        job["attempts"],
                        now + self.cfg.lease_seconds,
                        job["job_id"],
                    ),
                )
                return job
        return super().claim()

    def sweep(self):
        """Reconcile only generated objects on a dedicated storage profile, after a grace period."""
        for bucket in (self.store.quarantine, self.store.originals):
            stage = bucket == self.store.quarantine
            paths = (
                [
                    r"staging/(\d{10})_job_[0-9a-f]{32}\.(?:txt|md|pdf|docx|doc|png|jpe?g|tiff?|webp)"
                ]
                if stage
                else [
                    r"documents/doc_[0-9a-f]{32}/revisions/[1-9]\d*/(\d{10})_[0-9a-f]{32}\.(?:txt|md|pdf|docx|doc|png|jpe?g|tiff?|webp)",
                    r"documents/doc_[0-9a-f]{32}/revisions/[1-9]\d*/derived/(\d{10})_[0-9a-f]{32}_[0-9a-f]{32}\.docx",
                ]
            )
            patterns = [
                re.compile(re.escape(self.prefix) + r"[^/]+/kb/[^/]+/" + path)
                for path in paths
            ]
            for key in self.store.keys(bucket, self.prefix):
                match = next(
                    (
                        pattern.fullmatch(key)
                        for pattern in patterns
                        if pattern.fullmatch(key)
                    ),
                    None,
                )
                if not match or int(match[1]) > time.time() - 86400:
                    continue
                with self.db.session() as s:
                    if stage:
                        from app.db.orchestration import installed as orch_installed

                        checkpoint_keep = (
                            " OR EXISTS (SELECT 1 FROM job_page_checkpoints p WHERE p.job_id=j.job_id)"
                            if orch_installed(s)
                            else ""
                        )
                        keep = s.one(
                            f"""SELECT 1 FROM doc_versions v JOIN jobs j
                            USING(tenant,kb_id,document_id,revision)
                            WHERE v.quarantine=? AND (j.state IN ('running','queued')
                            OR (j.state='failed' AND (substr(j.error,1,7)='gemini_'
                            OR substr(j.error,1,7)='visual_' OR j.error='external_vision_not_allowed'
                            OR j.error='cancelled_by_user'{checkpoint_keep})))""",
                            (key,),
                        )
                    else:
                        keep = s.one(
                            "SELECT 1 FROM doc_versions WHERE object_key=?", (key,)
                        )
                        from app.db.document_formats import installed

                        if not keep and installed(s):
                            keep = s.one(
                                "SELECT 1 FROM document_assets WHERE object_key=?",
                                (key,),
                            )
                if not keep:
                    self.store.delete(bucket, key)

    def renew(self, job):
        from app.ingest.orchestration import is_cancelled

        with self.db.session(write=True) as s:
            if is_cancelled(s, job["job_id"]):
                return False
            now = time.time()
            return bool(
                s.execute(
                    """UPDATE jobs SET wake_at=?
                WHERE job_id=? AND owner=? AND state='running' AND wake_at>?""",
                    (now + self.cfg.lease_seconds, job["job_id"], job["owner"], now),
                ).rowcount
            )

    @staticmethod
    def _current(s, job):
        from app.ingest.orchestration import is_cancelled

        if is_cancelled(s, job["job_id"]):
            return False
        row = s.one("SELECT deleted FROM doc_heads WHERE " + VERSION + s.lock, ids(job))
        if not row or bool(row["deleted"]) != (job["operation"] == "purge"):
            return False
        lease = s.one(
            """SELECT wake_at FROM jobs WHERE job_id=? AND owner=? AND state='running'"""
            + s.lock,
            (job["job_id"], job["owner"]),
        )
        return lease and lease["wake_at"] > time.time()

    def fail(self, job, error, retry):
        from app.ingest.orchestration import is_cancelled

        with self.db.session(write=True) as s:
            cancelled = is_cancelled(s, job["job_id"])
            if not cancelled and not self._current(s, job):
                return
            if cancelled:
                error = "cancelled_by_user"
                again = False
            else:
                again = retry and job["attempts"] < self.cfg.attempts
            s.execute(
                "UPDATE jobs SET state=?,error=?,owner=NULL,wake_at=? WHERE job_id=?",
                (
                    "queued" if again else "failed",
                    error,
                    time.time() + 2 ** job["attempts"],
                    job["job_id"],
                ),
            )
            from app.db.orchestration import installed as orch_installed

            has_checkpoints = False
            if orch_installed(s):
                s.execute(
                    "UPDATE job_checkpoints SET stage=?, updated_at=? WHERE job_id=?",
                    ("cancelled" if cancelled else ("queued" if again else "failed"), time.time(), job["job_id"]),
                )
                has_checkpoints = bool(
                    s.one(
                        "SELECT 1 FROM job_page_checkpoints WHERE job_id=?",
                        (job["job_id"],),
                    )
                )
            version = s.one(
                "SELECT quarantine FROM doc_versions WHERE " + VERSION, ids(job)
            )
        keep_visual = (
            error.startswith(("gemini_", "visual_"))
            or error == "external_vision_not_allowed"
            or error == "cancelled_by_user"
            or has_checkpoints
        )
        if not again and version and job["operation"] == "index" and not keep_visual:
            self._discard(self.store.quarantine, version["quarantine"])

    def _discard(self, bucket, key):
        try:
            self.store.delete(bucket, key)
        except ProviderError:
            pass  # sweep retries after the grace period

    def _purge(self, job):
        from app.db.document_formats import installed

        with self.db.session() as s:
            rows = s.all("SELECT * FROM doc_versions WHERE " + SCOPE, ids(job)[:3])
            assets = (
                s.all("SELECT * FROM document_assets WHERE " + SCOPE, ids(job)[:3])
                if installed(s)
                else []
            )
        # Validate the complete document manifest before deleting any object.
        for row in (*rows, *assets):
            if (
                row["storage_profile_id"] != self.store.profile
                or row["bucket"] != self.store.originals
            ):
                raise ProviderError("storage_profile_mismatch", False)
        for asset in assets:
            if not self.renew(job):
                return
            self.store.delete(asset["bucket"], asset["object_key"])
        for row in rows:
            if not self.renew(job):
                return
            self.store.delete(self.store.quarantine, row["quarantine"])
            if row["object_key"]:
                if not self.renew(job):
                    return
                self.store.delete(self.store.originals, row["object_key"])
        with self.db.session(write=True) as s:
            if self._current(s, job):
                if installed(s):
                    s.execute("DELETE FROM vector_reuse WHERE " + SCOPE, ids(job)[:3])
                s.execute("DELETE FROM doc_versions WHERE " + SCOPE, ids(job)[:3])
                self._finish(s, job)

    @staticmethod
    def _finish(s, job):
        from app.ingest.orchestration import is_cancelled

        if is_cancelled(s, job["job_id"]):
            raise Problem(409, "cancelled_by_user")
        changed = s.execute(
            """UPDATE jobs SET state='ready',owner=NULL,error=NULL
            WHERE job_id=? AND owner=? AND state='running' AND wake_at>?""",
            (job["job_id"], job["owner"], time.time()),
        )
        if not changed.rowcount:
            raise Problem(409, "lost_lease")
        from app.db.orchestration import installed as orch_installed

        if orch_installed(s):
            s.execute(
                "UPDATE job_checkpoints SET stage='ready', updated_at=? WHERE job_id=?",
                (time.time(), job["job_id"]),
            )

    def index(self, job):
        if job["operation"] == "purge":
            return self._purge(job)
        from app.db.document_formats import installed

        with self.db.session() as s:
            structured = installed(s)
        if structured:
            from app.ingest.document_pipeline import DocumentPipeline

            return DocumentPipeline(self).index(job)
        tenant, kb, doc, rev = ids(job)
        with self.db.session() as s:
            v = s.one("SELECT * FROM doc_versions WHERE " + VERSION, ids(job))
        if not v or not self.renew(job):
            return
        raw = verify(self.store, self.store.quarantine, v["quarantine"], v)
        text = validate_text(raw)
        parts = split_pages([text], f"{tenant}/{kb}/{doc}/{rev}", 1150, 0)
        values = []
        for i in range(0, len(parts), 32):
            if not self.renew(job):
                return
            batch = parts[i : i + 32]
            vectors = self.embedder.embed([p.text for p in batch])
            for p, vector in zip(batch, vectors, strict=True):
                if text[p.start : p.end] != p.text:
                    raise Problem(422, "invalid_offsets")
                values.append(
                    (
                        *ids(job),
                        len(values),
                        p.chunk_id,
                        p.start,
                        p.end,
                        p.text,
                        normalize(p.text),
                        "hash-384-v1",
                        encode_vector(unit(vector, 384), self.db.pg),
                    )
                )
        if not self.renew(job):
            return
        key = (
            f"{self.prefix}{tenant}/kb/{kb}/documents/{doc}/revisions/{rev}/"
            f"{int(time.time())}_{job['owner']}.txt"
        )
        self.store.put(self.store.originals, key, raw)
        try:
            verify(self.store, self.store.originals, key, v)
            ready = self._promote(job, v, key, values)
        except Problem:
            self._discard(self.store.originals, key)
            raise
        if ready:
            self._discard(self.store.quarantine, v["quarantine"])
        else:
            self._discard(self.store.originals, key)

    def _promote(self, job, v, key, values):
        with self.db.session(write=True) as s:
            if not self._current(s, job):
                return False
            prev = s.one(
                "SELECT valid_from FROM doc_versions WHERE "
                + SCOPE
                + " AND object_key IS NOT NULL ORDER BY revision DESC LIMIT 1",
                ids(job)[:3],
            )
            if prev and (
                prev["valid_from"] > today() or v["valid_from"] < prev["valid_from"]
            ):
                raise Problem(409, "schedule_conflict")
            s.execute(
                "UPDATE doc_versions SET valid_to=? WHERE "
                + SCOPE
                + " AND object_key IS NOT NULL AND (valid_to IS NULL OR valid_to>?)",
                (v["valid_from"], *ids(job)[:3], v["valid_from"]),
            )
            cast = "CAST(? AS vector)" if s.pg else "?"
            sql = f"INSERT INTO doc_chunks VALUES (?,?,?,?,?,?,?,?,?,?,?,{cast})"
            with_cursor = s.conn.cursor()
            try:
                with_cursor.executemany(sql.replace("?", "%s") if s.pg else sql, values)
            finally:
                with_cursor.close()
            s.execute(
                "UPDATE doc_versions SET object_key=? WHERE " + VERSION,
                (key, *ids(job)),
            )
            self._finish(s, job)
            return True


if __name__ == "__main__":
    import argparse

    from app.ingest.s3 import configured_store

    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    options = parser.parse_args()
    worker = TxtWorker(database(os.environ["DOCUMENTS_DATABASE"]), configured_store())
    if options.once:
        worker.once()
    else:
        worker.run(Event())

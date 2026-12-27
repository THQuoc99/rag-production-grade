"""Durable SQL queue with leases, bounded retry and stale-writer fencing."""
import json
import logging
from threading import Event
import time
from uuid import uuid4

from app.core.errors import Problem, ProviderError
from app.core.text import normalize
from app.core.types import Metadata
from app.db.database import Database, Session, encode_vector
from app.ingest.chunking import anchor_edges, split_pages
from app.ingest.context import contextualize
from app.providers.embeddings import Embedder, unit

logger = logging.getLogger("rag.worker")


class Worker:
    def __init__(self, db: Database, embedder: Embedder, segmenter=None, extractor=None):
        self.extractor = extractor
        self.segmenter = segmenter or split_pages
        self.db, self.embedder = db, embedder
        self.cfg = db.cfg

    def claim(self):
        now = time.time()
        with self.db.session(write=True) as s:
            lock = " FOR UPDATE SKIP LOCKED" if s.pg else ""
            row = s.one("""SELECT * FROM jobs WHERE state IN ('queued','running') AND wake_at<=?
                           ORDER BY wake_at,job_id LIMIT 1""" + lock, (now,))
            if not row:
                return None
            job = dict(row)
            job["owner"] = uuid4().hex
            job["attempts"] += 1
            s.execute("""UPDATE jobs SET owner=?,state='running',attempts=?,wake_at=?
                         WHERE job_id=?""", (job["owner"], job["attempts"],
                                              now + self.cfg.lease_seconds, job["job_id"]))
            return job

    def renew(self, job) -> bool:
        with self.db.session(write=True) as s:
            return bool(s.execute("""UPDATE jobs SET wake_at=?
                WHERE job_id=? AND owner=? AND state='running'""", (
                time.time() + self.cfg.lease_seconds, job["job_id"], job["owner"])).rowcount)

    @staticmethod
    def _current(s: Session, job) -> bool:
        # Writer lock order is always documents then jobs.
        head = s.one("""SELECT revision,state FROM documents
                       WHERE tenant=? AND document_id=?""" + s.lock, (job["tenant"], job["document_id"]))
        return bool(head and head["state"] == "queued" and head["revision"] == job["revision"] and
                    s.one("SELECT 1 FROM jobs WHERE job_id=? AND owner=? AND state='running'" + s.lock,
                          (job["job_id"], job["owner"])))

    def index(self, job):
        cfg = self.cfg
        payload = json.loads(job["payload"])
        meta = Metadata.model_validate(payload["meta"])
        ids = (job["tenant"], job["document_id"], job["revision"])
        key = "/".join(map(str, ids))
        parts = self.segmenter(payload["pages"], key, cfg.chunk_chars, cfg.overlap)
        if not parts or len(parts) > 3000 or any(len(part.text) > cfg.chunk_chars for part in parts):
            raise Problem(422, "invalid_chunks")
        enriched = contextualize(meta.title, payload["pages"], parts)
        edges = set(anchor_edges(meta.facts, parts))
        if self.extractor:
            for part in parts:
                if not self.renew(job):
                    return
                edges.update(anchor_edges(self.extractor.extract(part), [part]))
        encoded = []
        for i in range(0, len(parts), 16):
            if not self.renew(job):
                return
            batch = parts[i:i+16]
            vectors = self.embedder.embed(enriched[i:i+16])
            if len(vectors) != len(batch):
                raise ProviderError("embedding_count", False)
            encoded.extend(encode_vector(unit(v, cfg.dimensions), self.db.pg) for v in vectors)
        with self.db.session(write=True) as s:
            if not self._current(s, job):
                return
            cast = "CAST(? AS vector)" if s.pg else "?"
            for p, v, text in zip(parts, encoded, enriched, strict=True):
                s.execute(f"""INSERT INTO chunks(chunk_id,tenant,document_id,revision,page,
                             start_pos,end_pos,body,terms,embedding)
                             VALUES(?,?,?,?,?,?,?,?,?,{cast})""",
                          (p.chunk_id, *ids, p.page, p.start, p.end, p.text,
                           normalize(text), v))
            for edge in edges:
                s.execute("INSERT INTO edges VALUES(?,?,?,?)", edge)
            s.execute("""UPDATE documents SET state='ready',updated=?
                         WHERE tenant=? AND document_id=?""", (time.time(), *ids[:2]))
            s.execute("""UPDATE jobs SET state='ready',owner=NULL,payload=NULL,error=NULL
                         WHERE job_id=?""", (job["job_id"],))

    def fail(self, job, error: str, retry: bool):
        with self.db.session(write=True) as s:
            if not self._current(s, job):
                return
            if retry and job["attempts"] < self.cfg.attempts:
                due = time.time() + 2 ** job["attempts"]
                s.execute("""UPDATE jobs SET state='queued',wake_at=?,owner=NULL,error=?
                             WHERE job_id=?""", (due, error, job["job_id"]))
            else:
                s.execute("""UPDATE jobs SET state='failed',owner=NULL,payload=NULL,error=?
                             WHERE job_id=?""", (error, job["job_id"]))
                s.execute("""UPDATE documents SET state='failed',updated=?
                             WHERE tenant=? AND document_id=?""", (time.time(),job["tenant"],job["document_id"]))

    def once(self) -> bool:
        job = self.claim()
        if not job:
            return False
        try:
            if job["attempts"] > self.cfg.attempts:
                self.fail(job, "lease_expired", False)
            else:
                self.index(job)
        except Problem as exc:
            self.fail(job, exc.code, isinstance(exc, ProviderError) and exc.retryable)
        except Exception as exc:
            logger.error("index_failed job=%s type=%s", job["job_id"], type(exc).__name__)
            self.fail(job, "index_failed", True)
        return True

    def run(self, stop: Event):
        while not stop.is_set():
            try:
                if not self.once():
                    stop.wait(0.45)
            except Exception as exc:
                logger.error("worker_loop_error type=%s", type(exc).__name__)
                stop.wait(2)

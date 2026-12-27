"""Composition root shared by HTTP, worker, evaluation and integration tests."""
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Event, Thread

import httpx

from app.chat.memory import Chat
from app.core.config import Settings
from app.db.database import Database
from app.ingest.worker import Worker
from app.observability.runtime import RateLimit
from app.plugins.ports import Plugins
from app.providers.embeddings import FeatureHash
from app.providers.models import Extract, RemoteModels
from app.retrieval.rank import Reranker
from app.services.rag import RagService


@dataclass
class Runtime:
    db: Database
    rag: RagService
    worker: Worker
    chat: Chat
    quota: RateLimit


@contextmanager
def resources(cfg: Settings, *, start_worker=False, transport=None, plugins=Plugins()):
    db = Database(cfg)
    db.check()
    with httpx.Client(timeout=httpx.Timeout(cfg.timeout, connect=5), trust_env=False,
                      follow_redirects=False, transport=transport) as http:
        remote = RemoteModels(cfg, http)
        encoder = FeatureHash(cfg.dimensions) if cfg.embedder == "hash" else remote
        generator = Extract() if cfg.generator == "extract" else remote
        service = RagService(db, encoder, generator, Reranker(cfg), plugins)
        worker = Worker(db, encoder, plugins.segmenter, plugins.entity_extractor)
        stop = Event()
        thread = Thread(target=worker.run, args=(stop,), name="index-worker", daemon=True)
        if start_worker:
            thread.start()
        try:
            yield Runtime(db, service, worker, Chat(db, service), RateLimit(cfg.max_requests))
        finally:
            stop.set()
            if start_worker:
                thread.join(timeout=cfg.timeout + 5)

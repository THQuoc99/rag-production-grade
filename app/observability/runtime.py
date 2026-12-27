"""No prompt, key, source text or user-supplied path is logged."""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
import json
import logging
from threading import Lock
import time
from uuid import uuid4

from app.core.errors import Problem

request_id = ContextVar("request_id", default="background")
logger = logging.getLogger("rag")


@contextmanager
def span(name: str):
    start = time.perf_counter()
    ok = False
    try:
        yield
        ok = True
    finally:
        logger.info(json.dumps({"request_id": request_id.get(), "stage": name, "ok": ok,
                                "duration_ms": round((time.perf_counter() - start) * 1000, 2)}))


class RateLimit:
    """Single-process, fixed-minute quota. Use a shared gateway with multiple replicas."""
    def __init__(self, maximum: int):
        self.maximum = maximum
        self._minute = -1
        self._counts = Counter()
        self._lock = Lock()

    def take(self, key: str):
        with self._lock:
            minute = int(time.monotonic() // 60)
            if self._minute != minute:
                self._counts.clear()
                self._minute = minute
            self._counts[key] += 1
            if self._counts[key] > self.maximum:
                raise Problem(429, "rate_limited")


class TraceMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        rid = uuid4().hex
        token = request_id.set(rid)
        code = 500
        start = time.perf_counter()

        async def transmit(message):
            nonlocal code
            if message["type"] == "http.response.start":
                code = message["status"]
                message.setdefault("headers", []).extend([
                    (b"x-request-id", rid.encode()), (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff")])
            await send(message)

        try:
            await self.app(scope, receive, transmit)
        finally:
            path = getattr(scope.get("route"), "path", "unmatched")
            logger.info(json.dumps({"request_id": rid, "route": path, "status": code,
                                    "ms": round((time.perf_counter() - start)*1000, 1)}))
            request_id.reset(token)

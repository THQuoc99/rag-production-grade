"""Explicit synthetic text embedding runtime. Existing Documents profiles stay unchanged."""

import hashlib
from contextlib import contextmanager
from contextvars import ContextVar
from threading import RLock

from app.core.errors import Problem
from app.providers.embeddings import unit
from app.providers.gemini_api import GeminiAPI


class GeminiEmbedding:
    model = "gemini-embedding-2"
    dimensions = 768
    max_tokens = 8192
    batch_tokens = 8192
    profile = "gemini-embedding-2/version-2/768/search-prefix-v1/countTokens-v1"

    def __init__(
        self, key, *, keys=None, allow_external=False, transport=None, max_calls=256
    ):
        if allow_external is not True:
            raise Problem(403, "external_embedding_not_allowed")
        if type(max_calls) is not int or not 1 <= max_calls <= 4096:
            raise Problem(503, "embedding_call_budget_invalid")
        self.api = GeminiAPI(self.model, key, keys=keys, transport=transport)
        self._counts = {}
        self.calls = 0
        self.max_calls = max_calls
        self._guard = ContextVar("embedding_guard", default=None)
        self._operation_calls = ContextVar("embedding_operation_calls", default=None)
        self._client = ContextVar("embedding_client", default=None)
        self._lock = RLock()
        self._verified_model = False

    @contextmanager
    def operation(self, guard=None):
        token = self._guard.set(guard)
        budget = self._operation_calls.set([0])
        with self.api.client() as client:
            connection = self._client.set(client)
            try:
                yield
            finally:
                self._client.reset(connection)
                self._operation_calls.reset(budget)
                self._guard.reset(token)

    @staticmethod
    def document_input(title, path, content):
        return (
            f"title: {title or 'none'} | text: "
            + (" > ".join(path) + "\n" if path else "")
            + content
        )

    @staticmethod
    def query_input(query):
        return "task: search result | query: " + query

    def _request(self, action, body):
        if action != "getModel" and not self._verified_model:
            metadata = self._request("getModel", None)
            if (
                metadata.get("name") != "models/" + self.model
                or metadata.get("version") != "2"
                or metadata.get("inputTokenLimit") != self.max_tokens
            ):
                raise Problem(503, "embedding_model_contract_changed")
            self._verified_model = True
        with self._lock:
            guard = self._guard.get()
            if guard is not None and not guard():
                raise Problem(409, "lost_lease")
            budget = self._operation_calls.get()
            used = budget[0] if budget is not None else self.calls
            if used >= self.max_calls:
                raise Problem(429, "embedding_call_budget_exceeded")
            if budget is not None:
                budget[0] += 1
            self.calls += 1
            data = self.api.request_json(action, body, client=self._client.get())
        if not isinstance(data, dict):
            raise Problem(422, "embedding_invalid_response")
        return data

    def count(self, text):
        if (
            not isinstance(text, str)
            or not text
            or len(text.encode("utf-8")) > 1_000_000
        ):
            raise Problem(422, "embedding_text_limit")
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        cached = self._counts.get(digest)
        if cached is not None:
            return cached
        else:
            data = self._request(
                "countTokens", {"contents": [{"parts": [{"text": text}]}]}
            )
            count = data.get("totalTokens")
            if type(count) is not int or count < 0:
                raise Problem(422, "embedding_token_count_invalid")
            if len(self._counts) >= 512:
                self._counts.clear()
            self._counts[digest] = count
        return count

    def embed(self, texts):
        if not isinstance(texts, list) or not 1 <= len(texts) <= 32:
            raise Problem(422, "embedding_batch_limit")
        counts = [self.count(text) for text in texts]
        if (
            any(count > self.max_tokens for count in counts)
            or sum(counts) > self.batch_tokens
        ):
            raise Problem(422, "embedding_token_limit")
        data = self._request(
            "batchEmbedContents",
            {
                "requests": [
                    {
                        "model": "models/" + self.model,
                        "content": {"parts": [{"text": text}]},
                        "outputDimensionality": self.dimensions,
                    }
                    for text in texts
                ]
            },
        )
        try:
            # Provider-side usage must match our model-specific preflight. No silent truncation.
            used = data["usageMetadata"]["promptTokenCount"]
            items = data["embeddings"]
            if type(used) is not int or used != sum(counts) or len(items) != len(texts):
                raise ValueError
            return [unit(item["values"], self.dimensions) for item in items]
        except (KeyError, TypeError, ValueError):
            raise Problem(422, "embedding_invalid_or_truncated_output") from None

    def embed_query(self, query):
        return self.embed([self.query_input(query)])[0]

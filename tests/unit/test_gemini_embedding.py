"""REST/token accounting tests use MockTransport only."""

import json
import unittest

import httpx
from pydantic import SecretStr

from app.core.errors import Problem
from app.providers.gemini_embedding import GeminiEmbedding


class GeminiEmbeddingTests(unittest.TestCase):
    def runtime(self, handler, **kwargs):
        def route(request):
            if request.method == "GET":
                return httpx.Response(
                    200,
                    json={
                        "name": "models/gemini-embedding-2",
                        "version": "2",
                        "inputTokenLimit": 8192,
                    },
                )
            return handler(request)

        return GeminiEmbedding(
            SecretStr("fake-key"),
            allow_external=True,
            transport=httpx.MockTransport(route),
            **kwargs,
        )

    def test_model_counter_batch_vectors_and_usage_match(self):
        calls = []

        def handler(request):
            calls.append(request)
            body = json.loads(request.content)
            self.assertEqual(request.headers["x-goog-api-key"], "fake-key")
            if request.url.path.endswith(":countTokens"):
                return httpx.Response(200, json={"totalTokens": 5})
            self.assertEqual(len(body["requests"]), 2)
            self.assertTrue(all("taskType" not in item for item in body["requests"]))
            return httpx.Response(
                200,
                json={
                    "embeddings": [{"values": [1.0] + [0.0] * 767}] * 2,
                    "usageMetadata": {"promptTokenCount": 10},
                },
            )

        runtime = self.runtime(handler)
        texts = [
            runtime.document_input("Title", ["Section"], value)
            for value in ("Alpha", "Beta")
        ]
        vectors = runtime.embed(texts)
        self.assertEqual([len(value) for value in vectors], [768, 768])
        self.assertEqual(len(calls), 3)
        self.assertEqual(runtime.count(texts[0]), 5)
        self.assertEqual(len(calls), 3, "counter cache avoids another remote request")
        self.assertTrue(
            runtime.query_input("Alpha").startswith("task: search result | query: ")
        )

    def test_budget_stops_before_embedding_or_infinite_calls(self):
        calls = []

        def handler(request):
            calls.append(request)
            return httpx.Response(200, json={"totalTokens": 8193})

        runtime = self.runtime(handler)
        with self.assertRaises(Problem) as caught:
            runtime.embed(["Synthetic"])
        self.assertEqual(caught.exception.code, "embedding_token_limit")
        self.assertEqual(len(calls), 1)
        runtime = self.runtime(handler, max_calls=2)
        runtime.count("First")
        with self.assertRaises(Problem) as caught:
            runtime.count("Second")
        self.assertEqual(caught.exception.code, "embedding_call_budget_exceeded")

    def test_truncated_missing_usage_invalid_dimensions_and_nan_rejected(self):
        for payload in (
            {"embeddings": [], "usageMetadata": {"promptTokenCount": 5}},
            {"embeddings": [{"values": [1.0] * 768}]},
            {
                "embeddings": [{"values": [1.0] * 768}],
                "usageMetadata": {"promptTokenCount": 4},
            },
            {
                "embeddings": [{"values": [1.0] * 3}],
                "usageMetadata": {"promptTokenCount": 5},
            },
            {
                "embeddings": [{"values": [float("nan")] * 768}],
                "usageMetadata": {"promptTokenCount": 5},
            },
        ):

            def handler(request, payload=payload):
                return (
                    httpx.Response(200, json={"totalTokens": 5})
                    if request.url.path.endswith(":countTokens")
                    else httpx.Response(200, content=json.dumps(payload).encode())
                )

            with self.subTest(fields=list(payload)), self.assertRaises(Problem):
                self.runtime(handler).embed(["Synthetic"])

    def test_changed_provider_model_and_lost_lease_stop_before_embedding(self):
        runtime = GeminiEmbedding(
            SecretStr("fake"),
            allow_external=True,
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    200,
                    json={
                        "name": "models/gemini-embedding-2",
                        "version": "3",
                        "inputTokenLimit": 8192,
                    },
                )
            ),
        )
        with self.assertRaises(Problem) as caught:
            runtime.count("Synthetic")
        self.assertEqual(caught.exception.code, "embedding_model_contract_changed")
        calls = []
        runtime = self.runtime(lambda request: calls.append(request))
        with self.assertRaises(Problem) as caught, runtime.operation(lambda: False):
            runtime.embed(["Synthetic"])
        self.assertEqual(caught.exception.code, "lost_lease")
        self.assertEqual(calls, [])

    def test_no_consent_or_bad_token_count_is_rejected(self):
        with self.assertRaises(Problem):
            GeminiEmbedding(SecretStr("fake-key"))
        for count in (True, -1, "19", None):
            with self.subTest(count=count), self.assertRaises(Problem):
                self.runtime(
                    lambda request, count=count: httpx.Response(
                        200, json={"totalTokens": count}
                    )
                ).count("Synthetic")

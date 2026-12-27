import json
import unittest
from unittest.mock import patch

import httpx

from app.core.config import Settings
from app.core.errors import ProviderError
from app.core.types import Hit, Candidate
from app.providers.models import RemoteModels
from app.retrieval.rank import Reranker


def sample(key="c1"):
    return Hit(chunk_id=key, document_id="a",revision=1,title="Áo",page=1,start=0,end=4,
               text="Áo A",channels=[])


class Contracts(unittest.TestCase):
    def provider(self, name, handler):
        config = Settings(_env_file=None, embedder=name, generator=name, dimensions=32,
                          embed_url="https://embed.invalid",chat_url="https://chat.invalid",
                          embed_key="one",chat_key="two")
        client = self.enterContext(httpx.Client(transport=httpx.MockTransport(handler)))
        return RemoteModels(config, client)

    def test_ollama_payload(self):
        def respond(req):
            body = json.loads(req.content)
            if req.url.path == "/api/embed":
                self.assertFalse(body["truncate"])
                return httpx.Response(200,json={"embeddings":[[1]*32]})
            self.assertEqual(req.url.path, "/api/chat")
            self.assertFalse(body["stream"])
            self.assertIn("claims",body["format"]["properties"])
            return httpx.Response(200,json={"message":{"content":'{"claims":[]}'}})
        models = self.provider("ollama",respond)
        self.assertEqual(len(models.embed(["a"])[0]),32)
        self.assertEqual(models.generate("abc",[sample()]).claims,[])

    def test_compatible_order_and_auth(self):
        def respond(req):
            if req.url.path == "/embeddings":
                self.assertEqual(req.headers["authorization"],"Bearer one")
                return httpx.Response(200,json={"data":[{"index":1,"embedding":[-1]*32},
                                                      {"index":0,"embedding":[1]*32}]})
            self.assertEqual(req.url.path,"/chat/completions")
            self.assertEqual(req.headers["authorization"],"Bearer two")
            return httpx.Response(200,json={"choices":[{"message":{"content":'{"claims":[]}'}}]})
        models = self.provider("openai",respond)
        self.assertGreater(models.embed(["a","b"])[0][0],0)
        self.assertFalse(models.generate("question",[sample()]).claims)

    def test_reject_corrupt_embedding(self):
        for vector in ([0]*32,[1,2],["a"]*32):
            models = self.provider("ollama",lambda req:httpx.Response(200,json={"embeddings":[vector]}))
            with self.assertRaises(ProviderError):
                models.embed(["a"])

    def test_rate_limit_retryable(self):
        models = self.provider("ollama",lambda req:httpx.Response(429))
        with self.assertRaises(ProviderError) as ctx:
            models.embed(["a"])
        self.assertTrue(ctx.exception.retryable)

    def test_bad_json(self):
        models = self.provider("ollama",lambda req:httpx.Response(200,json={"message":{"content":"?"}}))
        with self.assertRaises(ProviderError):
            models.generate("q",[sample()])

    def test_cross_encoder_order_and_size(self):
        rerank = Reranker(Settings(_env_file=None,reranker="cross_encoder"))
        items = [Candidate(sample("x")),Candidate(sample("y"))]
        with patch.object(rerank,"_predict",return_value=[0.1,0.9]):
            self.assertEqual(rerank.order("áo",items)[0].hit.chunk_id,"y")
        with patch.object(rerank,"_predict",return_value=[1]):
            with self.assertRaises(ProviderError):
                rerank.order("áo",items)

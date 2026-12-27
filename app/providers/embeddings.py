"""Provider-independent unit vectors. The offline adapter is a lexical baseline."""
from collections import Counter
from hashlib import blake2b
import math
from typing import Protocol

from app.core.errors import ProviderError
from app.core.text import normalize


class Embedder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


def unit(vector, dimensions: int) -> list[float]:
    if (not isinstance(vector, list) or len(vector) != dimensions
            or any(type(x) not in (float, int) or not math.isfinite(x) for x in vector)):
        raise ProviderError("invalid_embedding", retryable=False)
    norm = math.hypot(*vector)
    if norm <= 1e-12 or not math.isfinite(norm):
        raise ProviderError("invalid_embedding_norm", retryable=False)
    return [x / norm for x in vector]


class FeatureHash:
    """Signed hashing of character trigrams and whole words, reproducible across processes."""
    def __init__(self, dimensions: int):
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            plain = normalize(text) or text.strip().casefold() or "_"
            padded = " " + plain + " "
            counts = Counter(padded[i:i + 3] for i in range(len(padded) - 2))
            counts.update("word:" + word for word in plain.split())
            v = [0.0] * self.dimensions
            for term, count in counts.items():
                raw = blake2b(term.encode(), digest_size=8).digest()
                bucket = int.from_bytes(raw[:7], "big") % self.dimensions
                weight = 1.8 if term.startswith("word:") else 1.0
                v[bucket] += (1 if raw[7] % 2 else -1) * weight * math.sqrt(count)
            if not any(v):
                v[0] = 1.0
            vectors.append(unit(v, self.dimensions))
        return vectors

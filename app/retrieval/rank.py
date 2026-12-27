from collections.abc import Iterable
import math
from threading import Lock

from app.core.config import Settings
from app.core.errors import ProviderError
from app.core.text import normalize, terms
from app.core.types import Candidate, Hit


def fuse(channels: dict[str, list[Hit]], cosines: dict[str, float], k: int = 60) -> list[Candidate]:
    """Reciprocal rank fusion, with at most one vote per channel per chunk."""
    items: dict[str, Candidate] = {}
    for name, hits in channels.items():
        for rank, h in enumerate(hits, 1):
            item = items.setdefault(h.chunk_id, Candidate(h, cosine=cosines.get(h.chunk_id)))
            if name not in item.channels:
                item.fusion += 1.0 / (k + rank)
                item.channels.add(name)
    return sorted(items.values(), key=lambda c: (-c.fusion, c.hit.chunk_id))


def coverage(question: str, h: Hit) -> float:
    q_terms = set(terms(question))
    visible = set(normalize(h.title + " " + h.text).split())
    return len(visible & q_terms) / max(1, len(q_terms))


class Reranker:
    def __init__(self, cfg: Settings):
        self.cfg = cfg
        self._model = None
        self._lock = Lock()

    def _predict(self, pairs):
        # Large optional dependency, not imported by the SQLite baseline or worker.
        with self._lock:
            if self._model is None:
                from sentence_transformers import CrossEncoder
                self._model = CrossEncoder(self.cfg.cross_model, device=self.cfg.cross_device,
                                           trust_remote_code=False)
            return self._model.predict(pairs, batch_size=8, show_progress_bar=False)

    def order(self, question: str, items: list[Candidate]) -> list[Candidate]:
        if not items or self.cfg.reranker == "off":
            return items
        if self.cfg.reranker == "cross_encoder":
            pairs = [(question, c.hit.title + "\n" + c.hit.text) for c in items]
            try:
                scores = self._predict(pairs)
                for c, score in zip(items, scores, strict=True):
                    c.rank_score = float(score)
                    if not math.isfinite(c.rank_score):
                        raise ValueError
            except Exception as exc:
                raise ProviderError("reranker_unavailable") from exc
        else:
            phrase = normalize(question)
            for c in items:
                exact = bool(phrase) and phrase in normalize(c.hit.text)
                c.rank_score = coverage(question, c.hit) + 0.18 * exact + c.fusion
        return sorted(items, key=lambda c: (-c.rank_score, -c.fusion, c.hit.chunk_id))


def pack(items: Iterable[Candidate], k: int, budget: int) -> list[Hit]:
    """Skip near duplicates and never truncate a passage across an exception."""
    selected: list[Hit] = []
    seen: list[set[str]] = []
    for c in items:
        h = c.hit
        if len(h.text) > budget:
            continue
        # Preserve changes of number, negation or detail in short rules.
        tokens = h.text.casefold().split()
        fingerprint = {" ".join(tokens[i:i+4]) for i in range(max(1, len(tokens)-3))}
        if any(len(fingerprint & past) / len(fingerprint | past) >= 0.94 for past in seen):
            continue
        seen.append(fingerprint)
        selected.append(h.model_copy(update={"channels": sorted(c.channels)}))
        budget -= len(h.text)
        if len(selected) == k:
            break
    return selected


def mmr(items: list[Candidate], weight: float) -> list[Candidate]:
    """Diversify using reciprocal position as relevance and token Jaccard for redundancy."""
    if weight == 1:
        return items
    remaining = list(range(len(items)))
    features = [set(normalize(c.hit.text).split()) for c in items]
    order = []
    while remaining:
        def score(i):
            similar = max((len(features[i] & features[j]) / max(1, len(features[i] | features[j]))
                           for j in order), default=0.0)
            return weight / (i+1) - (1-weight) * similar
        pick = max(remaining, key=score)
        remaining.remove(pick)
        order.append(pick)
    return [items[i] for i in order]

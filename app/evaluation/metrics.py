"""Binary relevance. One vote per distinct document ID, not per chunk."""
from math import log2, ceil
from random import Random
from statistics import mean


def retrieval(ranked: list[str], relevant: set[str], k: int) -> dict[str, float]:
    if not relevant or k < 1:
        raise ValueError("Ranking metrics need non-empty gold and k>0")
    top = list(dict.fromkeys(ranked))[:k]
    ranks = [i for i, doc in enumerate(top, 1) if doc in relevant]
    dcg = sum(1/log2(r + 1) for r in ranks)
    ideal = sum(1/log2(i + 2) for i in range(min(k, len(relevant))))
    return {"recall": len(ranks)/len(relevant), "precision": len(ranks)/k,
            "rr": 1/ranks[0] if ranks else 0, "ndcg": dcg/ideal,
            "all_sources": float(len(ranks) == len(relevant))}


def percentile(times: list[float], q: float):
    if not times or not 0 < q <= 1:
        raise ValueError("Need observations and a quantile within (0,1]")
    return sorted(times)[ceil(len(times)*q)-1]


def paired_interval(deltas: list[float], seed=42, repetitions=2000):
    """Sample one delta per independent scenario, not per paraphrase."""
    if not deltas:
        raise ValueError("No paired scenarios")
    rng = Random(seed)
    sampled = [mean(rng.choices(deltas, k=len(deltas))) for _ in range(repetitions)]
    return percentile(sampled, 0.025), percentile(sampled, 0.975)


def cost_per_resolution(input_tokens: int, output_tokens: int, resolved: int,
                        input_per_million: float, output_per_million: float, other_cost: float):
    if resolved <= 0:
        return None
    return ((input_tokens * input_per_million + output_tokens * output_per_million) / 1e6
            + other_cost) / resolved

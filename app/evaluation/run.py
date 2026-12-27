"""Explicitly isolated fixtures. Never write to the configured deployment database."""
import argparse
from datetime import date
import json
from pathlib import Path
from statistics import mean
import tempfile
from time import perf_counter

from app.bootstrap import resources
from app.core.config import Settings
from app.core.types import DocumentIn, SearchIn
from app.db.access import issue, authenticate
from app.db.database import Database
from app.db.documents import enqueue
from app.db.schema import migrate
from app.evaluation.metrics import percentile, retrieval


def records(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()]


def evaluate(runtime, actor, cases, mode, k):
    details, scores, times, rejected = [], [], [], []
    for row in cases:
        query = SearchIn(question=row["question"], mode=mode, top_k=k,
                         as_of=row.get("as_of",date(2026,7,1)))
        start = perf_counter()
        result = runtime.rag.search(actor,query)
        times.append(1000*(perf_counter()-start))
        answer = runtime.rag.answer(actor,query)
        ranked = list(dict.fromkeys(h.document_id for h in result.hits))
        used = sorted({h.document_id for h in answer.sources})
        if (set(ranked) | set(used)) & set(row.get("forbidden", [])):
            raise AssertionError(f"Forbidden source in {row['id']}")
        gold = set(row["gold"])
        if gold:
            scores.append(retrieval(ranked, gold, k))
        else:
            rejected.append(not used)
        details.append({"id": row["id"], "ranked": ranked, "cited": used, "gold": sorted(gold),
                        "exact_sources": set(used) == gold})
    return {"mode": mode, "k": k, "questions": len(cases), "positives": len(scores),
            "mean": {key: mean(row[key] for row in scores) for key in scores[0]} if scores else {},
            "abstention_on_negatives": mean(rejected) if rejected else None,
            "exact_source_set": mean(r["exact_sources"] for r in details),
            "search_p95_ms": round(percentile(times, 0.95), 2), "cases": details}


def run(root: Path, k: int = 3, configured: bool = False):
    with tempfile.TemporaryDirectory() as tmp:
        opts = {"database": "sqlite:///" + str(Path(tmp)/"eval.db"), "inline_worker": False}
        if not configured:
            opts.update(embedder="hash", dimensions=384, generator="extract", reranker="lexical")
        cfg = Settings(**opts)
        db = Database(cfg)
        migrate(db)
        admin = authenticate(db, issue(db, "eval", "admin", [])[1])
        reader = authenticate(db, issue(db, "eval", "reader", [])[1])
        with resources(cfg) as runtime:
            for row in records(root/"documents.jsonl"):
                doc_id = row.pop("id")
                doc = DocumentIn(**row)
                enqueue(db, admin, doc_id, doc, [doc.text])
                runtime.worker.once()
            with db.session() as s:
                if s.one("SELECT 1 FROM jobs WHERE state!='ready'"):
                    raise RuntimeError("Evaluation ingestion incomplete. Check provider and fixture.")
            cases = records(root/"questions.jsonl")
            return [evaluate(runtime, reader, cases, mode, k)
                    for mode in ("lexical", "dense", "hybrid", "graph")]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, default=Path("data/eval"))
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--configured", action="store_true", help="Allow configured provider calls")
    args = p.parse_args()
    print(json.dumps(run(args.data, args.k, args.configured), indent=2, ensure_ascii=False))

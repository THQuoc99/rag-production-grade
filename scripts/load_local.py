"""Small read-only smoke benchmark restricted to the local API."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from time import perf_counter

import httpx
from app.evaluation.metrics import percentile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--requests", type=int, choices=range(1,101), default=12)
    parser.add_argument("--parallel", type=int, choices=range(1,9), default=2)
    args = parser.parse_args()
    token = os.getenv("RAG_TOKEN") or Path(".local/admin.key").read_text().strip()
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60,trust_env=False,
                      headers={"Authorization":"Bearer "+token}) as client:
        def run(_):
            start = perf_counter()
            response = client.post("/v1/search",json={"question":"Áo trơn đổi size?"})
            response.raise_for_status()
            return (perf_counter()-start)*1000
        with ThreadPoolExecutor(args.parallel) as pool:
            durations = list(pool.map(run,range(args.requests)))
    print({"n":len(durations), "p50_ms":percentile(durations,0.5), "p95_ms":percentile(durations,0.95)})


if __name__ == "__main__":
    main()

"""Run from repository root: python -m examples.quickstart"""
import json
import os
from pathlib import Path
import time

import httpx


def main():
    key = os.getenv("RAG_TOKEN") or Path(".local/admin.key").read_text().strip()
    with httpx.Client(base_url="http://127.0.0.1:8000/v1/", headers={"Authorization": "Bearer " + key},
                      timeout=120, trust_env=False) as api:
        record = {"title":"Đổi size", "revision":1,
                  "text":"Áo trơn còn tem, chưa giặt được đổi size trong 14 ngày kể từ lúc nhận."}
        job = api.put("documents/demo-policy", json=record).raise_for_status().json()
        for _ in range(120):
            job = api.get("jobs/" + job["job_id"]).raise_for_status().json()
            if job["state"] == "ready":
                break
            if job["state"] in ("failed", "superseded"):
                raise RuntimeError(job)
            time.sleep(1)
        else:
            raise TimeoutError("Check worker or indexing provider")
        result = api.post("answers", json={"question":"Áo trơn đổi size trong mấy ngày?"})
        print(json.dumps(result.raise_for_status().json(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

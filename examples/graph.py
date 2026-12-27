"""Run after examples.sync and indexing. Use the graph branch explicitly."""
from pathlib import Path
import time
import httpx

if __name__ == "__main__":
    token = Path(".local/admin.key").read_text().strip()
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=90) as client:
        auth = {"Authorization": "Bearer " + token}
        for _ in range(60):
            visible = client.get("/v1/documents", headers=auth).raise_for_status().json()
            if {"supplier", "city"} <= {r["document_id"] for r in visible}:
                break
            time.sleep(1)
        else:
            raise TimeoutError("Run examples.sync and check worker status.")
        result = client.post("/v1/answers", headers=auth,
                             json={"question":"Xưởng cung cấp MX-17 đặt ở đâu?", "mode":"graph"})
        for item in result.raise_for_status().json()["sources"]:
            print(item["document_id"],item["text"])

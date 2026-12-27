"""Synthetic HTTPS quality API smoke check. No production DB, model, or dependency install."""

import hashlib
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import tempfile
import threading
import time

import httpx
import uvicorn
from app.db.native_text import migrate
from app.db.knowledge import database, provision
from app.knowledge import create_app
from app.ingest.txt_worker import TxtWorker
from tests.integration.test_txt import Store


def main():
    output = Path("artifacts/T-010/api.documents.quality")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        conf = root / "openssl.cnf"
        conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n")
        cert, key = root / "cert.pem", root / "key.pem"
        executable = os.environ["TEST_OPENSSL"]
        subprocess.run(
            [
                executable,
                "req",
                "-config",
                str(conf),
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-x509",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=IP:127.0.0.1",
                "-keyout",
                str(key),
                "-out",
                str(cert),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
        db = database("sqlite:///" + str(root / "quality.db"))
        migrate(db)
        with db.session(write=True) as s:
            credentials = {u: provision(s, "demo", u) for u in ("it", "reader")}
            s.execute("INSERT INTO kbs VALUES ('demo','shared','Quality test')")
            s.execute("INSERT INTO domains VALUES ('demo','shared','policy','Policy')")
            s.execute("INSERT INTO kb_grants VALUES ('demo','it','shared',1,1,1)")
            s.execute("INSERT INTO kb_grants VALUES ('demo','reader','shared',1,0,1)")
        store = Store()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(db, store=store),
                host="127.0.0.1",
                port=port,
                ssl_certfile=str(cert),
                ssl_keyfile=str(key),
                log_level="critical",
                access_log=False,
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        records = []
        context = ssl.create_default_context(cafile=str(cert))
        try:
            with httpx.Client(
                base_url=f"https://127.0.0.1:{port}", verify=context, trust_env=False, timeout=15
            ) as client:
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(0.05)
                assert server.started

                def login(user):
                    response = client.post(
                        "/v1/session",
                        json={"credential": credentials[user]},
                        headers={"X-Requested-With": "documents"},
                    )
                    assert response.status_code == 200
                    return {"X-CSRF-Token": response.json()["csrf_token"]}

                headers = login("it")
                raw = "Thanh toán 15.000.000 VNĐ.".encode()
                metadata = {
                    "title": "Synthetic quality",
                    "domain_id": "policy",
                    "kind": "guide",
                    "valid_from": "2026-01-01",
                }
                response = client.post(
                    "/v1/kbs/shared/documents",
                    headers={**headers, "Idempotency-Key": "quality-smoke"},
                    files={"file": ("quality.txt", raw, "text/plain")},
                    data={"metadata": json.dumps(metadata)},
                )
                assert response.status_code == 202, response.text
                receipt = response.json()
                TxtWorker(db, store).once()
                state = client.get("/v1/jobs/" + receipt["job_id"]).json()
                assert state["state"] == "ready", state
                path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
                report = client.get(path + "/quality-report?limit=100")
                assert report.status_code == 200, report.text
                body = report.json()
                assert body["decision"] == "NEEDS_REVIEW" and body["review_decision"] == "needs_review"
                assert "score" not in body
                records.append(
                    {"method": "GET", "path": path + "/quality-report", "status": 200, "response": body}
                )
                downloaded = client.get(path + "/file")
                assert downloaded.content == raw
                records.append(
                    {"check": "original bytes unchanged", "sha256": hashlib.sha256(raw).hexdigest()}
                )
                login("reader")
                denied = client.get(path + "/quality-report")
                assert denied.status_code == 403, denied.text
                records.append({"method": "GET", "principal": "read-only", "status": 403})
                client.delete("/v1/session", headers=login("reader"))
                denied = client.get(path + "/quality-report")
                assert denied.status_code == 401
                records.append({"method": "GET", "principal": "anonymous", "status": 401})
                artifact = {
                    "transport": "HTTPS, verified temporary CA",
                    "checks": records,
                    "limits": "Synthetic data, SQLite and memory ObjectStore; not PostgreSQL/S3/model/production benchmark",
                }
                (output / "https-smoke.json").write_text(
                    json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                print(
                    "PASS HTTPS upload, job, quality snapshot, original hash, IT/read-only/anonymous access"
                )
        finally:
            server.should_exit = True
            thread.join(10)
            if thread.is_alive():
                raise RuntimeError("Quality test server did not stop")


if __name__ == "__main__":
    main()

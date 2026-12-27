"""Verified HTTPS API + production Next build + installed Edge, synthetic data only."""

import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading

import httpx
import uvicorn
from app.db.knowledge import database, provision
from app.db.review import migrate, enable
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from scripts.check_txt import port, await_ready
from tests.integration.test_txt import Store

OUT = Path("artifacts/T-011/api.documents.review")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        temp = Path(tmp)
        cert = temp / "cert.pem"
        key = temp / "key.pem"
        conf = temp / "openssl.cnf"
        conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n")
        subprocess.run(
            [
                os.environ["TEST_OPENSSL"],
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
        )
        db = database("sqlite:///" + str(temp / "review.db"))
        migrate(db)
        with db.session(write=True) as s:
            credential = provision(s, "ui-test", "it")
            s.execute("INSERT INTO kbs VALUES ('ui-test','shared','Enterprise review')")
            s.execute("INSERT INTO domains VALUES ('ui-test','shared','policy','Policy')")
            s.execute("INSERT INTO kb_grants VALUES ('ui-test','it','shared',1,1,0)")
        enable(db, "ui-test")
        store = Store()
        api_port = port()
        base = "https://127.0.0.1:" + api_port
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(db, store=store),
                host="127.0.0.1",
                port=int(api_port),
                ssl_certfile=str(cert),
                ssl_keyfile=str(key),
                log_level="error",
                access_log=False,
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        stop = threading.Event()
        worker = TxtWorker(db, store)
        worker_thread = threading.Thread(target=worker.run, args=(stop,), daemon=True)
        next_process = None
        try:
            with httpx.Client(
                base_url=base, verify=ssl.create_default_context(cafile=str(cert)), trust_env=False
            ) as c:
                await_ready(c, "/ready")
                session = c.post(
                    "/v1/session",
                    headers={"X-Requested-With": "documents"},
                    json={"credential": credential},
                ).json()
                result = c.post(
                    "/v1/kbs/shared/documents",
                    headers={"X-CSRF-Token": session["csrf_token"], "Idempotency-Key": "ui-upload"},
                    files={
                        "file": ("policy.txt", b"Enterprise original policy 48 hours.", "text/plain")
                    },
                    data={
                        "metadata": json.dumps(
                            {
                                "title": "Enterprise policy",
                                "domain_id": "policy",
                                "kind": "guide",
                                "valid_from": "2026-01-01",
                            }
                        )
                    },
                )
                assert result.status_code == 202, result.text
                doc = result.json()["document_id"]
                worker.once()
                worker_thread.start()
            env = {
                **os.environ,
                "DOCUMENTS_API_URL": base,
                "NODE_EXTRA_CA_CERTS": str(cert),
                "NEXT_TELEMETRY_DISABLED": "1",
            }
            with (OUT / "web-build.log").open("w", encoding="utf-8") as log:
                result = subprocess.run(
                    ["node", "node_modules/next/dist/bin/next", "build"],
                    cwd="web",
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            assert result.returncode == 0, "See web-build.log"
            web_port = port()
            with (OUT / "web-server.log").open("w", encoding="utf-8") as log:
                next_process = subprocess.Popen(
                    ["node", "node_modules/next/dist/bin/next", "start", "-p", web_port],
                    cwd="web",
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                with httpx.Client(trust_env=False) as c:
                    await_ready(c, "http://127.0.0.1:" + web_port)
                info = temp / "browser.json"
                info.write_text(json.dumps({"doc": doc, "credential": credential}), encoding="utf-8")
                subprocess.run(
                    [
                        sys._base_executable,
                        "scripts/check_review_browser.py",
                        str(info),
                        web_port,
                        str(temp),
                    ],
                    check=True,
                )
        finally:
            if next_process:
                next_process.terminate()
                next_process.wait(10)
            stop.set()
            if worker_thread.is_alive():
                worker_thread.join(10)
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()

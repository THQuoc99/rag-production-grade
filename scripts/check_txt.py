"""T-003 end-to-end check. Only synthetic data, new Compose project and HTTPS loopback."""

import asyncio
import hashlib
import json
import os
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import boto3
import httpx
import psycopg
import uvicorn
from psycopg import sql

from app.core.errors import ProviderError
from app.db.ingestion import migrate
from app.db.knowledge import database, provision
from app.ingest.s3 import configured_store
from app.knowledge import create_app
from tests.integration.test_txt import META, SAMPLE


async def check_disabled(app):
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="https://kb.test"
    ) as c:
        assert (await c.get("/ready")).status_code == 200
        result = await c.post("/v1/kbs/k02/documents")
        print("Storage off, POST /v1/kbs/k02/documents", result.status_code)
        assert result.status_code == 404


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def secret():
    return secrets.token_hex(24)


def await_ready(client, url):
    for _ in range(100):
        try:
            if client.get(url, timeout=1).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.25)
    raise RuntimeError("Test service failed readiness")


def exercise(compose, owner, api, worker, endpoint, cert, key):
    with httpx.Client(trust_env=False) as direct:
        await_ready(direct, endpoint + "/minio/health/ready")
        store = configured_store()
        print("boto3", boto3.__version__, flush=True)
        store.create_buckets()
        store.check()
        for _ in range(80):
            try:
                conn = psycopg.connect(owner, connect_timeout=2)
                break
            except psycopg.OperationalError:
                time.sleep(0.25)
        else:
            raise RuntimeError("PG not ready")
        with conn:
            for role, url in [("documents_api", api), ("documents_worker", worker)]:
                password = psycopg.conninfo.conninfo_to_dict(url)["password"]
                conn.execute(
                    sql.SQL("CREATE ROLE {} LOGIN NOINHERIT NOBYPASSRLS PASSWORD {}").format(
                        sql.Identifier(role), sql.Literal(password)
                    )
                )
        db = database(owner)
        migrate(db)
        with db.session(write=True) as s:
            credential = provision(s, "demo", "it")
            s.execute("INSERT INTO kbs VALUES ('demo','k02','Support')")
            s.execute("INSERT INTO domains VALUES ('demo','k02','returns','Returns')")
            s.execute("INSERT INTO kb_grants VALUES ('demo','it','k02',0,1,0)")

        os.environ.pop("DOCUMENTS_S3_ENDPOINT")
        asyncio.run(check_disabled(create_app(database(api))))
        os.environ["DOCUMENTS_S3_ENDPOINT"] = endpoint

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            base = f"https://127.0.0.1:{sock.getsockname()[1]}"
            config = uvicorn.Config(
                create_app(database(api), store=store),
                ssl_certfile=str(cert),
                ssl_keyfile=str(key),
                log_level="error",
                access_log=False,
            )
            server = uvicorn.Server(config)
            thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
            thread.start()
            try:
                with httpx.Client(
                    verify=ssl.create_default_context(cafile=str(cert)),
                    trust_env=False,
                    base_url=base,
                    timeout=30,
                ) as c:
                    await_ready(c, "/ready")

                    def call(method, path, status, **kwargs):
                        response = c.request(method, path, **kwargs)
                        print(
                            method,
                            path.replace(doc, "{id}") if doc else path,
                            response.status_code,
                            flush=True,
                        )
                        assert response.status_code == status and response.headers.get("x-request-id")
                        assert response.headers["cache-control"] == "no-store"
                        return response

                    doc = ""
                    session = call(
                        "POST",
                        "/v1/session",
                        200,
                        json={"credential": credential},
                        headers={"X-Requested-With": "documents"},
                    ).json()
                    upload = "/v1/kbs/k02/documents"
                    headers = {"X-CSRF-Token": session["csrf_token"], "Idempotency-Key": "trial"}

                    def send(meta, status):
                        return call(
                            "POST",
                            upload,
                            status,
                            headers=headers,
                            files={"file": ("doi-ao.txt", SAMPLE, "text/plain")},
                            data={"metadata": json.dumps(meta)},
                        ).json()

                    assert "/v1/kbs/{kb}/documents" in config.app.openapi()["paths"]
                    receipt = send(META, 202)
                    doc = receipt["document_id"]
                    assert send(META, 202) == receipt
                    send(dict(META, title="other"), 409)
                    assert len(list(store.keys(store.quarantine, "trial/"))) == 1
                    env = {**os.environ, "DOCUMENTS_DATABASE": worker}
                    subprocess.run(
                        [sys.executable, "-B", "-m", "app.ingest.txt_worker", "--once"],
                        check=True,
                        timeout=90,
                        env=env,
                    )
                    job = c.get("/v1/jobs/" + receipt["job_id"]).raise_for_status().json()
                    print("GET /v1/jobs/{job}", job["state"])
                    assert job["state"] == "ready"
                    url = f"/v1/documents/{doc}/versions/1"
                    item = call("GET", url + "/preview", 200).json()["items"][0]
                    assert (item["start_pos"], item["end_pos"], item["body"]) == (0, 71, SAMPLE.decode())
                    assert call("GET", url + "/file", 200).content == SAMPLE
                    assert not list(store.keys(store.quarantine, "trial/"))
                    objects = list(store.keys(store.originals, "trial/"))
                    assert len(objects) == 1
                    try:
                        store.put(store.originals, objects[0], b"reject overwrite")
                    except ProviderError as exc:
                        assert not exc.retryable
                    else:
                        raise AssertionError("Immutable key was overwritten")
                    print("Overwrite rejected", flush=True)
                    print("Quarantine empty, preview [0,71), original bytes matched")
                    before = compose("ps", "-q", "minio")
                    compose("up", "-d", "--force-recreate", "--no-deps", "minio")
                    after = compose("ps", "-q", "minio")
                    assert before and after and before != after
                    await_ready(direct, endpoint + "/minio/health/ready")
                    print("New MinIO container, same volume")
                    data = call("GET", url + "/file", 200).content
                    assert data == SAMPLE
                    print("SHA-256", hashlib.sha256(data).hexdigest())
                    public = direct.get(f"{endpoint}/{store.originals}/{objects[0]}")
                    print("Unsigned GET", public.status_code)
                    assert public.status_code == 403
                    call("DELETE", "/v1/session", 204, headers={"X-CSRF-Token": session["csrf_token"]})
                    call("GET", url + "/file", 401)
            finally:
                server.should_exit = True
                thread.join(10)
        # Disable the optional store on the same DB. Access and the stored original survive.
        os.environ.pop("DOCUMENTS_S3_ENDPOINT")
        api_without_files = create_app(database(api))
        assert "/v1/kbs/{kb}/documents" not in api_without_files.openapi()["paths"]
        assert "/v1/session" in api_without_files.openapi()["paths"]
        asyncio.run(check_disabled(api_without_files))
        assert b"".join(store.stream(store.originals, objects[0])) == SAMPLE
        print("Rollback check passed")


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    project = "txt-" + secrets.token_hex(6)
    db_port, minio_port = port(), port()
    password = secret()
    server = f"@127.0.0.1:{db_port}/documents_test"
    owner = "postgresql://postgres:" + password + server
    api = "postgresql://documents_api:" + secret() + server
    worker = "postgresql://documents_worker:" + secret() + server
    endpoint = "http://127.0.0.1:" + minio_port
    access, private = secret()[:16], secret()
    os.environ.update(
        DOCUMENTS_S3_ACCESS_KEY=access,
        DOCUMENTS_S3_SECRET_KEY=private,
        DOCUMENTS_STORAGE_PROFILE="trial",
        DOCUMENTS_S3_ENDPOINT=endpoint,
        DOCUMENTS_S3_REGION="us-east-1",
        DOCUMENTS_ORIGINALS="rag-documents",
        DOCUMENTS_QUARANTINE="rag-quarantine",
    )

    def compose(*args):
        env = {
            **os.environ,
            "TEST_OWNER_PASSWORD": password,
            "TEST_DB_PORT": db_port,
            "TEST_MINIO_PORT": minio_port,
            "TEST_MINIO_USER": access,
            "TEST_MINIO_PASSWORD": private,
        }
        return subprocess.check_output(
            ["docker", "compose", "-p", project, "-f", "compose.documents-test.yaml", *args],
            env=env,
            text=True,
            timeout=120,
        ).strip()

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        cert, key = p / "cert.pem", p / "key.pem"
        conf = p / "openssl.cnf"
        conf.write_text("[req]\ndistinguished_name=dn\n[dn]\n")
        openssl = os.environ.get("TEST_OPENSSL") or shutil.which("openssl")
        if not openssl:
            raise RuntimeError("Set TEST_OPENSSL to openssl executable")
        subprocess.run(
            [
                openssl,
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
            stderr=subprocess.DEVNULL,
        )
        compose("config", "--quiet")
        try:
            compose("up", "-d")
            exercise(compose, owner, api, worker, endpoint, cert, key)
        finally:
            compose("down")  # retain the dedicated test volume


if __name__ == "__main__":
    main()

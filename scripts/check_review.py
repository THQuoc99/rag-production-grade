"""Isolated real HTTPS/PostgreSQL/S3 acceptance plus role-restricted review regressions."""

import io
import json
import os
import ssl
import threading
import time
import unittest
from pathlib import Path

import httpx
import psycopg
import uvicorn
from psycopg import sql

from app.db.knowledge import database, provision
from app.db.review import enable, migrate
from app.ingest.s3 import configured_store
from app.ingest.txt_worker import TxtWorker
from app.knowledge import create_app
from scripts import check_txt as harness


def exercise(
    compose,
    owner,
    api,
    worker,
    endpoint,
    cert,
    key,
    *,
    output=Path("artifacts/T-011/api.documents.review"),
    extra_checks=None,
):
    with httpx.Client(trust_env=False) as direct:
        harness.await_ready(direct, endpoint + "/minio/health/ready")
    for _ in range(100):
        try:
            conn = psycopg.connect(owner, connect_timeout=2)
            break
        except psycopg.OperationalError:
            time.sleep(0.25)
    else:
        raise RuntimeError("PostgreSQL not ready")
    with conn:
        for role, dsn in (("documents_api", api), ("documents_worker", worker)):
            password = psycopg.conninfo.conninfo_to_dict(dsn)["password"]
            conn.execute(
                sql.SQL(
                    "CREATE ROLE {} LOGIN NOINHERIT NOBYPASSRLS PASSWORD {}"
                ).format(sql.Identifier(role), sql.Literal(password))
            )
    db = database(owner)
    migrate(db)
    migrate(db)
    with db.session(write=True) as s:
        credential = provision(s, "review-test", "it")
        s.execute("INSERT INTO kbs VALUES ('review-test','shared','Review')")
        s.execute(
            "INSERT INTO domains VALUES ('review-test','shared','policy','Policy')"
        )
        s.execute("INSERT INTO kb_grants VALUES ('review-test','it','shared',0,1,0)")
    enable(db, "review-test")
    store = configured_store()
    store.create_buckets()
    store.check()
    base = "https://127.0.0.1:" + harness.port()
    server = uvicorn.Server(
        uvicorn.Config(
            create_app(database(api), store=store),
            host="127.0.0.1",
            port=int(base.rsplit(":", 1)[-1]),
            ssl_certfile=str(cert),
            ssl_keyfile=str(key),
            log_level="error",
            access_log=False,
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    checks = []
    try:
        with httpx.Client(
            base_url=base,
            verify=ssl.create_default_context(cafile=str(cert)),
            trust_env=False,
            timeout=60,
        ) as c:
            harness.await_ready(c, "/ready")
            response = c.post(
                "/v1/session",
                headers={"X-Requested-With": "documents"},
                json={"credential": credential},
            )
            assert response.status_code == 200, response.text
            headers = {"X-CSRF-Token": response.json()["csrf_token"]}
            raw = b"Local review policy 48 hours."
            response = c.post(
                "/v1/kbs/shared/documents",
                headers=dict(headers, **{"Idempotency-Key": "upload"}),
                files={"file": ("policy.txt", raw, "text/plain")},
                data={
                    "metadata": json.dumps(
                        {
                            "title": "Review",
                            "domain_id": "policy",
                            "kind": "policy",
                            "groups": [],
                            "valid_from": "2026-12-01",
                        }
                    )
                },
            )
            assert response.status_code == 202, response.text
            receipt = response.json()
            w = TxtWorker(database(worker), store)
            assert w.once()
            path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
            report = c.get(path + "/review")
            assert report.status_code == 200, report.text
            body = report.json()
            assert body["review_status"] == "needs_review" and not w.once()
            assert c.get(path + "/file").content == raw
            checks.append(
                "HTTPS + real S3 immutable original; restricted worker waits for review"
            )
            response = c.post(
                path + "/review/resolve",
                headers=dict(headers, **{"Idempotency-Key": "resolve"}),
                json={
                    "expected_revision": body["content_revision"],
                    "issue_ids": [i["issue_id"] for i in body["issues"]],
                    "reason": "Compared all source text",
                },
            )
            assert response.status_code == 200, response.text
            report = c.get(path + "/review").json()
            response = c.post(
                path + "/review/approve",
                headers=dict(headers, **{"Idempotency-Key": "approve"}),
                json={
                    "expected_revision": report["content_revision"],
                    "policy_token": report["policy_token"],
                    "confirmed": True,
                    "reason": "Confirmed original matches",
                },
            )
            assert response.status_code == 200, response.text
            assert w.once()
            response = c.get("/v1/jobs/" + receipt["job_id"])
            assert response.json()["availability_status"] == "ready", response.text
            response = c.post(
                "/v1/search", headers=headers, json={"question": "Local review policy"}
            )
            assert (
                response.status_code == 200 and response.json()["hits"]
            ), response.text
            checks.append(
                "Restricted API approval + worker activation + approved search over PostgreSQL"
            )
            with database(api).session() as s:
                assert not s.all("SELECT * FROM review_revisions")
                assert not s.all("SELECT * FROM review_chunks")
            checks.append("RLS denies anonymous SQL inspection")
            if extra_checks is not None:
                checks.extend(extra_checks(c, w, store, compose, db, endpoint, headers))
        os.environ.update(
            TEST_DOCUMENTS_OWNER_DSN=owner,
            TEST_DOCUMENTS_API_DSN=api,
            TEST_DOCUMENTS_WORKER_DSN=worker,
        )
        from tests.integration.test_asset_lifecycle import AssetLifecycle
        from tests.integration.test_review import ReviewWorkflow

        stream = io.StringIO()
        suite = unittest.TestSuite(
            [
                unittest.defaultTestLoader.loadTestsFromTestCase(ReviewWorkflow),
                unittest.defaultTestLoader.loadTestsFromTestCase(AssetLifecycle),
            ]
        )
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        log = output / "postgres-tests.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(stream.getvalue(), encoding="utf-8")
        assert result.wasSuccessful(), stream.getvalue()
        checks.append(
            str(result.testsRun) + " role-restricted PostgreSQL HTTP/worker regressions"
        )
        (output / "postgres-check.json").write_text(
            json.dumps(
                {
                    "checks": checks,
                    "passed": len(checks),
                    "regression_tests": result.testsRun,
                    "regression_skipped": len(result.skipped),
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        for check in checks:
            print("PASS", check, flush=True)
    finally:
        server.should_exit = True
        thread.join(10)
        for name in (
            "TEST_DOCUMENTS_OWNER_DSN",
            "TEST_DOCUMENTS_API_DSN",
            "TEST_DOCUMENTS_WORKER_DSN",
        ):
            os.environ.pop(name, None)


def main():
    harness.exercise = exercise
    harness.main()


if __name__ == "__main__":
    main()

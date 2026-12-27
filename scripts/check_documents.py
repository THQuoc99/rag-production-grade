"""Synthetic four-format end-to-end check using the existing isolated Compose harness."""

import hashlib
import json
import os
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import psycopg
from psycopg import sql
import uvicorn

from app.db.native_text import migrate
from app.db.knowledge import database, provision
from app.db.knowledge_membership import migrate as migrate_members, provision_manager
from app.ingest.s3 import configured_store
from app.knowledge import create_app
from scripts import check_txt as harness
from tests.document_fixtures import pdf, docx_table
from app.ingest.document_formats import MIMES


def exercise(
    compose, owner, api, worker, endpoint, cert, key, *, verify_quality=False, output_path=None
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
            raise RuntimeError("PostgreSQL test service not ready")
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
        migrate(db)
        migrate_members(db)
        with db.session(write=True) as s:
            it = provision(s, "demo", "it")
            reader = provision(s, "demo", "reader")
            other = provision(s, "other", "other-it")
            for tenant in ("demo", "other"):
                s.execute("INSERT INTO kbs VALUES (?,'k02','Support')", (tenant,))
                s.execute("INSERT INTO domains VALUES (?,'k02','returns','Returns')", (tenant,))
            provision_manager(s, "demo", "it")
            s.execute("INSERT INTO kb_grants VALUES ('demo','reader','k02',1,0,1)")
            s.execute("INSERT INTO kb_grants VALUES ('other','other-it','k02',1,1,1)")
            s.execute("INSERT INTO sites VALUES ('demo','documents-test',1)")
            s.execute("INSERT INTO site_kbs VALUES ('demo','documents-test','k02')")
        store = configured_store()
        store.create_buckets()
        store.check()
        base = "https://127.0.0.1:" + harness.port()
        config = uvicorn.Config(
            create_app(database(api), store=store),
            host="127.0.0.1",
            port=int(base.rsplit(":", 1)[-1]),
            ssl_certfile=str(cert),
            ssl_keyfile=str(key),
            log_level="error",
            access_log=False,
        )
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        checks = []

        def passed(name):
            checks.append(name)
            print("PASS", name, flush=True)

        context = ssl.create_default_context(cafile=str(cert))
        try:
            with httpx.Client(base_url=base, verify=context, trust_env=False, timeout=60) as client:
                harness.await_ready(client, "/ready")

                def login(credential):
                    result = client.post(
                        "/v1/session",
                        json={"credential": credential},
                        headers={"X-Requested-With": "documents"},
                    )
                    assert result.status_code == 200, result.text
                    return {"X-CSRF-Token": result.json()["csrf_token"]}

                headers = login(it)

                def upload(
                    name,
                    raw,
                    request,
                    doc=None,
                    revision=None,
                    title="Returns",
                    start="2026-01-01",
                    encoding=None,
                ):
                    meta = {"title": title, "domain_id": "returns", "kind": "guide", "valid_from": start}
                    if encoding is not None:
                        meta["text_encoding"] = encoding
                    if revision:
                        meta.update(base_revision=revision, reason="Synthetic revision")
                    result = client.post(
                        "/v1/kbs/k02/documents" if not doc else "/v1/documents/" + doc + "/versions",
                        headers={**headers, "Idempotency-Key": request},
                        files={"file": (name, raw, MIMES[name.rsplit(".", 1)[-1]])},
                        data={"metadata": json.dumps(meta)},
                    )
                    assert result.status_code == 202, result.text
                    return result.json()

                def process(receipt):
                    subprocess.run(
                        [sys.executable, "-B", "-m", "app.ingest.txt_worker", "--once"],
                        env={**os.environ, "DOCUMENTS_DATABASE": worker},
                        check=True,
                        timeout=90,
                    )
                    result = client.get("/v1/jobs/" + receipt["job_id"])
                    assert result.status_code == 200, result.text
                    job = result.json()
                    assert job["state"] == "ready", job
                    return job

                originals = []
                for index, (name, raw) in enumerate(
                    [
                        ("policy.txt", b"Returns within 48 hours."),
                        ("policy.md", b"# Returns\n\nReturns within 72 hours."),
                        ("sizes.docx", docx_table()),
                        (
                            "pages.pdf",
                            pdf(
                                [
                                    "Returns\nReport within 48 hours.",
                                    "Exceptions\nWrong embroidery is eligible.",
                                ]
                            ),
                        ),
                    ]
                ):
                    receipt = upload(name, raw, "format-" + str(index))
                    assert upload(name, raw, "format-" + str(index)) == receipt
                    process(receipt)
                    path = "/v1/documents/" + receipt["document_id"] + "/versions/1"
                    response = client.get(path + "/file")
                    assert response.status_code == 200 and response.content == raw
                    assert (
                        response.headers["content-type"].split(";")[0] == MIMES[name.rsplit(".", 1)[-1]]
                    )
                    items = client.get(path + "/preview").json()["items"]
                    for item in items:
                        loc = item["locator"]
                        source = client.get(path + "/sources/" + loc["source_id"])
                        assert source.status_code == 200, source.text
                        assert source.json()["source_text"][loc["start"] : loc["end"]] == item["body"]
                    canonical = client.get(path + "/canonical?limit=1")
                    assert canonical.status_code == 200, canonical.text
                    snapshot = canonical.json()
                    assert (
                        snapshot["document_id"] == receipt["document_id"]
                        and snapshot["review_status"] == "not_started"
                    )
                    assert snapshot["source_format"] == name.rsplit(".", 1)[-1]
                    assert (
                        snapshot["blocks"] and snapshot["blocks"][0]["provenance"]["method"] == "native"
                    )
                    if verify_quality:
                        quality = client.get(path + "/quality-report?limit=1")
                        assert quality.status_code == 200, quality.text
                        q = quality.json()
                        assert q["decision"] == "NEEDS_REVIEW" and q["review_decision"] == "needs_review"
                        assert q["checks"]["source_snapshot_consistency"] == "passed"
                        assert q["checked_blocks"] > 0 and "score" not in q
                        passed(
                            "Quality report restricted PostgreSQL "
                            + name
                            + " source, revision and no fake score"
                        )
                    originals.append((path, raw, receipt))
                    passed("PostgreSQL/S3 " + name + " receipt, job, source, MIME and original hash")
                for index, (encoding, raw, expected) in enumerate(
                    [
                        (
                            "auto",
                            "Chính sách đổi trả.\r\nGiữ dấu.".encode("utf-16"),
                            "Chính sách đổi trả.\nGiữ dấu.",
                        ),
                        ("utf-16be", "Chính sách đổi trả.".encode("utf-16-be"), "Chính sách đổi trả."),
                        (
                            "windows-1258",
                            "Gia\u0309m gia\u0301 a\u0301o".encode("cp1258"),
                            "Giảm giá áo",
                        ),
                    ]
                ):
                    r = upload("encoded.txt", raw, "encoding-" + str(index), encoding=encoding)
                    process(r)
                    p = "/v1/documents/" + r["document_id"] + "/versions/1"
                    snapshot = client.get(p + "/canonical").json()
                    assert snapshot["blocks"][0]["text"] == expected
                    assert snapshot["text_encoding"] == ("utf-16le" if encoding == "auto" else encoding)
                    assert client.get(p + "/file").content == raw
                    originals.append((p, raw, r))
                md = b"# AST\n\n- Parent\n  - Child\n\n| Code | Note |\n|---|---|\n| MX | A \\| B |\n\n$$\nx=1\n$$\n"
                r = upload("ast.md", md, "ast")
                process(r)
                p = "/v1/documents/" + r["document_id"] + "/versions/1"
                blocks = client.get(p + "/canonical").json()["blocks"]
                assert {"list", "table_row", "math"}.issubset({b["block_type"] for b in blocks})
                originals.append((p, md, r))
                passed(
                    "Restricted PostgreSQL worker Unicode encodings and Markdown AST with original bytes"
                )
                publication = client.put(
                    "/v1/documents/"
                    + originals[3][2]["document_id"]
                    + "/versions/1/publications/documents-test",
                    headers=headers,
                    json={"display_title": "Published PDF", "confirmed": True},
                )
                assert publication.status_code == 200, publication.text
                answer = client.post(
                    "/v1/public/documents-test/chat", json={"question": "Wrong embroidery"}
                )
                assert answer.status_code == 200 and answer.json()["citations"], answer.text
                citation = answer.json()["citations"][0]
                assert citation["locator"].startswith("Trang"), citation
                opened = client.get("/v1/public/documents-test/citations/" + citation["ref"])
                assert (
                    opened.status_code == 200 and opened.json()["locator"] == citation["locator"]
                ), opened.text
                passed("Public PDF citations retain physical page and site authorization")
                paragraphs = [f"Policy {i} allows returns in {i+10} days." for i in range(100)]
                r = upload("reuse.txt", "\n\n".join(paragraphs).encode(), "reuse-1")
                assert process(r)["report"]["new_vectors"] == 100
                for i in (7, 19, 63):
                    paragraphs[i] += " Updated."
                r = upload("reuse.txt", "\n\n".join(paragraphs).encode(), "reuse-2", r["document_id"], 1)
                report = process(r)["report"]
                assert (report["new_vectors"], report["reused_vectors"]) == (3, 97), report
                passed("Restricted worker reuse 97/100 within document")
                headers = login(reader)
                assert client.get(originals[0][0] + "/file").status_code == 403
                assert client.get(originals[0][0] + "/canonical").status_code == 403
                if verify_quality:
                    assert client.get(originals[0][0] + "/quality-report").status_code == 403
                from app.db.knowledge_access import authorized
                from app.knowledge import COOKIE

                with authorized(database(api), client.cookies.get(COOKIE), write=False) as (
                    reader_session,
                    _,
                ):
                    assert reader_session.one("SELECT count(*) n FROM canonical_documents")["n"] == 0
                passed("PostgreSQL RLS independently denies canonical snapshots to read-only members")
                search = client.post(
                    "/v1/search", headers=headers, json={"question": "Returns", "mode": "lexical"}
                )
                assert search.status_code == 200 and search.json()["hits"], search.text
                source = search.json()["hits"][0]["chunk_id"]
                assert client.get("/v1/citations/" + source).status_code == 200
                headers = login(it)
                assert client.delete("/v1/kbs/k02/members/reader", headers=headers).status_code == 204
                headers = login(reader)
                assert (
                    client.post("/v1/search", headers=headers, json={"question": "Returns"}).json()[
                        "hits"
                    ]
                    == []
                )
                assert client.get("/v1/citations/" + source).status_code == 404
                headers = login(other)
                assert client.get(originals[0][0] + "/file").status_code == 404
                if verify_quality:
                    assert client.get(originals[0][0] + "/quality-report").status_code == 404
                    passed("Quality endpoint independently denies read-only and cross-tenant requests")
                passed("Member reads evidence, cannot get raw files; revoke and cross-tenant denial")
                headers = login(it)
                before = compose("ps", "-q", "minio")
                compose("up", "-d", "--force-recreate", "--no-deps", "minio")
                assert compose("ps", "-q", "minio") != before
                harness.await_ready(direct, endpoint + "/minio/health/ready")
                for path, raw, _ in originals:
                    downloaded = client.get(path + "/file")
                    assert (
                        downloaded.status_code == 200
                        and hashlib.sha256(downloaded.content).digest() == hashlib.sha256(raw).digest()
                    )
                passed("All eight originals survive MinIO recreation with matching SHA-256")
                objects = list(store.keys(store.originals, "trial/"))
                assert (
                    objects
                    and direct.get(endpoint + "/" + store.originals + "/" + objects[0]).status_code
                    == 403
                )
                passed("Unsigned MinIO download denied")
                if os.environ.get("DOCUMENTS_UI_CHECK") == "1":
                    from threading import Event
                    from app.ingest.txt_worker import TxtWorker

                    info = cert.parent / "ui-check.json"
                    done = cert.parent / "ui-check.done"
                    info.write_text(
                        json.dumps(
                            {
                                "api_url": base,
                                "ca_file": str(cert),
                                "credential": it,
                                "done_file": str(done),
                            }
                        ),
                        encoding="utf-8",
                    )
                    stop = Event()
                    background = threading.Thread(
                        target=TxtWorker(database(worker), store).run, args=(stop,), daemon=True
                    )
                    background.start()
                    print("UI_CONFIG " + str(info), flush=True)
                    try:
                        deadline = time.monotonic() + 900
                        while not done.exists() and time.monotonic() < deadline:
                            time.sleep(0.25)
                        assert done.exists(), "UI check did not finish"
                        passed("Live browser UI upload, worker, canonical preview and original download")
                    finally:
                        stop.set()
                        background.join(10)
                        info.unlink(missing_ok=True)
                output = output_path or Path(
                    "artifacts/T-009/api.documents.native-text/check-documents.json"
                )
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(
                    json.dumps({"checks": checks, "passed": len(checks)}, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
        finally:
            server.should_exit = True
            thread.join(10)


def main():
    harness.exercise = exercise
    harness.main()


if __name__ == "__main__":
    main()

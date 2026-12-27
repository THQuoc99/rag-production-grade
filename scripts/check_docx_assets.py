"""Synthetic DOCX/DOC checks over the real HTTPS, restricted PostgreSQL and S3 stack."""

import hashlib
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import httpx
from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import parse_xml

from app.core.errors import ProviderError
from app.db.knowledge import provision
from app.ingest.doc_converter import APPROVED_IMAGE_ID
from app.ingest.document_formats import MIMES
from app.ingest.txt_worker import TxtWorker
from scripts.check_doc_converter import content, run
from scripts.check_txt import await_ready

OUTPUT = Path("artifacts/T-012/api.documents.docx/asset-lifecycle-pg-s3")


def docx_fixture():
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "UniqueInheritedHeader 125 million"
    doc.sections[0].first_page_header.paragraphs[0].text = "DisabledFirstHeader"
    doc.sections[0].even_page_footer.paragraphs[0].text = "DisabledEvenFooter"
    paragraph = doc.add_paragraph("Synthetic policy ")
    paragraph._p.append(
        parse_xml(
            '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
            "<m:r><m:t>125+48</m:t></m:r>"
            '<m:phant><m:phantPr><m:show m:val="0"/></m:phantPr>'
            "<m:e><m:r><m:t>999HiddenValue</m:t></m:r></m:e></m:phant></m:oMath>"
        )
    )
    doc.add_section(WD_SECTION.NEW_PAGE)
    doc.add_paragraph("Second section synthetic policy.")
    output = BytesIO()
    doc.save(output)
    return output.getvalue()


def exercise(c, worker, store, compose, owner, endpoint, headers):
    checks = []
    calls = []

    def call(method, path, status=200, **kwargs):
        response = c.request(method, path, **kwargs)
        calls.append({"method": method, "path": path, "status": response.status_code})
        assert response.status_code == status, (
            method,
            path,
            response.status_code,
            response.text[:300],
        )
        assert (
            response.headers.get("x-request-id")
            and response.headers.get("cache-control") == "no-store"
        )
        return response

    def upload(filename, raw, key, *, expected=202, document_id=None):
        metadata = {
            "title": "Synthetic asset check",
            "domain_id": "policy",
            "kind": "policy",
            "groups": [],
            "valid_from": "2026-12-01",
        }
        route = "/v1/kbs/shared/documents"
        if document_id is not None:
            route = "/v1/documents/" + document_id + "/versions"
            metadata.update(base_revision=1, reason="Synthetic second revision")
        return call(
            "POST",
            route,
            expected,
            headers=dict(headers, **{"Idempotency-Key": key}),
            files={
                "file": (
                    filename,
                    raw,
                    (
                        MIMES["docx"]
                        if filename.endswith(".docx")
                        else "application/msword"
                    ),
                )
            },
            data={"metadata": json.dumps(metadata)},
        )

    def capture(receipt, raw):
        assert worker.once()
        job = call("GET", "/v1/jobs/" + receipt["job_id"]).json()
        assert job["processing_status"] == "waiting_for_review", job
        path = (
            "/v1/documents/"
            + receipt["document_id"]
            + "/versions/"
            + str(receipt["revision"])
        )
        canonical = call("GET", path + "/canonical").json()
        assert canonical["reader_version"] == "documents-docx-structure-v6/docx1.2.0"
        assert call("GET", path + "/file").content == raw
        report = call("GET", path + "/review").json()
        assert report["review_status"] == "needs_review"
        with owner.session() as session:
            count = session.one(
                "SELECT count(*) n FROM review_chunks WHERE tenant=? AND document_id=? AND revision=?",
                ("review-test", receipt["document_id"], receipt["revision"]),
            )
            assert count["n"] == 0
        return path, canonical

    def approve(path, receipt, key, question):
        report = call("GET", path + "/review").json()
        call(
            "POST",
            path + "/review/resolve",
            headers=dict(headers, **{"Idempotency-Key": key + "-resolve"}),
            json={
                "expected_revision": report["content_revision"],
                "issue_ids": [item["issue_id"] for item in report["issues"]],
                "reason": "Compared synthetic fixture with source",
            },
        )
        report = call("GET", path + "/review").json()
        call(
            "POST",
            path + "/review/approve",
            headers=dict(headers, **{"Idempotency-Key": key + "-approve"}),
            json={
                "expected_revision": report["content_revision"],
                "policy_token": report["policy_token"],
                "confirmed": True,
                "reason": "Confirmed synthetic source",
            },
        )
        assert worker.once()
        state = call("GET", "/v1/jobs/" + receipt["job_id"]).json()
        assert state["availability_status"] == "ready", state
        hits = call(
            "POST", "/v1/search", headers=headers, json={"question": question}
        ).json()["hits"]
        return hits

    original_docx = docx_fixture()
    receipt = upload("source.docx", original_docx, "s3-docx-v6").json()
    path, canonical = capture(receipt, original_docx)
    texts = "\n".join(block["text"] for block in canonical["blocks"])
    for hidden in ("DisabledFirstHeader", "DisabledEvenFooter", "999HiddenValue"):
        assert hidden not in texts
    assert "Synthetic policy 125+48" in texts
    header = next(
        block
        for block in canonical["blocks"]
        if block["text"] == "UniqueInheritedHeader 125 million"
    )
    references = header["source_refs"][0]["location"]["section_refs"]
    assert [ref["section"] for ref in references] == [1, 2]
    assert references[1]["inherited_from_section"] == 1
    checks.append(
        "HTTPS DOCX -> restricted PostgreSQL worker -> real S3 -> native v6 review capture; hidden variants/math excluded"
    )
    hits = approve(path, receipt, "s3-docx", "UniqueInheritedHeader")
    hit = next(
        item for item in hits if item["text"] == "UniqueInheritedHeader 125 million"
    )
    assert hit["locator"]["section_refs"][1]["inherited_from_section"] == 1
    citation = call("GET", "/v1/citations/" + hit["chunk_id"]).json()
    assert citation["text"] == hit["text"]
    checks.append(
        "DOCX source section inheritance survives approval, real PostgreSQL retrieval and HTTPS citation"
    )

    fixture, _ = run(APPROVED_IMAGE_ID, args=("--fixture",))
    original_doc = content(fixture)
    upload("source.doc", original_doc, "public-doc-stays-disabled", expected=415)
    staged = upload("synthetic-staging.docx", docx_fixture(), "internal-doc-s3").json()
    with owner.session() as session:
        version = session.one(
            "SELECT * FROM doc_versions WHERE tenant=? AND document_id=? AND revision=1",
            ("review-test", staged["document_id"]),
        )
    assert version is not None and version["object_key"] is None
    store.delete(store.quarantine, version["quarantine"])
    store.put(store.quarantine, version["quarantine"], original_doc)
    with owner.session(write=True) as session:
        session.execute(
            """UPDATE doc_versions SET filename=?,size_bytes=?,sha256=?,media_type=?
                           WHERE tenant=? AND document_id=? AND revision=1""",
            (
                "source.doc",
                len(original_doc),
                hashlib.sha256(original_doc).hexdigest(),
                "application/msword",
                "review-test",
                staged["document_id"],
            ),
        )
    converted_path, converted = capture(staged, original_doc)
    assert (
        converted["original_format"] == "doc" and len(converted["derived_assets"]) == 1
    )
    asset = converted["derived_assets"][0]
    asset_path = converted_path + "/assets/" + asset["asset_id"] + "/file"
    derived = call("GET", asset_path).content
    assert derived.startswith(b"PK\x03\x04") and len(derived) == asset["size_bytes"]
    assert hashlib.sha256(derived).hexdigest() == asset["sha256"]
    assert all(
        block["source_refs"][0]["asset_id"] == asset["asset_id"]
        for block in converted["blocks"]
    )
    checks.append(
        "Public DOC upload remains 415; synthetic internal DOC -> pinned converter -> restricted PG/S3 stores original and derived bytes/hash/source asset"
    )
    hits = approve(
        converted_path, staged, "s3-converted", "Synthetic procurement policy"
    )
    hit = next(item for item in hits if "Synthetic procurement policy" in item["text"])
    assert call("GET", "/v1/citations/" + hit["chunk_id"]).json()["text"] == hit["text"]
    converted_citation = "/v1/citations/" + hit["chunk_id"]
    source = call(
        "GET", converted_path + "/sources/" + converted["blocks"][0]["block_id"]
    ).json()
    assert source["asset_id"] == asset["asset_id"]
    checks.append(
        "Converted DOC approval activates real PostgreSQL search/citation with derived source identity"
    )

    before = compose("ps", "-q", "minio")
    compose("up", "-d", "--force-recreate", "--no-deps", "minio")
    after = compose("ps", "-q", "minio")
    assert before and after and before != after
    with httpx.Client(trust_env=False) as direct:
        await_ready(direct, endpoint + "/minio/health/ready")
        assert call("GET", path + "/file").content == original_docx
        assert call("GET", converted_path + "/file").content == original_doc
        assert call("GET", asset_path).content == derived
        with owner.session() as session:
            stored_asset = session.one(
                "SELECT bucket,object_key FROM document_assets WHERE tenant=? AND document_id=? AND asset_id=?",
                ("review-test", staged["document_id"], asset["asset_id"]),
            )
        assert stored_asset is not None
        assert (
            direct.get(
                endpoint
                + "/"
                + stored_asset["bucket"]
                + "/"
                + stored_asset["object_key"]
            ).status_code
            == 403
        )
    checks.append(
        "MinIO container recreated on retained test volume; DOCX original, DOC original and derived DOCX unchanged; unsigned derived download denied"
    )

    with owner.session(write=True) as session:
        credential = provision(session, "review-test", "outside")
    manager_cookies = httpx.Cookies(c.cookies)
    c.cookies.clear()
    login = c.post(
        "/v1/session",
        headers={"X-Requested-With": "documents"},
        json={"credential": credential},
    )
    assert login.status_code == 200
    for route in (path + "/file", converted_path + "/file", asset_path):
        response = c.get(route)
        assert response.status_code in (403, 404), response.status_code
        calls.append(
            {
                "method": "GET",
                "path": route,
                "status": response.status_code,
                "identity": "no-kb-grant",
            }
        )
    checks.append(
        "Authenticated member without KB grant cannot download DOCX/DOC original or derived asset over HTTPS"
    )
    c.cookies.clear()
    c.cookies.update(manager_cookies)
    second = upload(
        "second-staging.docx",
        docx_fixture(),
        "internal-doc-second",
        document_id=staged["document_id"],
    ).json()
    with owner.session() as session:
        row = session.one(
            "SELECT quarantine FROM doc_versions WHERE tenant=? AND document_id=? AND revision=2",
            ("review-test", staged["document_id"]),
        )
    store.delete(store.quarantine, row["quarantine"])
    store.put(store.quarantine, row["quarantine"], original_doc)
    with owner.session(write=True) as session:
        session.execute(
            """UPDATE doc_versions SET filename=?,size_bytes=?,sha256=?,media_type=?
                           WHERE tenant=? AND document_id=? AND revision=2""",
            (
                "source.doc",
                len(original_doc),
                hashlib.sha256(original_doc).hexdigest(),
                "application/msword",
                "review-test",
                staged["document_id"],
            ),
        )
    second_path, second_canonical = capture(second, original_doc)
    second_asset = second_canonical["derived_assets"][0]
    second_asset_path = second_path + "/assets/" + second_asset["asset_id"] + "/file"
    second_derived = call("GET", second_asset_path).content
    assert hashlib.sha256(second_derived).hexdigest() == second_asset["sha256"]
    prefix = stored_asset["object_key"].split("/revisions/")[0] + "/"
    original_keys = set(store.keys(store.originals, prefix))
    assert len(original_keys) == 4
    deleted = call(
        "DELETE", "/v1/documents/" + staged["document_id"], 202, headers=headers
    ).json()
    for route in (
        converted_path + "/file",
        asset_path,
        second_path + "/file",
        second_asset_path,
        converted_citation,
    ):
        call("GET", route, 404)
    hidden_hits = call(
        "POST",
        "/v1/search",
        headers=headers,
        json={"question": "Synthetic procurement policy"},
    ).json()["hits"]
    assert not any(
        "Synthetic procurement policy" in item["text"] for item in hidden_hits
    )
    checks.append(
        "Tombstone immediately denies both DOC revisions, derived assets and prior citation before physical purge"
    )
    real_delete = store.delete
    delete_calls = 0

    def fail_after_one_delete(bucket, key):
        nonlocal delete_calls
        if bucket == store.originals and key in original_keys:
            delete_calls += 1
            if delete_calls == 2:
                raise ProviderError("storage_unavailable", True)
        real_delete(bucket, key)

    with patch.object(store, "delete", side_effect=fail_after_one_delete):
        assert worker.once()
    state = call("GET", "/v1/jobs/" + deleted["job_id"]).json()
    assert state["state"] == "queued", state
    assert len(list(store.keys(store.originals, prefix))) == 3
    with owner.session(write=True) as session:
        for table in ("doc_versions", "document_assets"):
            assert (
                session.one(
                    "SELECT count(*) n FROM "
                    + table
                    + " WHERE tenant=? AND document_id=?",
                    ("review-test", staged["document_id"]),
                )["n"]
                == 2
            )
        session.execute(
            "UPDATE jobs SET wake_at=0 WHERE job_id=?", (deleted["job_id"],)
        )
    replacement = TxtWorker(worker.db, store)
    assert replacement.once()
    assert call("GET", "/v1/jobs/" + deleted["job_id"]).json()["state"] == "ready"
    assert not list(store.keys(store.originals, prefix))
    with owner.session() as session:
        for table in (
            "doc_versions",
            "document_assets",
            "canonical_documents",
            "review_revisions",
        ):
            assert (
                session.one(
                    "SELECT count(*) n FROM "
                    + table
                    + " WHERE tenant=? AND document_id=?",
                    ("review-test", staged["document_id"]),
                )["n"]
                == 0
            )
    assert call("GET", path + "/file").content == original_docx
    checks.append(
        "Injected retryable failure after one real S3 deletion retains two-revision manifest; new worker instance retries idempotently and purges all four original/derived objects"
    )
    orphan = prefix + "revisions/1/1000000000_" + "a" * 32 + ".doc"
    staged_orphan = (
        worker.prefix
        + "review-test/kb/shared/staging/1000000000_job_"
        + "b" * 32
        + ".doc"
    )
    unrelated = worker.prefix + "do-not-delete/1000000000_saved.doc"
    store.put(store.originals, orphan, original_doc)
    store.put(store.quarantine, staged_orphan, original_doc)
    store.put(store.originals, unrelated, b"Synthetic preserved marker")
    replacement.sweep()
    assert orphan not in set(store.keys(store.originals, prefix))
    assert staged_orphan not in set(store.keys(store.quarantine, worker.prefix))
    assert store.size(store.originals, unrelated) == len(b"Synthetic preserved marker")
    assert call("GET", path + "/file").content == original_docx
    checks.append(
        "Real S3 sweep removes generated old DOC orphans in originals/quarantine while preserving unrelated keys and another live document"
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "https-assets.json").write_text(
        json.dumps(
            {
                "synthetic_only": True,
                "transport": "real HTTPS + PostgreSQL restricted roles + S3",
                "docx_reader": canonical["reader_version"],
                "section_refs": references,
                "doc_sha256": hashlib.sha256(original_doc).hexdigest(),
                "derived_sha256": asset["sha256"],
                "derived_bytes": len(derived),
                "minio_recreated": True,
                "public_doc_upload_enabled": False,
                "purge": {
                    "revisions": 2,
                    "objects": 4,
                    "partial_delete_then_retry": True,
                    "manifest_retained": True,
                    "new_worker_instance": True,
                    "other_document_preserved": True,
                },
                "checks": checks,
                "calls": calls,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return checks

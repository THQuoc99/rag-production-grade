"""Probe the unchanged bridge with synthetic local links, using no network or host mounts."""

import base64
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

from app.ingest.doc_converter import (
    APPROVED_IMAGE_ID,
    _communicate_bounded,
    _sandbox,
    cleanup,
)
from app.ingest.document_formats import extract
from app.ingest.parser_process import parse_isolated

OUTPUT = Path("artifacts/T-012/api.documents.doc-converter/policy")


def run_fixture(fixture_path):
    """Run reviewed, repository-owned fixture code in the pinned test sandbox.

    Not an upload executor: callers supply a fixed local script path. The test
    entrypoint override is checked here; application entrypoint checks stay strict.
    """
    script = fixture_path.read_bytes()
    name = "doc-convert-" + uuid4().hex
    command = _sandbox(APPROVED_IMAGE_ID, name)
    command[-1:-1] = ["--entrypoint", "/usr/bin/python3"]
    command.extend(("-I", "-"))
    try:
        with tempfile.TemporaryFile() as diagnostic:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=diagnostic,
            )
            try:
                stdout = _communicate_bounded(process, script)
            except Exception:
                diagnostic.seek(0)
                print(diagnostic.read(4096).decode("utf-8", "replace"))
                raise
            if process.returncode:
                diagnostic.seek(0)
                raise RuntimeError(diagnostic.read(4096).decode("utf-8", "replace"))
        payload = json.loads(stdout)
        state = json.loads(
            subprocess.check_output(["docker", "inspect", name], timeout=5)
        )[0]
        config = state["HostConfig"]
        assert (
            state["Image"] == APPROVED_IMAGE_ID and state["State"]["Status"] == "exited"
        )
        assert config["NetworkMode"] == "none" and config["ReadonlyRootfs"]
        assert (
            not config["Binds"]
            and not config["PortBindings"]
            and not config["Privileged"]
        )
        assert state["Config"]["User"] == "65532:65532" and "ALL" in config["CapDrop"]
        assert "no-new-privileges" in config["SecurityOpt"] and not config["CapAdd"]
        assert state["Config"]["Entrypoint"] == ["/usr/bin/python3"]
        assert config["Memory"] == config["MemorySwap"] == 512 * 1024**2
        assert config["PidsLimit"] == 64 and not state["State"]["OOMKilled"]
        assert config["NanoCpus"] == 1_000_000_000
        assert config["Tmpfs"] == {
            "/work": "rw,nosuid,noexec,size=112m,uid=65532,gid=65532,mode=0700",
            "/tmp": "rw,nosuid,noexec,size=16m,uid=65532,gid=65532,mode=0700",
        }
    finally:
        cleanup(name)
    assert not subprocess.check_output(
        ["docker", "ps", "-aq", "--filter", "name=" + name], timeout=5
    ).strip()
    return payload, script


def main():
    payload, script = run_fixture(Path("tools/doc_converter/policy_fixture.py"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    raw = base64.b64decode(payload.pop("source_base64"), validate=True)
    derived = base64.b64decode(payload.pop("derived_base64"), validate=True)
    (OUTPUT / "synthetic-linked.doc").write_bytes(raw)
    (OUTPUT / "synthetic-linked.docx").write_bytes(derived)
    assert hashlib.sha256(raw).hexdigest() == payload["source_sha256"]
    assert payload["kernel_guards"] == {
        "uid": 65532,
        "no_new_privs": 1,
        "effective_caps": 0,
    }
    assert payload["retained_file_link"]["url"] == "file:///work/canary.txt"
    assert payload["cached_before_save"].strip() == "CACHED_125_SYNTHETIC"
    assert payload["hardened_load"].strip() == "CACHED_125_SYNTHETIC"
    assert payload["explicit_update_control"].strip() == "UPDATED_999_SYNTHETIC"
    assert payload["explicit_rebind_control"].strip() == "UPDATED_999_SYNTHETIC"
    with_canary = extract("linked.docx", derived)
    assert (
        "\n".join(item["text"] for item in with_canary["sources"]).strip()
        == "CACHED_125_SYNTHETIC"
    )

    previous_image = os.environ.get("RAG_DOC_CONVERTER_IMAGE")
    os.environ["RAG_DOC_CONVERTER_IMAGE"] = APPROVED_IMAGE_ID
    try:
        parsed = parse_isolated("synthetic-linked.doc", raw)
    finally:
        if previous_image is None:
            os.environ.pop("RAG_DOC_CONVERTER_IMAGE", None)
        else:
            os.environ["RAG_DOC_CONVERTER_IMAGE"] = previous_image
    application_docx = base64.b64decode(
        parsed.pop("derived_content_base64"), validate=True
    )
    assert parsed["original_format"] == "doc" and parsed["format"] == "docx"
    assert parsed["provenance"]["method"] == "converted"
    assert parsed["conversion"]["source_sha256"] == hashlib.sha256(raw).hexdigest()
    assert (
        parsed["conversion"]["output_sha256"]
        == hashlib.sha256(application_docx).hexdigest()
    )
    assert parsed["conversion"]["output_bytes"] == len(application_docx)
    assert "conversion_requires_source_comparison" in parsed["conversion"]["warnings"]
    text = "\n".join(item["text"] for item in parsed["sources"])
    assert (
        text.strip() == "CACHED_125_SYNTHETIC" and "UPDATED_999_SYNTHETIC" not in text
    )
    (OUTPUT / "application-linked.docx").write_bytes(application_docx)
    (OUTPUT / "application-parse.json").write_text(
        json.dumps(parsed, indent=2) + "\n", encoding="utf-8"
    )
    payload.update(
        image_id=APPROVED_IMAGE_ID,
        fixture_script_sha256=hashlib.sha256(script).hexdigest(),
        transport="trusted fixture entrypoint; unchanged image bridge.Session",
        container_removed=True,
        synthetic_only=True,
        linked_doc_no_update="PASS_WITH_LOCAL_POSITIVE_CONTROL",
        application_parser="PASS_FRESH_SANDBOX_WITHOUT_CANARY",
        conversion_with_live_canary="PASS_CACHED_SOURCE_TEXT",
        application_conversion=parsed["conversion"],
        macro_execution_tested=False,
        api_or_review_integration_tested=False,
    )
    (OUTPUT / "check.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload))


if __name__ == "__main__":
    main()

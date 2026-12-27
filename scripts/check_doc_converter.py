"""Exercise the real Q-028 runtime with synthetic documents only, with no host data mounts."""

import base64
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from uuid import uuid4

from app.core.errors import Problem
from app.ingest.doc_converter import convert
from app.ingest.document_formats import extract
from app.ingest.parser_process import parse_isolated

OUTPUT = Path("artifacts/T-012/api.documents.doc-converter")


def run(image, raw=b"", args=(), expected=0):
    name = "doc-synthetic-" + uuid4().hex
    command = [
        "docker",
        "run",
        "--interactive",
        "--pull",
        "never",
        "--name",
        name,
        "--network",
        "none",
        "--read-only",
        "--user",
        "65532:65532",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "64",
        "--cpus",
        "1",
        "--memory",
        "512m",
        "--memory-swap",
        "512m",
        "--tmpfs",
        "/work:rw,nosuid,noexec,size=112m,uid=65532,gid=65532,mode=0700",
        "--tmpfs",
        "/tmp:rw,nosuid,noexec,size=16m,uid=65532,gid=65532,mode=0700",
        "--env",
        "TMPDIR=/work",
        image,
        *args,
    ]
    started = time.monotonic()
    try:
        result = subprocess.run(
            command, input=raw, capture_output=True, timeout=60, check=False
        )
        state = json.loads(
            subprocess.check_output(["docker", "inspect", name], timeout=10)
        )[0]
        config = state["HostConfig"]
        assert config["NetworkMode"] == "none" and config["ReadonlyRootfs"]
        assert not config["Binds"] and not config["PortBindings"]
        assert state["Config"]["User"] == "65532:65532" and "ALL" in config["CapDrop"]
        assert state["Config"]["Entrypoint"] == [
            "/usr/bin/python3",
            "-I",
            "/opt/doc-converter/bridge.py",
        ]
        assert not config["Privileged"] and not config["CapAdd"]
        assert "no-new-privileges" in config["SecurityOpt"]
        assert config["Memory"] == 512 * 1024**2 and config["PidsLimit"] == 64
        assert not state["State"]["OOMKilled"]
        if len(result.stdout) > 9 * 1024**2:
            raise AssertionError("unbounded converter stdout")
        payload = json.loads(result.stdout)
        if result.returncode != expected:
            raise AssertionError(
                {
                    "exit": result.returncode,
                    "payload": payload,
                    "stderr": result.stderr.decode("utf-8")[:500],
                }
            )
        return payload, {
            "exit": result.returncode,
            "host_elapsed_seconds": round(time.monotonic() - started, 3),
            "container_config_verified": True,
            "stderr_bytes": len(result.stderr),
        }
    finally:
        subprocess.run(
            ["docker", "rm", "--force", name],
            capture_output=True,
            timeout=15,
            check=False,
        )


def content(payload):
    raw = base64.b64decode(payload["output_base64"], validate=True)
    assert len(raw) == payload["output_bytes"] <= 6 * 1024**2
    assert hashlib.sha256(raw).hexdigest() == payload["output_sha256"]
    return raw


def password_fixture(image):
    """Create a password-protected synthetic Word97 file inside the pinned sandbox."""
    name = "doc-synthetic-password-" + uuid4().hex
    source = """
import base64
import sys
from pathlib import Path
sys.path.insert(0, "/opt/doc-converter")
from bridge import Session
with Session() as office:
    document = office.load("private:factory/swriter")
    try:
        document.getText().setString("Synthetic password converter test. No real data.")
        document.storeAsURL(Path("/work/locked.doc").as_uri(), office.properties(
            FilterName="MS Word 97", Password="Synthetic-only-42!", Overwrite=False
        ))
    finally:
        document.close(True)
raw = Path("/work/locked.doc").read_bytes()
if not raw.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
    raise RuntimeError("synthetic password fixture is not OLE")
print(base64.b64encode(raw).decode("ascii"))
"""
    command = [
        "docker",
        "run",
        "--interactive",
        "--pull",
        "never",
        "--name",
        name,
        "--network",
        "none",
        "--read-only",
        "--user",
        "65532:65532",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "64",
        "--cpus",
        "1",
        "--memory",
        "512m",
        "--memory-swap",
        "512m",
        "--tmpfs",
        "/work:rw,nosuid,noexec,size=112m,uid=65532,gid=65532,mode=0700",
        "--tmpfs",
        "/tmp:rw,nosuid,noexec,size=16m,uid=65532,gid=65532,mode=0700",
        "--env",
        "TMPDIR=/work",
        "--entrypoint",
        "/usr/bin/python3",
        image,
        "-I",
        "-",
    ]
    try:
        result = subprocess.run(
            command,
            input=source.encode("utf-8"),
            capture_output=True,
            timeout=60,
            check=False,
        )
        state = json.loads(
            subprocess.check_output(["docker", "inspect", name], timeout=10)
        )[0]
        config = state["HostConfig"]
        assert state["Image"] == image and state["State"]["Status"] == "exited"
        assert config["NetworkMode"] == "none" and config["ReadonlyRootfs"]
        assert not config["Binds"] and not config["PortBindings"]
        assert state["Config"]["User"] == "65532:65532" and "ALL" in config["CapDrop"]
        assert not config["Privileged"] and not config["CapAdd"]
        assert "no-new-privileges" in config["SecurityOpt"]
        assert config["Memory"] == 512 * 1024**2 and config["PidsLimit"] == 64
        if result.returncode != 0:
            raise AssertionError(result.stderr.decode("utf-8", "replace")[:500])
        raw = base64.b64decode(result.stdout.strip(), validate=True)
        if not raw.startswith(bytes.fromhex("d0cf11e0a1b11ae1")):
            raise AssertionError("synthetic password fixture is not OLE")
        return raw, {
            "generator_container_verified": True,
            "input_bytes": len(raw),
        }
    finally:
        subprocess.run(
            ["docker", "rm", "--force", name],
            capture_output=True,
            timeout=15,
            check=False,
        )


def reject_password_fixture(image, raw):
    name = "doc-convert-" + uuid4().hex
    converter_name = os.environ.get("RAG_DOC_CONVERTER_CONTAINER")
    os.environ["RAG_DOC_CONVERTER_CONTAINER"] = name
    try:
        try:
            convert(raw, image=image)
        except Problem as error:
            if error.code != "converter_failed":
                raise AssertionError(
                    f"unexpected password fixture result: {error.code}"
                )
        else:
            raise AssertionError("password-protected DOC unexpectedly converted")
    finally:
        if converter_name is None:
            os.environ.pop("RAG_DOC_CONVERTER_CONTAINER", None)
        else:
            os.environ["RAG_DOC_CONVERTER_CONTAINER"] = converter_name
    containers = (
        subprocess.check_output(
            ["docker", "ps", "-a", "--format", "{{.Names}}"], timeout=10
        )
        .decode("utf-8")
        .splitlines()
    )
    if name in containers:
        raise AssertionError("password fixture converter container was not cleaned")
    return {"conversion_error": "converter_failed", "container_cleaned": True}


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    build = json.loads(
        Path("artifacts/T-012/doc-converter-build/build-result.json").read_text(
            encoding="utf-8"
        )
    )
    image = build["image_id"]
    source = Path("tools/doc_converter/bridge.py").read_text(encoding="utf-8")
    assert build["bridge_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    fixture, fixture_state = run(image, args=("--fixture",))
    original = content(fixture)
    assert original.startswith(bytes.fromhex("d0cf11e0a1b11ae1"))
    (OUTPUT / "synthetic-original.doc").write_bytes(original)
    converted, converted_state = run(image, original)
    assert converted["source_sha256"] == hashlib.sha256(original).hexdigest()
    docx = content(converted)
    (OUTPUT / "synthetic-converted.docx").write_bytes(docx)
    (OUTPUT / "conversion-before-parse.json").write_text(
        json.dumps(
            {k: v for k, v in converted.items() if k != "output_base64"}, indent=2
        )
        + "\n",
        encoding="utf-8",
    )
    parsed = extract("synthetic.docx", docx)
    text = "\n".join(item["text"] for item in parsed["sources"])
    for value in (
        "Synthetic procurement policy",
        "INV-125",
        "48 hours",
        "125 million VND",
        "975",
    ):
        assert value in text, (value, text)
    assert any(item["kind"] == "table_row" for item in parsed["sources"])
    os.environ["RAG_DOC_CONVERTER_IMAGE"] = image
    parser_started = time.monotonic()
    application_parse = parse_isolated("synthetic.doc", original, timeout=40)
    application_parser_state = {
        "elapsed_seconds": round(time.monotonic() - parser_started, 3),
        "format": application_parse["format"],
        "original_format": application_parse["original_format"],
        "provenance": application_parse["provenance"],
        "conversion": application_parse["conversion"],
        "source_count": len(application_parse["sources"]),
    }
    derived_content = base64.b64decode(
        application_parse["derived_content_base64"], validate=True
    )
    assert len(derived_content) == application_parse["conversion"]["output_bytes"]
    assert (
        hashlib.sha256(derived_content).hexdigest()
        == application_parse["conversion"]["output_sha256"]
    )
    application_parser_state["derived_content_verified"] = True
    application_parser_state["derived_bytes"] = len(derived_content)
    assert application_parser_state["format"] == "docx"
    assert application_parser_state["original_format"] == "doc"
    assert application_parser_state["provenance"]["method"] == "converted"
    assert (
        application_parser_state["conversion"]["source_sha256"]
        == hashlib.sha256(original).hexdigest()
    )
    assert len(application_parse["sources"]) == len(parsed["sources"])
    denied, denied_state = run(image, b"Not a Word document", expected=1)
    assert denied["error"] == "conversion_failed"
    corrupt, corrupt_state = run(
        image, bytes.fromhex("d0cf11e0a1b11ae1") + bytes(512), expected=1
    )
    assert corrupt["error"] == "conversion_failed"
    password_raw, password_state = password_fixture(image)
    (OUTPUT / "synthetic-password.doc").write_bytes(password_raw)
    password_result = reject_password_fixture(image, password_raw)
    password_state.update(password_result)
    (OUTPUT / "synthetic-original.doc").write_bytes(original)
    (OUTPUT / "synthetic-converted.docx").write_bytes(docx)
    report = {
        "image_id": image,
        "bridge_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "fixture": {k: v for k, v in fixture.items() if k != "output_base64"},
        "fixture_state": fixture_state,
        "conversion": {k: v for k, v in converted.items() if k != "output_base64"},
        "conversion_state": converted_state,
        "invalid_input": denied_state,
        "corrupt_ole": corrupt_state,
        "password_doc": password_state,
        "parsed_sources": len(parsed["sources"]),
        "application_parser": application_parser_state,
        "real_documents_or_production": False,
        "macro_execution_tested": False,
        "api_or_review_integration_tested": False,
    }
    (OUTPUT / "check.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()

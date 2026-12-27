"""Pinned, local LibreOffice conversion inside a disposable Docker sandbox."""

import base64
import hashlib
import json
import os
import re
import subprocess
import threading
import time
from uuid import uuid4

from app.core.errors import Problem

MAX_INPUT = 6 * 1024**2
MAX_OUTPUT = 6 * 1024**2
MAX_STDOUT = 9 * 1024**2
OLE = bytes.fromhex("d0cf11e0a1b11ae1")
APPROVED_IMAGE_ID = (
    "sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b"
)
ENGINE_PREFIX = "LibreOffice 26.8.3.1"
CONVERTER_TIMEOUT = 32
CONTAINER_NAME = re.compile(r"^doc-convert-[0-9a-f]{32}$")
READ_SIZE = 64 * 1024
SANDBOX_TMPFS = {
    "/work": "rw,nosuid,noexec,size=112m,uid=65532,gid=65532,mode=0700",
    "/tmp": "rw,nosuid,noexec,size=16m,uid=65532,gid=65532,mode=0700",
}


def _image(value=None):
    image = value or os.environ.get("RAG_DOC_CONVERTER_IMAGE", "")
    if image != APPROVED_IMAGE_ID:
        raise Problem(503, "converter_unavailable")
    return image


def _sandbox(image, name):
    return [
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
        "/work:" + SANDBOX_TMPFS["/work"],
        "--tmpfs",
        "/tmp:" + SANDBOX_TMPFS["/tmp"],
        "--env",
        "TMPDIR=/work",
        image,
    ]


def _container_name(value=None):
    name = value or os.environ.get("RAG_DOC_CONVERTER_CONTAINER")
    if name is None:
        return "doc-convert-" + uuid4().hex
    if not CONTAINER_NAME.fullmatch(name):
        raise Problem(503, "converter_unavailable")
    return name


def cleanup(name):
    """Remove one generated job container; a missing name is already clean."""
    if not CONTAINER_NAME.fullmatch(name):
        raise Problem(503, "converter_cleanup_failed")
    try:
        result = subprocess.run(
            ["docker", "rm", "--force", name],
            capture_output=True,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return
    except subprocess.SubprocessError:
        raise Problem(503, "converter_cleanup_failed") from None
    if result.returncode == 0 or b"No such container" in result.stderr:
        return
    raise Problem(503, "converter_cleanup_failed")


def _kill(process):
    try:
        if process.poll() is None:
            process.kill()
    except OSError:
        pass


def _communicate_bounded(process, raw):
    """Pump stdin/stdout concurrently and stop before stdout can grow without bound."""
    output = bytearray()
    overflow = threading.Event()
    reader_done = threading.Event()
    writer_done = threading.Event()
    reader_errors = []

    def read_output():
        try:
            while True:
                chunk = process.stdout.read1(READ_SIZE)
                if not chunk:
                    break
                if len(output) + len(chunk) > MAX_STDOUT:
                    overflow.set()
                    break
                output.extend(chunk)
        except (OSError, ValueError) as error:
            reader_errors.append(error)
            overflow.set()
        finally:
            reader_done.set()

    def write_input():
        try:
            process.stdin.write(raw)
            process.stdin.flush()
        except (OSError, ValueError):
            pass
        finally:
            try:
                process.stdin.close()
            except (OSError, ValueError):
                pass
            writer_done.set()

    reader = threading.Thread(target=read_output, name="doc-converter-output")
    writer = threading.Thread(target=write_input, name="doc-converter-input")
    reader.start()
    writer.start()
    deadline = time.monotonic() + CONVERTER_TIMEOUT
    timed_out = False
    try:
        while process.poll() is None:
            if overflow.is_set():
                _kill(process)
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                _kill(process)
                break
            overflow.wait(min(0.01, remaining))
        process.wait()
        reader.join(timeout=2)
        writer.join(timeout=2)
        if reader.is_alive() or writer.is_alive():
            raise Problem(422, "converter_failed")
        if timed_out:
            raise Problem(422, "converter_timeout")
        if overflow.is_set():
            if reader_errors:
                raise Problem(422, "converter_failed")
            raise Problem(413, "converter_output_limit")
        return bytes(output)
    finally:
        if process.poll() is None:
            _kill(process)
            process.wait()
        for stream in (process.stdout, process.stdin):
            if stream and not stream.closed:
                try:
                    stream.close()
                except (OSError, ValueError):
                    pass
        if not reader_done.is_set() or not writer_done.is_set():
            reader.join(timeout=2)
            writer.join(timeout=2)


def _inspect(name, image):
    try:
        result = subprocess.run(
            ["docker", "inspect", name], capture_output=True, timeout=5, check=True
        )
        state = json.loads(result.stdout)[0]
        config = state["HostConfig"]
        image_config = state["Config"]
        secure = (
            state["Image"] == image
            and state["State"]["Status"] == "exited"
            and not state["State"]["OOMKilled"]
            and config["NetworkMode"] == "none"
            and config["ReadonlyRootfs"]
            and not config.get("Binds")
            and not config.get("Mounts")
            and not config.get("VolumesFrom")
            and isinstance(state.get("Mounts"), list)
            and all(
                isinstance(mount, dict)
                and mount.get("Type") == "tmpfs"
                and mount.get("Destination") in SANDBOX_TMPFS
                for mount in state["Mounts"]
            )
            and not config.get("PortBindings")
            and not config.get("CapAdd")
            and "ALL" in config.get("CapDrop", [])
            and not config["Privileged"]
            and "no-new-privileges" in config.get("SecurityOpt", [])
            and config["Memory"] == 512 * 1024**2
            and config["MemorySwap"] == 512 * 1024**2
            and config["PidsLimit"] == 64
            and config.get("NanoCpus") == 1_000_000_000
            and config.get("Tmpfs") == SANDBOX_TMPFS
            and image_config["User"] == "65532:65532"
            and image_config["Entrypoint"]
            == ["/usr/bin/python3", "-I", "/opt/doc-converter/bridge.py"]
        )
        if not secure:
            raise Problem(503, "converter_sandbox_unverified")
    except Problem:
        raise
    except (
        IndexError,
        KeyError,
        TypeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ):
        raise Problem(503, "converter_sandbox_unverified") from None


def convert(raw: bytes, image=None) -> dict:
    """Return verified DOCX bytes and converter provenance for a legacy DOC."""
    if not raw or len(raw) > MAX_INPUT or not raw.startswith(OLE):
        raise Problem(422, "invalid_doc_input")
    image = _image(image)
    name = _container_name()
    process = None
    try:
        process = subprocess.Popen(
            _sandbox(image, name),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        stdout = _communicate_bounded(process, raw)
        if len(stdout) > MAX_STDOUT:
            raise Problem(413, "converter_output_limit")
        if process.returncode != 0:
            raise Problem(422, "converter_failed")
        _inspect(name, image)
        try:
            result = json.loads(stdout)
            output = base64.b64decode(result["output_base64"], validate=True)
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            raise Problem(422, "converter_failed") from None
        if (
            result.get("operation") != "doc_to_docx"
            or result.get("profile") != "uno-word97-docx-v1"
            or not result.get("engine", "").startswith(ENGINE_PREFIX)
            or result.get("requested_macro_policy") != "NEVER_EXECUTE"
            or result.get("requested_update_policy") != "NO_UPDATE"
            or result.get("kernel_guards")
            != {"uid": 65532, "no_new_privs": 1, "effective_caps": 0}
            or not output.startswith(b"PK\x03\x04")
            or not 0 < len(output) <= MAX_OUTPUT
            or len(output) != result.get("output_bytes")
            or hashlib.sha256(raw).hexdigest() != result.get("source_sha256")
            or hashlib.sha256(output).hexdigest() != result.get("output_sha256")
        ):
            raise Problem(422, "converter_failed")
        return {
            "content": output,
            "engine": "LibreOffice",
            "engine_version": result["engine"],
            "profile": result["profile"],
            "source_sha256": result["source_sha256"],
            "output_sha256": result["output_sha256"],
            "output_bytes": result["output_bytes"],
            "elapsed_seconds": result.get("elapsed_seconds"),
            "warnings": result.get("warnings", []),
        }
    except FileNotFoundError:
        raise Problem(503, "converter_unavailable") from None
    except subprocess.TimeoutExpired:
        raise Problem(422, "converter_timeout") from None
    except Problem:
        raise
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ):
        raise Problem(422, "converter_failed") from None
    finally:
        if process is not None and process.poll() is None:
            try:
                process.kill()
            except OSError:
                pass
            process.wait()
        if process is not None:
            for stream in (process.stdin, process.stdout):
                if stream and not stream.closed:
                    stream.close()
            cleanup(name)

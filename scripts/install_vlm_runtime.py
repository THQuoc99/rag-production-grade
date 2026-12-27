"""Q-029 exact approved artifacts only. Does not extract or execute binaries."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
REVISION = "52d6c8ffea26cc873ac5ad116f8631268d7eb503"
BASE = f"https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct-GGUF/resolve/{REVISION}/"
RUNTIME = "llama-b13718-bin-win-vulkan-x64.zip"
APPROVED = {
    RUNTIME: (
        31191918,
        "5d23e70dfc05201518b05ec7d5b3f475c8a068febf9faf86e79d6d717597f5af",
        "https://github.com/ggml-org/llama.cpp/releases/download/b13718/" + RUNTIME,
    ),
    "Qwen3VL-2B-Instruct-Q4_K_M.gguf": (
        1107409952,
        "089d75c52f4b7ffc56ba998ffc50aae89fcafc755f9e7208aacca281dca6c2ae",
        BASE + "Qwen3VL-2B-Instruct-Q4_K_M.gguf",
    ),
    "mmproj-Qwen3VL-2B-Instruct-F16.gguf": (
        819394848,
        "c3d5afbef5287953acd57b4043d2269456e5761a4eaccb3b71b062996970aea5",
        BASE + "mmproj-Qwen3VL-2B-Instruct-F16.gguf",
    ),
}


def verify(path, size, expected):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError("Q029 file missing or size mismatch; existing file preserved")
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError("Q029 SHA256 mismatch; existing file preserved")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    proposal = json.loads(
        (ROOT / "artifacts/T-014/runtime-review/proposal.json").read_text(
            encoding="utf-8"
        )
    )
    files = proposal["files"]
    if len(files) != 3 or {f["filename"] for f in files} != set(APPROVED):
        raise ValueError("Q029 proposal differs from approved group")
    for item in files:
        if (item["bytes"], item["sha256"], item["url"]) != APPROVED[item["filename"]]:
            raise ValueError("Q029 proposal pin mismatch")
    target = ROOT / "models/vlm-q029"
    if not target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Q029 target outside repository")
    if not args.verify_only:
        target.mkdir(parents=True, exist_ok=True)
    installed = []
    for item in files:
        name = item["filename"]
        size, checksum, url = APPROVED[name]
        path = target / name
        reused = path.exists()
        if not reused and not args.verify_only:
            partial = path.with_name(path.name + "." + uuid4().hex + ".Q029.part")
            print(
                json.dumps({"file": name, "state": "downloading", "bytes": size}),
                flush=True,
            )
            with urlopen(url, timeout=60) as response, partial.open("xb") as stream:
                if urlsplit(response.url).scheme != "https":
                    raise ValueError("Q029 non-HTTPS redirect")
                total = 0
                next_progress = 128 * 1024**2
                while chunk := response.read(min(1024**2, size - total + 1)):
                    total += len(chunk)
                    if total > size:
                        raise ValueError("Q029 download exceeded approved byte limit")
                    stream.write(chunk)
                    if total >= next_progress:
                        print(
                            json.dumps({"file": name, "received_bytes": total}),
                            flush=True,
                        )
                        next_progress += 128 * 1024**2
            verify(partial, size, checksum)
            os.link(partial, path)  # Atomic exclusive install, never replace a path.
            partial.unlink()  # Only this invocation's verified temporary file.
        verify(path, size, checksum)
        installed.append(
            item | {"path": path.relative_to(ROOT).as_posix(), "verified": True}
        )
        print(
            json.dumps({"file": name, "state": "sha256_verified", "reused": reused}),
            flush=True,
        )
    report = {
        "approval": "Q-029 explicit user approval, exact ADR-012 three artifacts",
        "scope": "synthetic local development/benchmark only",
        "files": installed,
        "binary_extracted": False,
        "binary_executed": False,
        "inference_run": False,
        "python_dependencies_changed": False,
        "production": False,
    }
    output = ROOT / "artifacts/T-014/local-runtime"
    output.mkdir(parents=True, exist_ok=True)
    (output / "installed.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

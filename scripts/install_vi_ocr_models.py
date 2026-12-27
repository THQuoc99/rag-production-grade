"""Q-030: install only the approved Vietnamese recognizer and dictionary."""

import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
from uuid import uuid4

REVISION = "6bf8e49a3e20eefc3b1f719b49038d22cba57706"
REPOSITORY = "dekthedev/PP-OCRv5-mobile-rec-vi-synth-RK3588"
BASE = f"https://huggingface.co/{REPOSITORY}/resolve/{REVISION}/"
APPROVED = {
    "ppocrv5_vi_rec.onnx": (
        8068048,
        "7b024adc9b764447ed81704bf845c84ceb493bdf69b2f0053af2d29c184b84a3",
    ),
    "vi_dict.txt": (
        2976,
        "0081e7f08724242c40ca7be750260c158c2431a120db5f7e1bdff8a5afaba76d",
    ),
}


def verified(path, size, checksum):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
        raise ValueError("Q030 existing file is not the approved artifact; preserved")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != checksum:
            raise ValueError("Q030 sha256 mismatch; file preserved")


def main():
    root = Path(__file__).resolve().parents[1]
    proposal = json.loads(
        (root / "artifacts/T-013/recognizer-review/proposal.json").read_text(
            encoding="utf-8"
        )
    )
    assert proposal["repository"] == REPOSITORY and proposal["revision"] == REVISION
    assert len(proposal["files"]) == 2
    assert {f["filename"] for f in proposal["files"]} == set(APPROVED)
    for item in proposal["files"]:
        size, checksum = APPROVED[item["filename"]]
        assert (item["bytes"], item["sha256"], item["url"]) == (
            size,
            checksum,
            BASE + item["filename"],
        )
    target = root / "models/ocr-vi"
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError("Q030 target outside repository")
    target.mkdir(parents=True, exist_ok=True)
    files = []
    for item in proposal["files"]:
        path = target / item["filename"]
        size, checksum = APPROVED[item["filename"]]
        reused = path.exists()
        if reused:
            verified(path, size, checksum)
        else:
            partial = path.with_name(path.name + "." + uuid4().hex + ".Q030.part")
            with urlopen(item["url"], timeout=45) as response, partial.open(
                "xb"
            ) as stream:
                if urlsplit(response.url).scheme != "https":
                    raise ValueError("Q030 non-HTTPS redirect")
                total = 0
                while chunk := response.read(min(1024 * 1024, size - total + 1)):
                    total += len(chunk)
                    if total > size:
                        raise ValueError("Q030 byte limit exceeded")
                    stream.write(chunk)
            verified(partial, size, checksum)
            # Same-directory hard link installs atomically without replacing any
            # existing path. Only this invocation's verified partial is removed.
            os.link(partial, path)
            partial.unlink()
        verified(path, size, checksum)
        files.append(
            {
                **item,
                "path": str(path.relative_to(root)).replace("\\", "/"),
                "verified": True,
            }
        )
        print(
            json.dumps(
                {
                    "file": item["filename"],
                    "bytes": size,
                    "sha256_verified": True,
                    "reused": reused,
                }
            ),
            flush=True,
        )
    report = {
        "approval": "Q-030 only; user: Chi duyet Q-030",
        "scope": "synthetic local development/benchmark only",
        "repository": REPOSITORY,
        "revision": REVISION,
        "files": files,
        "python_dependencies_changed": False,
        "production": False,
        "inference_verified": False,
    }
    artifact = root / "artifacts/T-013/vietnamese-runtime"
    artifact.mkdir(parents=True, exist_ok=True)
    for output in (target / "manifest.json", artifact / "installed.json"):
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

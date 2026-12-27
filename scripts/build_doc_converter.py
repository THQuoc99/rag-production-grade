"""Q-028: fetch only the reviewed archives, verify bytes, and build the synthetic-only runtime."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import time
from urllib.request import urlopen

CONTEXT = Path("artifacts/T-012/doc-converter-build")
TAG = "rag-doc-converter-runtime:t012-26.8.3.1"
INVENTORY_SHA256 = "8e6a62c8e080f9121d274824193a7ba1cfe4b48d990560b11cccd966d4434cd4"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive(package):
    checksum = package["SHA256"]
    size = int(package["Size"])
    name = package["Filename"]
    if (
        not re.fullmatch(r"[0-9a-f]{64}", checksum)
        or not 0 < size <= 64 * 1024**2
        or not name.startswith("pool/")
        or ".." in PurePosixPath(name).parts
    ):
        raise ValueError("invalid reviewed archive descriptor")
    target = CONTEXT / "debs" / (checksum + ".deb")
    if target.is_file() and target.stat().st_size == size and digest(target) == checksum:
        return {
            "package": package["Package"],
            "version": package["Version"],
            "sha256": checksum,
            "bytes": size,
        }
    base = (
        "https://security.debian.org/debian-security/"
        if name.startswith("pool/updates/")
        else "https://deb.debian.org/debian/"
    )
    partial = target.with_suffix(".part")
    total = 0
    calculated = hashlib.sha256()
    with urlopen(base + name, timeout=30) as response, partial.open("wb") as output:
        while data := response.read(1024**2):
            total += len(data)
            if total > size:
                raise ValueError("archive size exceeded")
            calculated.update(data)
            output.write(data)
    if total != size or calculated.hexdigest() != checksum:
        raise ValueError("archive size/SHA256 mismatch: " + package["Package"])
    partial.replace(target)
    return {
        "package": package["Package"],
        "version": package["Version"],
        "sha256": checksum,
        "bytes": size,
    }


def main():
    started = time.monotonic()
    (CONTEXT / "debs").mkdir(parents=True, exist_ok=True)
    inventory = Path("tools/doc_converter/packages.lock.json")
    if digest(inventory) != INVENTORY_SHA256:
        raise ValueError("Q-028 inventory changed; review delta first")
    packages = json.loads(inventory.read_text(encoding="utf-8"))
    if len(packages["packages"]) != 201:
        raise ValueError("reviewed Q-028 package count changed; review delta first")
    with ThreadPoolExecutor(max_workers=3) as pool:
        verified = list(pool.map(archive, packages["packages"]))
    (CONTEXT / "download-verified.json").write_text(
        json.dumps(verified, indent=2) + "\n", encoding="utf-8"
    )
    source = Path("tools/doc_converter/Dockerfile")
    shutil.copyfile(source, CONTEXT / "Dockerfile")
    bridge = Path("tools/doc_converter/bridge.py")
    shutil.copyfile(bridge, CONTEXT / "bridge.py")
    (CONTEXT / ".dockerignore").write_text(
        "*\n!Dockerfile\n!bridge.py\n!debs\n!debs/*.deb\n", encoding="ascii"
    )
    command = [
        "docker",
        "build",
        "--network",
        "none",
        "--progress",
        "plain",
        "--tag",
        TAG,
        "--iidfile",
        str((CONTEXT / "image-id.txt").resolve()),
        str(CONTEXT.resolve()),
    ]
    with (CONTEXT / "build.log").open("wb") as log:
        result = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, timeout=600)
    if result.returncode:
        raise RuntimeError(f"build exit {result.returncode}; inspect {CONTEXT / 'build.log'}")
    image = (CONTEXT / "image-id.txt").read_text(encoding="ascii").strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("invalid image ID")
    installed_text = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "--pull",
            "never",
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
            "16",
            "--memory",
            "32m",
            "--entrypoint",
            "/usr/bin/dpkg-query",
            image,
            "-W",
            "-f=${binary:Package}\t${Version}\n",
        ],
        timeout=30,
        encoding="utf-8",
    )
    installed = dict(line.split("\t", 1) for line in installed_text.splitlines())
    normalized = {name.split(":", 1)[0]: value for name, value in installed.items()}
    for package in packages["packages"]:
        if normalized.get(package["Package"]) != package["Version"]:
            raise ValueError("installed group version mismatch: " + package["Package"])
    (CONTEXT / "installed-packages.json").write_text(
        json.dumps(installed, indent=2) + "\n", encoding="utf-8"
    )
    report = {
        "approval": "Q-028 synthetic-sandbox-only",
        "tag": TAG,
        "image_id": image,
        "verified_archives": len(verified),
        "archive_bytes": sum(p["bytes"] for p in verified),
        "dockerfile_sha256": digest(source),
        "bridge_sha256": digest(bridge),
        "inventory_sha256": digest(inventory),
        "installed_package_count_including_base": len(installed),
        "reviewed_201_versions_match_installed": True,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "production_or_real_document_permission": False,
    }
    (CONTEXT / "build-result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()

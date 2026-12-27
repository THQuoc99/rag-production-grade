"""Read official container/APT metadata. Never pull an image or install/execute candidates."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.request import Request, urlopen
from uuid import uuid4

OUTPUT = Path("artifacts/document-intelligence/20261225")
EXISTING_IMAGE = "e6d8e5e37ceb"
PACKAGES = (
    "libreoffice-writer-nogui=4:26.8.3.1-0+deb13u1",
    "python3-uno=4:26.8.3.1-0+deb13u1",
    "fonts-liberation=1:2.1.5-3",
)
INDEX_ACCEPT = ", ".join(
    (
        "application/vnd.oci.image.index.v1+json",
        "application/vnd.docker.distribution.manifest.list.v2+json",
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    )
)


def fetch(url, headers=None):
    with urlopen(Request(url, headers=headers or {}), timeout=30) as response:
        raw = response.read(4 * 1024**2 + 1)
        if len(raw) > 4 * 1024**2:
            raise ValueError("metadata response too large")
        return raw


def registry():
    token = json.loads(
        fetch(
            "https://auth.docker.io/token?service=registry.docker.io&scope=repository:library/debian:pull"
        )
    )["token"]
    headers = {"Authorization": "Bearer " + token, "Accept": INDEX_ACCEPT}
    base = "https://registry-1.docker.io/v2/library/debian/manifests/"
    raw = fetch(base + "trixie-slim", headers)
    index = json.loads(raw)
    selected = [
        m for m in index["manifests"] if m.get("platform") == {"architecture": "amd64", "os": "linux"}
    ]
    if len(selected) != 1:
        raise ValueError("ambiguous Linux amd64 manifest")
    digest = selected[0]["digest"]
    manifest_raw = fetch(base + digest, headers)
    if "sha256:" + hashlib.sha256(manifest_raw).hexdigest() != digest:
        raise ValueError("manifest integrity mismatch")
    manifest = json.loads(manifest_raw)
    return {
        "repository": "docker.io/library/debian",
        "tag_observed": "trixie-slim",
        "index_sha256": hashlib.sha256(raw).hexdigest(),
        "platform": "linux/amd64",
        "manifest_digest": digest,
        "manifest": manifest,
        "compressed_layer_bytes": sum(layer["size"] for layer in manifest["layers"]),
        "image_pulled": False,
    }


def apt_metadata():
    # Only Debian-signed repositories. Ignore the host image's PostgreSQL repository.
    script = """set -eu
cat > /tmp/sources.list <<'SOURCES'
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie main
deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://security.debian.org/debian-security trixie-security main
SOURCES
apt_opts='-o Dir::Etc::sourcelist=/tmp/sources.list -o Dir::Etc::sourceparts=- -o APT::Sandbox::User=root -o Acquire::Retries=0 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o Acquire::https::CaInfo=/research-ca.pem -o Acquire::Languages=none -o APT::Update::Error-Mode=any'
apt-get $apt_opts update
printf '\\n__PLAN__\\n'
apt-get $apt_opts -s --no-install-recommends -o Dir::State::status=/dev/null install "$@" > /tmp/plan
cat /tmp/plan
awk '/^Inst / {print $2 "=" substr($3,2)}' /tmp/plan > /tmp/packages
printf '\\n__METADATA__\\n'
xargs apt-cache $apt_opts show < /tmp/packages
"""
    name = "doc-research-" + uuid4().hex[:12]
    # Existing public CA bundle, mounted read-only. Never turn off TLS or APT signatures.
    ca_file = Path(".venv/Lib/site-packages/certifi/cacert.pem").resolve(strict=True)
    args = [
        "docker",
        "run",
        "--rm",
        "--pull",
        "never",
        "--name",
        name,
        "--read-only",
        "--mount",
        f"type=bind,source={ca_file},target=/research-ca.pem,readonly",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "32",
        "--memory",
        "256m",
        "--cpus",
        "1",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--tmpfs",
        "/var/lib/apt/lists:rw,noexec,nosuid,size=192m",
        "--tmpfs",
        "/var/cache/apt:rw,noexec,nosuid,size=32m",
        "--entrypoint",
        "/bin/sh",
        EXISTING_IMAGE,
        "-c",
        script,
        "metadata-only",
        *PACKAGES,
    ]
    try:
        process = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "--force", name], capture_output=True, timeout=30)
        raise
    (OUTPUT / "doc-converter-apt.log").write_bytes(process.stdout)
    if process.returncode:
        raise RuntimeError(
            f"metadata container exit {process.returncode}; inspect doc-converter-apt.log"
        )
    text = process.stdout.decode("utf-8")
    plan, metadata = text.split("\n__PLAN__\n", 1)[1].split("\n__METADATA__\n", 1)
    expected = set(re.findall(r"^Inst (\S+) \((\S+)", plan, re.M))
    result = []
    for stanza in metadata.strip().split("\n\n"):
        values = dict(
            line.split(": ", 1)
            for line in stanza.splitlines()
            if ": " in line and not line.startswith(" ")
        )
        if (values.get("Package"), values.get("Version")) not in expected:
            continue
        fields = {
            key: values[key]
            for key in (
                "Package",
                "Version",
                "Architecture",
                "Size",
                "Installed-Size",
                "Filename",
                "SHA256",
            )
        }
        fields["Source"] = values.get("Source", values["Package"])
        if not re.fullmatch(r"[0-9a-f]{64}", fields["SHA256"]):
            raise ValueError("missing package SHA256")
        result.append(fields)
    if {(r["Package"], r["Version"]) for r in result} != expected:
        raise ValueError("incomplete dependency metadata")
    return {
        "roots": PACKAGES,
        "packages": result,
        "compressed_deb_bytes": sum(int(p["Size"]) for p in result),
        "installed_kib": sum(int(p["Installed-Size"]) for p in result),
        "resolver_basis": "Empty dpkg status; conservative closure, not a slim-image installation diff",
        "research_image": EXISTING_IMAGE,
        "packages_installed_or_executed": False,
    }


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    image = registry()
    (OUTPUT / "doc-converter-base.json").write_text(json.dumps(image, indent=2) + "\n", encoding="utf-8")
    packages = apt_metadata()
    (OUTPUT / "doc-converter-packages.json").write_text(
        json.dumps(packages, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "base": image["manifest_digest"],
                "packages": len(packages["packages"]),
                "deb_bytes": packages["compressed_deb_bytes"],
                "installed_kib": packages["installed_kib"],
            }
        )
    )


if __name__ == "__main__":
    main()

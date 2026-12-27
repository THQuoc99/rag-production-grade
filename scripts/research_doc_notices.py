"""Read missing notices from SHA-pinned Debian archives without installing/extracting to disk."""

import hashlib
from io import BytesIO
import json
import re
import tarfile
from urllib.request import urlopen

from scripts.research_doc_converter import OUTPUT

SELECTION = {
    "libreoffice": "libreoffice-common",
    "libxcb": "libxcb1",
    "libxcrypt": "libcrypt1",
    "shadow": "passwd",
}


def read_notices(package):
    name = package["Filename"]
    if not name.startswith("pool/") or ".." in name.split("/"):
        raise ValueError("unexpected Debian package path")
    base = (
        "https://security.debian.org/debian-security/"
        if name.startswith("pool/updates/")
        else "https://deb.debian.org/debian/"
    )
    url = base + name
    with urlopen(url, timeout=30) as response:
        raw = response.read(32 * 1024**2 + 1)
    if len(raw) != int(package["Size"]) or hashlib.sha256(raw).hexdigest() != package["SHA256"]:
        raise ValueError("Debian archive integrity mismatch")
    if not raw.startswith(b"!<arch>\n"):
        raise ValueError("invalid ar archive")
    offset = 8
    data = None
    while offset < len(raw):
        header = raw[offset : offset + 60]
        if len(header) != 60 or header[-2:] != b"`\n":
            raise ValueError("invalid ar header")
        size = int(header[48:58])
        if size < 0 or offset + 60 + size > len(raw):
            raise ValueError("invalid ar member bounds")
        if header[:16].decode("ascii").strip().rstrip("/") in {"data.tar.xz", "data.tar.gz"}:
            if data is not None:
                raise ValueError("duplicate data archive")
            data = raw[offset + 60 : offset + 60 + size]
        offset += 60 + size + size % 2
    if data is None:
        raise ValueError("no supported data archive")
    notices = []
    expanded = 0
    with tarfile.open(fileobj=BytesIO(data), mode="r|*") as archive:
        for index, member in enumerate(archive):
            expanded += member.size
            if index > 20000 or expanded > 256 * 1024**2:
                raise ValueError("archive inspection limit")
            if not member.name.startswith(
                ("./usr/share/doc/", "usr/share/doc/")
            ) or not member.name.endswith("/copyright"):
                continue
            if not member.isfile():
                continue
            if not 0 < member.size <= 1024**2:
                raise ValueError("notice size limit")
            file = archive.extractfile(member)
            content = file.read(1024**2 + 1)
            notices.append((member.name, content))
    if not notices:
        raise ValueError("no literal copyright notice in selected archive")
    return url, notices


def main():
    packages = json.loads((OUTPUT / "doc-converter-packages.json").read_text(encoding="utf-8"))
    path = OUTPUT / "doc-converter-source-review.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    for row in report["sources"]:
        if row["source"] not in SELECTION or "error" not in row["copyright"]:
            continue
        package = next(p for p in packages["packages"] if p["Package"] == SELECTION[row["source"]])
        url, notices = read_notices(package)
        records = []
        fields = set()
        for index, (member, content) in enumerate(notices):
            target = (
                OUTPUT
                / "doc-converter-notices"
                / (row["source"] + "_archive_copyright_" + str(index) + ".txt")
            )
            target.write_bytes(content)
            fields.update(
                line.strip() for line in re.findall(r"^License: (.+)$", content.decode("utf-8"), re.M)
            )
            records.append(
                {
                    "member": member,
                    "path": target.as_posix(),
                    "sha256": hashlib.sha256(content).hexdigest(),
                    "bytes": len(content),
                }
            )
        row["copyright"] = {
            "fallback_reason": row["copyright"],
            "url": url,
            "package": package["Package"],
            "package_sha256_verified": package["SHA256"],
            "notices": records,
            "license_fields": sorted(fields),
            "package_installed_or_executed": False,
        }
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps({"remaining_errors": sum("error" in row["copyright"] for row in report["sources"])})
    )


if __name__ == "__main__":
    main()

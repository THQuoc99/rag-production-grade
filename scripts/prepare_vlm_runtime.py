"""Inspect approved PE dependencies and extract only the local MTMD CLI closure."""

import hashlib
import json
import os
import re
import stat
import struct
import zipfile
from pathlib import Path, PurePosixPath

from scripts.install_vlm_runtime import APPROVED, ROOT, RUNTIME, verify


def pe_imports(raw):
    if len(raw) < 256 or raw[:2] != b"MZ":
        raise ValueError("invalid PE header")
    header = struct.unpack_from("<I", raw, 0x3C)[0]
    if header + 24 > len(raw) or raw[header : header + 4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    machine, sections = struct.unpack_from("<HH", raw, header + 4)
    size = struct.unpack_from("<H", raw, header + 20)[0]
    optional = header + 24
    if (
        machine != 0x8664
        or not 1 <= sections <= 96
        or size < 128
        or optional + size + sections * 40 > len(raw)
        or struct.unpack_from("<H", raw, optional)[0] != 0x20B
    ):
        raise ValueError("unsupported PE architecture or layout")
    ranges = []
    for index in range(sections):
        _virtual_size, va, length, pointer = struct.unpack_from(
            "<IIII", raw, optional + size + index * 40 + 8
        )
        ranges.append((va, length, pointer))

    def offset(rva):
        for va, length, pointer in ranges:
            if va <= rva < va + length and pointer + rva - va < len(raw):
                return pointer + rva - va
        raise ValueError("PE RVA outside file-backed section")

    if struct.unpack_from("<I", raw, optional + 108)[0] < 2:
        return []
    rva, length = struct.unpack_from("<II", raw, optional + 120)
    if not rva:
        return []
    start = offset(rva)
    result = []
    for index in range(min(length // 20, 256)):
        location = start + 20 * index
        if location + 20 > len(raw):
            raise ValueError("PE import bounds")
        values = struct.unpack_from("<IIIII", raw, location)
        if not any(values):
            return result
        name_offset = offset(values[3])
        text = raw[name_offset : name_offset + 256].split(b"\0", 1)[0].decode("ascii")
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.dll", text, re.IGNORECASE):
            raise ValueError("invalid PE imported DLL name")
        result.append(text.lower())
    raise ValueError("PE import count or terminator limit")


def main():
    archive = ROOT / "models/vlm-q029" / RUNTIME
    size, checksum, _ = APPROVED[RUNTIME]
    verify(archive, size, checksum)
    entries = {}
    with zipfile.ZipFile(archive) as stream:
        total = 0
        if len(stream.infolist()) > 128:
            raise ValueError("ZIP entry limit")
        for info in stream.infolist():
            path = PurePosixPath(info.filename.replace("\\", "/"))
            if (
                path.is_absolute()
                or len(path.parts) != 1
                or ".." in path.parts
                or ":" in info.filename
                or stat.S_ISLNK(info.external_attr >> 16)
            ):
                raise ValueError("unsafe ZIP path")
            key = info.filename.lower()
            total += info.file_size
            if (
                key in entries
                or info.file_size > 128 * 1024**2
                or total > 256 * 1024**2
            ):
                raise ValueError("ZIP duplicate or expansion limit")
            entries[key] = (info.filename, stream.read(info))
    imports = {
        name: pe_imports(raw)
        for name, (_, raw) in entries.items()
        if name.endswith((".dll", ".exe"))
    }
    selected = {"llama-mtmd-cli.exe", "license-llvm-openmp"}
    selected.update(
        name
        for name in entries
        if name.startswith("ggml-cpu-") and name.endswith(".dll")
    )
    selected.add("ggml-vulkan.dll")
    pending = list(selected)
    system = set()
    while pending:
        name = pending.pop()
        if name not in entries:
            raise ValueError("approved archive lacks required CLI component")
        for dependency in imports.get(name, []):
            if "rpc" in dependency or "server" in dependency:
                raise ValueError("network component in MTMD dependency closure")
            if dependency in entries:
                if dependency not in selected:
                    selected.add(dependency)
                    pending.append(dependency)
            else:
                system.add(dependency)
                if (
                    not dependency.startswith(("api-ms-", "ext-ms-"))
                    and not (
                        Path(os.environ["SYSTEMROOT"]) / "System32" / dependency
                    ).is_file()
                ):
                    raise ValueError("existing system DLL unavailable: " + dependency)
    target = ROOT / "tools/vlm-q029/b13718"
    if not target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("runtime target outside repository")
    target.mkdir(parents=True, exist_ok=True)
    manifest = []
    for key in sorted(selected):
        name, raw = entries[key]
        checksum = hashlib.sha256(raw).hexdigest()
        path = target / name
        if path.exists():
            verify(path, len(raw), checksum)
        else:
            with path.open("xb") as stream:
                stream.write(raw)
        verify(path, len(raw), checksum)
        manifest.append(
            {
                "path": path.relative_to(ROOT).as_posix(),
                "bytes": len(raw),
                "sha256": checksum,
                "imports": imports.get(key, []),
            }
        )
    output = ROOT / "artifacts/T-014/local-runtime"
    report = {
        "approved_archive_sha256": APPROVED[RUNTIME][1],
        "release": "b13718",
        "files": manifest,
        "system_imports": sorted(system),
        "unused_archive_members_not_extracted": sorted(set(entries) - selected),
        "inspection": "PE32+ x64/import closure only; not malware or complete security clearance",
        "binary_executed": False,
    }
    (output / "runtime-files.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "extracted_files": len(manifest),
                "system_imports": sorted(system),
                "binary_executed": False,
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()

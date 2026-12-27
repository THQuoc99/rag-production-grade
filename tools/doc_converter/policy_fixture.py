"""Trusted synthetic canary; runs only in the pinned no-network sandbox."""

import base64
import hashlib
import json
import struct
import sys
from pathlib import Path


def include_text_fixture(source):
    """Change one generated hyperlink field to INCLUDETEXT without moving CPs.

    MS-CFB and MS-DOC FibRgFcLcb97/Plcfld/Fld specify these offsets.
    This bounded fixture helper accepts only our immediately generated v3 CFB;
    it is never imported by the application or used on uploaded documents.
    """
    raw = bytearray(source.read_bytes())
    assert 512 <= len(raw) <= 65536 and len(raw) % 512 == 0
    assert raw[:8] == bytes.fromhex("d0cf11e0a1b11ae1")
    assert struct.unpack_from("<HHHH", raw, 26) == (3, 0xFFFE, 9, 6)
    assert struct.unpack_from("<I", raw, 56)[0] == 4096
    fat_count = struct.unpack_from("<I", raw, 44)[0]
    assert 0 < fat_count <= 109
    fat = []
    for sector in struct.unpack_from("<109I", raw, 76)[:fat_count]:
        assert (sector + 2) * 512 <= len(raw)
        fat.extend(struct.unpack_from("<128I", raw, (sector + 1) * 512))

    def chain(start, allocation, size, base):
        positions, seen = [], set()
        while start != 0xFFFFFFFE:
            assert 0 <= start < len(allocation) and start not in seen
            seen.add(start)
            offset = start * size
            assert offset + size <= len(base)
            positions.extend(base[offset : offset + size])
            start = allocation[start]
        return positions

    physical = list(range(512, len(raw)))
    directory_positions = chain(
        struct.unpack_from("<I", raw, 48)[0], fat, 512, physical
    )
    directory = bytes(raw[p] for p in directory_positions)
    entries = {}
    for offset in range(0, len(directory), 128):
        name_size = struct.unpack_from("<H", directory, offset + 64)[0]
        if directory[offset + 66] not in (2, 5):
            continue
        assert 2 <= name_size <= 64
        name = directory[offset : offset + name_size - 2].decode("utf-16le")
        entries[name] = struct.unpack_from("<IQ", directory, offset + 116)
    root_start, root_size = entries["Root Entry"]
    mini_positions = chain(root_start, fat, 512, physical)[:root_size]
    mini_fat_positions = chain(struct.unpack_from("<I", raw, 60)[0], fat, 512, physical)
    mini_fat_bytes = bytes(raw[p] for p in mini_fat_positions)
    mini_fat = struct.unpack("<" + "I" * (len(mini_fat_bytes) // 4), mini_fat_bytes)
    positions_by_name = {}

    def read(name):
        start, size = entries[name]
        if size < 4096:
            positions = chain(start, mini_fat, 64, mini_positions)
        else:
            positions = chain(start, fat, 512, physical)
        assert 0 < size <= len(positions)
        positions_by_name[name] = positions[:size]
        return bytearray(raw[p] for p in positions[:size])

    def replace(name, data):
        positions = positions_by_name[name]
        assert len(data) == len(positions)
        for position, value in zip(positions, data, strict=True):
            raw[position] = value

    word = read("WordDocument")
    assert struct.unpack_from("<H", word)[0] == 0xA5EC
    assert struct.unpack_from("<H", word, 32)[0] == 14
    assert struct.unpack_from("<H", word, 62)[0] == 22
    table_name = "1Table" if struct.unpack_from("<H", word, 10)[0] & 0x200 else "0Table"
    table = read(table_name)
    offset, length = struct.unpack_from("<II", word, 0x11A)
    assert length == 22 and offset + length <= len(table)
    fields = offset + 16
    assert table[fields : fields + 2] == b"\x13\x58"
    assert table[fields + 2] & 0x1F == 0x14 and table[fields + 4] & 0x1F == 0x15
    table[fields + 1] = 0x44
    for encoding in ("utf-16le", "ascii"):
        prefix = " HYPERLINK ".encode(encoding)
        start = word.find(prefix)
        if start >= 0:
            end = word.index("\x14".encode(encoding), start)
            chars = (end - start) // len(" ".encode(encoding))
            command = ' INCLUDETEXT "/work/canary.txt" '
            assert len(command) <= chars
            word[start:end] = command.ljust(chars).encode(encoding)
            break
    else:
        raise AssertionError("generated hyperlink instruction missing")
    replace("WordDocument", word)
    replace(table_name, table)
    source.write_bytes(raw)


def main():
    sys.path.insert(0, "/opt/doc-converter")
    from bridge import Session, kernel_guards

    guards = kernel_guards()
    target = Path("/work/canary.txt")
    source = Path("/work/linked.doc")
    target.write_text("CACHED_125_SYNTHETIC", encoding="utf-8")
    with Session() as office:
        document = office.load("private:factory/swriter")
        try:
            document.getText().setString("CACHED_125_SYNTHETIC")
            cursor = document.getText().createTextCursor()
            cursor.gotoEnd(True)
            cursor.setPropertyValue(
                "HyperLinkURL", "file:///work/synthetic-hyperlink-padding-only.txt"
            )
            before = document.getText().getString()
            document.storeAsURL(
                source.as_uri(),
                office.properties(FilterName="MS Word 97", Overwrite=False),
            )
        finally:
            document.close(True)
        include_text_fixture(source)
        raw = source.read_bytes()
        target.write_text("UPDATED_999_SYNTHETIC", encoding="utf-8")
        document = office.load(source.as_uri(), FilterName="MS Word 97")
        try:
            hardened = document.getText().getString()
            sections = document.getTextSections().getElementNames()
            section = document.getTextSections().getByName(sections[0])
            link = section.getPropertyValue("FileLink")
            retained_link = {"url": link.FileURL, "filter": link.FilterName}
            document.storeToURL(
                Path("/work/linked.docx").as_uri(),
                office.properties(FilterName="Office Open XML Text", Overwrite=False),
            )
        finally:
            document.close(True)
        control = office.load(source.as_uri(), FilterName="MS Word 97")
        try:
            control.updateLinks()
            updated = control.getText().getString()
            section = control.getTextSections().getByName(sections[0])
            section.setPropertyValue("FileLink", section.getPropertyValue("FileLink"))
            rebound = control.getText().getString()
        finally:
            control.close(True)
        derived = Path("/work/linked.docx").read_bytes()
    print(
        json.dumps(
            {
                "kernel_guards": guards,
                "cached_before_save": before,
                "hardened_load": hardened,
                "explicit_update_control": updated,
                "explicit_rebind_control": rebound,
                "retained_file_link": retained_link,
                "section_names_after_doc_import": list(sections),
                "source_bytes": len(raw),
                "source_sha256": hashlib.sha256(raw).hexdigest(),
                "source_base64": base64.b64encode(raw).decode("ascii"),
                "derived_base64": base64.b64encode(derived).decode("ascii"),
                "source_url": target.as_uri(),
            }
        )
    )


if __name__ == "__main__":
    main()

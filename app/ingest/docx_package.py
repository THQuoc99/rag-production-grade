"""Bounded, non-executing OOXML package loading. Reuses the existing python-docx distribution."""

from io import BytesIO
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from docx import Document
from docx.oxml import parse_xml

from app.core.errors import Problem

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"


def load(raw):
    with ZipFile(BytesIO(raw)) as package:
        entries = package.infolist()
        names = [f.filename for f in entries]
        if len(entries) > 1000 or sum(f.file_size for f in entries) > 32 * 1024**2:
            raise Problem(413, "docx_expansion_limit")
        if len(names) != len(set(names)) or any(
            f.flag_bits & 1
            or PurePosixPath(f.filename).is_absolute()
            or ".." in PurePosixPath(f.filename).parts
            or "\\" in f.filename
            for f in entries
        ):
            raise Problem(422, "unsafe_docx_package")
        if not {"[Content_Types].xml", "word/document.xml"}.issubset(names):
            raise Problem(422, "invalid_docx")
        for entry in entries:
            name = entry.filename.lower()
            if "vbaproject" in name or name.startswith(
                ("word/embeddings/", "word/activex/")
            ):
                raise Problem(422, "active_content")
            if name.endswith((".xml", ".rels")):
                raw_xml = package.read(entry)
                check = raw_xml.replace(b"\x00", b"").upper()
                if b"<!DOCTYPE" in check or b"<!ENTITY" in check:
                    raise Problem(422, "unsafe_xml")
                if name == "[content_types].xml" and b"macroenabled" in raw_xml.lower():
                    raise Problem(422, "active_content")
                root = ET.fromstring(raw_xml)
                if name.endswith(".rels") and any(
                    "oleobject" in e.get("Type", "").lower()
                    or "attachedtemplate" in e.get("Type", "").lower()
                    for e in root
                ):
                    raise Problem(422, "active_content")
    return Document(BytesIO(raw))


def target(part, key, role):
    rel = part.rels.get(key)
    if not rel or rel.is_external or not rel.reltype.endswith("/" + role):
        raise Problem(422, "invalid_docx_relationship")
    target = rel.target_part
    name = str(target.partname).lstrip("/")
    if not name.startswith("word/") or ".." in PurePosixPath(name).parts:
        raise Problem(422, "invalid_docx_relationship")
    return target


def relationship(part, key, role):
    value = target(part, key, role)
    return value, parse_xml(value.blob)


def content_children(parent, names, depth=0):
    if depth > 16:
        raise Problem(413, "docx_structure_depth")
    accepted = {W + name for name in names}
    for child in parent:
        if child.tag in accepted:
            yield child
        elif child.tag in {W + "sdt", W + "sdtContent"}:
            yield from content_children(child, names, depth + 1)


def property_value(parent, name, default=None):
    value = parent.find(W + name) if parent is not None else None
    return value.get(W + "val", default) if value is not None else default

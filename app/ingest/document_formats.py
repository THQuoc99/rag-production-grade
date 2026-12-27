"""Bounded structural readers for the Documents API. No network or executable content."""

import re
from dataclasses import dataclass
from io import BytesIO
from statistics import median

from app.core.errors import Problem
from app.ingest.text_decoding import MAX_TEXT, decode_text

READER_VERSION = "documents-structure-v1"
MIMES = {
    "txt": "text/plain",
    "md": "text/markdown",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
IMAGE_MIMES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "tif": "image/tiff",
    "tiff": "image/tiff",
    "webp": "image/webp",
}
MAX_BYTES = 6 * 1024**2
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class Source:
    source_id: str
    text: str
    locator: dict
    path: list[str]
    kind: str = "paragraph"
    structure: dict | None = None


@dataclass
class NativeExtraction:
    sources: list[Source]
    metadata: dict | None = None


def extension(filename, *, allow_legacy_doc=False, allow_images=False):
    if (
        not filename
        or len(filename) > 255
        or any(c in "/\\" or ord(c) < 32 for c in filename)
    ):
        raise Problem(415, "invalid_filename")
    ext = filename.rsplit(".", 1)[-1].lower()
    if (
        ext not in MIMES
        and not (allow_legacy_doc and ext == "doc")
        and not (allow_images and ext in IMAGE_MIMES)
    ):
        raise Problem(415, "unsupported_file")
    return ext


def text_bytes(raw):
    return decode_text(raw, "utf-8", markdown=True).text


def envelope(filename, raw, declared=None, encoding="auto", *, allow_images=False):
    ext = extension(filename, allow_images=allow_images)
    if not raw:
        raise Problem(422, "empty_file")
    if len(raw) > MAX_BYTES:
        raise Problem(413, "file_too_large")
    if declared is not None:
        allowed = {(MIMES | IMAGE_MIMES)[ext]}
        if ext == "md":
            allowed |= {"text/plain", "text/x-markdown"}
        if declared.split(";")[0].strip().lower() not in allowed:
            raise Problem(415, "invalid_content_type")
    if ext in IMAGE_MIMES:
        signatures = {
            "png": raw.startswith(b"\x89PNG\r\n\x1a\n"),
            "jpg": raw.startswith(b"\xff\xd8\xff"),
            "jpeg": raw.startswith(b"\xff\xd8\xff"),
            "tif": raw.startswith((b"II*\0", b"MM\0*")),
            "tiff": raw.startswith((b"II*\0", b"MM\0*")),
            "webp": raw.startswith(b"RIFF") and raw[8:12] == b"WEBP",
        }
        if not signatures[ext]:
            raise Problem(415, "signature_mismatch")
        if encoding != "auto":
            raise Problem(422, "encoding_not_applicable")
    elif ext in {"txt", "md"}:
        decode_text(raw, encoding, markdown=ext == "md")
    elif encoding != "auto":
        raise Problem(422, "encoding_not_applicable")
    elif (ext == "pdf" and not raw.startswith(b"%PDF-")) or (
        ext == "docx" and not raw.startswith(b"PK\x03\x04")
    ):
        raise Problem(415, "signature_mismatch")
    return ext


def _trimmed(text, start, end):
    span = text[start:end]
    return start + len(span) - len(span.lstrip()), end - (
        len(span) - len(span.rstrip())
    )


def heading_path(stack, level, title):
    stack[:] = [(depth, name) for depth, name in stack if depth < level] + [
        (level, title)
    ]
    return [name for _, name in stack]


def _text_sources(text, markdown=False):
    lines = text.splitlines(keepends=True)
    sources = []
    path = []
    headings = []
    i = 0
    offset = 0
    while i < len(lines):
        start = i
        line = lines[i]
        if not line.strip():
            i += 1
            offset += len(line)
            continue
        heading = (
            re.match(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line.rstrip())
            if markdown
            else None
        )
        setext = (
            markdown
            and i + 1 < len(lines)
            and re.fullmatch(r"\s*(?:={3,}|-{3,})\s*", lines[i + 1])
        )
        if heading or setext:
            level = len(heading[1]) if heading else (1 if "=" in lines[i + 1] else 2)
            title = heading[2] if heading else line.strip()
            path = heading_path(headings, level, title)
            count = 1 if heading else 2
            offset += sum(len(x) for x in lines[i : i + count])
            i += count
            continue
        fence = re.match(r"^\s*(`{3,}|~{3,})", line) if markdown else None
        kind = "code" if fence else "paragraph"
        i += 1
        if fence:
            while i < len(lines) and not re.match(
                r"^\s*"
                + re.escape(fence[1][0])
                + r"{"
                + str(len(fence[1]))
                + r",}\s*$",
                lines[i].rstrip(),
            ):
                i += 1
            if i == len(lines):
                raise Problem(422, "unclosed_code_block")
            i += 1
        else:
            while i < len(lines) and lines[i].strip():
                if markdown and re.match(r"^\s*(?:#{1,6}\s|`{3,}|~{3,})", lines[i]):
                    break
                if (
                    markdown
                    and i + 1 < len(lines)
                    and re.fullmatch(r"\s*(?:={3,}|-{3,})\s*", lines[i + 1])
                ):
                    break
                i += 1
        raw = "".join(lines[start:i])
        a, b = _trimmed(raw, 0, len(raw))
        value = raw[a:b]
        # A Markdown table is a structural block. Validate the column count.
        if (
            markdown
            and len(lines[start:i]) >= 2
            and "|" in lines[start]
            and re.fullmatch(r"[\s|:\-]+", lines[start + 1].strip())
        ):
            rows = [r.strip().strip("|").split("|") for r in lines[start:i]]
            if any(len(r) != len(rows[0]) for r in rows):
                raise Problem(422, "unsupported_table")
            kind = "table"
        if kind == "table":
            header = lines[start].strip()
            columns = [cell.strip() for cell in header.strip("|").split("|")]
            for row_index, row in enumerate(lines[start + 2 : i], start + 3):
                row_text = row.strip()
                if not row_text:
                    continue
                sources.append(
                    Source(
                        "block_" + str(len(sources) + 1),
                        header + "\n" + row_text,
                        {
                            "kind": "line",
                            "line_start": row_index,
                            "line_end": row_index,
                            "header_line": start + 1,
                            "columns": columns,
                        },
                        list(path),
                        "table_row",
                    )
                )
        else:
            sources.append(
                Source(
                    "block_" + str(len(sources) + 1),
                    value,
                    {
                        "kind": "line",
                        "line_start": start + 1,
                        "line_end": i,
                        "document_start": offset + a,
                    },
                    list(path),
                    kind,
                )
            )
        offset += len(raw)
    return sources


def _docx_sources(raw):
    from app.ingest.docx_structure import read

    return read(raw)


def _pdf_sources(raw, *, allow_ocr=False, inspection=None):
    from pypdf import PdfReader

    try:
        reader = PdfReader(BytesIO(raw), strict=True)
        if reader.is_encrypted:
            raise Problem(422, "encrypted_pdf")
        if not 0 < len(reader.pages) <= 300:
            raise Problem(413, "page_limit")
        root = reader.trailer["/Root"]
        if any(k in root for k in ("/OpenAction", "/AA", "/AcroForm")):
            raise Problem(422, "active_content")
        if root.get("/Names") and any(
            k in root["/Names"] for k in ("/JavaScript", "/EmbeddedFiles")
        ):
            raise Problem(422, "active_content")
        sources = []
        path = []
        total = 0
        for page_no, page in enumerate(reader.pages, 1):
            if page.get("/AA"):
                raise Problem(422, f"active_content:page={page_no}")
            if page.get("/Annots"):
                for annotation in page["/Annots"]:
                    item = annotation.get_object()
                    if (
                        item.get("/A")
                        or item.get("/AA")
                        or item.get("/Subtype") not in {"/Link", "/Text", "/Highlight"}
                    ):
                        raise Problem(422, f"unsupported_pdf_annotation:page={page_no}")
            from app.ingest.pdf_content import inspect_content

            text_risks = set()
            text_state = None
            if allow_ocr:
                from app.ingest.pdf_text_trust import TextTrust

                text_state = TextTrust(text_risks)
            images, painted = inspect_content(
                page.get_contents(),
                page.get("/Resources", {}),
                reader,
                text_risks=text_risks if allow_ocr else None,
                text_state=text_state,
            )
            if images and not allow_ocr:
                raise Problem(422, f"ocr_required:page={page_no}")
            fragments = []

            def visitor(text, cm, tm, font, size, fragments=fragments):
                if text.strip():
                    if allow_ocr and len(fragments) > 5_000:
                        return
                    x = (
                        float(tm[4]) * float(cm[0])
                        + float(tm[5]) * float(cm[2])
                        + float(cm[4])
                    )
                    y = (
                        float(tm[4]) * float(cm[1])
                        + float(tm[5]) * float(cm[3])
                        + float(cm[5])
                    )
                    fragments.append((text.strip(), float(size), font or {}, x, y))

            text = page.extract_text(visitor_text=visitor) or ""
            if allow_ocr and text.strip() and not text_risks:
                if len(fragments) > 5_000:
                    text_risks.add("text_fragment_limit")
                else:
                    positions = set()
                    for value, size, _font, x, y in fragments:
                        position = (
                            value,
                            round(size, 2),
                            round(x, 2),
                            round(y, 2),
                        )
                        if position in positions:
                            text_risks.add("duplicate_text_position")
                            break
                        positions.add(position)
            if allow_ocr and text.strip() and not text_risks:
                visible = tuple(float(value) for value in page.cropbox)
                origin_outside = any(
                    not (
                        visible[0] <= fragment[3] <= visible[2]
                        and visible[1] <= fragment[4] <= visible[3]
                    )
                    for fragment in fragments
                )
                # A glyph can extend past the visible page even when its text
                # origin is inside and CropBox equals MediaBox. Audit bounds
                # for every OCR-enabled text page before trusting native text.
                from app.ingest.pdf_overlap import text_outside_crop

                cropped = text_outside_crop(raw, page_no)
                if cropped is True:
                    text_risks.add("text_outside_crop")
                elif cropped is None:
                    text_risks.add(
                        "crop_geometry_unknown"
                        if page.cropbox != page.mediabox or origin_outside
                        else "visible_text_geometry_unknown"
                    )
                elif origin_outside:
                    text_risks.add("crop_geometry_disagreement")
            if (
                text_state is not None
                and text.strip()
                and any(text_state.candidates.values())
                and not text_risks
            ):
                from app.ingest.pdf_overlap import late_overlap

                overlap = late_overlap(raw, page_no, text_state.candidates)
                if overlap is True:
                    text_risks.add("late_paint_overlap")
                elif overlap is None:
                    text_risks.add("late_paint_geometry_unknown")
            if inspection is not None:
                inspection.append(
                    {
                        "page": page_no,
                        "images": images,
                        "painted": painted,
                        "native_text": text,
                        "native_reliable": "\ufffd" not in text
                        and "\x00" not in text
                        and not text_risks,
                        "text_layer_risks": sorted(text_risks),
                    }
                )
            if len(text.strip()) == 0:
                if painted and not allow_ocr:
                    raise Problem(422, f"ocr_required:page={page_no}")
                continue
            if "\ufffd" in text or "\x00" in text:
                if allow_ocr:
                    continue
                raise Problem(422, f"invalid_pdf_text:page={page_no}")
            if text_risks:
                # All native sources on this page are excluded, including table
                # and heading inference. OCR sees the actual rendered pixels.
                continue
            total += len(text)
            if total > MAX_TEXT:
                raise Problem(413, "too_many_characters")
            first = text.strip().splitlines()[0].strip()
            normal = median([f[1] for f in fragments]) if fragments else 12
            large = next((f for f in fragments if f[0].startswith(first)), None)
            if len(first) <= 120 and (
                large
                and (large[1] > normal * 1.15 or "Bold" in str(large[2]))
                or len(first.split()) <= 8
                and not re.search(r"[.!?:;]$", first)
            ):
                path = [first]
            from app.ingest.pdf_tables import table_rows

            table_sources = table_rows(fragments, page_no, path)
            if table_sources:
                sources.extend(table_sources)
                continue
            # Retain physical page numbers, even when a verified blank page was skipped.
            sources.append(
                Source(
                    "page_" + str(page_no),
                    text,
                    {"kind": "page", "page": page_no},
                    list(path),
                    "page",
                )
            )
        return sources
    except Problem:
        raise
    except Exception:  # noqa: BLE001
        # Normalize third-party parser failures without leaking input details.
        raise Problem(422, "invalid_pdf") from None


def extract(filename, raw, encoding="auto"):
    from app.ingest.document_processors import extract as process

    return process(filename, raw, encoding)

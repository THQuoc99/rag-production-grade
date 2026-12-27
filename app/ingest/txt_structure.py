"""Lightweight deterministic TXT markers and sentence spans in normalized code-point coordinates."""

import re
from app.core.errors import Problem
from app.ingest.document_formats import Source, heading_path, _trimmed

METHOD = "txt-markers-v1"
HEADING = re.compile(
    r"^(CHƯƠNG|PHẦN|CHAPTER|PART|SECTION|MỤC|ĐIỀU|ARTICLE|ANNEX|APPENDIX|PHỤ LỤC)\s+(?:\d+(?:\.\d+)*|[IVXLCDM]+)[.:]?(?:\s+|$)",
    re.I,
)
LIST = re.compile(r"^(?P<indent>[ \t]*)(?P<marker>[-*•‣▪]|\d{1,9}[.)]|[A-Za-z][.)])[ \t]+\S")
ABBREVIATIONS = {
    "mr",
    "mrs",
    "ms",
    "dr",
    "prof",
    "ts",
    "ths",
    "pgs",
    "tp",
    "q",
    "p",
    "st",
    "vs",
    "etc",
    "e.g",
    "i.e",
    "v.v",
}


def sentence_spans(text):
    result = []
    start = 0
    line_start = 0
    line_scan = 0

    def add(a, b):
        a, b = _trimmed(text, a, b)
        if b > a:
            result.append({"start": a, "end": b})
            if len(result) > 10000:
                raise Problem(413, "txt_structure_limit")

    for match in re.finditer(r"""[.!?…]+["'”’)\]]*[ \t\n]+""", text):
        end = match.start() + len(match.group().rstrip())
        token_start = end
        while token_start > 0 and not text[token_start - 1].isspace():
            token_start -= 1
        token = text[token_start:end].rstrip("\"'”’)]")
        short = token.rstrip(".!?…").casefold()
        newline = text.rfind("\n", line_scan, match.start())
        if newline >= 0:
            line_start = newline + 1
        line_scan = match.start()
        if short in ABBREVIATIONS or re.fullmatch(r"(?:[A-Za-z]\.){2,}", token):
            continue
        if match.start() - line_start <= 32 and re.compile(r"\s*(?:\d+|[A-Za-zĐ])").fullmatch(
            text, line_start, match.start()
        ):
            continue
        add(start, end)
        start = match.end()
    add(start, len(text))
    return result


def structure(text, *, inferred=False):
    items = []
    offset = 0
    for line in text.split("\n"):
        marker = LIST.match(line)
        if marker:
            if len(marker["indent"]) > 256:
                raise Problem(413, "txt_structure_limit")
            items.append(
                {
                    "start": offset + marker.start("marker"),
                    "end": offset + len(line.rstrip()),
                    "marker": marker["marker"],
                    "indent": marker["indent"],
                }
            )
            if len(items) > 3000:
                raise Problem(413, "txt_structure_limit")
        offset += len(line) + 1
    return {
        "method": METHOD,
        "inferred": inferred,
        "sentences": sentence_spans(text),
        "list_items": items,
    }


def read(text):
    pieces = text.split("\n")
    lines = [value + ("\n" if n < len(pieces) - 1 else "") for n, value in enumerate(pieces)]
    offsets = []
    total = 0
    for line in lines:
        offsets.append(total)
        total += len(line)
    sources = []
    headings = []
    path = []
    i = 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        lo = i
        heading = HEADING.match(lines[i].strip())
        listing = LIST.match(lines[i])
        if heading:
            label = heading[1].upper()
            level = 3 if label in {"ĐIỀU", "ARTICLE"} else 2 if label in {"SECTION", "MỤC"} else 1
            path = heading_path(headings, level, lines[i].strip())
            kind = "heading"
            i += 1
        elif listing:
            kind = "list"
            i += 1
            while i < len(lines) and lines[i].strip():
                if HEADING.match(lines[i].strip()):
                    break
                if not LIST.match(lines[i]) and not lines[i].startswith((" ", "\t")):
                    break
                i += 1
        else:
            kind = "paragraph"
            i += 1
            while (
                i < len(lines)
                and lines[i].strip()
                and not HEADING.match(lines[i].strip())
                and not LIST.match(lines[i])
            ):
                i += 1
        value = "".join(lines[lo:i])
        a, b = _trimmed(value, 0, len(value))
        value = value[a:b]
        sources.append(
            Source(
                "block_" + str(len(sources) + 1),
                value,
                {"kind": "line", "line_start": lo + 1, "line_end": i, "document_start": offsets[lo] + a},
                list(path),
                kind,
                structure(value, inferred=kind in {"heading", "list"}),
            )
        )
        if len(sources) > 3000:
            raise Problem(413, "txt_structure_limit")
    return sources

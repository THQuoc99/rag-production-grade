"""AST-based Markdown blocks with stable source lines; never renders HTML or fetches assets."""

from bisect import bisect_right
import re

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode
from markdown_it.rules_block.table import escapedSplit
from mdit_py_plugins.front_matter import front_matter_plugin
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.dollarmath import dollarmath_plugin
from mdit_py_plugins.amsmath import amsmath_plugin

from app.core.errors import Problem
from app.ingest.document_formats import Source, heading_path


def descendants(node):
    stack = [node]
    while stack:
        item = stack.pop()
        yield item
        stack.extend(reversed(item.children or []))


def mapped_range(node):
    ranges = [child.map for child in descendants(node) if child.map is not None]
    return (min(start for start, _ in ranges), max(end for _, end in ranges)) if ranges else None


def table_cells(line):
    cells = escapedSplit(line.strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def markdown_sources(text):
    parser = (
        MarkdownIt("commonmark", {"html": True, "maxNesting": 32})
        .enable("table")
        .use(front_matter_plugin)
        .use(footnote_plugin)
        .use(dollarmath_plugin)
        .use(amsmath_plugin)
    )
    tokens = parser.parse(text, {})
    if len(tokens) > 100_000:
        raise Problem(413, "markdown_complexity_limit")
    root = SyntaxTreeNode(tokens)
    lines = text.split("\n")
    lines = [line + "\n" for line in lines[:-1]] + ([lines[-1]] if lines[-1] else [])
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    covered = [False] * len(lines)
    events = []
    segments = []

    def mark(start, end):
        covered[start:end] = [True] * (end - start)

    def add(node, kind):
        span = mapped_range(node)
        if span:
            start, end = span
            segments.append((start, end, kind, None))
            mark(start, end)

    for node in descendants(root):
        if node.type == "fence":
            start, end = node.map
            marker = node.markup[0]
            minimum = len(node.markup)
            if end - start < 2 or not re.search(
                r"(?:^|[\s>])" + re.escape(marker) + "{" + str(minimum) + r",}[ \t]*$",
                lines[end - 1].rstrip("\n"),
            ):
                raise Problem(422, "unclosed_code_block")
    table_id = 0
    for node in root.children:
        if node.type == "heading":
            start, end = node.map
            title = next(
                (child.content for child in node.children if child.type == "inline"), ""
            ).strip()
            events.append((start, int(node.tag[1:]), title))
            mark(start, end)
        elif node.type == "table":
            table_id += 1
            start, end = node.map
            rows = [item for item in descendants(node) if item.type == "tr"]
            if len(rows) < 2:
                raise Problem(422, "unsupported_table")
            header_start = rows[0].map[0]
            columns = table_cells(lines[header_start])
            if not columns or any(not cell for cell in columns):
                raise Problem(422, "unsupported_table")
            for index, row in enumerate(rows[1:], 2):
                row_start, row_end = row.map
                cells = table_cells(lines[row_start])
                if len(cells) != len(columns):
                    raise Problem(422, "unsupported_table")
                locator = {
                    "header_line": header_start + 1,
                    "columns": columns,
                    "table": table_id,
                    "row": index,
                }
                segments.append((row_start, row_end, "table_row", locator))
            mark(start, end)
        elif node.type in {"bullet_list", "ordered_list"}:
            for item in node.children:
                add(item, "list")
        elif node.type == "footnote_block":
            for item in node.children:
                add(item, "footnote")
        elif node.type == "hr":
            mark(*node.map)
        else:
            kind = {
                "fence": "code",
                "code_block": "code",
                "blockquote": "blockquote",
                "front_matter": "front_matter",
                "math_block": "math",
                "amsmath": "math",
                "html_block": "html",
            }.get(node.type, "paragraph")
            if node.type == "paragraph":
                inline = next((c for c in node.children if c.type == "inline"), None)
                if (
                    inline
                    and inline.children
                    and all(c.type in {"image", "softbreak"} for c in inline.children)
                ):
                    kind = "image"
            add(node, kind)
    # CommonMark removes reference definitions and unused footnotes from its rendered tree.
    # Preserve all remaining nonblank source ranges as literal reference blocks.
    index = 0
    while index < len(lines):
        if covered[index] or not lines[index].strip():
            index += 1
            continue
        start = index
        while index < len(lines) and not covered[index] and lines[index].strip():
            index += 1
        segments.append((start, index, "reference", None))
        mark(start, index)
    positions = []
    paths = []
    stack = []
    for start, level, title in sorted(events):
        positions.append(start)
        paths.append(list(heading_path(stack, level, title)))
    if not segments and events:
        for start, _, _ in events:
            segments.append((start, start + 1, "heading", None))
    result = []
    for start, end, kind, extra in sorted(segments, key=lambda item: (item[0], item[1])):
        value = "".join(lines[start:end]).rstrip("\n")
        if not value.strip():
            continue
        locator = {
            "kind": "line",
            "line_start": start + 1,
            "line_end": end,
            "document_start": offsets[start],
        }
        if extra:
            value = lines[extra["header_line"] - 1].rstrip("\n") + "\n" + value
            locator.update(extra)
            locator.pop("document_start", None)
        path_index = bisect_right(positions, start) - 1
        path = paths[path_index] if path_index >= 0 else []
        result.append(Source("block_" + str(len(result) + 1), value, locator, list(path), kind))
    return result

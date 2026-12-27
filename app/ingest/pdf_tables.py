"""Conservative recognition of simple, unmerged PDF tables with stable cell positions."""

import re
from app.core.errors import Problem


def table_rows(fragments, page, path):
    from app.ingest.document_formats import Source

    lines = {}
    for text, size, font, x, y in fragments:
        if "\n" in text.strip():
            continue
        lines.setdefault(round(y / 2) * 2, []).append((x, text.strip()))
    lines = {y: sorted(cells) for y, cells in lines.items()}
    candidates = [(y, cells) for y, cells in sorted(lines.items(), reverse=True) if len(cells) > 1]
    if len(candidates) < 2:
        return None
    if any("\n" in text.strip() for text, *_ in fragments):
        raise Problem(422, f"unsupported_table:page={page}")
    columns = len(candidates[0][1])
    positions = [x for x, _ in candidates[0][1]]
    if any(
        len(cells) != columns or any(abs(x - ref) > 5 for (x, _), ref in zip(cells, positions))
        for _, cells in candidates
    ):
        raise Problem(422, f"unsupported_table:page={page}")
    header = [value for _, value in candidates[0][1]]
    if any(not value for value in header) or any(re.fullmatch(r"[\d.,%+-]+", value) for value in header):
        raise Problem(422, f"unsupported_table:page={page}")
    table_ys = {y for y, _ in candidates}
    sources = []
    for y, cells in sorted(lines.items(), reverse=True):
        if y in table_ys:
            index = next(i for i, (candidate, _) in enumerate(candidates) if candidate == y)
            if index == 0:
                continue
            value = " | ".join(header) + "\n" + " | ".join(text for _, text in cells)
            sources.append(
                Source(
                    f"page_{page}_table_1_row_{index+1}",
                    value,
                    {"kind": "table", "page": page, "table": 1, "row": index + 1, "columns": header},
                    list(path),
                    "table_row",
                )
            )
        else:
            value = " ".join(text for _, text in cells)
            if value:
                sources.append(
                    Source(
                        f"page_{page}_line_{len(sources)+1}",
                        value,
                        {"kind": "page", "page": page},
                        list(path),
                    )
                )
    return sources

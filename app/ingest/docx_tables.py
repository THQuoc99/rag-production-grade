"""Physical OOXML grid origins, including vertical continuations and horizontal spans."""

from app.core.errors import Problem
from app.ingest.docx_package import W, property_value, content_children


def positive(value, default=1):
    try:
        number = int(value if value is not None else default)
    except (ValueError, TypeError):
        raise Problem(422, "invalid_table_grid") from None
    if not 0 <= number <= 3000:
        raise Problem(422, "invalid_table_grid")
    return number


def is_header(row):
    header = row.find(W + "trPr/" + W + "tblHeader")
    if header is None:
        return False
    value = header.get(W + "val", "true")
    if value not in {"true", "false", "1", "0", "on", "off"}:
        raise Problem(422, "invalid_table_header")
    return value in {"true", "1", "on"}


def grid(table):
    width = len(table.findall(W + "tblGrid/" + W + "gridCol"))
    if not 1 <= width <= 1000:
        raise Problem(422, "invalid_table_grid")
    result = []
    active = {}
    for row_number, row in enumerate(content_children(table, ("tr",)), 1):
        before = positive(property_value(row.find(W + "trPr"), "gridBefore", 0), 0)
        cells = []
        column = before
        next_active = {}
        for element in content_children(row, ("tc",)):
            props = element.find(W + "tcPr")
            span = positive(property_value(props, "gridSpan", 1))
            if span < 1 or column + span > width:
                raise Problem(422, "invalid_table_grid")
            merge = props.find(W + "vMerge") if props is not None else None
            continuation = merge is not None and merge.get(W + "val", "continue") == "continue"
            origin = None
            if continuation:
                origins = [active.get(c) for c in range(column, column + span)]
                if not origins or any(o is None or o is not origins[0] for o in origins):
                    raise Problem(422, "invalid_table_merge")
                origin = origins[0]
                if origin["column_span"] != span:
                    raise Problem(422, "invalid_table_merge")
                origin["row_span"] += 1
            data = {
                "row": row_number,
                "column": column + 1,
                "row_span": 1,
                "column_span": span,
                "origin_row": origin["row"] if origin else row_number,
                "origin_column": origin["column"] if origin else column + 1,
                "continuation": continuation,
            }
            cells.append((element, data))
            if merge is not None:
                if merge.get(W + "val", "continue") not in {"continue", "restart"}:
                    raise Problem(422, "invalid_table_merge")
                for c in range(column, column + span):
                    next_active[c] = origin if continuation else data
            column += span
        after = positive(property_value(row.find(W + "trPr"), "gridAfter", 0), 0)
        if column + after != width:
            raise Problem(422, "invalid_table_grid")
        result.append((row, cells))
        active = next_active
        if row_number * width > 100_000:
            raise Problem(413, "table_cell_limit")
    return result

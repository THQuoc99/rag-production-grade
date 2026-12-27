"""Bounded, non-evaluating linear projection of common OMML expressions."""

from app.core.errors import Problem
from app.ingest.docx_package import M

MAX_DEPTH = 64
MAX_NODES = 10_000
MAX_OUTPUT = 64 * 1024
PROJECTION_VERSION = "omml-linear-v2"
PROPERTY_CONTAINERS = {
    "accPr",
    "barPr",
    "boxPr",
    "ctrlPr",
    "dPr",
    "eqArrPr",
    "fPr",
    "funcPr",
    "groupChrPr",
    "limLowPr",
    "limUppPr",
    "mPr",
    "naryPr",
    "oMathParaPr",
    "phantPr",
    "radPr",
    "rPr",
    "sPrePr",
    "sSubPr",
    "sSubSupPr",
    "sSupPr",
}


def _child(node, local_name, required=True):
    found = [item for item in node if item.tag == M + local_name]
    if len(found) > 1 or (required and len(found) != 1):
        raise Problem(422, "invalid_docx_math")
    return found[0] if found else None


def _property(node, container_name, local_name, default):
    props = _child(node, container_name, required=False)
    if props is None:
        return default
    value = _child(props, local_name, required=False)
    return value.get(M + "val", "") if value is not None else default


def _on_off(node, container_name, local_name, default=False):
    props = _child(node, container_name, required=False)
    value = _child(props, local_name, required=False) if props is not None else None
    if value is None:
        return default
    raw = value.get(M + "val")
    if raw is None or raw in {"1", "true", "on"}:
        return True
    if raw in {"0", "false", "off"}:
        return False
    raise Problem(422, "invalid_docx_math")


def _preflight(node):
    """Count the entire tree, including content that does not produce visible text."""
    pending = [iter((node,))]
    count = 0
    hidden = False
    while pending:
        current = next(pending[-1], None)
        if current is None:
            pending.pop()
            continue
        depth = len(pending) - 1
        count += 1
        if depth > MAX_DEPTH or count > MAX_NODES:
            raise Problem(413, "docx_math_limit")
        if current.tag == M + "phant":
            _child(current, "e")
            if any(child.tag not in {M + "phantPr", M + "e"} for child in current):
                raise Problem(422, "unsupported_docx_math_construct")
            hidden = not _on_off(current, "phantPr", "show", default=True) or hidden
        pending.append(iter(current))
    return hidden


def _emit(parts, value, budget):
    if not value:
        return
    output_size = budget[1] + len(value)
    if output_size > MAX_OUTPUT:
        raise Problem(413, "docx_math_limit")
    budget[1] = output_size
    parts.append(value)


def _render(node, depth, budget, parts):
    budget[0] += 1
    if depth > MAX_DEPTH or budget[0] > MAX_NODES:
        raise Problem(413, "docx_math_limit")
    if node.tag == M + "t":
        _emit(parts, node.text or "", budget)
        return
    if not isinstance(node.tag, str) or not node.tag.startswith(M):
        raise Problem(422, "unsupported_docx_math_construct")
    name = node.tag[len(M) :]
    if name in PROPERTY_CONTAINERS:
        return
    if name in {
        "oMath",
        "oMathPara",
        "r",
        "e",
        "num",
        "den",
        "deg",
        "sub",
        "sup",
        "lim",
        "fName",
        "mr",
    }:
        for item in node:
            _render(item, depth + 1, budget, parts)
        return
    if name == "f":
        _emit(parts, "(", budget)
        _render(_child(node, "num"), depth + 1, budget, parts)
        _emit(parts, ")/(", budget)
        _render(_child(node, "den"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "sSup":
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, "^(", budget)
        _render(_child(node, "sup"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "sSub":
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, "_(", budget)
        _render(_child(node, "sub"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "sSubSup":
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, "_(", budget)
        _render(_child(node, "sub"), depth + 1, budget, parts)
        _emit(parts, ")^(", budget)
        _render(_child(node, "sup"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "sPre":
        prefix_parts = []
        prefix_budget = [budget[0], 0]
        subscript = _child(node, "sub", required=False)
        exponent = _child(node, "sup", required=False)
        if subscript is not None and not _on_off(node, "sPrePr", "subHide"):
            _emit(prefix_parts, "_(", prefix_budget)
            _render(subscript, depth + 1, prefix_budget, prefix_parts)
            _emit(prefix_parts, ")", prefix_budget)
        if exponent is not None and not _on_off(node, "sPrePr", "supHide"):
            _emit(prefix_parts, "^(", prefix_budget)
            _render(exponent, depth + 1, prefix_budget, prefix_parts)
            _emit(prefix_parts, ")", prefix_budget)
        budget[0] = prefix_budget[0]
        if prefix_parts:
            _emit(parts, "".join(prefix_parts) + "(", budget)
            _render(_child(node, "e"), depth + 1, budget, parts)
            _emit(parts, ")", budget)
        else:
            _render(_child(node, "e"), depth + 1, budget, parts)
        return
    if name == "rad":
        if _on_off(node, "radPr", "degHide"):
            _emit(parts, "sqrt(", budget)
            _render(_child(node, "e"), depth + 1, budget, parts)
            _emit(parts, ")", budget)
            return
        degree = _child(node, "deg", required=False)
        if degree is None:
            _emit(parts, "sqrt(", budget)
            _render(_child(node, "e"), depth + 1, budget, parts)
            _emit(parts, ")", budget)
            return
        degree_parts = []
        degree_budget = [budget[0], 0]
        _render(degree, depth + 1, degree_budget, degree_parts)
        budget[0] = degree_budget[0]
        degree_text = "".join(degree_parts)
        if not degree_text:
            _emit(parts, "sqrt(", budget)
            _render(_child(node, "e"), depth + 1, budget, parts)
            _emit(parts, ")", budget)
            return
        _emit(parts, "root(" + degree_text + ",", budget)
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "func":
        function_parts = []
        function_budget = [budget[0], 0]
        _render(_child(node, "fName"), depth + 1, function_budget, function_parts)
        budget[0] = function_budget[0]
        function = "".join(function_parts)
        if not function.strip():
            raise Problem(422, "invalid_docx_math")
        _emit(parts, function + "(", budget)
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "nary":
        operator = _property(node, "naryPr", "chr", "∫")
        if not operator:
            raise Problem(422, "invalid_docx_math")
        _emit(parts, operator, budget)
        lower = _child(node, "sub", required=False)
        upper = _child(node, "sup", required=False)
        if lower is not None and not _on_off(node, "naryPr", "subHide"):
            _emit(parts, "_(", budget)
            _render(lower, depth + 1, budget, parts)
            _emit(parts, ")", budget)
        if upper is not None and not _on_off(node, "naryPr", "supHide"):
            _emit(parts, "^(", budget)
            _render(upper, depth + 1, budget, parts)
            _emit(parts, ")", budget)
        _emit(parts, "(", budget)
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "d":
        delimiter = _property(node, "dPr", "begChr", "(")
        close = _property(node, "dPr", "endChr", ")")
        separator = _property(node, "dPr", "sepChr", "|")
        elements = [item for item in node if item.tag == M + "e"]
        if not elements:
            raise Problem(422, "invalid_docx_math")
        _emit(parts, delimiter, budget)
        for index, element in enumerate(elements):
            if index:
                _emit(parts, separator, budget)
            _render(element, depth + 1, budget, parts)
        _emit(parts, close, budget)
        return
    if name == "phant":
        if _on_off(node, "phantPr", "show", default=True):
            _render(_child(node, "e"), depth + 1, budget, parts)
        return
    if name in {"bar", "acc", "groupChr", "box", "borderBox"}:
        operator = {
            "bar": "bar",
            "acc": "accent",
            "groupChr": "group",
            "box": "box",
            "borderBox": "border",
        }[name]
        if name in {"acc", "groupChr"}:
            property_name = "accPr" if name == "acc" else "groupChrPr"
            mark = _property(node, property_name, "chr", "")
            if mark:
                _emit(parts, operator + "(", budget)
                _render(_child(node, "e"), depth + 1, budget, parts)
                _emit(parts, "," + mark + ")", budget)
                return
        if name == "bar":
            position = _property(node, "barPr", "pos", "top")
            if position not in {"top", "bot"}:
                raise Problem(422, "invalid_docx_math")
            operator = "overbar" if position == "top" else "underbar"
        _emit(parts, operator + "(", budget)
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name in {"limLow", "limUpp"}:
        _emit(parts, name + "(", budget)
        _render(_child(node, "e"), depth + 1, budget, parts)
        _emit(parts, ",", budget)
        _render(_child(node, "lim"), depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    if name == "eqArr":
        rows = [item for item in node if item.tag == M + "e"]
        if not rows:
            raise Problem(422, "invalid_docx_math")
        for index, row in enumerate(rows):
            if index:
                _emit(parts, "\n", budget)
            _render(row, depth + 1, budget, parts)
        return
    if name == "m":
        rows = []
        for row in node:
            if row.tag == M + "mPr":
                continue
            if row.tag != M + "mr":
                raise Problem(422, "invalid_docx_math")
            cells = list(row)
            if any(cell.tag != M + "e" for cell in cells):
                raise Problem(422, "invalid_docx_math")
            rows.append(cells)
        if not rows:
            raise Problem(422, "invalid_docx_math")
        _emit(parts, "matrix(", budget)
        for row_index, row in enumerate(rows):
            if row_index:
                _emit(parts, ";", budget)
            for cell_index, cell in enumerate(row):
                if cell_index:
                    _emit(parts, ",", budget)
                _render(cell, depth + 1, budget, parts)
        _emit(parts, ")", budget)
        return
    raise Problem(422, "unsupported_docx_math_construct")


def linearize(node):
    """Return a bounded, deterministic text projection without evaluating the formula."""
    if node.tag not in {M + "oMath", M + "oMathPara"}:
        raise Problem(422, "invalid_docx_math")
    has_hidden_content = _preflight(node)
    parts = []
    _render(node, 0, [0, 0], parts)
    output = "".join(parts)
    if not output.strip() and not has_hidden_content:
        raise Problem(422, "invalid_docx_math")
    return output

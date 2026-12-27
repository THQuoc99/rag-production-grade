"""Reject ambiguous source semantics until the corresponding projection is implemented."""

from app.core.errors import Problem
from app.ingest.docx_package import W

REVISIONS = {
    W + name
    for name in (
        "ins",
        "del",
        "delText",
        "delInstrText",
        "moveFrom",
        "moveTo",
        "moveFromRangeStart",
        "moveFromRangeEnd",
        "moveToRangeStart",
        "moveToRangeEnd",
        "pPrChange",
        "rPrChange",
        "tblPrChange",
        "tblPrExChange",
        "tblGridChange",
        "trPrChange",
        "tcPrChange",
        "sectPrChange",
        "numberingChange",
        "cellIns",
        "cellDel",
        "cellMerge",
        "customXmlInsRangeStart",
        "customXmlInsRangeEnd",
        "customXmlDelRangeStart",
        "customXmlDelRangeEnd",
        "customXmlMoveFromRangeStart",
        "customXmlMoveFromRangeEnd",
        "customXmlMoveToRangeStart",
        "customXmlMoveToRangeEnd",
    )
}
UNSUPPORTED = {
    W + name
    for name in (
        "altChunk",
        "object",
        "drawing",
        "pict",
        "customXml",
        "contentPart",
        "subDoc",
        "txbxContent",
    )
}
ALTERNATE = (
    "{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent"
)


def _check_hidden_text(node):
    if node.tag not in {W + "vanish", W + "webHidden"}:
        return
    value = node.get(W + "val", "1").lower()
    if value in {"1", "true", "on"}:
        raise Problem(
            422,
            (
                "unsupported_docx_hidden_text"
                if node.tag == W + "vanish"
                else "unsupported_docx_web_hidden"
            ),
        )
    if value not in {"0", "false", "off"}:
        raise Problem(422, "invalid_docx_hidden_text")


def check_hidden_styles(styles_root, content_root):
    """Check defaults and referenced styles, without rejecting unused styles."""
    defaults = styles_root.find(W + "docDefaults")
    if defaults is not None:
        for name in ("vanish", "webHidden"):
            for node in defaults.iter(W + name):
                _check_hidden_text(node)
    styles = {}
    active = set()
    for style in styles_root.iter(W + "style"):
        style_id = style.get(W + "styleId")
        if style_id:
            styles[style_id] = style
            if style.get(W + "default") in {"1", "true", "on"}:
                active.add(style_id)
    for kind in ("pStyle", "rStyle", "tblStyle"):
        active.update(
            node.get(W + "val")
            for node in content_root.iter(W + kind)
            if node.get(W + "val")
        )
    if len(styles) > 3000 or len(active) > 3000:
        raise Problem(413, "docx_style_limit")
    seen = set()
    pending = list(active)
    while pending:
        style_id = pending.pop()
        if style_id in seen:
            continue
        seen.add(style_id)
        style = styles.get(style_id)
        if style is None:
            continue
        for name in ("vanish", "webHidden"):
            for node in style.iter(W + name):
                _check_hidden_text(node)
        for kind in ("basedOn", "link"):
            relation = style.find(W + kind)
            if relation is not None and relation.get(W + "val"):
                pending.append(relation.get(W + "val"))


def check(root, *, allow_drawings=False):
    for node in root.iter():
        _check_hidden_text(node)
        if node.tag in REVISIONS:
            raise Problem(422, "unresolved_docx_revision")
        if node.tag == ALTERNATE:
            raise Problem(422, "unsupported_docx_alternate")
        if node.tag == W + "sym":
            raise Problem(422, "unsupported_docx_symbol")
        if node.tag in UNSUPPORTED:
            if node.tag == W + "drawing" and allow_drawings:
                continue
            raise Problem(422, "unsupported_docx_content")

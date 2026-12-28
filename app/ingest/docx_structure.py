"""Ordered DOCX native structure with exact part/element provenance. No URL or field evaluation."""

from app.core.errors import Problem
from app.ingest.document_formats import NativeExtraction, Source, heading_path
from app.ingest.docx_fields import Projection
from app.ingest.docx_guards import check as check_content
from app.ingest.docx_guards import check_hidden_styles
from app.ingest.docx_math import PROJECTION_VERSION, linearize
from app.ingest.docx_package import (
    M,
    R,
    W,
    content_children,
    load,
    property_value,
    relationship,
)
from app.ingest.docx_sections import MAX_SECTION_REFERENCE_USES, referenced_parts
from app.ingest.docx_tables import grid, is_header
from app.ingest.docx_text import TEXT_LEAVES


class Reader:
    def __init__(self, document, image_handler=None):
        self.document = document
        self.image_handler = image_handler
        self.sources = []
        self.paragraph = 0
        self.section = 1
        self.fields = None
        self.part_paragraphs = {}
        self.table = 0
        self.headings = []
        self.path = []
        self.notes = {}
        self.numbering = {}
        self.active_section_refs = None
        self.section_reference_uses = 0
        numbering = [
            rel
            for rel in document.part.rels.values()
            if rel.reltype.endswith("/numbering")
        ]
        if len(numbering) > 1:
            raise Problem(422, "invalid_docx_numbering")
        self.numbering_root = (
            relationship(document.part, numbering[0].rId, "numbering")[1]
            if numbering
            else None
        )

    def locator(self, node, part, role, **values):
        if role in {"header", "footer"} and self.active_section_refs:
            self.section_reference_uses += len(self.active_section_refs)
            if self.section_reference_uses > MAX_SECTION_REFERENCE_USES:
                raise Problem(413, "docx_structure_limit")
        return {
            "kind": "paragraph",
            "paragraph": self.part_paragraphs.get(str(part.partname), 1),
            "part": str(part.partname).lstrip("/"),
            "element_path": node.getroottree().getpath(node),
            "role": role,
            **({"section": self.section} if role == "body" else {}),
            **(
                {"section_refs": list(self.active_section_refs)}
                if role in {"header", "footer"} and self.active_section_refs
                else {}
            ),
            **values,
        }

    def emit(self, key, text, location, kind="paragraph"):
        if text.strip():
            self.sources.append(
                Source(key, text.strip(), location, list(self.path), kind)
            )
            if len(self.sources) > 3000:
                raise Problem(413, "docx_structure_limit")

    def style_properties(self, node):
        props = node.find(W + "pPr")
        chain = [props] if props is not None else []
        style_id = property_value(props, "pStyle")
        visited = set()
        while style_id and style_id not in visited:
            if len(visited) > 32:
                raise Problem(422, "invalid_docx_styles")
            visited.add(style_id)
            try:
                style = self.document.styles.get_by_id(style_id, 1)
            except KeyError:
                break
            if style is None:
                break
            chain.append(style.element.find(W + "pPr"))
            style_id = property_value(style.element, "basedOn")
        return chain

    def _numbering_style_num_id(self, style_id):
        for style in self.document.styles.element.findall(W + "style"):
            if style.get(W + "styleId") != style_id:
                continue
            num = style.find(W + "pPr/" + W + "numPr")
            if num is not None:
                return property_value(num, "numId")
            return None
        return None

    def _numbering_level_definition(self, num_id, level):
        visited = set()
        current_num_id = num_id
        while current_num_id and current_num_id != "0":
            if current_num_id in visited or len(visited) >= 16:
                raise Problem(422, "invalid_docx_numbering")
            visited.add(current_num_id)
            num = next(
                (
                    e
                    for e in self.numbering_root.findall(W + "num")
                    if e.get(W + "numId") == current_num_id
                ),
                None,
            )
            if num is None:
                return None
            override = next(
                (
                    e
                    for e in num.findall(W + "lvlOverride")
                    if e.get(W + "ilvl") == str(level)
                ),
                None,
            )
            if override is not None:
                overridden_level = override.find(W + "lvl")
                if overridden_level is not None:
                    return overridden_level
            abstract_id = property_value(num, "abstractNumId")
            abstract = next(
                (
                    e
                    for e in self.numbering_root.findall(W + "abstractNum")
                    if e.get(W + "abstractNumId") == abstract_id
                ),
                None,
            )
            if abstract is None:
                return None
            definition = next(
                (
                    e
                    for e in abstract.findall(W + "lvl")
                    if e.get(W + "ilvl") == str(level)
                ),
                None,
            )
            if definition is not None:
                return definition
            style_link = property_value(abstract, "numStyleLink")
            if not style_link:
                return None
            current_num_id = self._numbering_style_num_id(style_link)
        return None

    def numbering_info(self, chain):
        num_id = None
        level = None
        for props in chain:
            num = props.find(W + "numPr") if props is not None else None
            if num is None:
                continue
            if num_id is None:
                num_id = property_value(num, "numId")
            depth = property_value(num, "ilvl")
            if level is None and depth is not None:
                level = int(depth)
        if num_id in {None, "0"}:
            return None
        level = 0 if level is None else level
        info = {"num_id": str(num_id), "level": level}
        if not 0 <= level <= 8:
            raise Problem(422, "invalid_docx_numbering")
        if self.numbering_root is not None:
            definition = self._numbering_level_definition(str(num_id), level)
            if definition is not None:
                info.update(
                    format=property_value(definition, "numFmt"),
                    pattern=property_value(definition, "lvlText"),
                )
        return info

    def segments(self, node, include_math=True):
        fragments = []
        pending = [iter((node,))]
        while pending:
            child = next(pending[-1], None)
            if child is None:
                pending.pop()
                continue
            if self.fields and not self.fields.visible(child):
                continue
            if child.tag == W + "drawing":
                if fragments:
                    yield "".join(fragments)
                    fragments = []
                yield child
                continue
            if child.tag == M + "oMath":
                if include_math:
                    fragments.append(linearize(child))
                # The math projection owns visibility within its entire subtree.
                continue
            elif child.tag in TEXT_LEAVES:
                literal = TEXT_LEAVES[child.tag]
                fragments.append((child.text or "") if literal is None else literal)
            pending.append(iter(child))
        if fragments:
            yield "".join(fragments)

    def text(self, node, include_math=True):
        return "".join(
            piece
            for piece in self.segments(node, include_math)
            if isinstance(piece, str)
        )

    def picture_sources(self, node, part, role, **context):
        if self.image_handler is None:
            return
        location = self.locator(node, part, role, **context)
        links = [
            link
            for ancestor in node.iterancestors(W + "hyperlink")
            for link in self.links(ancestor, part)
        ]
        if links:
            location["hyperlinks"] = links
        if "table" in context:
            location.pop("paragraph", None)
        sources = self.image_handler(node, part, location, list(self.path))
        if role in {"header", "footer"} and self.active_section_refs:
            self.section_reference_uses += max(0, len(sources) - 1) * len(
                self.active_section_refs
            )
            if self.section_reference_uses > MAX_SECTION_REFERENCE_USES:
                raise Problem(413, "docx_structure_limit")
        self.sources.extend(sources)
        if len(self.sources) > 3000:
            raise Problem(413, "docx_structure_limit")

    def formula_locations(self, node):
        return [
            {
                "element_path": formula.getroottree().getpath(formula),
                "projection": PROJECTION_VERSION,
            }
            for formula in node.iter(M + "oMath")
            if (not self.fields or self.fields.visible(formula))
            and linearize(formula).strip()
        ]

    def links(self, node, part):
        links = []
        for link in node.iter(W + "hyperlink"):
            if self.fields and not self.fields.visible(link):
                continue
            if not self.text(link).strip() and not (
                self.image_handler and next(link.iter(W + "drawing"), None) is not None
            ):
                continue
            rel_id = link.get(R + "id")
            anchor = link.get(W + "anchor")
            if rel_id:
                rel = part.rels.get(rel_id)
                if not rel or not rel.reltype.endswith("/hyperlink"):
                    raise Problem(422, "invalid_docx_link")
                links.append(
                    {
                        "label": self.text(link),
                        "target": str(rel.target_ref),
                        "external": bool(rel.is_external),
                    }
                )
            elif anchor:
                links.append(
                    {
                        "label": self.text(link),
                        "target": "#" + anchor,
                        "external": False,
                    }
                )
        return links

    def note_refs(self, node):
        note_refs = []
        for kind in ("footnote", "endnote"):
            for ref in node.iter(W + kind + "Reference"):
                if self.fields and not self.fields.visible(ref):
                    continue
                key = ref.get(W + "id")
                if not key or not key.isdigit():
                    raise Problem(422, "invalid_docx_note")
                note_refs.append(kind + ":" + key)
        return note_refs

    def paragraph_source(self, node, part, role):
        self.paragraph += 1
        key = str(part.partname)
        self.part_paragraphs[key] = self.part_paragraphs.get(key, 0) + 1
        value = self.text(node)
        formulas = self.formula_locations(node)
        chain = self.style_properties(node)
        outline = next(
            (
                property_value(p, "outlineLvl")
                for p in chain
                if property_value(p, "outlineLvl") is not None
            ),
            None,
        )
        if outline is not None and int(outline) < 9 and value.strip():
            self.path = heading_path(self.headings, int(outline) + 1, value.strip())
        numbering = self.numbering_info(chain)
        location = self.locator(node, part, role)
        if formulas:
            location["formulas"] = formulas
        fields = self.fields.metadata(node) if self.fields else []
        if fields:
            location["fields"] = fields
        if numbering:
            location["numbering"] = numbering
        style_id = property_value(node.find(W + "pPr"), "pStyle")
        if style_id:
            location["style_id"] = style_id
        styles = [
            p.getparent().get(W + "styleId")
            for p in chain
            if p is not None and p.getparent().tag == W + "style"
        ]
        if "Title" in styles or style_id == "Title":
            location["semantic_role"] = "title"
        elif "Caption" in styles or style_id == "Caption":
            location["semantic_role"] = "caption"
        breaks = sum(
            e.get(W + "type") == "page" and (not self.fields or self.fields.visible(e))
            for e in node.iter(W + "br")
        )
        if breaks:
            location["page_breaks"] = breaks
        before = next(
            (
                p.find(W + "pageBreakBefore")
                for p in chain
                if p is not None and p.find(W + "pageBreakBefore") is not None
            ),
            None,
        )
        if before is not None:
            location["page_break_before"] = before.get(W + "val", "true") not in {
                "0",
                "false",
                "off",
            }
        links = self.links(node, part)
        if links:
            location["hyperlinks"] = links
        if location.get("semantic_role") == "title" and value.strip():
            self.path = heading_path(self.headings, 0, value.strip())
        note_refs = self.note_refs(node)
        if note_refs:
            location["note_refs"] = note_refs
        kind = (
            "math"
            if formulas and not self.text(node, include_math=False).strip()
            else (
                "list"
                if numbering
                else "heading" if outline is not None else "paragraph"
            )
        )
        segments = list(self.segments(node)) if self.image_handler else []
        if any(not isinstance(piece, str) for piece in segments):
            for index, piece in enumerate(segments, 1):
                if isinstance(piece, str):
                    self.emit(
                        f"paragraph_{self.paragraph}_segment_{index}",
                        piece,
                        dict(location, paragraph_segment=index),
                        kind,
                    )
                else:
                    self.picture_sources(piece, part, role)
            return
        self.emit(
            "paragraph_" + str(self.paragraph),
            value,
            location,
            kind,
        )

    def table_sources(self, node, part, role, depth):
        self.table += 1
        table_id = self.table
        rows = grid(node)
        headers = []
        header_rows = []
        for header_row, (element, cells) in enumerate(rows, 1):
            if is_header(element):
                header_rows.append(header_row)
                if not headers:
                    headers = [""] * len(node.findall(W + "tblGrid/" + W + "gridCol"))
                for cell, data in cells:
                    text = "\n".join(
                        self.text(p) for p in content_children(cell, ("p",))
                    ).strip()
                    if data["continuation"]:
                        continue
                    for c in range(
                        data["column"] - 1, data["column"] - 1 + data["column_span"]
                    ):
                        if text and text not in headers[c].split("\n"):
                            headers[c] += (" \n" if headers[c] else "") + text
        has_data = any(
            i not in header_rows
            and any(
                self.text(p).strip()
                for element, _ in cells
                for p in content_children(element, ("p",))
            )
            for i, (_, cells) in enumerate(rows, 1)
        )
        for row_number, (row, cells) in enumerate(rows, 1):
            texts = []
            nested = []
            pictures = []
            for element, cell in cells:
                content = []
                for child in content_children(element, ("p", "tbl")):
                    if child.tag == W + "p":
                        content.append(self.text(child))
                        pictures.extend(
                            (piece, cell["column"])
                            for piece in self.segments(child)
                            if not isinstance(piece, str)
                        )
                    elif child.tag == W + "tbl":
                        nested.append(child)
                text = "\n".join(content).strip()
                cell["original_text"] = text
                if cell["continuation"] and not text:
                    continue
                texts.append((text, cell))
            header = is_header(row)
            if header and has_data:
                for picture, column in pictures:
                    self.picture_sources(
                        picture,
                        part,
                        role,
                        table=table_id,
                        row=row_number,
                        column=column,
                    )
                for child in nested:
                    self.walk(child, part, role, depth + 1)
                continue
            if pictures:
                # A combined row source would put every picture after all text,
                # even when a cell contains text, image, then more text.
                for element, cell in cells:
                    column = cell["column"]
                    for child_index, child in enumerate(
                        content_children(element, ("p", "tbl")), 1
                    ):
                        if child.tag == W + "tbl":
                            self.walk(child, part, role, depth + 1)
                            continue
                        for segment, piece in enumerate(self.segments(child), 1):
                            if not isinstance(piece, str):
                                self.picture_sources(
                                    piece,
                                    part,
                                    role,
                                    table=table_id,
                                    row=row_number,
                                    column=column,
                                    columns=headers,
                                )
                                continue
                            location = self.locator(
                                child,
                                part,
                                role,
                                kind="table",
                                table=table_id,
                                row=row_number,
                                column=column,
                                columns=headers,
                                header_present=bool(header_rows),
                                header_rows=header_rows,
                                cells=[item for _, item in cells],
                                paragraph_segment=segment,
                            )
                            location.pop("paragraph", None)
                            fields = self.fields.metadata(child) if self.fields else []
                            if fields:
                                location["fields"] = fields
                            links = self.links(child, part)
                            if links:
                                location["hyperlinks"] = links
                            notes = self.note_refs(child)
                            if notes:
                                location["note_refs"] = notes
                            formulas = self.formula_locations(child)
                            if formulas:
                                location["formulas"] = formulas
                            heading = headers[column - 1] if headers else ""
                            self.emit(
                                f"table_{table_id}_row_{row_number}_col_{column}_child_{child_index}_segment_{segment}",
                                (heading + "\n" if heading and not header else "")
                                + piece,
                                location,
                                "table_row",
                            )
                continue
            value = " | ".join(t for t, _ in texts)
            if any(text.strip() for text, _ in texts):
                prefix = " | ".join(headers) + "\n" if headers and not header else ""
                loc = self.locator(
                    row,
                    part,
                    role,
                    kind="table",
                    table=table_id,
                    row=row_number,
                    columns=headers,
                    header_present=bool(header_rows),
                    header_rows=header_rows,
                    cells=[c for _, c in cells],
                )
                loc.pop("paragraph", None)
                paragraphs = [
                    paragraph
                    for element, _ in cells
                    for paragraph in content_children(element, ("p",))
                ]
                fields = []
                for p in paragraphs:
                    for field in self.fields.metadata(p) if self.fields else []:
                        if field not in fields:
                            fields.append(field)
                if fields:
                    loc["fields"] = fields
                links = [
                    link
                    for paragraph in paragraphs
                    for link in self.links(paragraph, part)
                ]
                notes = [
                    note
                    for paragraph in paragraphs
                    for note in self.note_refs(paragraph)
                ]
                formulas = [
                    formula
                    for paragraph in paragraphs
                    for formula in self.formula_locations(paragraph)
                ]
                if links:
                    loc["hyperlinks"] = links
                if notes:
                    loc["note_refs"] = notes
                if formulas:
                    loc["formulas"] = formulas
                self.emit(
                    f"table_{table_id}_row_{row_number}",
                    prefix + value,
                    loc,
                    "table_row",
                )
            for picture, column in pictures:
                self.picture_sources(
                    picture, part, role, table=table_id, row=row_number, column=column
                )
            for child in nested:
                self.walk(child, part, role, depth + 1)

    def walk(self, node, part, role="body", depth=0):
        if depth > 16:
            raise Problem(413, "docx_structure_depth")
        if node.tag == W + "p":
            self.paragraph_source(node, part, role)
            if role == "body" and node.find(W + "pPr/" + W + "sectPr") is not None:
                self.section += 1
            return
        if node.tag == W + "tbl":
            self.table_sources(node, part, role, depth)
            return
        for child in node:
            if child.tag in {W + "p", W + "tbl", W + "sdt", W + "sdtContent"}:
                self.walk(child, part, role, depth + 1)

    def guard(self, root):
        check_content(root, allow_drawings=self.image_handler is not None)
        check_hidden_styles(self.document.styles.element, root)
        observer = getattr(self.image_handler, "observe", None)
        if observer:
            observer(root)

    def extract(self):
        body = self.document.element.body
        self.guard(body)
        self.fields = Projection(body)
        self.walk(body, self.document.part)
        for entry in referenced_parts(self.document):
            part, root, role = entry["part"], entry["root"], entry["role"]
            self.path = []
            self.headings = []
            self.active_section_refs = entry["section_refs"]
            self.guard(root)
            self.fields = Projection(root)
            self.walk(root, part, role)
        self.active_section_refs = None
        for role in ("footnote", "endnote"):
            related = [
                rel
                for rel in self.document.part.rels.values()
                if rel.reltype.endswith("/" + role + "s")
            ]
            if len(related) > 1:
                raise Problem(422, "invalid_docx_notes")
            if not related:
                continue
            part, root = relationship(self.document.part, related[0].rId, role + "s")
            self.guard(root)
            self.fields = Projection(root)
            known = set()
            for note in root:
                if note.tag != W + role:
                    continue
                note_id = note.get(W + "id")
                if note.get(W + "type") in {
                    "separator",
                    "continuationSeparator",
                    "continuationNotice",
                }:
                    continue
                if not note_id or not note_id.isdigit() or note_id in known:
                    raise Problem(422, "invalid_docx_note")
                known.add(note_id)
                self.path = []
                self.headings = []
                start = len(self.sources)
                self.walk(note, part, role)
                for source in self.sources[start:]:
                    source.locator["note_id"] = note_id
                    source.source_id = role + "_" + note_id + "_" + source.source_id
                    source.kind = "footnote"
        referenced = {
            value for s in self.sources for value in s.locator.get("note_refs", [])
        }
        present = {
            s.locator["role"] + ":" + s.locator["note_id"]
            for s in self.sources
            if s.locator.get("note_id")
        }
        if referenced - present:
            raise Problem(422, "missing_docx_note")
        return self.sources


def core_metadata(document):
    from xml.etree import ElementTree as ET

    rels = [
        rel
        for rel in document.part.package.rels.values()
        if rel.reltype.endswith("/metadata/core-properties")
    ]
    if not rels:
        return None
    if len(rels) != 1 or rels[0].is_external:
        raise Problem(422, "invalid_docx_metadata")
    part = rels[0].target_part
    root = ET.fromstring(part.blob)
    dc = "{http://purl.org/dc/elements/1.1/}"
    dct = "{http://purl.org/dc/terms/}"
    cp = "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}"
    names = {
        **{
            dc + k: k
            for k in ("title", "creator", "subject", "description", "language")
        },
        cp + "keywords": "keywords",
        dct + "created": "created",
        dct + "modified": "modified",
        cp + "lastModifiedBy": "last_modified_by",
    }
    result = {"source_part": str(part.partname).lstrip("/")}
    for child in root:
        key = names.get(child.tag)
        if key and child.text:
            if key in result or len(child.text) > 16384:
                raise Problem(422, "invalid_docx_metadata")
            result[key] = child.text
    return result


def read(raw, *, image_handler=None):
    try:
        document = load(raw)
        return NativeExtraction(
            Reader(document, image_handler).extract(), core_metadata(document)
        )
    except Problem:
        raise
    except Exception:  # noqa: BLE001
        # Normalize python-docx/XML plugin failures at the parser boundary.
        raise Problem(422, "invalid_docx") from None

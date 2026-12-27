"""Resolve source header/footer references by section without rendering pages."""

from app.core.errors import Problem
from app.ingest.docx_package import R, W, relationship

MAX_SECTION_REFERENCE_USES = 50_000


def _on_off(root, name):
    elements = root.findall(W + name) if root is not None else []
    if not elements:
        return False
    if len(elements) != 1:
        raise Problem(422, "invalid_docx_sections")
    value = elements[0].get(W + "val", "true")
    if value in {"1", "true", "on"}:
        return True
    if value in {"0", "false", "off"}:
        return False
    raise Problem(422, "invalid_docx_sections")


def _properties(body):
    sections = []
    for section in body.iter(W + "sectPr"):
        if len(sections) >= 3000:
            raise Problem(413, "docx_structure_limit")
        sections.append(section)
    terminal = False
    parents = set()
    for section in sections:
        parent = section.getparent()
        if parent in parents:
            raise Problem(422, "invalid_docx_sections")
        parents.add(parent)
        if parent is body:
            last = next(
                (child for child in reversed(body) if isinstance(child.tag, str)), None
            )
            if terminal or section is not sections[-1] or section is not last:
                raise Problem(422, "invalid_docx_sections")
            terminal = True
        elif (
            parent.tag != W + "pPr"
            or parent.getparent().tag != W + "p"
            or any(ancestor.tag == W + "tbl" for ancestor in section.iterancestors())
        ):
            raise Problem(422, "invalid_docx_sections")
    if not terminal:
        sections.append(None)
    if len(sections) > 3000:
        raise Problem(413, "docx_structure_limit")
    return sections


def referenced_parts(document):
    settings = [
        rel for rel in document.part.rels.values() if rel.reltype.endswith("/settings")
    ]
    if len(settings) > 1:
        raise Problem(422, "invalid_docx_sections")
    settings_root = (
        relationship(document.part, settings[0].rId, "settings")[1]
        if settings
        else None
    )
    if settings_root is not None and settings_root.tag != W + "settings":
        raise Problem(422, "invalid_docx_sections")
    even = _on_off(settings_root, "evenAndOddHeaders")
    effective = {}
    resolved = {}
    parts = {}
    for number, properties in enumerate(_properties(document.element.body), 1):
        first = _on_off(properties, "titlePg")
        seen = set()
        for reference in properties if properties is not None else ():
            if reference.tag not in {W + "headerReference", W + "footerReference"}:
                continue
            role = "header" if reference.tag == W + "headerReference" else "footer"
            variant = reference.get(W + "type", "default")
            slot = (role, variant)
            if variant not in {"default", "first", "even"} or slot in seen:
                raise Problem(422, "invalid_docx_sections")
            seen.add(slot)
            key = (role, reference.get(R + "id"))
            if key not in resolved:
                part, root = relationship(document.part, key[1], role)
                if root.tag != W + ("hdr" if role == "header" else "ftr"):
                    raise Problem(422, "invalid_docx_relationship")
                resolved[key] = part, root
            part, root = resolved[key]
            path = str(part.partname)
            entry = parts.setdefault(
                path,
                {
                    "part": part,
                    "root": root,
                    "role": role,
                    "section_refs": [],
                },
            )
            if entry["role"] != role:
                raise Problem(422, "invalid_docx_relationship")
            effective[slot] = entry, number
        for (_, variant), (entry, origin) in effective.items():
            enabled = (
                first if variant == "first" else even if variant == "even" else True
            )
            reference = {
                "section": number,
                "variant": variant,
                "enabled_by_settings": enabled,
            }
            if origin != number:
                reference["inherited_from_section"] = origin
            entry["section_refs"].append(reference)
            if len(entry["section_refs"]) > 3000:
                raise Problem(413, "docx_structure_limit")
    return [
        entry
        for entry in parts.values()
        if any(ref["enabled_by_settings"] for ref in entry["section_refs"])
    ]

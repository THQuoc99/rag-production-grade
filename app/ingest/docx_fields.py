"""Project cached Office field display without evaluating instructions or following targets."""

import hashlib
from lxml.etree import iterwalk
from app.core.errors import Problem
from app.ingest.docx_package import W
from app.ingest.docx_text import TEXT_LEAVES

ACTIVE = {"DDE", "DDEAUTO", "INCLUDETEXT", "INCLUDEPICTURE", "LINK", "MACROBUTTON", "GOTOBUTTON"}
SUPPORTED = {
    "PAGE",
    "NUMPAGES",
    "SECTION",
    "SECTIONPAGES",
    "SEQ",
    "REF",
    "PAGEREF",
    "NOTEREF",
    "DATE",
    "TIME",
    "CREATEDATE",
    "SAVEDATE",
    "PRINTDATE",
    "AUTHOR",
    "TITLE",
    "SUBJECT",
    "DOCPROPERTY",
    "DOCVARIABLE",
    "HYPERLINK",
    "TOC",
    "INDEX",
    "XE",
    "TC",
    "TA",
    "TOA",
    "LISTNUM",
    "QUOTE",
    "IF",
    "COMPARE",
    "=",
    "FILENAME",
    "FILESIZE",
    "LASTSAVEDBY",
    "REVNUM",
    "NUMWORDS",
    "NUMCHARS",
    "FORMTEXT",
    "FORMDROPDOWN",
}
MARKERS = {"XE", "TC", "TA"}


class Projection:
    def __init__(self, root):
        self.hidden = set()
        self.by_paragraph = {}
        seen = {}
        stack = []
        paragraphs = []
        all_fields = []
        associations = 0

        def attach(context):
            nonlocal associations
            if not paragraphs:
                return
            records = self.by_paragraph.setdefault(paragraphs[-1], [])
            indexes = seen.setdefault(paragraphs[-1], set())
            if context["index"] not in indexes:
                indexes.add(context["index"])
                records.append(context)
                associations += 1
                if associations > 10000:
                    raise Problem(413, "docx_field_limit")

        def begin(node, simple=False):
            if len(stack) >= 16 or len(all_fields) >= 3000:
                raise Problem(413, "docx_field_limit")
            context = {
                "node": node,
                "simple": simple,
                "phase": "result" if simple else "code",
                "parts": [node.get(W + "instr", "")] if simple else [],
                "cache_present": False,
                "index": len(all_fields),
                "code_length": 0,
            }
            stack.append(context)
            all_fields.append(context)
            attach(context)

        def finish():
            context = stack.pop()
            instruction = "".join(context["parts"]).strip()
            if not instruction or len(instruction) > 4096:
                raise Problem(422, "invalid_docx_field")
            kind = "=" if instruction.startswith("=") else instruction.split(maxsplit=1)[0].upper()
            if kind in ACTIVE:
                raise Problem(422, "active_content")
            if kind not in SUPPORTED:
                raise Problem(422, "unsupported_docx_field")
            if not context["cache_present"] and kind not in MARKERS:
                raise Problem(422, "field_cache_missing")
            context["metadata"] = {
                "kind": kind,
                "instruction_sha256": hashlib.sha256(instruction.encode()).hexdigest(),
                "cache_present": context["cache_present"],
                "element_path": context["node"].getroottree().getpath(context["node"]),
            }
            context["parts"].clear()

        for event, node in iterwalk(root, events=("start", "end")):
            if event == "end":
                if node.tag == W + "fldSimple":
                    if not stack or stack[-1]["node"] is not node:
                        raise Problem(422, "invalid_docx_field")
                    finish()
                if node.tag == W + "p":
                    paragraphs.pop()
                continue
            if node.tag == W + "p":
                paragraphs.append(node)
                for context in stack:
                    attach(context)
            if node.tag == W + "fldSimple":
                begin(node, True)
            elif node.tag == W + "fldChar":
                mode = node.get(W + "fldCharType")
                if mode == "begin":
                    begin(node)
                elif mode == "separate":
                    if not stack or stack[-1]["simple"] or stack[-1]["phase"] != "code":
                        raise Problem(422, "invalid_docx_field")
                    stack[-1]["phase"] = "result"
                elif mode == "end":
                    if not stack or stack[-1]["simple"]:
                        raise Problem(422, "invalid_docx_field")
                    finish()
                else:
                    raise Problem(422, "invalid_docx_field")
            elif node.tag == W + "instrText":
                if not stack or stack[-1]["phase"] != "code":
                    raise Problem(422, "invalid_docx_field")
                stack[-1]["parts"].append(node.text or "")
                stack[-1]["code_length"] += len(node.text or "")
                if stack[-1]["code_length"] > 4096:
                    raise Problem(413, "docx_field_limit")
            elif node.tag in TEXT_LEAVES:
                if any(context["phase"] == "code" for context in stack):
                    self.hidden.add(node)
                for index, context in enumerate(stack):
                    attach(context)
                    if context["phase"] == "result" and all(
                        c["phase"] == "result" for c in stack[index:]
                    ):
                        if node.text or node.tag != W + "t":
                            context["cache_present"] = True
            if any(context["phase"] == "code" for context in stack):
                self.hidden.add(node)
        if stack:
            raise Problem(422, "invalid_docx_field")

    def visible(self, node):
        return node not in self.hidden

    def metadata(self, paragraph):
        return [context["metadata"] for context in self.by_paragraph.get(paragraph, [])]

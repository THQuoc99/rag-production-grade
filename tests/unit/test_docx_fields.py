"""Office field cached-display extraction; instructions are data and are never evaluated."""

import unittest
from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn

from app.core.errors import Problem
from app.ingest.document_formats import extract


def field_run(paragraph, kind, text=None):
    run = paragraph.add_run()._r
    node = OxmlElement("w:instrText" if kind == "instruction" else "w:fldChar")
    if kind == "instruction":
        node.text = text
    else:
        node.set(qn("w:fldCharType"), kind)
    run.append(node)
    return node


def raw(document):
    target = BytesIO()
    document.save(target)
    return target.getvalue()


def simple(paragraph, instruction, value):
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), instruction)
    if value is not None:
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = value
        run.append(text)
        field.append(run)
    paragraph._p.append(field)


class DocxFields(unittest.TestCase):
    def test_simple_cached_field_retains_value_and_provenance(self):
        doc = Document()
        p = doc.add_paragraph("Budget: ")
        simple(p, 'DOCPROPERTY "Budget"', "125 million")
        result = extract("fields.docx", raw(doc))
        source = result["sources"][0]
        self.assertEqual(source["text"], "Budget: 125 million")
        self.assertEqual(source["locator"]["fields"][0]["kind"], "DOCPROPERTY")
        self.assertTrue(source["locator"]["fields"][0]["cache_present"])
        self.assertEqual(len(source["locator"]["fields"][0]["instruction_sha256"]), 64)
        import hashlib

        from app.ingest.canonical import from_extraction
        from app.ingest.quality import assess

        canonical = from_extraction(
            result,
            {"title": "Fields", "sha256": hashlib.sha256(raw(doc)).hexdigest()},
            ("t", "k", "d", 1),
        )
        self.assertTrue(
            any(i.issue_type == "cached_office_field" for i in assess(canonical).issues)
        )

    def test_nested_instruction_result_does_not_leak_as_visible_text(self):
        doc = Document()
        p = doc.add_paragraph("Before ")
        field_run(p, "begin")
        field_run(p, "instruction", "IF ")
        field_run(p, "begin")
        field_run(p, "instruction", 'DOCVARIABLE "InternalCondition"')
        field_run(p, "separate")
        p.add_run("HIDDEN_OPERAND")
        field_run(p, "end")
        field_run(p, "instruction", ' = "x" "Approved" "Rejected"')
        field_run(p, "separate")
        p.add_run("Approved")
        field_run(p, "end")
        p.add_run(" After")
        result = extract("nested-field.docx", raw(doc))
        source = result["sources"][0]
        self.assertEqual(source["text"], "Before Approved After")
        self.assertNotIn("HIDDEN_OPERAND", source["text"])
        self.assertEqual(
            {f["kind"] for f in source["locator"]["fields"]}, {"IF", "DOCVARIABLE"}
        )

    def test_formula_in_hidden_field_instruction_has_no_visible_provenance(self):
        doc = Document()
        p = doc.add_paragraph()
        field_run(p, "begin")
        field_run(p, "instruction", "DATE")
        p._p.append(
            parse_xml(
                '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                "<m:r><m:t>HIDDEN_FORMULA</m:t></m:r></m:oMath>"
            )
        )
        field_run(p, "separate")
        p.add_run("Cached date")
        field_run(p, "end")

        result = extract("hidden-field-formula.docx", raw(doc))
        source = result["sources"][0]
        self.assertEqual(source["text"], "Cached date")
        self.assertNotIn("formulas", source["locator"])
        self.assertNotIn("HIDDEN_FORMULA", source["text"])

    def test_active_external_field_is_refused_even_in_nested_instruction(self):
        for complex_field in ("simple", "complex", "nested"):
            doc = Document()
            p = doc.add_paragraph("Do not execute")
            if complex_field != "simple":
                if complex_field == "nested":
                    field_run(p, "begin")
                    field_run(p, "instruction", "IF ")
                field_run(p, "begin")
                field_run(p, "instruction", "DDEAUTO fake command")
                field_run(p, "separate")
                p.add_run("cached")
                field_run(p, "end")
                if complex_field == "nested":
                    field_run(p, "separate")
                    p.add_run("Visible")
                    field_run(p, "end")
            else:
                simple(p, "INCLUDETEXT unsafe-path", "cached")
            with self.subTest(complex_field=complex_field), self.assertRaises(
                Problem
            ) as caught:
                extract("active.docx", raw(doc))
            self.assertEqual(caught.exception.code, "active_content")

    def test_missing_cache_and_unbalanced_field_are_explicit_errors(self):
        doc = Document()
        simple(doc.add_paragraph(), "DATE", None)
        with self.assertRaises(Problem) as caught:
            extract("missing.docx", raw(doc))
        self.assertEqual(caught.exception.code, "field_cache_missing")
        doc = Document()
        p = doc.add_paragraph("Partial")
        field_run(p, "begin")
        field_run(p, "instruction", "DATE")
        with self.assertRaises(Problem) as caught:
            extract("unbalanced.docx", raw(doc))
        self.assertEqual(caught.exception.code, "invalid_docx_field")

    def test_complex_field_can_span_paragraphs_without_executing_or_inventing_pages(
        self,
    ):
        doc = Document()
        p = doc.add_paragraph()
        field_run(p, "begin")
        field_run(p, "instruction", "TOC")
        field_run(p, "separate")
        doc.add_paragraph("Existing heading 5")
        field_run(doc.add_paragraph(), "end")
        result = extract("toc.docx", raw(doc))
        source = next(s for s in result["sources"] if "Existing heading" in s["text"])
        self.assertEqual(source["locator"]["fields"][0]["kind"], "TOC")
        self.assertNotIn("page", source["locator"])

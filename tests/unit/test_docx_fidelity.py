"""Prevent silent source loss or mixing mutually exclusive Word representations."""

import unittest
from io import BytesIO

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn

from app.core.errors import Problem
from app.ingest.document_formats import extract


def read(document):
    buffer = BytesIO()
    document.save(buffer)
    return extract("source.docx", buffer.getvalue())


class DocxFidelity(unittest.TestCase):
    def test_web_view_hidden_run_and_style_are_ambiguous_sources(self):
        for inherited in (False, True):
            with self.subTest(inherited=inherited):
                document = Document()
                paragraph = document.add_paragraph("Visible invoice 125 ")
                run = paragraph.add_run("WEB-HIDDEN-CANARY-999")
                if inherited:
                    style = document.styles.add_style(
                        "WebHiddenCanary", WD_STYLE_TYPE.CHARACTER
                    )
                    style.element.get_or_add_rPr().append(OxmlElement("w:webHidden"))
                    run.style = style
                else:
                    run._r.get_or_add_rPr().append(OxmlElement("w:webHidden"))
                with self.assertRaises(Problem) as caught:
                    read(document)
                self.assertEqual(caught.exception.code, "unsupported_docx_web_hidden")

        visible = Document()
        style = visible.styles.add_style("UnusedWebHidden", WD_STYLE_TYPE.CHARACTER)
        style.element.get_or_add_rPr().append(OxmlElement("w:webHidden"))
        visible.add_paragraph("Visible invoice 125")
        self.assertEqual(read(visible)["sources"][0]["text"], "Visible invoice 125")

    def test_hidden_run_and_inherited_hidden_style_do_not_enter_sources(self):
        for inherited in (False, True):
            with self.subTest(inherited=inherited):
                document = Document()
                paragraph = document.add_paragraph("Visible 125 ")
                hidden = paragraph.add_run("HIDDEN-CANARY-999")
                if inherited:
                    style = document.styles.add_style(
                        "HiddenCanary", WD_STYLE_TYPE.CHARACTER
                    )
                    style.font.hidden = True
                    hidden.style = style
                else:
                    hidden.font.hidden = True
                with self.assertRaises(Problem) as caught:
                    read(document)
                self.assertEqual(caught.exception.code, "unsupported_docx_hidden_text")

        visible = Document()
        run = visible.add_paragraph("Visible 125 ").add_run("Shown 777")
        run.font.hidden = False
        self.assertIn("Shown 777", read(visible)["sources"][0]["text"])

    def test_unused_hidden_style_does_not_reject_visible_content(self):
        document = Document()
        style = document.styles.add_style("UnusedHidden", WD_STYLE_TYPE.CHARACTER)
        style.font.hidden = True
        document.add_paragraph("Visible invoice 125")
        self.assertEqual(read(document)["sources"][0]["text"], "Visible invoice 125")

    def test_hidden_base_or_default_style_is_not_trusted(self):
        inherited = Document()
        base = inherited.styles.add_style("HiddenBase", WD_STYLE_TYPE.CHARACTER)
        base.font.hidden = True
        derived = inherited.styles.add_style("Derived", WD_STYLE_TYPE.CHARACTER)
        derived.base_style = base
        inherited.add_paragraph("Visible 125 ").add_run("HIDDEN-999").style = derived

        default = Document()
        default.styles["Normal"].font.hidden = True
        default.add_paragraph("HIDDEN-999")

        for document in (inherited, default):
            with self.subTest(kind="basedOn" if document is inherited else "default"):
                with self.assertRaises(Problem) as caught:
                    read(document)
                self.assertEqual(caught.exception.code, "unsupported_docx_hidden_text")

    def test_unhandled_embedded_content_part_is_not_silently_omitted(self):
        document = Document()
        document.add_paragraph("Invoice 125")
        self.assertEqual(read(document)["sources"][0]["text"], "Invoice 125")
        embedded = OxmlElement("w:contentPart")
        embedded.set(qn("r:id"), "rIdSynthetic")
        document.element.body.insert(0, embedded)
        with self.assertRaises(Problem) as caught:
            read(document)
        self.assertEqual(caught.exception.code, "unsupported_docx_content")

    def test_moved_content_and_property_revisions_require_explicit_resolution(self):
        for name in ("moveFrom", "moveTo", "pPrChange", "rPrChange", "delText"):
            with self.subTest(element=name):
                doc = Document()
                paragraph = doc.add_paragraph("Published amount 125")
                if name in {"pPrChange", "rPrChange"}:
                    parent = (
                        paragraph._p.get_or_add_pPr()
                        if name == "pPrChange"
                        else paragraph.add_run()._r.get_or_add_rPr()
                    )
                    parent.append(OxmlElement("w:" + name))
                else:
                    element = OxmlElement("w:" + name)
                    if name == "delText":
                        element.text = "Deleted amount 175"
                    else:
                        run = OxmlElement("w:r")
                        text = OxmlElement("w:t")
                        text.text = "Moved amount 175"
                        run.append(text)
                        element.append(run)
                    paragraph._p.append(element)
                with self.assertRaises(Problem) as caught:
                    read(doc)
                self.assertEqual(caught.exception.code, "unresolved_docx_revision")

    def test_alternate_branches_are_never_both_indexed_or_silently_dropped(self):
        template = """<mc:AlternateContent
            xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"
            xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml">
            <mc:Choice Requires="w14">{}</mc:Choice>
            <mc:Fallback>{}</mc:Fallback></mc:AlternateContent>"""
        for block in (True, False):
            with self.subTest(block=block):
                doc = Document()
                paragraph = doc.add_paragraph("Unrelated valid paragraph")
                fragment = lambda text: "<w:r><w:t>" + text + "</w:t></w:r>"
                choice, fallback = fragment("Amount 125"), fragment("Amount 175")
                if block:
                    choice, fallback = (
                        "<w:p>" + choice + "</w:p>",
                        "<w:p>" + fallback + "</w:p>",
                    )
                parent = doc.element.body if block else paragraph._p
                parent.append(parse_xml(template.format(choice, fallback)))
                with self.assertRaises(Problem) as caught:
                    read(doc)
                self.assertEqual(caught.exception.code, "unsupported_docx_alternate")

    def test_font_encoded_symbols_are_not_silently_erased(self):
        doc = Document()
        paragraph = doc.add_paragraph("Payment ")
        symbol = OxmlElement("w:sym")
        symbol.set(qn("w:font"), "Wingdings")
        symbol.set(qn("w:char"), "F0FC")
        paragraph.add_run()._r.append(symbol)
        paragraph.add_run(" 125")
        with self.assertRaises(Problem) as caught:
            read(doc)
        self.assertEqual(caught.exception.code, "unsupported_docx_symbol")

    def test_hyphen_tokens_keep_identifiers_and_optional_hyphens_distinct(self):
        doc = Document()
        paragraph = doc.add_paragraph("INV")
        paragraph.add_run()._r.append(OxmlElement("w:noBreakHyphen"))
        paragraph.add_run("125 re")
        paragraph.add_run()._r.append(OxmlElement("w:softHyphen"))
        paragraph.add_run("view")
        source = read(doc)["sources"][0]
        self.assertEqual(source["text"], "INV\u2011125 re\u00adview")
        self.assertEqual(source["locator"]["part"], "word/document.xml")

    def test_hyphen_only_cached_field_is_visible_but_instruction_tokens_are_hidden(
        self,
    ):
        doc = Document()
        paragraph = doc.add_paragraph("A")
        for mode in ("begin", "separate", "end"):
            marker = OxmlElement("w:fldChar")
            marker.set(qn("w:fldCharType"), mode)
            paragraph.add_run()._r.append(marker)
            if mode == "begin":
                instruction = OxmlElement("w:instrText")
                instruction.text = ' QUOTE "operand" '
                paragraph.add_run()._r.append(instruction)
                paragraph.add_run()._r.append(OxmlElement("w:noBreakHyphen"))
            elif mode == "separate":
                paragraph.add_run()._r.append(OxmlElement("w:noBreakHyphen"))
        paragraph.add_run("B")
        source = read(doc)["sources"][0]
        self.assertEqual(source["text"], "A\u2011B")
        self.assertTrue(source["locator"]["fields"][0]["cache_present"])

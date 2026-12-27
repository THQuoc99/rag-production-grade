"""Section header/footer selection is derived from source references, never page guesses."""

import unittest

from docx import Document
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement

from app.core.errors import Problem
from app.ingest.document_formats import extract
from tests.unit.test_docx_structure import package


class DocxSections(unittest.TestCase):
    def test_missing_settings_part_uses_defaults_without_creating_a_part(self):
        from io import BytesIO
        from zipfile import ZipFile

        from app.ingest.docx_package import load
        from app.ingest.docx_structure import Reader

        doc = Document()
        doc.add_paragraph("VisibleBody")
        first = doc.sections[0]
        first.header.paragraphs[0].text = "DefaultHeader"
        first.even_page_header.paragraphs[0].text = "DisabledEven"
        for key, rel in list(doc.part.rels.items()):
            if rel.reltype.endswith("/settings"):
                del doc.part.rels[key]
        raw = package(doc)
        with ZipFile(BytesIO(raw)) as archive:
            self.assertNotIn("word/settings.xml", archive.namelist())
        loaded = load(raw)
        self.assertEqual(
            {source.text for source in Reader(loaded).extract()},
            {"VisibleBody", "DefaultHeader"},
        )
        self.assertFalse(
            any(rel.reltype.endswith("/settings") for rel in loaded.part.rels.values())
        )

    def test_legacy_section_reference_and_invalid_origin_contract(self):
        from pydantic import ValidationError

        from app.ingest.canonical import SectionReference

        original = {"section": 2, "variant": "default"}
        self.assertEqual(
            SectionReference.model_validate(original).model_dump(exclude_none=True),
            original,
        )
        for origin in (0, 2, 3):
            with self.subTest(origin=origin), self.assertRaises(ValidationError):
                SectionReference.model_validate(
                    dict(original, inherited_from_section=origin)
                )

    def test_repeated_section_metadata_is_bounded_before_output(self):
        from unittest.mock import patch

        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "HeaderOne"
        doc.sections[0].header.add_paragraph("HeaderTwo")
        doc.add_section(WD_SECTION.NEW_PAGE)
        doc.add_paragraph("VisibleBody")
        with (
            patch("app.ingest.docx_structure.MAX_SECTION_REFERENCE_USES", 2),
            self.assertRaises(Problem) as caught,
        ):
            extract("bounded-sections.docx", package(doc))
        self.assertEqual(caught.exception.code, "docx_structure_limit")

    def test_inherited_header_and_footer_track_origin_and_overrides(self):
        doc = Document()
        first = doc.sections[0]
        first.header.paragraphs[0].text = "HeaderOne"
        first.footer.paragraphs[0].text = "FooterOne"
        doc.add_paragraph("BodyOne")
        doc.add_section(WD_SECTION.NEW_PAGE)
        doc.add_paragraph("BodyTwo")
        third = doc.add_section(WD_SECTION.NEW_PAGE)
        third.header.is_linked_to_previous = False
        third.header.paragraphs[0].text = "HeaderThree"
        doc.add_paragraph("BodyThree")
        parsed = extract("sections.docx", package(doc))
        by_text = {source["text"]: source for source in parsed["sources"]}
        self.assertEqual(
            by_text["HeaderOne"]["locator"]["section_refs"],
            [
                {"section": 1, "variant": "default", "enabled_by_settings": True},
                {
                    "section": 2,
                    "variant": "default",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
            ],
        )
        self.assertEqual(
            by_text["HeaderThree"]["locator"]["section_refs"],
            [
                {"section": 3, "variant": "default", "enabled_by_settings": True},
            ],
        )
        self.assertEqual(
            by_text["FooterOne"]["locator"]["section_refs"],
            [
                {"section": 1, "variant": "default", "enabled_by_settings": True},
                {
                    "section": 2,
                    "variant": "default",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
                {
                    "section": 3,
                    "variant": "default",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
            ],
        )
        self.assertEqual(
            [
                by_text[text]["locator"]["section"]
                for text in ("BodyOne", "BodyTwo", "BodyThree")
            ],
            [1, 2, 3],
        )
        self.assertTrue(all("page" not in s["locator"] for s in parsed["sources"]))

    def test_disabled_first_and_even_parts_do_not_become_searchable_text(self):
        doc = Document()
        doc.add_paragraph("VisibleBody")
        first = doc.sections[0]
        first.header.paragraphs[0].text = "DefaultHeader"
        first.first_page_header.paragraphs[0].text = "DisabledFirst"
        first.even_page_footer.paragraphs[0].text = "DisabledEven"
        parsed = extract("settings-off.docx", package(doc))
        self.assertEqual(
            {s["text"] for s in parsed["sources"]}, {"VisibleBody", "DefaultHeader"}
        )

    def test_variant_inherits_when_reenabled_and_blank_part_breaks_inheritance(self):
        doc = Document()
        doc.settings.odd_and_even_pages_header_footer = True
        first = doc.sections[0]
        first.different_first_page_header_footer = False
        first.first_page_header.paragraphs[0].text = "FirstOnlyLater"
        first.even_page_header.paragraphs[0].text = "EvenHeader"
        doc.add_paragraph("VisibleBody")
        second = doc.add_section(WD_SECTION.NEW_PAGE)
        second.different_first_page_header_footer = True
        third = doc.add_section(WD_SECTION.NEW_PAGE)
        third.different_first_page_header_footer = True
        third.first_page_header.is_linked_to_previous = False
        parsed = extract("settings-on.docx", package(doc))
        by_text = {source["text"]: source for source in parsed["sources"]}
        self.assertEqual(
            by_text["FirstOnlyLater"]["locator"]["section_refs"],
            [
                {"section": 1, "variant": "first", "enabled_by_settings": False},
                {
                    "section": 2,
                    "variant": "first",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
            ],
        )
        self.assertEqual(
            [
                ref["section"]
                for ref in by_text["EvenHeader"]["locator"]["section_refs"]
            ],
            [1, 2, 3],
        )
        self.assertNotIn(
            "FirstOnlyLater",
            [s["text"] for s in parsed["sources"] if s["locator"].get("section") == 3],
        )

    def test_duplicate_variant_and_invalid_settings_are_rejected(self):
        for mode in ("duplicate", "invalid_boolean", "misplaced_terminal"):
            with self.subTest(mode=mode):
                doc = Document()
                doc.add_paragraph("VisibleBody")
                section = doc.sections[0]
                section.header.paragraphs[0].text = "Header"
                if mode == "duplicate":
                    from copy import deepcopy

                    reference = section._sectPr.find(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
                        "headerReference"
                    )
                    section._sectPr.append(deepcopy(reference))
                elif mode == "misplaced_terminal":
                    doc.element.body.append(OxmlElement("w:p"))
                else:
                    title = OxmlElement("w:titlePg")
                    title.set(
                        "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val",
                        "maybe",
                    )
                    section._sectPr.append(title)
                with self.assertRaises(Problem) as caught:
                    extract("invalid-sections.docx", package(doc))
                self.assertEqual(caught.exception.code, "invalid_docx_sections")

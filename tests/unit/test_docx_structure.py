"""Source fidelity for the complete DOCX reader, using synthetic Office documents."""

import unittest
from importlib.util import find_spec
from io import BytesIO

from docx import Document
from docx.oxml import OxmlElement, parse_xml

from app.core.errors import Problem
from app.ingest.document_formats import extract


def package(document):
    target = BytesIO()
    document.save(target)
    return target.getvalue()


class DocxStructure(unittest.TestCase):
    @unittest.skipUnless(find_spec("PIL"), "requires optional Pillow for image fixtures")
    def test_picture_inside_table_cell_keeps_text_image_text_order(self):
        from PIL import Image

        from app.ingest.document_formats import Source
        from app.ingest.docx_structure import read

        document = Document()
        cell = document.add_table(rows=1, cols=1).cell(0, 0)
        paragraph = cell.paragraphs[0]
        paragraph.add_run("Cell-before")
        with Image.new("RGB", (2, 2), "white") as image, BytesIO() as buffer:
            image.save(buffer, format="PNG")
            paragraph.add_run().add_picture(BytesIO(buffer.getvalue()))
        paragraph.add_run("Cell-after")
        cell.add_paragraph("Next paragraph")

        def image_handler(node, part, location, path):
            return [Source("picture_1", "IMAGE-125", location, path, "image")]

        sources = read(package(document), image_handler=image_handler).sources
        self.assertEqual(
            [source.text for source in sources],
            ["Cell-before", "IMAGE-125", "Cell-after", "Next paragraph"],
        )
        self.assertEqual(
            [
                (source.locator.get("table"), source.locator.get("row"))
                for source in sources
            ],
            [(1, 1), (1, 1), (1, 1), (1, 1)],
        )
        self.assertEqual(len({source.source_id for source in sources}), 4)

    @unittest.skipUnless(find_spec("PIL"), "requires optional Pillow for image fixtures")
    def test_picture_in_empty_vertical_continuation_is_preserved(self):
        from docx.oxml.ns import qn
        from PIL import Image

        from app.ingest.document_formats import Source
        from app.ingest.docx_structure import read

        document = Document()
        table = document.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Origin"
        table.cell(1, 1).text = "Second row"
        with Image.new("RGB", (2, 2), "white") as image, BytesIO() as buffer:
            image.save(buffer, format="PNG")
            table.cell(1, 0).paragraphs[0].add_run().add_picture(
                BytesIO(buffer.getvalue())
            )
        for row, value in ((0, "restart"), (1, "continue")):
            merge = OxmlElement("w:vMerge")
            merge.set(qn("w:val"), value)
            table.cell(row, 0)._tc.get_or_add_tcPr().append(merge)

        def image_handler(node, part, location, path):
            return [Source("picture_1", "IMAGE-175", location, path, "image")]

        sources = read(package(document), image_handler=image_handler).sources
        picture = next(source for source in sources if source.text == "IMAGE-175")
        self.assertEqual(picture.locator["row"], 2)
        self.assertEqual(picture.locator["column"], 1)
        self.assertLess(
            sources.index(picture),
            next(i for i, source in enumerate(sources) if "Second row" in source.text),
        )

    def test_phantom_projection_matches_show_property_without_hidden_facts(self):
        from app.ingest.docx_math import linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        for show in ('m:val="0"', 'm:val="false"', 'm:val="off"'):
            with self.subTest(show=show):
                xml = (
                    f"<m:oMath {namespace}><m:r><m:t>125+</m:t></m:r>"
                    f"<m:phant><m:phantPr><m:show {show}/></m:phantPr>"
                    "<m:e><m:r><m:t>999HiddenValue</m:t></m:r></m:e></m:phant>"
                    "<m:r><m:t>48</m:t></m:r></m:oMath>"
                )
                self.assertEqual(linearize(parse_xml(xml)), "125+48")
        for properties in (
            "",
            "<m:phantPr/>",
            "<m:phantPr><m:show/></m:phantPr>",
            '<m:phantPr><m:show m:val="true"/></m:phantPr>',
        ):
            with self.subTest(properties=properties):
                xml = (
                    f"<m:oMath {namespace}><m:phant>{properties}"
                    "<m:e><m:r><m:t>Visible125</m:t></m:r></m:e></m:phant></m:oMath>"
                )
                self.assertEqual(linearize(parse_xml(xml)), "Visible125")

    def test_hidden_only_formula_does_not_create_visible_source_or_provenance(self):
        doc = Document()
        paragraph = doc.add_paragraph("Policy125")
        hidden = (
            '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
            '<m:phant><m:phantPr><m:show m:val="0"/></m:phantPr>'
            "<m:e><m:r><m:t>999HiddenValue</m:t></m:r></m:e></m:phant></m:oMath>"
        )
        paragraph._p.append(parse_xml(hidden))
        paragraph._p.append(
            parse_xml(
                hidden.replace(
                    'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"',
                    'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
                    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"',
                ).replace(
                    "<m:r><m:t>999HiddenValue</m:t></m:r>",
                    "<w:r><w:t>HiddenWordRun</w:t></w:r>",
                )
            )
        )
        doc.add_paragraph()._p.append(parse_xml(hidden))
        parsed = extract("hidden-math.docx", package(doc))
        self.assertEqual([s["text"] for s in parsed["sources"]], ["Policy125"])
        self.assertNotIn("formulas", parsed["sources"][0]["locator"])

    def test_invalid_phantom_boolean_is_rejected_and_hidden_input_is_bounded(self):
        from app.ingest.docx_math import MAX_NODES, linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        xml = (
            f'<m:oMath {namespace}><m:phant><m:phantPr><m:show m:val="maybe"/>'
            "</m:phantPr><m:e><m:r><m:t>x</m:t></m:r></m:e></m:phant></m:oMath>"
        )
        with self.assertRaises(Problem) as caught:
            linearize(parse_xml(xml))
        self.assertEqual(caught.exception.code, "invalid_docx_math")
        hidden = (
            f'<m:oMath {namespace}><m:phant><m:phantPr><m:show m:val="0"/>'
            "</m:phantPr><m:e>"
            + "<m:r><m:t>x</m:t></m:r>" * MAX_NODES
            + "</m:e></m:phant></m:oMath>"
        )
        with self.assertRaises(Problem) as caught:
            linearize(parse_xml(hidden))
        self.assertEqual(caught.exception.code, "docx_math_limit")

    def test_display_and_inline_omml_formulas_keep_order_and_source_locations(self):
        math_xml = (
            '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
            "<m:f><m:num><m:r><m:t>1</m:t></m:r></m:num>"
            "<m:den><m:sSup><m:e><m:r><m:t>x</m:t></m:r></m:e>"
            "<m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:den></m:f>"
            "</m:oMath>"
        )
        doc = Document()
        display = doc.add_paragraph()
        display._p.append(
            parse_xml(
                '<m:oMathPara xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                + math_xml.replace(
                    '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">',
                    "<m:oMath>",
                )
                + "</m:oMathPara>"
            )
        )
        inline = doc.add_paragraph("Cost ")
        inline._p.append(parse_xml(math_xml))
        inline.add_run(" per unit")

        parsed = extract("formula.docx", package(doc))
        display_source = next(
            source for source in parsed["sources"] if source["kind"] == "math"
        )
        inline_source = next(
            source for source in parsed["sources"] if source["text"].startswith("Cost ")
        )
        self.assertEqual(display_source["text"], "(1)/(x^(2))")
        self.assertEqual(inline_source["text"], "Cost (1)/(x^(2)) per unit")
        self.assertEqual(
            display_source["locator"]["formulas"][0]["projection"], "omml-linear-v2"
        )
        self.assertTrue(display_source["locator"]["formulas"][0]["element_path"])

    def test_unknown_omml_structure_fails_closed_instead_of_dropping_formula(self):
        doc = Document()
        paragraph = doc.add_paragraph()
        paragraph._p.append(
            parse_xml(
                '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                "<m:unknown><m:r><m:t>formula value</m:t></m:r></m:unknown></m:oMath>"
            )
        )
        with self.assertRaises(Problem) as caught:
            extract("unsupported-formula.docx", package(doc))
        self.assertEqual(caught.exception.code, "unsupported_docx_math_construct")

    def test_nary_delimiter_and_matrix_keep_structure_markers(self):
        from app.ingest.docx_math import linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        cases = (
            (
                f'<m:oMath {namespace}><m:nary><m:naryPr><m:chr m:val="∑"/></m:naryPr>'
                + "<m:sub><m:r><m:t>i=1</m:t></m:r></m:sub>"
                + "<m:sup><m:r><m:t>n</m:t></m:r></m:sup>"
                + "<m:e><m:r><m:t>x_i</m:t></m:r></m:e></m:nary></m:oMath>",
                "∑_(i=1)^(n)(x_i)",
            ),
            (
                f'<m:oMath {namespace}><m:d><m:dPr><m:begChr m:val="("/>'
                + '<m:endChr m:val=")"/><m:sepChr m:val=";"/></m:dPr>'
                + "<m:e><m:r><m:t>a</m:t></m:r></m:e>"
                + "<m:e><m:r><m:t>b</m:t></m:r></m:e></m:d></m:oMath>",
                "(a;b)",
            ),
            (
                f"<m:oMath {namespace}><m:m><m:mPr/><m:mr>"
                + "<m:e><m:r><m:t>a</m:t></m:r></m:e>"
                + "<m:e><m:r><m:t>b</m:t></m:r></m:e></m:mr>"
                + "<m:mr><m:e><m:r><m:t>1</m:t></m:r></m:e>"
                + "<m:e><m:r><m:t>2</m:t></m:r></m:e></m:mr>"
                + "</m:m></m:oMath>",
                "matrix(a,b;1,2)",
            ),
        )
        for xml, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(linearize(parse_xml(xml)), expected)

    def test_hidden_radical_degree_is_not_added_to_linear_projection(self):
        from app.ingest.docx_math import linearize

        xml = (
            '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
            "<m:rad><m:radPr><m:degHide/></m:radPr>"
            "<m:deg><m:r><m:t>3</m:t></m:r></m:deg>"
            "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:rad></m:oMath>"
        )
        self.assertEqual(linearize(parse_xml(xml)), "sqrt(x)")

    def test_pre_scripts_and_hidden_nary_bounds_project_as_displayed(self):
        from app.ingest.docx_math import linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        prescript = (
            f"<m:oMath {namespace}><m:sPre><m:sub><m:r><m:t>i</m:t></m:r></m:sub>"
            "<m:sup><m:r><m:t>2</m:t></m:r></m:sup>"
            "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:sPre></m:oMath>"
        )
        hidden_bounds = (
            f'<m:oMath {namespace}><m:nary><m:naryPr><m:chr m:val="∑"/>'
            "<m:subHide/><m:supHide m:val='0'/></m:naryPr>"
            "<m:sub><m:r><m:t>SECRET</m:t></m:r></m:sub>"
            "<m:sup><m:r><m:t>n</m:t></m:r></m:sup>"
            "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:nary></m:oMath>"
        )
        self.assertEqual(linearize(parse_xml(prescript)), "_(i)^(2)(x)")
        self.assertEqual(linearize(parse_xml(hidden_bounds)), "∑^(n)(x)")

    def test_formula_output_limit_is_enforced_while_building_projection(self):
        from app.ingest.docx_math import MAX_OUTPUT, linearize

        xml = (
            '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
            "<m:r><m:t>" + ("x" * (MAX_OUTPUT + 1)) + "</m:t></m:r></m:oMath>"
        )
        with self.assertRaises(Problem) as caught:
            linearize(parse_xml(xml))
        self.assertEqual(caught.exception.status, 413)
        self.assertEqual(caught.exception.code, "docx_math_limit")

    def test_formula_depth_and_node_limits_are_enforced(self):
        from app.ingest.docx_math import MAX_DEPTH, MAX_NODES, linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        too_deep = (
            f"<m:oMath {namespace}>"
            + "<m:r>" * (MAX_DEPTH + 2)
            + "<m:t>x</m:t>"
            + "</m:r>" * (MAX_DEPTH + 2)
            + "</m:oMath>"
        )
        too_many_nodes = (
            f"<m:oMath {namespace}>"
            + "<m:r><m:t>x</m:t></m:r>" * (MAX_NODES // 2)
            + "</m:oMath>"
        )
        for xml in (too_deep, too_many_nodes):
            with self.subTest(input_size=len(xml)):
                with self.assertRaises(Problem) as caught:
                    linearize(parse_xml(xml))
                self.assertEqual(caught.exception.status, 413)
                self.assertEqual(caught.exception.code, "docx_math_limit")

    def test_common_omml_functions_limits_accents_and_bars_keep_markers(self):
        from app.ingest.docx_math import linearize

        namespace = (
            'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
        )
        cases = (
            (
                f"<m:oMath {namespace}><m:rad><m:deg><m:r><m:t>3</m:t></m:r></m:deg>"
                + "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:rad></m:oMath>",
                "root(3,x)",
            ),
            (
                f"<m:oMath {namespace}><m:func><m:fName><m:r><m:t>sin</m:t></m:r></m:fName>"
                + "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:func></m:oMath>",
                "sin(x)",
            ),
            (
                f"<m:oMath {namespace}><m:limUpp><m:e><m:r><m:t>x</m:t></m:r></m:e>"
                + "<m:lim><m:r><m:t>∞</m:t></m:r></m:lim></m:limUpp></m:oMath>",
                "limUpp(x,∞)",
            ),
            (
                f"<m:oMath {namespace}><m:bar><m:barPr><m:pos m:val='bot'/></m:barPr>"
                + "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:bar></m:oMath>",
                "underbar(x)",
            ),
            (
                f"<m:oMath {namespace}><m:acc><m:accPr><m:chr m:val='~'/></m:accPr>"
                + "<m:e><m:r><m:t>x</m:t></m:r></m:e></m:acc></m:oMath>",
                "accent(x,~)",
            ),
            (
                f"<m:oMath {namespace}><m:eqArr><m:e><m:r><m:t>x=1</m:t></m:r></m:e>"
                + "<m:e><m:r><m:t>y=2</m:t></m:r></m:e></m:eqArr></m:oMath>",
                "x=1\ny=2",
            ),
        )
        for xml, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(linearize(parse_xml(xml)), expected)

    def test_numbering_part_is_optional_and_reader_does_not_create_one(self):
        from zipfile import ZipFile

        doc = Document()
        doc.add_paragraph("Plain policy 48 hours without any lists.")
        for key, rel in list(doc.part.rels.items()):
            if rel.reltype.endswith("/numbering"):
                del doc.part.rels[key]
        raw = package(doc)
        with ZipFile(BytesIO(raw)) as archive:
            self.assertNotIn("word/numbering.xml", archive.namelist())
        parsed = extract("no-lists.docx", raw)
        self.assertEqual(
            parsed["sources"][0]["text"], "Plain policy 48 hours without any lists."
        )

    def test_merged_cells_have_unique_origin_spans_and_multiline_content(self):
        doc = Document()
        doc.add_paragraph("Company policy")
        table = doc.add_table(rows=3, cols=3)
        for cell, text in zip(
            table.rows[0].cells, ("Item", "Value", "Unit"), strict=True
        ):
            cell.text = text
        flag = OxmlElement("w:tblHeader")
        table.rows[0]._tr.get_or_add_trPr().append(flag)
        table.cell(1, 0).text = "MergedA"
        table.cell(1, 1).text = "MergedB"
        table.cell(1, 0).merge(table.cell(1, 1))
        table.cell(1, 2).text = "48"
        table.cell(2, 0).text = "Another"
        table.cell(2, 1).text = "125"
        table.cell(2, 2).text = "hours"
        parsed = extract("policy.docx", package(doc))
        rows = [s for s in parsed["sources"] if s["kind"] == "table_row"]
        merged = next(s for s in rows if "MergedA" in s["text"])
        self.assertEqual(merged["text"].count("MergedA"), 1)
        self.assertIn("MergedB", merged["text"])
        self.assertTrue(any(c["column_span"] == 2 for c in merged["locator"]["cells"]))
        self.assertEqual(merged["locator"]["part"], "word/document.xml")
        self.assertTrue(merged["locator"]["element_path"])
        self.assertTrue(merged["locator"]["header_present"])

    def test_footnotes_and_endnotes_keep_ids_and_anchor_relationships(self):
        from zipfile import ZipFile

        from docx.oxml.ns import qn

        doc = Document()
        paragraph = doc.add_paragraph("Budget 125 million")
        for role in ("footnote", "endnote"):
            ref = OxmlElement("w:" + role + "Reference")
            ref.set(qn("w:id"), "1")
            paragraph.add_run()._r.append(ref)
        base = package(doc)
        output = BytesIO()
        with ZipFile(BytesIO(base)) as original, ZipFile(output, "w") as result:
            for entry in original.infolist():
                raw = original.read(entry.filename)
                if entry.filename == "word/_rels/document.xml.rels":
                    raw = raw.replace(
                        b"</Relationships>",
                        b'<Relationship Id="rIdFootnote" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rIdEndnote" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes" Target="endnotes.xml"/></Relationships>',
                    )
                elif entry.filename == "[Content_Types].xml":
                    raw = raw.replace(
                        b"</Types>",
                        b'<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/endnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"/></Types>',
                    )
                result.writestr(entry, raw)
            for role, text in (
                ("footnote", "Accounting note 125 million."),
                ("endnote", "Endnote explanation."),
            ):
                xml = (
                    "<w:"
                    + role
                    + 's xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:'
                    + role
                    + ' w:id="1"><w:p><w:r><w:t>'
                    + text
                    + "</w:t></w:r></w:p></w:"
                    + role
                    + "></w:"
                    + role
                    + "s>"
                )
                result.writestr("word/" + role + "s.xml", xml.encode())
        parsed = extract("notes.docx", output.getvalue())
        anchors = next(
            s for s in parsed["sources"] if s["text"] == "Budget 125 million"
        )
        self.assertEqual(anchors["locator"]["note_refs"], ["footnote:1", "endnote:1"])
        notes = [s for s in parsed["sources"] if s["kind"] == "footnote"]
        self.assertEqual({s["locator"]["role"] for s in notes}, {"footnote", "endnote"})
        self.assertEqual({s["locator"]["note_id"] for s in notes}, {"1"})
        self.assertTrue(any("Accounting note" in s["text"] for s in notes))

    def test_vertical_merge_and_nested_table_preserve_values_without_duplicate_origin(
        self,
    ):
        doc = Document()
        table = doc.add_table(rows=3, cols=2)
        table.cell(0, 0).text = "Origin"
        table.cell(1, 0).text = "Continuation"
        table.cell(0, 0).merge(table.cell(1, 0))
        table.cell(0, 1).text = "Right1"
        table.cell(1, 1).text = "Right2"
        cell = table.cell(2, 1)
        cell.text = "Parent"
        nested = cell.add_table(rows=1, cols=1)
        nested.cell(0, 0).text = "NestedAmount 975"
        parsed = extract("nested.docx", package(doc))
        content = "\n".join(s["text"] for s in parsed["sources"])
        self.assertEqual(content.count("Origin"), 1)
        self.assertIn("NestedAmount 975", content)
        origin = next(
            c
            for s in parsed["sources"]
            for c in s["locator"].get("cells", [])
            if c["row_span"] == 2
        )
        self.assertEqual(origin["origin_row"], 1)
        self.assertTrue(any(s["locator"].get("table") == 2 for s in parsed["sources"]))

    def test_nested_table_metadata_stays_on_nested_source_row(self):
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.oxml.ns import qn

        doc = Document()
        outer = doc.add_table(rows=1, cols=1)
        outer.cell(0, 0).text = "Parent row value"
        nested = outer.cell(0, 0).add_table(rows=1, cols=1)
        paragraph = nested.cell(0, 0).paragraphs[0]
        paragraph.add_run("Nested value ")
        link = OxmlElement("w:hyperlink")
        link.set(
            qn("r:id"),
            doc.part.relate_to(
                "https://invalid.example/nested", RT.HYPERLINK, is_external=True
            ),
        )
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = "Nested source"
        run.append(text)
        link.append(run)
        paragraph._p.append(link)
        paragraph._p.append(
            parse_xml(
                '<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
                "<m:r><m:t>nestedFormula</m:t></m:r></m:oMath>"
            )
        )

        parsed = extract("nested-metadata.docx", package(doc))
        parent = next(s for s in parsed["sources"] if "Parent row value" in s["text"])
        child = next(s for s in parsed["sources"] if "Nested source" in s["text"])
        self.assertNotIn("hyperlinks", parent["locator"])
        self.assertNotIn("formulas", parent["locator"])
        self.assertEqual(child["locator"]["hyperlinks"][0]["label"], "Nested source")
        self.assertEqual(len(child["locator"]["formulas"]), 1)

    def test_metadata_sections_caption_pagebreak_and_hyperlink_are_grounded(self):
        from unittest.mock import patch

        from docx.enum.text import WD_BREAK
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        from docx.oxml.ns import qn

        doc = Document()
        doc.core_properties.title = "Actual source title"
        doc.core_properties.author = "Synthetic author"
        doc.add_heading("Visible document title", level=0)
        doc.add_paragraph("Figure caption", style="Caption")
        doc.add_paragraph("Before break").add_run().add_break(WD_BREAK.PAGE)
        doc.add_section()
        paragraph = doc.add_paragraph("After section ")
        link = OxmlElement("w:hyperlink")
        link.set(
            qn("r:id"),
            doc.part.relate_to(
                "https://invalid.example/never-fetched", RT.HYPERLINK, is_external=True
            ),
        )
        run = OxmlElement("w:r")
        text = OxmlElement("w:t")
        text.text = "Read company policy"
        run.append(text)
        link.append(run)
        paragraph._p.append(link)
        with patch(
            "urllib.request.urlopen", side_effect=AssertionError("No network allowed")
        ):
            parsed = extract("metadata.docx", package(doc))
        self.assertEqual(parsed["metadata"]["title"], "Actual source title")
        self.assertEqual(parsed["metadata"]["creator"], "Synthetic author")
        self.assertEqual(parsed["metadata"]["source_part"], "docProps/core.xml")
        title = next(
            s for s in parsed["sources"] if s["text"] == "Visible document title"
        )
        self.assertEqual(title["locator"]["semantic_role"], "title")
        caption = next(s for s in parsed["sources"] if s["text"] == "Figure caption")
        self.assertEqual(caption["locator"]["semantic_role"], "caption")
        before = next(s for s in parsed["sources"] if s["text"] == "Before break")
        self.assertEqual(before["locator"]["page_breaks"], 1)
        after = next(s for s in parsed["sources"] if "Read company policy" in s["text"])
        self.assertEqual(after["locator"]["section"], 2)
        self.assertEqual(
            after["locator"]["hyperlinks"][0]["target"],
            "https://invalid.example/never-fetched",
        )
        self.assertTrue(all("page" not in s["locator"] for s in parsed["sources"]))

    def test_direct_list_depth_overrides_inherited_style(self):
        doc = Document()
        doc.styles[
            "List Number"
        ].element.get_or_add_pPr().get_or_add_numPr().get_or_add_ilvl().val = 0
        paragraph = doc.add_paragraph("Nested task", style="List Number")
        paragraph._p.get_or_add_pPr().get_or_add_numPr().get_or_add_ilvl().val = 2
        parsed = extract("nested-list.docx", package(doc))
        self.assertEqual(parsed["sources"][0]["locator"]["numbering"]["level"], 2)

    def test_content_controls_wrapping_rows_cells_and_paragraphs_do_not_drop_values(
        self,
    ):
        from docx.oxml.ns import qn

        doc = Document()
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Code"
        table.cell(0, 1).text = "Amount"
        table.cell(1, 0).text = "Controlled item"
        table.cell(1, 1).text = "ControlValue 975"
        cell = table.cell(1, 1)._tc
        paragraph = cell.find(qn("w:p"))

        def wrap(parent, node):
            position = parent.index(node)
            parent.remove(node)
            sdt = OxmlElement("w:sdt")
            content = OxmlElement("w:sdtContent")
            content.append(node)
            sdt.append(content)
            parent.insert(position, sdt)

        wrap(cell, paragraph)
        row = table.rows[1]._tr
        wrap(row, cell)
        wrap(table._tbl, row)
        parsed = extract("controls.docx", package(doc))
        joined = "\n".join(s["text"] for s in parsed["sources"])
        self.assertEqual(joined.count("ControlValue 975"), 1)
        source = next(s for s in parsed["sources"] if "ControlValue" in s["text"])
        self.assertTrue(
            any(
                c["original_text"] == "ControlValue 975"
                for c in source["locator"]["cells"]
            )
        )

    def test_empty_rows_are_not_facts_and_vertical_continuation_keeps_origin_reference(
        self,
    ):
        doc = Document()
        table = doc.add_table(rows=3, cols=2)
        table.cell(0, 0).text = "Group"
        table.cell(0, 0).merge(table.cell(1, 0))
        table.cell(0, 1).text = "First 125"
        table.cell(1, 1).text = "Second 175"
        parsed = extract("grid.docx", package(doc))
        rows = [s for s in parsed["sources"] if s["kind"] == "table_row"]
        self.assertEqual(len(rows), 2)
        second = next(s for s in rows if "Second" in s["text"])
        self.assertTrue(
            any(
                c["continuation"] and c["origin_row"] == 1
                for c in second["locator"]["cells"]
            )
        )

    def test_explicitly_disabled_header_is_kept_as_data(self):
        from docx.oxml.ns import qn

        for value in ("0", "false", "off"):
            doc = Document()
            table = doc.add_table(rows=2, cols=1)
            table.cell(0, 0).text = "First actual data 125"
            table.cell(1, 0).text = "Second actual data 175"
            flag = OxmlElement("w:tblHeader")
            flag.set(qn("w:val"), value)
            table.rows[0]._tr.get_or_add_trPr().append(flag)
            parsed = extract("no-header.docx", package(doc))
            rows = [s for s in parsed["sources"] if s["kind"] == "table_row"]
            with self.subTest(value=value):
                self.assertEqual(len(rows), 2)
                self.assertFalse(rows[0]["locator"]["header_present"])
                self.assertEqual(rows[0]["text"], "First actual data 125")

    def test_header_with_only_blank_data_rows_is_not_lost(self):
        doc = Document()
        table = doc.add_table(rows=2, cols=2)
        table.cell(0, 0).text = "Actual header"
        table.cell(0, 1).text = "Unit"
        table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        parsed = extract("header-only.docx", package(doc))
        self.assertTrue(any("Actual header" in s["text"] for s in parsed["sources"]))

    def test_header_footer_and_list_source_roles_are_preserved(self):
        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "Internal document header"
        doc.sections[0].footer.paragraphs[0].text = "Company footer"
        doc.add_paragraph("Important first action", style="List Number")
        doc.add_paragraph("Important second action", style="List Number")
        parsed = extract("list.docx", package(doc))
        text = "\n".join(s["text"] for s in parsed["sources"])
        self.assertIn("Internal document header", text)
        self.assertIn("Company footer", text)
        roles = {s["locator"].get("role") for s in parsed["sources"]}
        self.assertTrue({"header", "footer"}.issubset(roles), roles)
        lists = [s for s in parsed["sources"] if s["kind"] == "list"]
        self.assertEqual(len(lists), 2)
        self.assertEqual(lists[0]["locator"]["numbering"]["level"], 0)
        self.assertTrue(lists[0]["locator"]["numbering"]["num_id"])
        self.assertNotIn("page", lists[0]["locator"])

    def test_header_source_records_section_and_reference_variant(self):
        from docx.enum.section import WD_SECTION

        doc = Document()
        first_section = doc.sections[0]
        first_section.header.paragraphs[0].text = "First section header"
        first_section.different_first_page_header_footer = True
        first_section.first_page_header.paragraphs[0].text = "First page header"
        second = doc.add_section(WD_SECTION.NEW_PAGE)
        second.header.is_linked_to_previous = False
        second.header.paragraphs[0].text = "Second section header"

        parsed = extract("section-headers.docx", package(doc))
        first = next(
            s for s in parsed["sources"] if s["text"] == "First section header"
        )
        first_page = next(
            s for s in parsed["sources"] if s["text"] == "First page header"
        )
        later = next(
            s for s in parsed["sources"] if s["text"] == "Second section header"
        )
        self.assertEqual(
            first["locator"]["section_refs"],
            [{"section": 1, "variant": "default", "enabled_by_settings": True}],
        )
        self.assertEqual(
            first_page["locator"]["section_refs"],
            [
                {"section": 1, "variant": "first", "enabled_by_settings": True},
                {
                    "section": 2,
                    "variant": "first",
                    "enabled_by_settings": True,
                    "inherited_from_section": 1,
                },
            ],
        )
        self.assertEqual(
            later["locator"]["section_refs"],
            [{"section": 2, "variant": "default", "enabled_by_settings": True}],
        )

    def _package_with_numbering(self, document, numbering_xml):
        from zipfile import ZipFile

        base = package(document)
        output = BytesIO()
        with ZipFile(BytesIO(base)) as original, ZipFile(output, "w") as result:
            for entry in original.infolist():
                raw = original.read(entry.filename)
                if (
                    entry.filename == "word/_rels/document.xml.rels"
                    and b"/numbering" not in raw
                ):
                    raw = raw.replace(
                        b"</Relationships>",
                        b'<Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>',
                    )
                elif (
                    entry.filename == "[Content_Types].xml"
                    and b"/word/numbering.xml" not in raw
                ):
                    raw = raw.replace(
                        b"</Types>",
                        b'<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/></Types>',
                    )
                elif entry.filename == "word/numbering.xml":
                    continue
                result.writestr(entry, raw)
            result.writestr("word/numbering.xml", numbering_xml)
        return output.getvalue()

    def test_list_lvl_override_replaces_abstract_level_format_and_pattern(self):
        doc = Document()
        p_override = doc.add_paragraph("Overridden item")
        num_pr = p_override._p.get_or_add_pPr().get_or_add_numPr()
        num_pr.get_or_add_numId().val = 2
        num_pr.get_or_add_ilvl().val = 0

        p_start_only = doc.add_paragraph("Start-only override item")
        num_pr_start = p_start_only._p.get_or_add_pPr().get_or_add_numPr()
        num_pr_start.get_or_add_numId().val = 3
        num_pr_start.get_or_add_ilvl().val = 0

        numbering_xml = (
            b'<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            b'<w:abstractNum w:abstractNumId="1">'
            b'<w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>'
            b"</w:abstractNum>"
            b'<w:num w:numId="2"><w:abstractNumId w:val="1"/>'
            b'<w:lvlOverride w:ilvl="0"><w:lvl w:ilvl="0">'
            b'<w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%1)"/>'
            b"</w:lvl></w:lvlOverride></w:num>"
            b'<w:num w:numId="3"><w:abstractNumId w:val="1"/>'
            b'<w:lvlOverride w:ilvl="0"><w:startOverride w:val="5"/></w:lvlOverride></w:num>'
            b"</w:numbering>"
        )
        raw = self._package_with_numbering(doc, numbering_xml)
        parsed = extract("lvl-override.docx", raw)
        overridden = next(
            s for s in parsed["sources"] if s["text"] == "Overridden item"
        )
        start_only = next(
            s for s in parsed["sources"] if s["text"] == "Start-only override item"
        )
        self.assertEqual(
            overridden["locator"]["numbering"],
            {
                "num_id": "2",
                "level": 0,
                "format": "lowerLetter",
                "pattern": "%1)",
            },
        )
        self.assertEqual(
            start_only["locator"]["numbering"],
            {
                "num_id": "3",
                "level": 0,
                "format": "decimal",
                "pattern": "%1.",
            },
        )

    def test_list_num_style_link_resolves_numbering_format_and_pattern(self):
        doc = Document()
        style_el = parse_xml(
            '<w:style xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'w:type="numbering" w:styleId="CustomListStyle">'
            '<w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr>'
            "</w:style>"
        )
        doc.styles.element.append(style_el)
        paragraph = doc.add_paragraph("Styled list item")
        num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
        num_pr.get_or_add_numId().val = 2
        num_pr.get_or_add_ilvl().val = 0

        numbering_xml = (
            b'<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            b'<w:abstractNum w:abstractNumId="0">'
            b'<w:styleLink w:val="CustomListStyle"/>'
            b'<w:lvl w:ilvl="0"><w:numFmt w:val="upperRoman"/><w:lvlText w:val="%1."/></w:lvl>'
            b"</w:abstractNum>"
            b'<w:abstractNum w:abstractNumId="1">'
            b'<w:numStyleLink w:val="CustomListStyle"/>'
            b"</w:abstractNum>"
            b'<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
            b'<w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>'
            b"</w:numbering>"
        )
        raw = self._package_with_numbering(doc, numbering_xml)
        parsed = extract("num-style-link.docx", raw)
        item = next(s for s in parsed["sources"] if s["text"] == "Styled list item")
        self.assertEqual(
            item["locator"]["numbering"],
            {
                "num_id": "2",
                "level": 0,
                "format": "upperRoman",
                "pattern": "%1.",
            },
        )

    def test_list_num_style_link_cycle_fails_closed(self):
        doc = Document()
        style_el = parse_xml(
            '<w:style xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'w:type="numbering" w:styleId="CycleListStyle">'
            '<w:pPr><w:numPr><w:numId w:val="2"/></w:numPr></w:pPr>'
            "</w:style>"
        )
        doc.styles.element.append(style_el)
        paragraph = doc.add_paragraph("Cyclic list item")
        num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
        num_pr.get_or_add_numId().val = 2
        num_pr.get_or_add_ilvl().val = 0

        numbering_xml = (
            b'<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            b'<w:abstractNum w:abstractNumId="2">'
            b'<w:numStyleLink w:val="CycleListStyle"/>'
            b"</w:abstractNum>"
            b'<w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>'
            b"</w:numbering>"
        )
        raw = self._package_with_numbering(doc, numbering_xml)
        with self.assertRaises(Problem) as caught:
            extract("cycle-list.docx", raw)
        self.assertEqual(caught.exception.code, "invalid_docx_numbering")

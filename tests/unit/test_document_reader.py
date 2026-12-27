import unittest
from io import BytesIO

from app.core.errors import Problem
from app.ingest.document_formats import extract
from app.ingest.document_pipeline import chunks
from app.ingest.parser_process import parse_isolated
from tests.document_fixtures import pdf, docx_table


class DocumentReader(unittest.TestCase):
    def test_markdown_heading_scopes_code_and_exact_offsets(self):
        raw = b"# Ao theu\n\n48 hours.\n\n## Exceptions\n\nWrong embroidery: 72 hours.\n\n# Ao tron\n\nNo exceptions.\n\n```python\nprint('DATA ONLY')\n```"
        parsed = extract("policy.md", raw)
        parts = chunks(parsed, "Policy", ("t", "k", "d", 1))
        sources = {s["source_id"]: s for s in parsed["sources"]}
        self.assertEqual(parsed["sources"][1]["path"], ["Ao theu", "Exceptions"])
        self.assertEqual(parsed["sources"][2]["path"], ["Ao tron"])
        self.assertEqual(parsed["sources"][-1]["kind"], "code")
        for part in parts:
            self.assertEqual(
                sources[part["source_id"]]["text"][part["start"] : part["end"]], part["text"]
            )
        self.assertNotEqual(parts[1]["parent_id"], parts[2]["parent_id"])

    def test_limits_and_no_truncated_document(self):
        for filename, raw, status, code in [
            ("x.txt", b"x" * 1_000_001, 413, "too_many_characters"),
            ("x.pdf", pdf([""] * 301), 413, "page_limit"),
            ("x.md", b"```python\nx=1", 422, "unclosed_code_block"),
            ("x.md", b"```", 422, "unclosed_code_block"),
            ("x.md", b"| A | B |\n|---|---|\n| only one |", 422, "unsupported_table"),
        ]:
            with self.subTest(code=code), self.assertRaises(Problem) as caught:
                extract(filename, raw)
            self.assertEqual((caught.exception.status, caught.exception.code), (status, code))

    def test_isolation_timeout_and_lost_lease(self):
        for renew, timeout, expected in [
            (lambda: True, 0, "parser_timeout"),
            (lambda: False, 40, "lost_lease"),
        ]:
            with self.assertRaises(Problem) as caught:
                parse_isolated("test.txt", b"hello", renew, timeout)
            self.assertEqual(caught.exception.code, expected)

    def test_docx_merged_table_preserves_both_cell_values(self):
        from docx import Document

        document = Document(BytesIO(docx_table()))
        document.tables[0].cell(1, 0).merge(document.tables[0].cell(1, 1))
        buffer = BytesIO()
        document.save(buffer)
        parsed = extract("x.docx", buffer.getvalue())
        text = "\n".join(s["text"] for s in parsed["sources"])
        self.assertIn("MX-17", text)
        self.assertIn("50", text)
        self.assertTrue(
            any(
                c["column_span"] == 2
                for s in parsed["sources"]
                if s["kind"] == "table_row"
                for c in s["locator"]["cells"]
            )
        )

    def test_markdown_table_rows_and_code_are_not_cut(self):
        parsed = extract(
            "table.md", b"# Sizes\n\n| Code | Width cm |\n|---|---|\n| MX17 | 50 |\n| MX71 | 54 |"
        )
        self.assertEqual(len(parsed["sources"]), 2)
        self.assertNotIn("MX71", parsed["sources"][0]["text"])
        self.assertEqual(parsed["sources"][0]["locator"]["header_line"], 3)
        code = extract("code.md", b"```\n" + b"x" * 901 + b"\n```")
        with self.assertRaises(Problem) as caught:
            chunks(code, "Title", ("t", "k", "d", 1))
        self.assertEqual(caught.exception.code, "structural_block_limit")

    def test_pdf_table_never_discards_multiline_text(self):
        from app.ingest.pdf_tables import table_rows

        fragments = [
            ("Important\nConditions", 12, {}, 20, 760),
            ("Code", 12, {}, 20, 700),
            ("Width cm", 12, {}, 180, 700),
            ("MX17", 12, {}, 20, 680),
            ("50", 12, {}, 180, 680),
        ]
        with self.assertRaises(Problem) as caught:
            table_rows(fragments, 1, [])
        self.assertEqual(caught.exception.code, "unsupported_table:page=1")

    def test_skipped_heading_levels_do_not_inherit_peers(self):
        parsed = extract(
            "headings.md", b"## First\n\nA.\n\n## Second\n\nB.\n\n#### Deep\n\nC.\n\n#### Peer\n\nD."
        )
        self.assertEqual(
            [s["path"] for s in parsed["sources"]],
            [["First"], ["Second"], ["Second", "Deep"], ["Second", "Peer"]],
        )
        from docx import Document

        document = Document()
        for heading, level in [("First", 2), ("Second", 2), ("Deep", 4), ("Peer", 4)]:
            document.add_heading(heading, level)
            document.add_paragraph("Content.")
        buffer = BytesIO()
        document.save(buffer)
        parsed = extract("headings.docx", buffer.getvalue())
        self.assertEqual(
            [s["path"] for s in parsed["sources"] if s["kind"] == "paragraph"],
            [["First"], ["Second"], ["Second", "Deep"], ["Second", "Peer"]],
        )

    def test_markdown_unicode_separators_do_not_shift_source_lines(self):
        text = "# Chính sách\n\nGiữ\u2028nguyên ký tự.\n\nTiếp theo."
        parsed = extract("separators.md", text.encode())
        self.assertEqual(
            [s["text"] for s in parsed["sources"]], ["Giữ\u2028nguyên ký tự.", "Tiếp theo."]
        )
        for source in parsed["sources"]:
            start = source["locator"]["document_start"]
            self.assertEqual(text[start : start + len(source["text"])], source["text"])
        self.assertEqual(parsed["sources"][-1]["locator"]["line_start"], 5)

    def test_profile_and_title_are_part_of_embedding_input(self):
        parsed = extract("a.md", b"# Policy\n\nSame sentence.")
        a = chunks(parsed, "Title A", ("t", "k", "d", 1))
        b = chunks(parsed, "Title B", ("t", "k", "d", 2))
        self.assertNotEqual(a[0]["input_sha"], b[0]["input_sha"])
        self.assertNotEqual(a[0]["chunk_id"], b[0]["chunk_id"])

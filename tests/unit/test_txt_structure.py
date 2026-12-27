"""Deterministic native TXT structure and code-point spans; no OCR or provider."""

import hashlib
import unittest
from app.ingest.document_formats import extract
from app.ingest.canonical import from_extraction
from app.review.service import machine_hash, project


class TxtStructure(unittest.TestCase):
    def test_heading_and_nested_list_keep_markers_line_references_and_characters(self):
        text = "CHƯƠNG I. QUY ĐỊNH\nÁp dụng toàn công ty.\n- Mục thứ nhất\n  - Mục con\n- Mục thứ hai\nKết thúc."
        parsed = extract("policy.txt", text.encode())
        sources = parsed["sources"]
        self.assertEqual([s["kind"] for s in sources], ["heading", "paragraph", "list", "paragraph"])
        listing = sources[2]
        self.assertEqual((listing["locator"]["line_start"], listing["locator"]["line_end"]), (3, 5))
        self.assertEqual(listing["path"], ["CHƯƠNG I. QUY ĐỊNH"])
        self.assertIn("  - Mục con", listing["text"])
        self.assertEqual(listing["structure"]["list_items"][1]["indent"], "  ")
        self.assertTrue(listing["structure"]["inferred"])
        self.assertEqual(
            text[listing["locator"]["document_start"] :][: len(listing["text"])], listing["text"]
        )

    def test_sentence_spans_do_not_split_amounts_abbreviations_or_unicode_codepoints(self):
        text = "TS. An trả 1.250.000 VNĐ. Tiếp tục kiểm tra! U.S. policy applies. Kết thúc 😀."
        source = extract("sentences.txt", text.encode())["sources"][0]
        spans = source["structure"]["sentences"]
        values = [source["text"][s["start"] : s["end"]] for s in spans]
        self.assertEqual(
            values,
            ["TS. An trả 1.250.000 VNĐ.", "Tiếp tục kiểm tra!", "U.S. policy applies.", "Kết thúc 😀."],
        )
        self.assertEqual(spans[-1]["end"], len(text))

    def test_unicode_separator_does_not_invent_physical_lf_line(self):
        text = "Giữ\u2028nguyên ký tự.\n\nĐoạn tiếp."
        sources = extract("unicode.txt", text.encode())["sources"]
        self.assertEqual(sources[0]["text"], "Giữ\u2028nguyên ký tự.")
        self.assertEqual(sources[1]["locator"]["line_start"], 3)
        self.assertEqual(sources[1]["locator"]["document_start"], text.index("Đoạn tiếp."))

    def test_human_correction_recomputes_sentence_spans_without_mutating_machine(self):
        text = "First sentence. Second sentence."
        parsed = extract("edit.txt", text.encode())
        machine = from_extraction(
            parsed,
            {"title": "Text", "sha256": hashlib.sha256(text.encode()).hexdigest()},
            ("t", "k", "d", 1),
        )
        before = machine.model_dump_json(exclude_none=True)
        payload = {
            "machine_hash": machine_hash(machine),
            "changes": {machine.blocks[0].block_id: {"text": "Short."}},
            "order": [b.block_id for b in machine.blocks],
            "resolved": {},
        }
        result = project(machine, payload)
        self.assertEqual(result.blocks[0].structure.sentences[-1].end, 6)
        self.assertEqual(machine.model_dump_json(exclude_none=True), before)

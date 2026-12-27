"""Heading edits must update descendant context without changing repeated sibling sections."""

from io import BytesIO
import hashlib
import unittest
from docx import Document
from app.ingest.document_formats import extract
from app.ingest.canonical import from_extraction
from app.review.service import machine_hash, project


class ReviewContext(unittest.TestCase):
    def machine(self):
        doc = Document()
        for body in ("First body", "Second body"):
            doc.add_heading("Confidential section", level=1)
            doc.add_paragraph(body)
        output = BytesIO()
        doc.save(output)
        raw = output.getvalue()
        return from_extraction(
            extract("sections.docx", raw),
            {"title": "Sections", "sha256": hashlib.sha256(raw).hexdigest()},
            ("t", "k", "d", 1),
        )

    def payload(self, machine, change):
        return {
            "machine_hash": machine_hash(machine),
            "changes": {machine.blocks[0].block_id: change},
            "order": [b.block_id for b in machine.blocks],
            "resolved": {},
        }

    def test_renamed_heading_updates_its_children_and_preserves_repeated_peer(self):
        machine = self.machine()
        before = machine.model_dump_json(exclude_none=True)
        result = project(machine, self.payload(machine, {"text": "Public section"}))
        first = next(b for b in result.blocks if b.text == "First body")
        second = next(b for b in result.blocks if b.text == "Second body")
        self.assertEqual(first.heading_path, ["Public section"])
        self.assertEqual(second.heading_path, ["Confidential section"])
        self.assertEqual(machine.model_dump_json(exclude_none=True), before)

    def test_irrelevant_heading_is_not_left_in_served_child_context(self):
        machine = self.machine()
        result = project(machine, self.payload(machine, {"irrelevant": True}))
        first = next(b for b in result.blocks if b.text == "First body")
        second = next(b for b in result.blocks if b.text == "Second body")
        self.assertEqual(first.heading_path, [])
        self.assertEqual(second.heading_path, ["Confidential section"])

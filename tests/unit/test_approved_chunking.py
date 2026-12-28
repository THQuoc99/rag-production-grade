"""Algorithm tests use an explicit byte-count fixture, not a production tokenizer."""

import hashlib
import unittest

from app.core.errors import Problem
from app.ingest.approved_chunking import ChunkPolicy, build_plan
from app.ingest.canonical import from_extraction
from app.ingest.document_formats import extract


class FixtureCounter:
    profile = "fixture-byte-counter-v1"
    model = "fixture-only"
    dimensions = 2
    max_tokens = 8192

    def count(self, text):
        return len(text.encode("utf-8")) + 2

    def document_input(self, title, path, content):
        return title + "\n" + " > ".join(path) + "\n" + content


def document(text, name="test.txt"):
    raw = text.encode("utf-8")
    return from_extraction(
        extract(name, raw),
        {"sha256": hashlib.sha256(raw).hexdigest(), "title": "Synthetic"},
        ("tenant", "shared", "document", 1),
    )


class ApprovedChunking(unittest.TestCase):
    def policy(self, **kwargs):
        values = {
            "target_tokens": 96,
            "max_tokens": 128,
            "parent_tokens": 256,
            "overlap_tokens": 12,
            "atomic_tokens": 256,
        }
        return ChunkPolicy(**(values | kwargs))

    def test_unicode_coverage_budget_source_refs_and_deterministic_ids(self):
        doc = document("Điều khoản 東京 được áp dụng. " * 25)
        runtime = FixtureCounter()
        _sources, parts, profile = build_plan(
            doc, ("t", "k", "d", 1, 2), runtime, self.policy()
        )
        self.assertGreater(len(parts), 1)
        ranges = {}
        for part in parts:
            self.assertLessEqual(runtime.count(part["input"]), 128)
            self.assertEqual(
                part["locator"]["content_hash"],
                hashlib.sha256(part["text"].encode()).hexdigest(),
            )
            self.assertIn("parent", part["locator"])
            for ref in part["locator"]["approved_source_refs"]:
                ranges.setdefault(ref["block_id"], []).append(
                    (ref["start"], ref["end"])
                )
        for block in doc.blocks:
            end = 0
            for start, stop in sorted(ranges[block.block_id]):
                self.assertLessEqual(start, end)
                end = max(end, stop)
            self.assertEqual(end, len(block.text))
        again = build_plan(doc, ("t", "k", "d", 1, 2), runtime, self.policy())
        self.assertEqual(parts, again[1])
        self.assertEqual(profile, again[2])

    def test_parent_preserves_section_boundaries_and_merges_small_blocks(self):
        doc = document(
            "# First\n\nShort one.\n\nShort two.\n\n# Second\n\nAnother section.",
            "test.md",
        )
        _, parts, _ = build_plan(doc, ("scope",), FixtureCounter(), self.policy())
        merged = [
            part for part in parts if len(part["locator"]["approved_source_refs"]) > 1
        ]
        self.assertTrue(merged)
        for part in parts:
            text = part["locator"]["parent"]["text"]
            self.assertFalse("Short one." in text and "Another section." in text)

    def test_code_line_boundaries_and_atomic_formula_do_not_silently_truncate(self):
        doc = document("```python\n" + 'print("synthetic")\n' * 20 + "```", "code.md")
        _, parts, _ = build_plan(
            doc, ("scope",), FixtureCounter(), self.policy(overlap_tokens=0)
        )
        self.assertEqual("".join(part["text"] for part in parts), doc.blocks[0].text)
        self.assertTrue(
            any(part["locator"]["strategy"] == "python-statement" for part in parts)
        )
        first = doc.blocks[0]
        formula = first.model_copy(update={"block_type": "math"})
        formula_doc = doc.model_copy(update={"blocks": [formula]})
        sources, references, _ = build_plan(
            formula_doc, ("scope",), FixtureCounter(), self.policy()
        )
        self.assertEqual(sources[0]["text"], first.text)
        self.assertEqual(references[0]["text"], first.text)
        self.assertEqual(references[0]["locator"]["strategy"], "atomic-reference")
        self.assertLessEqual(references[0]["locator"]["token_count"], 128)
        self.assertIn("full_block_reference", references[0]["locator"])
        self.assertTrue(references[0]["locator"]["parent"]["deferred_expansion"])
        self.assertNotIn("print(", references[0]["input"])
        self.assertIn("print(", references[0]["sparse_text"])

    def test_table_groups_keep_headers_cells_and_all_row_references(self):
        text = "| Product | Units |\n|---|---|\n" + "\n".join(
            f"| P{i} | {i+40} |" for i in range(10)
        )
        doc = document(text, "table.md")
        _, parts, _ = build_plan(doc, ("scope",), FixtureCounter(), self.policy())
        self.assertTrue(
            any(part["locator"]["strategy"] == "row-group" for part in parts)
        )
        seen = set()
        for part in parts:
            self.assertIn("Product", part["text"])
            self.assertIn("Units", part["text"])
            for ref in part["locator"]["approved_source_refs"]:
                block = next(
                    block for block in doc.blocks if block.block_id == ref["block_id"]
                )
                self.assertEqual((ref["start"], ref["end"]), (0, len(block.text)))
                self.assertEqual(ref["source_ref"]["location"]["table"], 1)
                seen.add(ref["block_id"])
        self.assertEqual(seen, {block.block_id for block in doc.blocks})

    def test_model_budget_and_context_are_part_of_policy(self):
        doc = document("Short content")
        runtime = FixtureCounter()
        with self.assertRaises(Problem):
            build_plan(doc, ("scope",), runtime, self.policy(max_tokens=9000))
        _, _, first = build_plan(doc, ("scope",), runtime, self.policy())
        _, _, second = build_plan(
            doc, ("scope",), runtime, self.policy(overlap_tokens=0)
        )
        self.assertNotEqual(first, second)

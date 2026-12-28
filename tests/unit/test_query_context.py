"""Context selection must share a budget and preserve citation source identity."""

import json
import unittest

from app.review.query_runtime import public_context_rows, public_source


def row(parent_id, tokens, text="Approved synthetic parent."):
    return {
        "body": "Child",
        "locator_json": json.dumps(
            {
                "kind": "line",
                "line_start": 1,
                "line_end": 2,
                "parent": {
                    "parent_chunk_id": parent_id,
                    "token_count": tokens,
                    "text": text,
                    "source_refs": [
                        {
                            "source_ref": {
                                "location": {
                                    "kind": "line",
                                    "line_start": 1,
                                    "line_end": 2,
                                }
                            }
                        }
                    ],
                },
            }
        ),
    }


class QueryContext(unittest.TestCase):
    def test_public_context_deduplicates_and_shares_total_budget(self):
        first, duplicate, second, over = (
            row("p1", 1000),
            row("p1", 1000),
            row("p2", 1000),
            row("p3", 49),
        )
        self.assertEqual(
            public_context_rows([first, duplicate, second, over]), [first, second]
        )
        for item in public_context_rows([first, duplicate, second, over]):
            self.assertEqual(public_source(item)["quote"], "Approved synthetic parent.")

    def test_deferred_oversized_source_is_available_but_not_answer_context(self):
        source = row("large", 3000)
        location = json.loads(source["locator_json"])
        location["full_block_reference"] = {"source_id": "s"}
        source["locator_json"] = json.dumps(location)
        self.assertEqual(public_context_rows([source]), [])
        self.assertFalse(public_source(source)["context_available"])
        self.assertEqual(public_source(source)["quote"], "")

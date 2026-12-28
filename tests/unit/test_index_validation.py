"""Staging integrity validation is independent of model inference."""

import json
import struct
import unittest
from unittest.mock import Mock

from app.core.errors import Problem
from app.review.index_validation import validate_staging


class IndexValidation(unittest.TestCase):
    def setup_records(self):
        self.source = {
            "source_id": "s",
            "original_block_id": "b",
            "text": "Approved content",
            "locator": {"kind": "line", "line_start": 1},
        }
        self.part = {
            "chunk_id": "c",
            "source_id": "s",
            "start": 0,
            "end": 16,
            "text": "Approved content",
            "input": "Title\nApproved content",
            "input_sha": "h",
            "locator": {"source_id": "s"},
        }
        self.vector = [1.0, 0.0]
        self.source_row = {
            "source_id": "s",
            "original_block_id": "b",
            "source_text": self.source["text"],
            "locator_json": json.dumps(self.source["locator"]),
        }
        self.chunk = {
            "position": 0,
            "chunk_id": "c",
            "source_id": "s",
            "start_pos": 0,
            "end_pos": 16,
            "body": self.part["text"],
            "terms": "title approved content",
            "embedding": struct.pack("<2f", *self.vector),
            "locator_json": json.dumps(self.part["locator"]),
        }

    def validate(self, source, chunks):
        session = Mock()
        session.all.side_effect = [[source], chunks]
        validate_staging(
            session,
            ("t", "k", "d", 1),
            2,
            "token",
            "profile",
            [self.source],
            [self.part],
            {"h": self.vector},
            2,
        )

    def test_valid_sqlite_and_postgres_vectors(self):
        self.setup_records()
        self.validate(self.source_row, [self.chunk])
        row = dict(self.chunk, embedding="[1.0,0.0]")
        self.validate(self.source_row, [row])

    def test_corruption_never_passes_even_with_same_counts(self):
        self.setup_records()
        for key, value in {
            "position": 1,
            "body": "Invented",
            "terms": "unexpected",
            "source_id": "wrong",
            "start_pos": 1,
            "locator_json": "{}",
            "embedding": struct.pack("<2f", 0.0, 1.0),
        }.items():
            with self.subTest(field=key), self.assertRaises(Problem) as caught:
                self.validate(self.source_row, [dict(self.chunk, **{key: value})])
            self.assertEqual(caught.exception.code, "index_integrity_mismatch")
        for key, value in {
            "source_text": "Invented",
            "original_block_id": "other",
            "locator_json": "{invalid",
        }.items():
            with self.subTest(source_field=key), self.assertRaises(Problem):
                self.validate(dict(self.source_row, **{key: value}), [self.chunk])

    def test_non_finite_bad_dimension_and_missing_chunk_fail(self):
        self.setup_records()
        for vector in (b"bad", struct.pack("<f", 1.0), "[NaN,0]", '[1,"secret"]'):
            with (
                self.subTest(vector_type=type(vector).__name__),
                self.assertRaises(Problem),
            ):
                self.validate(self.source_row, [dict(self.chunk, embedding=vector)])
        with self.assertRaises(Problem):
            self.validate(self.source_row, [])

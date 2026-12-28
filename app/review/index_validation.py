"""Validate staged dense, sparse and source records before moving the active pointer."""

import json
import math
import struct

from app.core.errors import Problem
from app.core.text import normalize

WHERE = "tenant=? AND kb_id=? AND document_id=? AND revision=?"


def vector_values(value):
    if isinstance(value, (bytes, memoryview)):
        value = bytes(value)
        return struct.unpack(f"<{len(value) // 4}f", value)
    return json.loads(value) if isinstance(value, str) else value


def validate_staging(
    session, scope, revision, token, profile, sources, parts, vectors, dimensions
):
    def mismatch():
        raise Problem(422, "index_integrity_mismatch")

    try:
        rows = session.all(
            "SELECT * FROM review_sources WHERE " + WHERE + " AND content_revision=?",
            (*scope, revision),
        )
        expected_sources = {source["source_id"]: source for source in sources}
        active_rows = [row for row in rows if row["source_id"] in expected_sources]
        if len(active_rows) != len(expected_sources):
            mismatch()
        for row in active_rows:
            source = expected_sources.get(row["source_id"])
            if (
                source is None
                or row["source_text"] != source["text"]
                or row["original_block_id"] != source["original_block_id"]
                or json.loads(row["locator_json"]) != source["locator"]
            ):
                mismatch()
        rows = session.all(
            "SELECT * FROM review_chunks WHERE "
            + WHERE
            + " AND content_revision=? AND policy_token=? AND profile=? ORDER BY position",
            (*scope, revision, token, profile),
        )
        if len(rows) != len(parts):
            mismatch()
        for position, (row, part) in enumerate(zip(rows, parts, strict=True)):
            expected = {
                "position": position,
                "chunk_id": part["chunk_id"],
                "source_id": part["source_id"],
                "start_pos": part["start"],
                "end_pos": part["end"],
                "body": part["text"],
                "terms": normalize(part.get("sparse_text", part["input"])),
            }
            if (
                any(row[key] != value for key, value in expected.items())
                or json.loads(row["locator_json"]) != part["locator"]
            ):
                mismatch()
            actual = vector_values(row["embedding"])
            wanted = vectors[part["input_sha"]]
            if (
                len(actual) != dimensions
                or len(wanted) != dimensions
                or any(
                    not math.isfinite(a)
                    or not math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-7)
                    for a, b in zip(actual, wanted, strict=True)
                )
            ):
                mismatch()
    except (ValueError, TypeError, KeyError, struct.error):
        mismatch()

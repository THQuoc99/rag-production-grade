import copy
import unittest

from pydantic import ValidationError

from app.ingest.canonical import CanonicalDocument, from_extraction
from app.ingest.document_formats import extract
from app.ingest.document_processors import PROCESSORS


class CanonicalContract(unittest.TestCase):
    def sample(self):
        return from_extraction(
            extract(
                "policy.md",
                "# Chính sách\n\nGiữ dấu tiếng Việt.\n\n  Hai dòng.\n  Nội dung.".encode(),
            ),
            {"sha256": "a" * 64, "title": "Chính sách"},
            ("tenant", "space", "doc", 1),
        )

    def test_registry_and_lossless_canonical_roundtrip(self):
        self.assertEqual(
            {p.extension for p in PROCESSORS}, {"txt", "md", "pdf", "docx"}
        )
        canonical = self.sample()
        self.assertEqual(
            CanonicalDocument.model_validate_json(canonical.model_dump_json()),
            canonical,
        )
        self.assertEqual(
            canonical.reader_payload()["sources"][1]["text"], "  Hai dòng.\n  Nội dung."
        )
        self.assertEqual(canonical.review_status, "not_started")
        self.assertNotIn("bbox", canonical.model_dump_json())
        self.assertEqual(canonical.blocks[0].provenance.engine, "markdown-it-py")

    def test_legacy_snapshot_without_encoding_and_new_format_constraints(self):
        old = self.sample().model_dump()
        old.pop("text_encoding")
        old["reader_version"] = "documents-structure-v1"
        for block in old["blocks"]:
            block["provenance"].update(
                engine="markdown-block-reader", reader_version="documents-structure-v1"
            )
        snapshot = CanonicalDocument.model_validate(old)
        self.assertIsNone(snapshot.text_encoding)
        self.assertEqual(snapshot.blocks[1].text, "  Hai dòng.\n  Nội dung.")
        invalid = copy.deepcopy(old)
        invalid["text_encoding"] = "utf-16le"
        with self.assertRaises(ValidationError):
            CanonicalDocument.model_validate(invalid)

    def test_reject_duplicate_order_foreign_asset_and_fake_page(self):
        base = self.sample().model_dump()
        invalid = []
        duplicate = copy.deepcopy(base)
        duplicate["blocks"][1]["block_id"] = duplicate["blocks"][0]["block_id"]
        invalid.append(duplicate)
        order = copy.deepcopy(base)
        order["blocks"][1]["reading_order"] = 99
        invalid.append(order)
        foreign = copy.deepcopy(base)
        foreign["blocks"][0]["source_refs"][0]["asset_id"] = "another-asset"
        invalid.append(foreign)
        fake = copy.deepcopy(base)
        fake["blocks"][0]["source_refs"][0]["location"]["page"] = 1
        invalid.append(fake)
        lines = copy.deepcopy(base)
        lines["blocks"][0]["source_refs"][0]["location"]["line_end"] = 0
        invalid.append(lines)
        for payload in invalid:
            with self.subTest(payload=invalid.index(payload)), self.assertRaises(
                ValidationError
            ):
                CanonicalDocument.model_validate(payload)

    def test_converted_sources_point_to_separate_derived_asset(self):
        parsed = {
            "format": "docx",
            "original_format": "doc",
            "reader": "documents-docx-structure-v4/docx1.2.0",
            "provenance": {
                "method": "converted",
                "engine": "LibreOffice",
                "engine_version": "LibreOffice 26.8.3.1 680(Build:1)",
                "reader_version": "documents-docx-structure-v4/docx1.2.0",
            },
            "conversion": {
                "profile": "uno-word97-docx-v1",
                "output_sha256": "b" * 64,
                "output_bytes": 128,
                "warnings": ["conversion_requires_source_comparison"],
            },
            "sources": [
                {
                    "source_id": "source-1",
                    "kind": "paragraph",
                    "text": "Synthetic source text",
                    "path": [],
                    "locator": {
                        "kind": "paragraph",
                        "paragraph": 1,
                        "formulas": [
                            {
                                "element_path": "/w:p/m:oMath",
                                "projection": "omml-linear-v1",
                            }
                        ],
                    },
                }
            ],
        }
        canonical = from_extraction(
            parsed,
            {"sha256": "a" * 64, "title": "Synthetic DOC"},
            ("tenant", "space", "doc", 1),
        )
        self.assertEqual(canonical.source_sha256, "a" * 64)
        self.assertEqual(canonical.original_format, "doc")
        self.assertNotEqual(
            canonical.blocks[0].source_refs[0].asset_id, canonical.original_asset_id
        )
        self.assertEqual(
            canonical.blocks[0].source_refs[0].asset_id,
            canonical.derived_assets[0].asset_id,
        )
        self.assertEqual(canonical.derived_assets[0].sha256, "b" * 64)
        self.assertEqual(
            canonical.reader_payload()["sources"][0]["asset_id"],
            canonical.derived_assets[0].asset_id,
        )
        self.assertEqual(
            CanonicalDocument.model_validate_json(canonical.model_dump_json()),
            canonical,
        )

    def test_converted_source_rejects_unregistered_derived_asset(self):
        canonical = self.sample().model_dump()
        canonical["derived_assets"] = [
            {
                "asset_id": "derived:known",
                "format": "docx",
                "sha256": "b" * 64,
                "size_bytes": 128,
                "conversion_profile": "uno-word97-docx-v1",
                "warnings": [],
            }
        ]
        canonical["blocks"][0]["source_refs"][0]["asset_id"] = "derived:unknown"
        with self.assertRaises(ValidationError):
            CanonicalDocument.model_validate(canonical)

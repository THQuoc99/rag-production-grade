import itertools
import unittest
from app.ingest.document_formats import extract
from app.ingest.canonical import from_extraction
from app.ingest.quality import assess, decide_review, PolicyLayer, QualityReport, SCOPES


def sample(text="Nội dung nguyên vẹn."):
    return from_extraction(
        extract("policy.txt", text.encode()),
        {"sha256": "a" * 64, "title": "Policy"},
        ("t", "k", "doc", 1),
    )


class QualityRules(unittest.TestCase):
    def test_consistency_does_not_prove_source_accuracy(self):
        doc = sample()
        source = doc.blocks[0]
        sources = {
            source.block_id: {
                "text": source.text,
                "location": source.source_refs[0].location.model_dump(exclude_none=True),
            }
        }
        report = assess(doc, sources=sources)
        self.assertEqual(report.checks["source_snapshot_consistency"], "passed")
        self.assertEqual(report.decision, "NEEDS_REVIEW")
        self.assertEqual(decide_review(report).decision, "needs_review")
        self.assertNotIn("score", report.model_dump())
        self.assertEqual(assess(doc, sources=sources), report)

    def test_unicode_numbers_duplicate_and_missing_sources(self):
        doc = sample("Gia\u0301 15.000.000 VNĐ.\r\n\nGia\u0301 15.000.000 VNĐ.")
        # Existing decoder normalizes new input; this simulates a valid legacy machine snapshot.
        payload = doc.model_dump()
        payload["blocks"][0]["text"] += "\r\u0085"
        doc = type(doc).model_validate(payload)
        report = assess(doc, sources={})
        codes = {issue.issue_type for issue in report.issues}
        self.assertTrue(
            {
                "source_missing",
                "invalid_unicode",
                "non_normalized_text",
                "numeric_accuracy_unverified",
            }.issubset(codes)
        )
        self.assertEqual(report.decision, "FAILED")
        self.assertEqual(decide_review(report).decision, "blocked")
        self.assertEqual(len({issue.issue_id for issue in report.issues}), len(report.issues))

    def test_mandatory_cannot_be_weakened_by_any_descendant_mode(self):
        # Resolver's PASS input represents a future fully verified quality result, not an OCR claim.
        base = assess(sample()).model_dump()
        base.update(
            decision="PASS",
            unverified_checks=[],
            issues=[],
            checks={"source_snapshot_consistency": "passed"},
        )
        clean = QualityReport.model_validate(base)
        for modes in itertools.product(("automatic", "smart_review", "mandatory"), repeat=5):
            layers = [PolicyLayer(scope=scope, mode=mode) for scope, mode in zip(SCOPES, modes)]
            decision = decide_review(clean, layers)
            if "mandatory" in modes:
                self.assertEqual(decision.mode, "mandatory")
                self.assertEqual(decision.decision, "needs_review")
            else:
                self.assertEqual(decision.decision, "auto_approved")
        layers = [
            PolicyLayer(scope="organization", mandatory=True),
            PolicyLayer(scope="document", mode="automatic"),
        ]
        self.assertEqual(decide_review(clean, layers).mandatory_scopes, ["organization"])
        with self.assertRaises(ValueError):
            decide_review(clean, [layers[0], layers[0]])

    def test_pass_cannot_hide_unverified_checks_or_unresolved_warning(self):
        from pydantic import ValidationError

        invalid = assess(sample()).model_dump()
        invalid["decision"] = "PASS"
        with self.assertRaises(ValidationError):
            QualityReport.model_validate(invalid)
        invalid["unverified_checks"] = []
        with self.assertRaises(ValidationError):
            QualityReport.model_validate(invalid)

    def test_automatic_never_ignores_unmeasured_quality(self):
        report = assess(sample("Đơn giá 7.000 VNĐ."))
        decision = decide_review(report, [PolicyLayer(scope="document", mode="automatic")])
        self.assertEqual(decision.decision, "needs_review")
        changed = assess(sample("Đơn giá 8.000 VNĐ."))
        self.assertNotEqual(report.revision_id, changed.revision_id)
        self.assertTrue(
            set(i.issue_id for i in report.issues).isdisjoint(i.issue_id for i in changed.issues)
        )

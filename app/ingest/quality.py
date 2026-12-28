"""Evidence-based checks on immutable canonical content, never an accuracy score."""

import hashlib
import json
import re
import unicodedata
from collections import Counter
from typing import Literal

from pydantic import Field, model_validator

from app.ingest.canonical import CanonicalDocument, CanonicalModel, SourceReference

ENGINE = "canonical-quality-v1"
Scope = Literal["organization", "workspace", "kb", "type", "document"]
Mode = Literal["automatic", "smart_review", "mandatory"]
SCOPES = ("organization", "workspace", "kb", "type", "document")
ATOMIC = {"code", "table_row", "list", "blockquote", "math", "front_matter", "footnote"}


class QualityIssue(CanonicalModel):
    issue_id: str
    document_version: int
    revision_id: str
    block_id: str
    source_refs: list[SourceReference]
    issue_type: str
    severity: Literal["INFO", "WARNING", "ERROR", "CRITICAL"]
    description: str
    evidence: dict[str, str | int]
    suggested_action: str
    retry_eligible: bool = False
    resolution_status: Literal["unresolved"] = "unresolved"


class QualityReport(CanonicalModel):
    engine: str = ENGINE
    document_id: str
    document_version: int
    revision_id: str
    source_sha256: str
    decision: Literal["PASS", "NEEDS_REVIEW", "FAILED"]
    checked_blocks: int
    checks: dict[str, str]
    unverified_checks: list[str]
    issues: list[QualityIssue]

    @model_validator(mode="after")
    def consistent_pass(self):
        if self.decision == "PASS" and (
            self.unverified_checks
            or not self.checks
            or any(value != "passed" for value in self.checks.values())
            or any(issue.severity != "INFO" for issue in self.issues)
        ):
            raise ValueError("unverified or unresolved quality cannot pass")
        return self


class QualityPageResult(QualityReport):
    issue_count: int = Field(ge=0)
    next_cursor: int | None
    review_mode: Mode
    review_decision: Literal["auto_approved", "needs_review", "blocked"]
    review_reasons: list[str]


class PolicyLayer(CanonicalModel):
    scope: Scope
    mode: Mode = "smart_review"
    mandatory: bool = False


class ReviewDecision(CanonicalModel):
    mode: Mode
    decision: Literal["auto_approved", "needs_review", "blocked"]
    mandatory_scopes: list[Scope] = Field(default_factory=list)
    reasons: list[str]


def decide_review(report: QualityReport, policies: list[PolicyLayer] | None = None):
    """Lower scopes may specialize a mode, never weaken a mandatory ancestor."""
    policies = policies or []
    if len({layer.scope for layer in policies}) != len(policies):
        raise ValueError("duplicate policy scope")
    ordered = sorted(policies, key=lambda layer: SCOPES.index(layer.scope))
    mandatory = [
        layer.scope for layer in ordered if layer.mandatory or layer.mode == "mandatory"
    ]
    mode = (
        "mandatory" if mandatory else (ordered[-1].mode if ordered else "smart_review")
    )
    if report.decision == "FAILED" or any(
        i.severity in {"CRITICAL", "ERROR"} for i in report.issues
    ):
        return ReviewDecision(
            mode=mode,
            decision="blocked",
            mandatory_scopes=mandatory,
            reasons=["blocking_quality_issues"],
        )
    if mandatory or report.decision != "PASS" or report.unverified_checks:
        return ReviewDecision(
            mode=mode,
            decision="needs_review",
            mandatory_scopes=mandatory,
            reasons=(["mandatory_policy"] if mandatory else [])
            + (["unverified_quality"] if report.unverified_checks else [])
            + (["quality_issues"] if report.decision != "PASS" else []),
        )
    return ReviewDecision(
        mode=mode, decision="auto_approved", reasons=["quality_passed"]
    )


def assess(
    document: CanonicalDocument, *, sources: dict | None = None
) -> QualityReport:
    """Read-only, bounded by canonical limits. Source copies prove consistency, not ground truth."""
    revision_id = (
        "machine_"
        + hashlib.sha256(
            document.model_dump_json(exclude_none=True).encode()
        ).hexdigest()[:32]
    )
    issues = []

    def add(block, code, severity, description, evidence, action):
        identity = json.dumps(
            [revision_id, block.block_id, code], separators=(",", ":")
        )
        issues.append(
            QualityIssue(
                issue_id="qi_" + hashlib.sha256(identity.encode()).hexdigest()[:32],
                document_version=document.document_version,
                revision_id=revision_id,
                block_id=block.block_id,
                source_refs=block.source_refs,
                issue_type=code,
                severity=severity,
                description=description,
                evidence=evidence,
                suggested_action=action,
            )
        )

    duplicates = Counter(block.text for block in document.blocks)
    for item in document.pending_visual or []:
        issues.append(
            QualityIssue(
                issue_id="qi_"
                + hashlib.sha256(
                    f"{revision_id}:visual:{item.page}".encode()
                ).hexdigest()[:32],
                document_version=document.document_version,
                revision_id=revision_id,
                block_id=document.blocks[0].block_id,
                source_refs=[
                    SourceReference(
                        asset_id=document.original_asset_id,
                        location={"kind": "page", "page": item.page},
                    )
                ],
                issue_type="visual_processing_pending",
                severity="ERROR",
                description="Ảnh trên trang chưa được VLM phân tích và đối chiếu.",
                evidence={
                    "page": item.page,
                    "state": item.state,
                    "reason": item.reason,
                },
                suggested_action="Hoàn tất phân tích hình hoặc quyết định phạm vi rõ ràng trước khi duyệt.",
            )
        )
    source_ok = True
    for block in document.blocks:
        if block.provenance.method == "vlm":
            add(
                block,
                "visual_description_unverified",
                "WARNING",
                "Mô tả hình do AI tạo, chưa được người dùng kiểm chứng.",
                {
                    "provider": block.provenance.visual.provider,
                    "model": block.provenance.visual.model,
                },
                "Đối chiếu ảnh gốc, sửa hoặc loại nội dung sai; chỉ xác nhận sau khi kiểm chứng.",
            )
        if block.provenance.method == "ocr":
            add(
                block,
                "ocr_accuracy_unverified",
                "WARNING",
                "OCR chưa được xác minh độ chính xác với bản gốc.",
                {"engine": block.provenance.engine},
                "Đối chiếu chữ, dấu và số với vùng ảnh gốc trước khi duyệt.",
            )
        ref = block.source_refs[0]
        if ref.location.pixel_normalization is not None:
            add(
                block,
                "image_bit_depth_normalized",
                "WARNING",
                "Ảnh grayscale 16-bit đã được chuẩn hóa xuống 8-bit cho OCR và preview.",
                ref.location.pixel_normalization.model_dump(),
                "Đối chiếu nét mờ, mức xám và số với tệp gốc trước khi duyệt.",
            )
        if ref.location.picture is not None:
            add(
                block,
                "embedded_picture_layout_unverified",
                "WARNING",
                "Ảnh nhúng đã được OCR; bố cục và quan hệ với nội dung xung quanh chưa được xác minh.",
                {
                    "layout": ref.location.picture.layout,
                    "profile": ref.location.picture.profile,
                },
                "Đối chiếu vùng cắt, hướng ảnh, chú thích và vị trí trong bản gốc trước khi duyệt.",
            )
        source = sources.get(block.block_id) if sources is not None else None
        if sources is not None:
            if source is None:
                source_ok = False
                add(
                    block,
                    "source_missing",
                    "CRITICAL",
                    "Không có nguồn đã đóng băng cho khối.",
                    {"expected_source_id": block.block_id},
                    "Khôi phục nguồn đúng revision; không duyệt.",
                )
            elif source["text"] != block.text or source[
                "location"
            ] != ref.location.model_dump(exclude_none=True):
                source_ok = False
                add(
                    block,
                    "source_snapshot_mismatch",
                    "CRITICAL",
                    "Canonical khác nguồn đã đóng băng.",
                    {"source_id": block.block_id},
                    "Đối chiếu và khôi phục snapshot đúng revision.",
                )
        if block.structure and block.structure.inferred:
            add(
                block,
                "txt_structure_inferred",
                "WARNING",
                "Tiêu đề hoặc danh sách được nhận diện bằng quy tắc ký hiệu trong TXT.",
                {"method": block.structure.method},
                "Đối chiếu thứ tự và cấp nội dung với bản gốc trước khi duyệt.",
            )
        if ref.location.fields:
            add(
                block,
                "cached_office_field",
                "WARNING",
                "Giá trị của trường tự động trong Word được lấy từ bản lưu, chưa được cập nhật lại.",
                {"field_count": len(ref.location.fields)},
                "Đối chiếu số liệu, ngày tháng của trường với bản gốc và thời điểm áp dụng trước khi duyệt.",
            )
        bad = sum(
            (ord(c) < 32 and c not in "\n\r\t") or 127 <= ord(c) <= 159 or c == "\ufffd"
            for c in block.text
        )
        if bad:
            add(
                block,
                "invalid_unicode",
                "ERROR",
                "Có ký tự điều khiển hoặc ký tự thay thế.",
                {"invalid_characters": bad},
                "Đối chiếu bản gốc và sửa qua content revision.",
            )
        if unicodedata.normalize("NFC", block.text) != block.text or "\r" in block.text:
            add(
                block,
                "non_normalized_text",
                "WARNING",
                "Nguồn chưa dùng NFC/LF.",
                {"normalization": "NFC/LF"},
                "Giữ snapshot máy; chuẩn hóa trong correction revision.",
            )
        if duplicates[block.text] > 1:
            add(
                block,
                "duplicate_text",
                "INFO",
                "Có khối cùng nội dung; chưa kết luận là dư thừa.",
                {"occurrences": duplicates[block.text]},
                "Kiểm tra header/footer hoặc nội dung lặp hợp lệ.",
            )
        numbers = re.findall(r"\d+(?:[.,]\d+)*", block.text)
        if numbers:
            add(
                block,
                "numeric_accuracy_unverified",
                "WARNING",
                "Chưa đối chiếu số liệu với bản gốc.",
                {"numeric_token_count": len(numbers)},
                "Đối chiếu số tiền, ngày tháng, đơn vị và mã định danh.",
            )
        if block.block_type == "table_row":
            add(
                block,
                "table_semantics_unverified",
                "WARNING",
                "Chưa kiểm cấu trúc bảng so với bản gốc.",
                {"column_count": len(ref.location.columns or [])},
                "Đối chiếu đầu cột, đơn vị, ô gộp và quan hệ từng hàng.",
            )
        if block.block_type in {"image", "html"}:
            add(
                block,
                "visual_reference_unverified",
                "WARNING",
                "Khối được giữ như dữ liệu nguồn, chưa xác minh thị giác.",
                {"block_type": block.block_type},
                "Review bản gốc; không coi mô tả sinh ra là fact.",
            )
        if block.block_type in ATOMIC and len(block.text) > 900:
            add(
                block,
                "structural_chunk_limit",
                "WARNING" if document.chunking_mode else "ERROR",
                (
                    "Khối dài cần đối chiếu và kiểm ngân sách token trước lập chỉ mục."
                    if document.chunking_mode
                    else "Khối vượt giới hạn cấu trúc của splitter hiện tại."
                ),
                {"characters": len(block.text), "limit": 900},
                "Chia theo cấu trúc hoặc dùng profile chunking đã kiểm; không cắt mất nội dung.",
            )
        # Consistent duplicate storage is not evidence that extraction saw all original content.
        add(
            block,
            "original_not_compared",
            "WARNING",
            "Chưa đối chiếu đầy đủ với nội dung hiển thị trong bản gốc.",
            {"evidence_level": "stored_source_consistency"},
            "Đối chiếu bản gốc trước approval; không tự kết luận extraction chính xác.",
        )

    checks = {
        "canonical_contract": "passed",
        "source_snapshot_consistency": (
            ("passed" if source_ok else "failed")
            if sources is not None
            else "not_checked"
        ),
        "unicode_controls": (
            "failed"
            if any(i.issue_type == "invalid_unicode" for i in issues)
            else "passed"
        ),
        "normalization": (
            "warning"
            if any(i.issue_type == "non_normalized_text" for i in issues)
            else "passed"
        ),
    }
    return QualityReport(
        document_id=document.document_id,
        document_version=document.document_version,
        revision_id=revision_id,
        source_sha256=document.source_sha256,
        decision=(
            "FAILED"
            if any(i.severity == "CRITICAL" for i in issues)
            else "NEEDS_REVIEW"
        ),
        checked_blocks=len(document.blocks),
        checks=checks,
        unverified_checks=[
            "original_content_coverage",
            "numeric_accuracy",
            "reading_order",
            "cross_page_continuity",
            "visual_grounding",
        ],
        issues=issues,
    )

# Sổ quyết định

Sao chép [mẫu](../../templates/decision.md) thành `docs/decisions/ADR-001-ten-ngan.md`. Liên kết task và PR. Giữ quyết định cũ khi có thay đổi, đánh dấu “được thay bởi ADR-…” và tạo bản mới. Với quyết định chỉ về kiến trúc, thay bảng ứng viên thư viện bằng phương án kiến trúc và tác động tương ứng.

| ID | Quyết định | Trạng thái | Người duyệt | Task | Điều kiện xem lại |
|---|---|---|---|---|---|
| [ADR-001](ADR-001-api-compatibility.md) | Giữ API 1.0 khi chuyển dần sang SPEC 2.0 | Đã duyệt A | Người dùng qua [Q-003](../questions.md) ngày 24/12/2026 | [T-001](../tasks/T-001.md) | Thay đổi tuyến, danh tính, dữ liệu hoặc điều kiện ngừng API |
| [ADR-004](ADR-004-document-readers.md) | Bộ đọc pypdf/python-docx hiện có và nguồn/cache có phạm vi | Triển khai, chờ nghiệm thu | Q-019 giao backend | [T-007](../tasks/T-007.md) | Bố cục phức tạp, model/tokenizer thật hoặc OCR |
| [ADR-005](ADR-005-canonical-extraction.md) | Canonical schema/registry/snapshot và UI thực trên pipeline hiện có | Triển khai thử, chờ nghiệm thu | Q-020 | [T-008](../tasks/T-008.md) | Trước review/correction/approved-index hoặc đổi parser/model |
| [ADR-006](ADR-006-native-text.md) | Markdown AST và TXT đa bảng mã, giữ canonical/source và API1 | Đã triển khai, T-009 nghiệm thu | Người dùng Q-022/Q-023 | [T-009](../tasks/T-009.md) | Thay version, cách giải mã hoặc giới hạn/source mapping |
| [ADR-007](ADR-007-quality-review.md) | Quality, correction/approval và approved-index gate | Hoàn tất kỹ thuật staging | Q-024 giao; chưa independent review | [T-010](../tasks/T-010.md), [T-011](../tasks/T-011.md) | Sampling/automatic thresholds/production rollout |
| [ADR-008](ADR-008-local-ocr.md) | OCR CPU nhẹ và3model pin | Đề xuất, chưa cài | Chờ Q-026 | [T-013](../tasks/T-013.md) | Trước cài/model download, advisory hoặc version đổi |
| [ADR-009](ADR-009-office-math.md) | Office XSL optional cho công thức DOCX | Đề xuất, chưa chạy | Chờ Q-027 | [T-012](../tasks/T-012.md) | Quyền sử dụng, hash hoặc codec/máy đích đổi |
| [ADR-010](ADR-010-native-structure.md) | Native DOCX/TXT structure, cache/context/fidelity | Đang triển khai, đã kiểm phần native | Q-024 giao | [T-012](../tasks/T-012.md) | Readerprofile/source contract hoặc semantics đổi |
| [ADR-011](ADR-011-doc-converter.md) | LibreOffice/UNO sandbox local, nhóm pin cụ thể | Đề xuất build/kiểm dữ liệu giả, chưa cài | Chờ Q-028 | [T-012](../tasks/T-012.md) | Hash/version/group, security/callpath, trước dữ liệu thật hoặc phân phối |



# Quyết định mới · 28/12

- [ADR-015 · Approved token-aware index](ADR-015-approved-token-index.md): Q-038, Gemini Embedding fake trial, giữ legacy và approved/policy boundary; chưa production hoặc tự nghiệm thu.

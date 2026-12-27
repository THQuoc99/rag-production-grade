# ADR-005 · Canonical extraction trong kiến trúc hiện có

25/12/2026 · Q-020 · T-008. Triển khai trong môi trường thử, chờ nghiệm thu. [Master](../document-intelligence/MASTER_SPEC.md) bổ sung đích DI, mục41 chỉ giao audit và task độc lập đầu tiên cho execution này.

Dùng Pydantic2.13.4 MIT và reader native đã cài thay vì đưa Docling/PyMuPDF/OCR runtime vào máy thiếu RAM/disk. Đã kiểm metadata cục bộ, [PyPI](https://pypi.org/project/pydantic/) và [nguồn/license](https://github.com/pydantic/pydantic/blob/main/LICENSE), không nâng cấp lên bản mới hoặc chép mã ngoài. Chưa quét CVE, chưa benchmark model.

Registry chỉ đăng ký4processor có implementation. Schema canonical kiểm source format/location, Unicode, ID/order/asset/provenance, không strip raw text hoặc tạo bbox. Worker xây canonical trước chunk và lưu machine snapshot cùng transaction promote nếu owner migration đã cài. Không thêm database/service/queue hoặc processor stub. Nếu chưa migration, pipeline T-007 còn nguyên, không giả backfill bản cũ.

canonical_documents là artifact machine bất biến theo doc revision, APIrole chỉ SELECT có RLS, worker không UPDATE. Endpoint kiểm IT quản lý đúng tenant/KB trước khi đọc snapshot, phân trang theo block. UI dùng capability API và số liệu job thật, nguồn hiển thị plain text. API1 không đổi.

Human review và approved-canonical revision là phase3, không coi checkbox publication hiện có là phê duyệt extraction. Không claim canonical not_started đã human approved. Chỉ dùng isolated staging, không rollout DI production trước gate review/security/index/benchmark. Chưa có OCR/VLM/DOC/image runtime hoặc quyền cài model mới.

Xem [kế hoạch](../document-intelligence/IMPLEMENTATION_PLAN.md) và [PROGRESS](../document-intelligence/PROGRESS.md) cho rollback, kết quả và phần còn lại.

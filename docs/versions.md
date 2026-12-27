# Bảng phiên bản sản phẩm

Mỗi đợt phát hành dùng một hàng. Chỉ điền mốc đã có bằng chứng, giữ riêng [phiên bản bộ khung](../VERSIONS.md).

| Bản hoặc tag | Ngày | Commit | Feature ID và thay đổi | Mức rủi ro | Migration và tương thích | Bằng chứng CI và runtime | Flag, bản quay lại | Người duyệt | Trạng thái |
|---|---|---|---|---|---|---|---|---|---|
| 1.0.0 theo `pyproject.toml` | Chưa rõ | Không có Git | Khung API RAG theo README và MAP_54 | Chưa phân loại | SQLite mặc định, PG tùy chọn | Test hiện thiếu dependency; CI chưa xác minh | Chưa thử | Chưa rõ | Hiện trạng tài liệu/code, chưa xác nhận phát hành |
| SPEC 2.0 · đích sản phẩm | 24/12/2026 | Không áp dụng | Ba giao diện, MinIO, KB/site, công bố theo revision | Cao | [ADR-001](decisions/ADR-001-api-compatibility.md) đã duyệt A theo Q-003 | T01–T24 chưa được kiểm chứng đầy đủ | Chưa có | Q-001 và Q-002 đã chốt đích và kế hoạch | Chưa triển khai |

## Môi trường có thể tái lập

| Thành phần | Phiên bản thực | Nơi ghim | Lần kiểm tra | Quyết định nâng cấp |
|---|---|---|---|---|
| Runtime | Python 3.12.6 trên máy khảo sát | `pyproject.toml` yêu cầu >=3.12,<3.14 | 24/12/2026 | Không nâng trong lượt này |
| Trình quản lý gói | — | — | — | — |
| Phụ thuộc và công cụ CI | — | — | — | — |
| Model và phiên bản skill dùng trong eval | — | — | — | — |

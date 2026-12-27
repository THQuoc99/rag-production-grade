# Kiểm chứng T-004 · api.documents.publications · 24/12/2026

Windows, Python 3.12, `.venv`. Repo không có Git. Dùng dữ liệu TXT giả và kho giả (`Store`) trên SQLite. Chưa có review độc lập, chưa chạy trực tiếp trên PostgreSQL RLS hay model sinh thật.

## Kết quả

| Lệnh hoặc phép thử | Quan sát |
|---|---|
| `python -m unittest tests.integration.test_publications -v` | 2/2 đạt: T01 (tìm có dấu/không dấu, `[0,71)`), T09 (cách ly nhóm), T10 (`as_of` và `valid_to` loại trừ), T15 (từ chối trường ngoài hợp đồng và site khác tenant), T16 (ẩn trước công bố, thu hồi giữa chừng chặn câu trả lời và trích dẫn cũ), T22 (trả lời `partial` khi thiếu thông tin phí) |
| `python -m unittest discover -s tests -v` | 60 ca, 59 đạt, 1 bỏ qua (`test_postgres_policy_without_app_predicates` cần DSN PostgreSQL dùng một lần) |
| `python -m scripts.check_repo` | Đạt: 54 lessons, local links, 15 API paths and authentication checked (API 1.0 giữ nguyên) |

## Tự rà soát và giới hạn

- Đã tự rà soát quyền `can_read`, `can_manage`, `can_history`, RLS policy trong [app/db/ingestion.py](../../../../app/db/ingestion.py), lọc ngày hiệu lực và không lộ `document_id`/`kb_id`/`tenant` trong phản hồi công khai.
- Chưa chạy lại bộ test trên PostgreSQL thật với 3 role + RLS; chưa có review độc lập hoặc CI từ xa.

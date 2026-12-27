# Kiểm chứng T-005 · api.documents.admin · 24/12/2026

Windows, Python 3.12, `.venv`. Repo không có Git. Dùng dữ liệu TXT giả và kho giả (`Store`) trên SQLite. Chưa có review độc lập, chưa chạy trực tiếp trên PostgreSQL RLS hay giao diện web M4.

## Kết quả

| Lệnh hoặc phép thử | Quan sát |
|---|---|
| `python -m unittest tests.integration.test_admin -v` | 1/1 đạt: T24 (khách bị `401`, IT thường bị `403`, Admin khác tenant bị cô lập), tập rỗng trả `Chưa đo` và `insufficient_rate: None` (không có `0%` giả), lặp `request_id` không tăng đếm, lỗi `503` tách vào `system_errors`, `/v1/admin/evaluations` đọc từ `evaluation_runs` |
| `python -m unittest discover -s tests -v` | 61 ca, 60 đạt, 1 bỏ qua (`test_postgres_policy_without_app_predicates` cần DSN PostgreSQL dùng một lần) |
| `python -m scripts.check_repo` | Đạt: 54 lessons, local links, 15 API paths and authentication checked (`/v1/stats` 1.0 giữ nguyên) |

## Tự rà soát và giới hạn

- Đã tự rà soát quyền `admin=1`, cách ly `tenant`, múi giờ `UTC+7` (`created_day`), chống trùng `request_id` và không lưu câu hỏi/nội dung thô trong `query_events`.
- Chưa chạy lại bộ test trên PostgreSQL thật với 3 role + RLS; chưa có review độc lập hoặc CI từ xa.

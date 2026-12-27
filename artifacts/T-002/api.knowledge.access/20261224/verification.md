# Kiểm chứng T-002 · api.knowledge.access · 24/12/2026

Windows, Python 3.12.6, `.venv` theo `requirements-postgres.txt`, FastAPI 0.141.1, psycopg 3.3.11. Repo không có Git. Dùng dữ liệu giả, mật khẩu ngẫu nhiên và tiến trình thử cục bộ. Không lưu khóa, cookie, DSN hoặc log thô. Không có UI để chụp.

## Kết quả

| Lệnh hoặc phép thử | Quan sát |
|---|---|
| `python -m pip check` | Không có phụ thuộc hỏng. Trước sửa, 42 test đạt và kiểm repo đạt |
| `python -m unittest discover -s tests -v` | 50 ca, 49 đạt, 1 ca SQL trực tiếp chỉ dành cho PostgreSQL bỏ qua ở SQLite. Gồm test API cũ với collection, từ chối kb_ids, thống kê, xóa lặp và quyền |
| `python -m unittest tests.integration.test_knowledge -v` với hai DSN thử | 7/7 đạt trên PostgreSQL 16.16 từ `pgvector/pgvector:1.0.0-pg16`. Dùng Docker với tmpfs, port loopback ngẫu nhiên và role riêng. Đã dừng container |
| `python -m app migrate`, `python -m scripts.pg_check` | Qua trên DB 1.0 tạm với `deploy/00-roles.sql`. Thử khởi tạo Documents vào DB 1.0 bị từ chối, kiểm legacy sau đó đạt |
| `python -m app.evaluation.run` | Thoát 0, fixture cục bộ. Ví dụ lexical@3 có 10 câu, tỷ lệ khớp đúng tập nguồn 0,9. Chưa đánh giá model thật |
| `ruff check --no-cache` và `ruff format --check --no-cache` | Đạt trên ba module mới và `tests/integration/test_knowledge.py` |
| `python tools/vibe.py verify` | Mã 1, chưa nối verify ứng dụng trong `vibe.json` giai đoạn 0. Đã chạy các phép kiểm trực tiếp ở trên |
| `python -m scripts.check_repo` | Đạt, OpenAPI 1.0 giữ nguyên 15 đường dẫn, 17 thao tác và SHA-256 ở ma trận T-001 |
| `python tools/vibe.py check`, `intake`, `status` | Đạt, 19 skill khớp khóa, 3 luồng, không còn P0 mở |
| `python tools/plan.py check`, `next` | 5 task hợp lệ, chưa chọn task tiếp theo |
| So SHA-256 trước và sau, trừ .venv | 232 file ban đầu, thêm 7, đổi 12, không mất file. Mọi file ứng dụng 1.0 giữ nguyên |

## Thử HTTPS trên Uvicorn

Khởi tạo file SQLite tạm bằng `python -m app.db.knowledge`. Cấp IT chỉ quản lý help, chứng chỉ TLS thử cho 127.0.0.1 được client tin cậy trong phiên. Driver httpx gọi Uvicorn trên socket hệ điều hành. Đã kiểm mỗi phản hồi có X-Request-ID và no-store. Tắt tiến trình và kết thúc vùng thử sau khi chạy. Xem [cách tái hiện](../../../../docs/knowledge-api.md).

| Thứ tự và yêu cầu | Kỳ vọng | Thực tế |
|---|---|---|
| GET /live, GET /ready | 200, 200 | 200, 200 |
| GET /v1/kbs chưa đăng nhập | 401 | 401 |
| POST rồi GET /v1/session, GET /v1/kbs | 200, danh sách chỉ có help | 200 cả ba, đúng kho |
| POST domain thiếu CSRF, rồi POST sang hr | 403, 403 | 403, 403 |
| POST /v1/kbs/help/domains và gửi lại | 201, 409 | 201, 409 |
| GET danh sách domain | 200, chỉ có returns | 200, đúng bản ghi |
| DELETE rồi GET /v1/session | 204, 401 | 204, 401 |

## Tự rà soát và giới hạn

- Đối chiếu [schema](../../../../app/db/knowledge.py), [kiểm quyền](../../../../app/db/knowledge_access.py), [HTTP](../../../../app/knowledge.py), workflow và hai file test. Hai tenant có cùng user, KB và domain ID vẫn thấy tên riêng. Hai lần migrate giữ dữ liệu. Cấm gán site khác tenant bằng khóa ngoại. Site tắt, trống hoặc lạ trả lỗi. Admin thiếu grant bị chặn và cấp thêm quyền riêng có hiệu lực. Truy vấn RLS bỏ bộ lọc chỉ thấy đúng kho, ghi trực tiếp bằng reader hoặc IT ngoài phạm vi bị chặn.
- Trước triển khai, test mới lỗi import. Khi rà thu hồi, phát hiện mức cao tại `members` và `sessions`. Sau khóa rồi mở lại tài khoản, cookie cũ trả 200. Đã thêm trigger thu hồi phiên khi khóa hoặc đổi mã. Đã sửa cú pháp hàm trigger PostgreSQL trong lúc thử. Test cuối trả 401 ở cả hai DB kể cả khi đổi mã.
- Chưa kiểm đồng thời đăng nhập và đổi khóa dưới tải, chưa có review độc lập, CI từ xa, chạy client ngoài, proxy sản xuất hoặc kiểm toán dependency. Chưa chuyển dữ liệu thật, thử công bố, tải tài liệu hay nghiệm thu toàn bộ T09/T15. Dừng ở review T-002.

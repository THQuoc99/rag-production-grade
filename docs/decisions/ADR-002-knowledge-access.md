# ADR-002 · Phiên nội bộ và quyền theo kho

24/12/2026 · [T-002](../tasks/T-002.md) · REQ-001, REQ-004 · Đã nghiệm thu cùng T-002 tại Q-006 trên DB thử

## Ranh giới

Theo [ADR-001](ADR-001-api-compatibility.md), chạy `app.knowledge:create_app` trên host HTTPS riêng, giữ `app.main` và dữ liệu 1.0. Hai cổng trên cùng host vẫn dùng chung phạm vi cookie. `DOCUMENTS_DATABASE` bắt buộc riêng, khởi tạo bằng tài khoản chủ trên DB trống. Ứng dụng PostgreSQL chạy dưới `documents_api` với RLS. SQLite dành cho thử cục bộ và dựa vào kiểm quyền trong truy vấn.

| Nguồn 1.0 | Đích | Điều kiện trước khi chuyển |
|---|---|---|
| tenant | tenant đã xác minh | Chủ dữ liệu xác nhận đối chiếu, kể cả khi ID giống nhau |
| tenant + collection + document_id + revision | tenant + KB + domain + document_id + revision | Duyệt từng dòng ánh xạ. Một collection có thể chia nhiều KB. Dừng khi thiếu, trùng hoặc khác quyền |
| Bearer, admin, reader, groups | tài khoản, quyền theo KB, nhóm từng KB | Cấp lại rõ ràng. Không đổi khóa cũ thành phiên hoặc suy ra IT từ admin |
| dữ liệu có sẵn | nội bộ | Site cần cấu hình riêng và công bố từng bản ở T-004 |

Chưa nhập dữ liệu. Trước khi chuyển thật cần đối chiếu số bản, hash, ACL, ca từ chối và diễn tập phục hồi bản sao. Hoàn tác thử nghiệm bằng cách dừng API mới, giữ nguyên DB riêng để kiểm tra và tiếp tục phục vụ API 1.0. Dùng chung DB sẽ giảm vận hành nhưng tăng ảnh hưởng khi gán sai quyền hoặc quay lui.

## Phiên và quyết định quyền

1. Cấp trước bí mật ngẫu nhiên 32 byte cho từng danh tính trong một tenant, chuyển qua kênh bí mật. Chỉ lưu SHA-256 của chuỗi ngẫu nhiên. Cách này chưa hỗ trợ mật khẩu tự chọn hoặc SSO.
2. `POST /v1/session` nhận JSON `credential` và header `X-Requested-With: documents` để chặn gửi form chéo nguồn. Không bật CORS. Trả cookie `__Host-documents` Secure, HttpOnly, SameSite Strict, Path=/ và mã CSRF trong JSON. `GET /v1/session` đọc quyền hiện tại. `DELETE /v1/session` và tạo domain cần `X-CSRF-Token` của phiên.
3. Chưa đăng nhập → phiên hợp lệ tối đa 8 giờ → đăng xuất, bị vô hiệu hoặc hết hạn thì từ chối. Kiểm lại phiên, tài khoản và quyền trong giao dịch mỗi lần truy cập. Trigger thu hồi các phiên hiện có trong giao dịch khóa tài khoản hoặc đổi mã đăng nhập.
4. `GET /v1/kbs` liệt kê các kho có quyền. `GET /v1/kbs/{kb}/domains` cho reader hoặc IT theo KB. `POST` tại cùng đường dẫn dành cho IT. Admin chỉ có cờ thống kê. IT có quyền lịch sử trong kho phụ trách. Quyền đọc đoạn nội bộ và nhóm cấp riêng. Chưa có đường dẫn nội dung hay truy xuất công khai. Site tắt, trống hoặc lạ đều đóng.
5. Khóa ngoại ghép ngăn gán chéo. PostgreSQL lọc theo mã băm phiên trong giao dịch, kể cả khi thiếu bộ lọc ứng dụng. Không nhận SQL hay cấu hình phiên DB từ client. Chủ DB là bên tin cậy, tách khỏi tài khoản phục vụ.

## P9 và căn cứ

Tái sử dụng các gói đã khai báo, không sao chép mã. Đối chiếu phiên bản trong môi trường thử với [FastAPI 0.141.1](https://pypi.org/project/fastapi/0.141.1/) ([nguồn](https://github.com/fastapi/fastapi), MIT) và [psycopg 3.3.11](https://pypi.org/project/psycopg/3.3.11/) ([nguồn](https://github.com/psycopg/psycopg), LGPL-3.0). Hai dự án có lịch sử phát hành trên PyPI. Theo dõi cập nhật cùng API cũ, kiểm lại phiên bản driver khi dựng môi trường vì repo dùng khoảng phiên bản. Chưa kiểm toán chuỗi cung ứng. Tham khảo [Python secrets](https://docs.python.org/3.12/library/secrets.html), [quản lý phiên OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) và [RLS PostgreSQL 16](https://www.postgresql.org/docs/16/ddl-rowsecurity.html).

# Tạo cấu trúc dự án và file thật

Đọc [quy trình khởi tạo](codebase-initialization.md), [kiến trúc](../docs/architecture.md) và các quyết định đã chốt. Trước khi ghi, lập bảng `đường dẫn → tạo/sửa/giữ/hoãn → lý do → yêu cầu → kiểm tra`. Tệp bên trong bộ khung đã ở đúng vị trí tương đối với repo.

## Phạm vi tạo file theo nhu cầu

| Thành phần | Python API, ví dụ đường dẫn | Nội dung phải có nếu chọn |
|---|---|---|
| Khởi động | `src/app/main.py` | Hàm tạo app, ghép router, phụ thuộc và điểm kiểm tra sẵn sàng phù hợp. |
| Cấu hình | `src/app/settings.py`, `.env.example` | Đọc cấu hình tại biên, báo thiếu biến bắt buộc, chỉ dùng giá trị giả trong mẫu. |
| HTTP | `src/app/features/<feature>/router.py` và `schemas.py` | Hợp đồng request/response, validation, ánh xạ lỗi, không chứa nghiệp vụ phức tạp. |
| Nghiệp vụ | `src/app/features/<feature>/service.py` | Use case, bất biến, nhánh lỗi, hợp đồng rõ với lớp ngoài. |
| Truy cập dữ liệu | `src/app/features/<feature>/repository.py` và `src/app/db/` | Nếu có dữ liệu bền, thêm transaction, truy vấn, fixture và test tích hợp. |
| Thay đổi schema | `migrations/` | Khi dùng DB có schema, có lệnh khởi tạo, nâng cấp và kế hoạch phục hồi đã thử. |
| Xác thực | `src/app/auth/` | Nếu có tài khoản, xác minh danh tính và kiểm quyền trên dữ liệu, test từ chối. |
| Tích hợp | `src/app/adapters/` | Bọc SDK của nhà cung cấp, timeout, xử lý lỗi, fake cho test. |
| Worker | `src/app/workers/` | Nếu có tác vụ nền, trạng thái, tính lặp an toàn, giới hạn thử lại và cách dừng. |
| Kiểm thử | `tests/` | Unit cho logic, integration cho biên, E2E cho đường chính. Mỗi file kiểm tra hành vi cụ thể. |
| Công cụ | Manifest, lockfile, `.gitignore`, CI | Ghim phiên bản, lệnh cài, định dạng, type, lint, test, scan và license. |
| Vận hành | `Dockerfile`, `compose.yaml` khi cần | Dịch vụ được chọn, cấu hình thử, kiểm tra khởi động, cách xem log và dừng. |

Nếu một module chưa có hành vi, ghi lý do hoãn trong bảng. Không tạo thư mục rỗng, repository giả hoặc endpoint trả thành công cố định thay cho nghiệp vụ.

## Những cấu trúc khác

- **Full-stack** — Đặt backend vào `apps/api/`, frontend vào `apps/web/` khi thực sự cần tách. Mỗi app có entry point, cấu hình và test riêng. Đặt hợp đồng dùng chung ở `packages/contracts/` khi có hai client hoặc nhu cầu kiểm tương thích. Một lệnh ở gốc kiểm cả hai.
- **Frontend** — Tách route, UI dùng lại, feature, truy cập dữ liệu và test tương tác. Có trạng thái chờ, rỗng, thành công, lỗi, thử lại và kích thước màn hình cần hỗ trợ.
- **CLI, mobile, desktop** — Tách lớp nhập/xuất khỏi nghiệp vụ. Với ứng dụng desktop nhiều tiến trình, phân rõ UI, tiến trình nền và hợp đồng IPC. Tránh dựng HTTP server nếu không có client mạng.
- **AI hoặc RAG** — Gắn mỗi module với một tiêu chí đo. Chỉ tách pipeline ingestion, truy xuất, model, đánh giá khi có luồng tương ứng. Đặt dữ liệu thử hợp lệ trong fixture, tránh commit dữ liệu cá nhân, vector thật và khóa.

## Thứ tự sinh

1. Kiểm tra file trùng và thay đổi chưa commit. Với repo cũ, làm trong phạm vi được giao. Dừng ghi file bị xung đột để hợp nhất, bảo toàn phần của người dùng.
2. Tạo manifest, module khởi động, config mẫu, test khói và hướng dẫn chạy. Xác minh app thực sự mở và dừng được.
3. Thêm công cụ kiểm tra, lockfile, CI và ranh giới. Chứng minh code sai bị chặn. Thêm thành phần có điều kiện theo bảng.
4. Nếu phạm vi cho phép, nối một luồng thật từ thao tác đến đầu ra. Gắn mã AC, feature, test biên, lỗi và log. Khi thiếu dịch vụ bên ngoài, ghi rõ phần kiểm bằng fake và phần tích hợp còn thiếu.
5. Chạy [kiểm chứng](codebase-validation.md), cập nhật tài liệu và bàn giao.

## Lệnh tạo nhanh khung FastAPI tùy chọn

Chỉ dùng nếu đã chọn FastAPI, có quyền tạo file và đã chốt phạm vi. Chạy ở **repo đích**. Mặc định xem trước. Thêm `--docker` ở cả hai lệnh nếu cần Dockerfile và Compose.

```sh
python tools/vibe.py intake
python tools/vibe.py scaffold --profile fastapi
python tools/vibe.py scaffold --profile fastapi --apply
```

Lệnh tạo một ứng dụng kiểm tra trạng thái, cấu hình, kiểm thử HTTP, danh sách phụ thuộc trực tiếp và hướng dẫn cục bộ. Chưa cài gói, chưa sinh nghiệp vụ và không ghi đè file khác nội dung. Đọc `BOOTSTRAP.md` tại repo sau khi tạo. Với stack khác, agent sinh từng file theo quy trình trên, không chạy profile FastAPI.

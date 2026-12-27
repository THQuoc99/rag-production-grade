# Dựng môi trường phát triển

## Hợp đồng môi trường

Ghi các lệnh thật tại [kiến trúc](../docs/architecture.md). Chọn một package manager theo repo, ghi runtime và cách cài trên máy mới. Ghim công cụ và phụ thuộc trực tiếp, tạo lockfile bắc cầu phù hợp, kiểm tra cài sạch và dùng cùng cách cài trong CI. Không trộn nhiều lockfile cho cùng một ứng dụng.

| Nhóm | Phải làm rõ | Cách kiểm |
|---|---|---|
| Runtime | Phiên bản và hệ điều hành hỗ trợ | Ghi kết quả lệnh phiên bản trên máy thử. |
| Biến môi trường | Tên, kiểu, bắt buộc, giá trị giả, môi trường áp dụng | Bỏ một biến bắt buộc trong môi trường thử, app phải báo tên biến và không in giá trị bí mật. |
| Dữ liệu thử | Dịch vụ, cổng, schema, seed và cách làm sạch | Dựng từ DB thử trắng, chạy migration, seed và test hai lần để phát hiện trùng. |
| Dịch vụ ngoài | URL thử, fake hoặc sandbox, giới hạn gọi | Thử timeout và lỗi. Không dùng khóa sản xuất khi chạy test. |
| Khởi động | Lệnh chạy, tín hiệu sẵn sàng, URL hoặc đầu vào | Chạy smoke test, xem log và dừng đúng tiến trình. |
| Chất lượng | Verify, lệnh một test, CI và artifact | Dùng cùng một commit để so kết quả local và CI. |

## Nếu dùng Python

Ví dụ dưới đây dành cho profile FastAPI của bộ khung sau khi sinh file. Dùng runtime tương thích với manifest. Nếu đã có môi trường và lockfile của dự án, ưu tiên quy trình của repo.

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir src --host 127.0.0.1 --port 8000
```

**Linux hoặc macOS**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m uvicorn app.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Trong cửa sổ khác, mở `http://127.0.0.1:8000/health` và kiểm trạng thái. Dừng bằng Ctrl+C. Mẫu chỉ ghim thư viện trực tiếp để bắt đầu. Tạo lockfile từ resolver đã chọn, thử cài lại từ môi trường sạch và kiểm scan trước khi xác nhận GĐ 1.

## Nếu chọn Docker

- Chỉ đóng gói file chạy cần thiết. Giữ bí mật, dữ liệu thật, log và môi trường ảo ngoài build context. Kiểm phiên bản image và ghim digest đã duyệt khi cần tái lập.
- Phân tách app, cơ sở dữ liệu, cache và worker theo nhu cầu. Chỉ mở cổng cần cho máy phát triển. Chờ dependency sẵn sàng trước khi chạy tác vụ cần nó.
- Với mẫu của bộ khung, dùng `docker compose config --quiet`, `docker compose up --build -d`, kiểm endpoint và `docker compose logs api`. Dừng bằng `docker compose down`. Không tự xóa volume của người dùng.
- Ghi đã thử ở môi trường nào. Sinh file cấu hình chưa chứng minh build image hoặc khởi động thành công.

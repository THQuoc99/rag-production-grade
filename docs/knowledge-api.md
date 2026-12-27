# Thử API quản lý kho của T-002

[ADR-002](decisions/ADR-002-knowledge-access.md) mô tả ranh giới, ánh xạ dự kiến và cách quay lui. Chỉ dùng dữ liệu giả. Chạy từ gốc repo bằng Python trong `.venv`. Dùng HTTPS trên hostname riêng, không chia sẻ cookie với dịch vụ khác trên cùng host. Không đưa mã cấp trước, cookie, token CSRF hay chuỗi kết nối vào log.

## Khởi tạo

1. Dùng DB trống dành riêng cho Documents. Trên PostgreSQL 16, chủ quản tạo role đăng nhập `documents_api` với `NOSUPERUSER NOBYPASSRLS NOINHERIT` và quyền dùng schema public, không cấp quyền sở hữu hoặc tạo bảng. Cấp mật khẩu qua kênh quản trị riêng. Xem job PostgreSQL trong [workflow](../.github/workflows/checks.yml) cho ví dụ chỉ dùng trong CI. SQLite dùng file riêng, ví dụ `$env:DOCUMENTS_DATABASE = "sqlite:///.local/documents-test.db"` trong PowerShell.
2. Trong môi trường chủ DB đặt `DOCUMENTS_DATABASE` tới DB thử. Chạy `python -m app.db.knowledge`. Chạy lại trên schema v1 giữ nguyên dữ liệu. Lệnh dừng nếu phát hiện bảng khác. Không dùng `RAG_DATABASE`.
3. Trong phiên Python riêng của chủ DB, cấp tài khoản một lần. Ví dụ dưới đây cấp IT, reader và site thử. Dùng ID dạng Slug và tên khác rỗng. Chuyển hai mã ngẫu nhiên qua kênh riêng cho đúng người sau khi giao dịch thành công. Không có tài khoản mặc định.

```python
import os
from app.db.knowledge import database, provision, resolve_site

db = database(os.environ["DOCUMENTS_DATABASE"])
with db.session(write=True) as s:
    s.execute("INSERT INTO kbs VALUES ('demo','help','Support')")
    it_key = provision(s, "demo", "it")
    reader_key = provision(s, "demo", "reader")
    s.execute("INSERT INTO kb_grants VALUES ('demo','it','help',0,1,0)")
    s.execute("INSERT INTO kb_grants VALUES ('demo','reader','help',1,0,0)")
    s.execute("INSERT INTO kb_groups VALUES ('demo','reader','help','sales')")
    s.execute("INSERT INTO sites VALUES ('demo','shop',1)")
    s.execute("INSERT INTO site_kbs VALUES ('demo','shop','help')")
assert resolve_site(db, "shop") == ("demo", ["help"])
```

Ba cờ cuối của `kb_grants` lần lượt là đọc, quản lý và lịch sử. IT có lịch sử mặc định. Cấp Admin bằng `provision(..., admin=True)`. Xóa dòng grant tương ứng để thu hồi quyền kho và nhóm đi kèm. Khóa tài khoản bằng `UPDATE members SET enabled=0 WHERE tenant=? AND user_id=?` với tham số từ chủ DB. Trước khi dùng lâu dài cần quy trình cấp đổi bí mật, dọn phiên hết hạn, giới hạn tốc độ dùng chung và kiểm tra cấu hình TLS/proxy.

## Chạy máy chủ và thử quyền

Trong tiến trình API riêng, đặt `DOCUMENTS_DATABASE` tới cùng DB với role `documents_api` trên PostgreSQL. SQLite dùng lại URL file thử. Chạy `python -m uvicorn app.knowledge:create_app --factory --host 127.0.0.1 --port 8001 --ssl-certfile cert.pem --ssl-keyfile key.pem --no-access-log` với chứng chỉ thử hợp lệ cho host. API mới không chạy cùng lúc trong factory cũ. Không chuyển hướng client cũ sang cổng này.

Dùng client giữ cookie qua HTTPS và tin cậy chứng chỉ. Gọi `GET /live` và `GET /ready`. Mẫu Python sau dùng biến `it_key` đã cấp, cùng `base_url` và `tls_context` trỏ đến máy thử.

```python
import httpx

with httpx.Client(base_url=base_url, verify=tls_context) as client:
    session = client.post("/v1/session", headers={"X-Requested-With": "documents"},
                          json={"credential": it_key}).raise_for_status().json()
    headers = {"X-CSRF-Token": session["csrf_token"]}
    assert client.get("/v1/kbs").json()[0]["kb_id"] == "help"
    path = "/v1/kbs/help/domains"
    body = {"domain_id": "returns", "name": "Returns"}
    assert client.post(path, json=body).status_code == 403
    assert client.post(path, json=body, headers=headers).status_code == 201
    assert client.get(path).json() == [body]
    assert client.delete("/v1/session", headers=headers).status_code == 204
    assert client.get("/v1/session").status_code == 401
```

Tạo lại cùng ID trả 409. Với `reader_key`, đọc được danh sách và tạo bị từ chối 403. Mọi trường thừa trong JSON và tham số query bị từ chối 422. Site chỉ tra được bằng hàm nội bộ, chưa cấp quyền công bố. Mã 503 yêu cầu kiểm tra DB và quyền của tiến trình.

## Kiểm tự động

`python -m unittest tests.integration.test_knowledge -v` dùng SQLite tạm khi chưa đặt hai biến thử. Để kiểm RLS, dùng PostgreSQL riêng có DB trống tên `documents_test`, đặt `TEST_DOCUMENTS_OWNER_DSN` và `TEST_DOCUMENTS_API_DSN` là URL PostgreSQL của chủ DB và `documents_api` tương ứng, không có query. Bộ thử thêm dữ liệu ngẫu nhiên. Xem [kết quả đã che bí mật](../artifacts/T-002/api.knowledge.access/20261224/verification.md).

# T-003 · Nạp TXT và tải bản gốc

Phạm vi hiện tại đã mở rộng trong M5. Dùng [hướng dẫn upload bốn định dạng](document-upload.md) cho migration, giới hạn và nguồn. Quyền theo Q-017, không dùng nhóm đọc hoặc nháp từ nhóm rỗng.

Áp dụng cho host HTTPS Documents theo [ADR-003](decisions/ADR-003-txt.md). API 1.0 giữ nguyên. [Ảnh kết quả thử](../artifacts/T-003/api.documents.txt/20261224/https.png) ghi các phản hồi trước, trong và sau khi bật lưu tệp.

## Chạy trên dữ liệu giả

Từ gốc repo dùng Python 3.12 trong `.venv` với `requirements-postgres.txt` và `extras/documents.txt` (boto3), Docker Desktop Linux/amd64, Compose v2 và OpenSSL. Lệnh kiểm thực tạo dự án Compose ngẫu nhiên, khởi tạo PostgreSQL tạm, hai bucket riêng trong MinIO thử, API Uvicorn HTTPS loopback và tiến trình worker. Nếu OpenSSL không có trên PATH, đặt `TEST_OPENSSL` trỏ đến file thực thi tin cậy. Không cần khóa có sẵn.

```powershell
.\.venv\Scripts\python.exe -m unittest tests.integration.test_txt -v
.\.venv\Scripts\python.exe -m scripts.check_txt
```

Lệnh đầu dùng SQLite và kho giả khi không đặt các DSN kiểm thử. Job PostgreSQL trong [CI](../.github/workflows/checks.yml) chạy cùng bộ test với ba role và pgvector. Lệnh thứ hai dùng [Compose thử](../compose.documents-test.yaml), có thể tải image, đổi container MinIO và giữ volume `txt-<id>_objects` chứa dữ liệu giả. Dừng dịch vụ thử sau mỗi lần chạy. Không dùng cho dữ liệu thật. DB tạm mất khi dừng, volume không phải bản sao lưu nhất quán.

## Thành phần để chạy thủ công trên môi trường riêng

1. Chuẩn bị DB Documents theo [hướng dẫn phiên](knowledge-api.md), thêm role đăng nhập `documents_worker` không sở hữu bảng, không superuser, không bypass RLS. Chủ DB chạy `python -m app.db.ingestion` với `DOCUMENTS_DATABASE` riêng. PostgreSQL cần extension vector. Có thể chạy từ DB trống hoặc sau T-002. Lệnh không tiếp nhận schema API 1.0.
2. Cấu hình `DOCUMENTS_S3_ENDPOINT` bằng URL gốc HTTPS, chỉ cho phép HTTP trên loopback. Cấu hình `DOCUMENTS_STORAGE_PROFILE` là mã ổn định dạng chữ thường, chữ số và gạch nối, dài 3–63 ký tự. `DOCUMENTS_S3_REGION` mặc định `us-east-1`. Mỗi môi trường dùng hai bucket riêng, mặc định `DOCUMENTS_ORIGINALS=rag-documents` và `DOCUMENTS_QUARANTINE=rag-quarantine`. Bucket riêng tư, không bật versioning ở bản thử. Dùng địa chỉ kiểu path. Mã DB và profile tham gia tiền tố khóa. Không trỏ bản sao DB vào kho gốc.
3. Cấp riêng `DOCUMENTS_S3_ACCESS_KEY` và `DOCUMENTS_S3_SECRET_KEY` theo từng tiến trình. API cần kiểm tra hai bucket, đọc bản gốc, ghi, đọc và dọn vùng cách ly. Worker cần kiểm tra, liệt kê, đọc và dọn hai vùng, ghi bản gốc. Bộ thử dùng khóa ngẫu nhiên của MinIO cục bộ cho việc tạo bucket và kiểm tra. Khi vận hành phải tách quyền, cấu hình mã hóa và bảo vệ thư mục tạm của tiến trình. Không để thông tin bí mật vào log.
4. API chạy bằng role `documents_api` theo hướng dẫn phiên. Worker chạy riêng bằng `python -m app.ingest.txt_worker` với `DOCUMENTS_DATABASE` trỏ tới role worker. `--once` chỉ xử lý tối đa một job. Không đặt endpoint thì API không đăng ký các đường dẫn tệp. `GET /ready` kiểm DB và kho khi bật.

## Hợp đồng

[Xem OpenAPI sinh riêng cho Documents](openapi-documents.json). Schema hiện được cập nhật theo M5, có 22 đường dẫn khi bật lưu tệp và Thành viên. Cookie, CSRF và điều kiện quyền được kiểm ở lớp ứng dụng, cần đọc cùng bảng dưới.

Mọi thao tác cần phiên IT đúng KB. Dùng header `X-CSRF-Token` cho ghi. Upload yêu cầu `Idempotency-Key` dạng Slug tối đa 96 ký tự. Multipart gồm đúng một `file` có tên đuôi .txt và MIME text/plain, một trường `metadata` dạng chuỗi JSON. Giới hạn file 6 MiB, toàn yêu cầu 7 MiB, UTF-8, 1 triệu ký tự, 3.000 đoạn. Không truyền tenant hoặc đường dẫn kho.

```json
{"title":"Đổi áo thêu","domain_id":"returns","kind":"policy","valid_from":"2026-12-01"}
```

| Thao tác trên host Documents | Hành vi |
|---|---|
| `POST /v1/kbs/{kb}/documents` | 202 gồm document_id, revision, job_id và state sau khi xác nhận byte cách ly và commit. Lặp cùng khóa và nội dung trả cùng job. Khác nội dung, tên file hoặc metadata trả 409 |
| `POST /v1/documents/{doc}/versions` | Thêm `base_revision` trong metadata, có thể thêm `reason` và `valid_to`. Hai lần sửa cùng revision chỉ một lần thắng |
| `GET /v1/jobs/{job}` | Trạng thái, thao tác, số lần thử và mã lỗi an toàn |
| `GET /v1/kbs/{kb}/documents` | Lọc q, domain, kind, format=txt, state, visibility=draft hoặc internal. Dùng cursor và limit. active_revision có thể khác revision mới nhất |
| `GET /v1/documents/{doc}/versions` | Lịch sử giảm dần. Q-017 bỏ nhóm đọc và trạng thái nháp suy từ nhóm. Ngày hiệu lực theo UTC+7, ngày cuối loại trừ |
| `GET /v1/documents/{doc}/versions/{rev}/preview` | Đoạn, vị trí Unicode đầu tính từ 0 và cuối loại trừ. Dùng cursor và limit |
| `GET /v1/documents/{doc}/versions/{rev}/file` | Kiểm hash, kiểm lại quyền, ghi dấu truy cập rồi trả byte gốc dạng attachment. Không phát URL kho |
| `DELETE /v1/documents/{doc}` | 202 với job dọn. Chặn truy cập ngay, cho theo dõi riêng job dọn |

Lỗi 401/403/404 cho phiên hoặc phạm vi truy cập, 413/415/422 cho đầu vào, 503 khi kho hoặc DB lỗi trước tiếp nhận. Sau 202 xem job. Luồng trạng thái `queued → running → ready`, lỗi tạm quay về queued tối đa ba lượt, lỗi cuối thành failed, thay bản hoặc xóa chuyển việc cũ sang superseded. Worker chạy liên tục đối soát tệp mồ côi quá 24 giờ trong không gian khóa do chính DB sinh. Theo dõi riêng job dọn thất bại.

Chạy thử trước với một KB giả và kiểm hash, quyền, thời gian chờ cùng lỗi. Nếu sai quyền, sai byte hoặc hồi quy 1.0 thì ngừng upload, dừng worker và khởi động lại Documents không có endpoint. Giữ DB và volume. Chưa chuyển dữ liệu thật, bật tùy chọn công bố hay thay thế API cũ.

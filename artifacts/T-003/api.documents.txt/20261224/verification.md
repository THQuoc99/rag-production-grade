# Kiểm chứng T-003 · api.documents.txt · 24/12/2026

Windows, Python 3.12, `.venv` theo `requirements-postgres.txt` và `extras/documents.txt` (`boto3 1.45.8`). Repo không có Git. Dùng dữ liệu giả, mật khẩu ngẫu nhiên và container thử cục bộ. Không lưu khóa, cookie, DSN hoặc log thô.

## Kết quả

| Lệnh hoặc phép thử | Quan sát |
|---|---|
| `python -m unittest discover -s tests -v` | 58 ca, 57 đạt, 1 bỏ qua (`test_postgres_policy_without_app_predicates` cần DSN PostgreSQL dùng một lần). Bao gồm 8/8 ca trong `tests/integration/test_txt.py` |
| `python -m scripts.check_repo` | Đạt: 54 lessons, local links, 15 API paths and authentication checked |
| `python -m scripts.check_txt` (với `TEST_OPENSSL`) | Thoát 0 sau 28s trên Docker `28.3.2` (PostgreSQL + MinIO Compose tạm `txt-1766d916ffe8`). Tự dọn container và network sau khi chạy |
| `python tools/vibe.py skills audit` | `OK · 19 skill đã khóa khớp nội dung` |
| `python tools/vibe.py check`, `intake`, `plan.py check` | Đạt kiểm bộ khung và cấu trúc 5 task |

## Thử HTTPS trên Uvicorn và MinIO

Xem chi tiết log phiên thử tại [https.txt](https.txt) và ảnh chụp [https.png](https.png).

| Thứ tự và yêu cầu | Kỳ vọng | Thực tế |
|---|---|---|
| Tắt kho (`DOCUMENTS_S3_ENDPOINT` trống) → `POST /v1/kbs/k02/documents` | 404 | 404 |
| `POST /v1/session` | 200 | 200 |
| `POST /v1/kbs/k02/documents` lần 1 và lặp cùng `Idempotency-Key` + payload | 202, 202 | 202, 202 |
| `POST /v1/kbs/k02/documents` cùng `Idempotency-Key`, khác payload | 409 | 409 |
| `GET /v1/jobs/{job}` | `ready` | `ready` |
| `GET /v1/documents/{id}/versions/1/preview` | 200, offset `[0,71)` | 200, `Quarantine empty`, `preview [0,71)` |
| `GET /v1/documents/{id}/versions/1/file` | 200, khớp byte gốc | 200, `original bytes matched`, `Overwrite rejected` |
| Tạo lại container `minio-1` giữ volume → `GET .../file` | 200, SHA-256 khớp | 200, `SHA-256 cc1dbd43e01161d9eaaa53e28d8f22bc278162f81614fc8842d07df11c989637` |
| Truy cập thiếu quyền / sau `DELETE /v1/session` | 403 / 401 | `Unsigned GET 403`, `DELETE /v1/session 204`, `GET .../file 401` |
| Tắt cấu hình kho → `POST /v1/kbs/k02/documents` | 404 | 404 (`Rollback check passed`) |

## Tự rà soát và giới hạn

- Đã đối chiếu [ADR-003](../../../../docs/decisions/ADR-003-txt.md), [txt-api.md](../../../../docs/txt-api.md) và [openapi-documents.json](../../../../docs/openapi-documents.json). API 1.0 giữ nguyên theo kiểm tra `check_repo` và `test_legacy_contract_during_documents_rollout`.
- Chưa có review độc lập hoặc CI từ xa. Chưa dùng dữ liệu thật hoặc triển khai MinIO cho môi trường sản xuất.

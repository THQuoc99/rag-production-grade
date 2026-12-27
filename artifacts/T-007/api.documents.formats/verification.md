# T-007 · Backend bốn định dạng · 25/12/2026

Trạng thái triển khai đã kiểm, chờ người dùng nghiệm thu. Không có Git trong D:/cun/rag-fastapi, không có commit/diff/untracked Git. Các thay đổi API Documents độc lập với API 1.0.

## Bằng chứng

| Lệnh | Kết quả thực tế |
|---|---|
| .venv/Scripts/python -B -X utf8 -m unittest discover -s tests -v | 82 ca, 81 đạt, 1 bỏ qua vì thiếu DSN PostgreSQL của ca RLS cũ. [Log](unittest.log) |
| .venv/Scripts/python -B -X utf8 -m scripts.check_documents | Đạt 9 nhóm qua Uvicorn HTTPS, PostgreSQL16/pgvector và MinIO thật, role API/worker không superuser hoặc bypass RLS. [Kết quả](check-documents.json) |
| web/node_modules/.bin/tsc --noEmit | Đạt |
| node --experimental-transform-types --test tests/*.test.mjs từ web | 7/7 đạt. Cần flag transform-types do TypeScript parameter property, npm test chưa có script |
| npm.cmd run build từ web | Đạt, sinh 10/10 trang |
| black --line-length 105 trên file Python tác động | Đạt |
| ruff --select F trên phạm vi mới | Đã sửa import thừa, tiếp tục kiểm cuối phiên |

## Phạm vi đã kiểm

- TXT/MD/DOCX/PDF qua upload → job → worker → ready → preview/source → byte gốc và MIME.
- PDF ảnh, mixed, mã hóa, hỏng, trang trắng vật lý; DOCX macro/path/zip bomb/merged table; UTF-8/BOM, MIME, 6MiB, số trang/ký tự và cấu trúc bảng/code.
- source_text[start:end] bằng body Unicode, header/đơn vị và từng hàng bảng giữ đúng mã MX17/MX71.
- 100 đoạn thay 3 tạo 3 vector mới và dùng lại 97; đổi title, heading 20/80 và thứ tự trang cập nhật đúng cache/locator.
- Revision lỗi giữ bản cũ, lịch tương lai và citation as_of, không fallback công khai, idempotency409, worker cũ không ghi chunk/cache sau xóa, cleanup nguồn/cache.
- PostgreSQL kiểm scope nguồn, membership/revoke/cross-tenant, public citation đúng trang; MinIO recreate vẫn giữ SHA-256 bốn bản gốc, anonymous GET403.
- Bắt và sửa thực tế lỗi RLS ghi metric, publication site context và ambiguous revision JOIN trên PostgreSQL. Bắt ca đỏ rồi xanh cho PDF table bỏ sót multiline và phạm vi Heading nhảy cấp.

## Tự rà và giới hạn

Đọc route upload/source/file/job, envelope, process boundary, OOXML/PDF inspection, vector cache, promote transaction, RLS và truy xuất/trích dẫn. Đây là tự rà, chưa có người review độc lập.

Không thêm dependency, skill hoặc model, không đổi lockfile, không di chuyển dữ liệu thật. Chưa migration DB thật, chưa CI từ xa, chưa kiểm tải hoặc dữ liệu doanh nghiệp. MinIO Community chỉ thử cô lập theo Q-007. Không có OCR hoặc chất lượng RAG sản phẩm. Bộ chia 900 ký tự và FeatureHash384 chưa thay cấu hình tokenizer thật trong SPEC. Parser process có giới hạn nhưng chưa là sandbox OS hay antivirus.

Hai lệnh web sai ban đầu là npm test (chưa khai báo) và node --test thiếu transform-types, đã dùng đúng lệnh và kiểm lại 7/7. Không giấu các lần lỗi này.

Mục tiêu tiếp theo theo đặc tả mới Q-020 lưu tại docs/document-intelligence/, không tự coi T-006/T-007 đã được nghiệm thu.

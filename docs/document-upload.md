# Backend upload tài liệu · M5

Áp dụng cho ứng dụng Documents riêng theo [ADR-001](decisions/ADR-001-api-compatibility.md). API 1.0 tiếp tục chạy trên địa chỉ và DB cũ. [T-007](tasks/T-007.md) bổ sung bốn định dạng theo Q-019. Quyền hiện hành theo Q-016/Q-017, thành viên không gian được đọc nội bộ và lịch sử, chỉ IT có quyền quản lý mới được upload, preview toàn bộ và tải file gốc. Công bố cho khách phải duyệt từng revision/site.

## Định dạng và giới hạn

| Tệp | MIME upload | Đọc và vị trí nguồn |
|---|---|---|
| TXT | text/plain | UTF-8, có hoặc không BOM, đoạn và khoảng dòng Unicode |
| Markdown | text/markdown, text/plain hoặc text/x-markdown | Tiêu đề ATX/Setext, đoạn, danh sách, code và bảng đơn giản theo hàng |
| DOCX | application/vnd.openxmlformats-officedocument.wordprocessingml.document | Đoạn/Heading và bảng đơn giản trong thân, bảng + hàng, không tạo số trang Word |
| PDF có chữ | application/pdf | Trang vật lý từ 1 và bảng đơn giản có cột xác định được |

Một file mỗi multipart, 6 MiB file, 7 MiB toàn yêu cầu, 300 trang PDF, 1.000.000 ký tự trích xuất, 3.000 đoạn. DOCX tối đa 1.000 ZIP entry và 32 MiB giải nén. Vượt giới hạn làm lỗi cả job. Không cắt phần vượt rồi báo ready.

PDF chứa ảnh bị từ chối với `ocr_required:page=N`, kể cả trang có cả ảnh và chữ. Đây là kiểm tra bảo thủ, ảnh logo cũng có thể cần xuất lại bản chỉ có chữ. Trang trắng chỉ được bỏ khi không có thao tác vẽ/chữ/ảnh. Tệp mã hóa, hỏng, nội dung hoạt động, bảng có cột mơ hồ, DOCX ô gộp/bảng lồng, hình, hộp chữ, công thức và tracked changes chưa chấp nhận sẽ lỗi. Không đọc URL ngoài hoặc thực thi code/macro. Phần footnote/header/footer Word không thuộc phạm vi thân tài liệu hỗ trợ.

Parser dùng tiến trình Python riêng, môi trường không mang DSN/khóa, chặn kết nối qua socket Python. Giới hạn 1 GiB bộ nhớ, 30 giây CPU và 40 giây thời gian thực, giữ lease trong khi đọc. Windows dùng Job Object, POSIX dùng rlimit. Đây chưa phải sandbox container/OS chống khai thác parser hoặc phần mềm chống mã độc. Khi triển khai hạ tầng cần áp dụng ranh giới OS riêng cho worker không tin cậy.

## Canonical và UI theo Master mới

T-008 có [registry/canonical snapshot](document-intelligence/API_CONTRACTS.md). T-012 bổ sung original/derived asset metadata và authorized source route; upload vẫn không nhận `.doc`, converter chỉ synthetic sandbox. API/worker không tự migrate DB; snapshot cũ không backfill.

Theo Master41, lượt Q-020 chốt Phase0 và task đầu tiên Phase1. OCR/VLM/DOC/ảnh/review đầy đủ là phase tiếp theo, không coi canonical not_started đã approved hoặc hệ thống production-ready.

## Bật trên DB Documents riêng

Đọc [cấu hình phiên](knowledge-api.md) và [cấu hình S3](txt-api.md). DB và hai bucket phải thuộc môi trường thử riêng, PostgreSQL có pgvector, các role documents_api/documents_worker không sở hữu bảng, không superuser hoặc bypass RLS. Khóa S3 được cấp từ môi trường, không ghi trong repo.

Chủ DB chạy migration cộng thêm với DOCUMENTS_DATABASE của owner, sau đó trả biến về DSN đúng role trước khi chạy API hoặc worker.

```powershell
.\.venv\Scripts\python.exe -m app.db.document_formats
.\.venv\Scripts\python.exe -m app.db.knowledge_membership
```

Migration formats gọi lại migration Documents/ingestion idempotently, tạo canonical sources/locators/reports/cache và `document_assets`. Không đọc/sửa DB API1, không backfill old revisions; owner mới chạy staging.

Chạy API với DOCUMENTS_DATABASE của documents_api, cùng endpoint/profile/bucket S3 đã kiểm trong txt-api.md. Chạy worker trong tiến trình khác với DSN documents_worker.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.knowledge:create_app --factory --host 127.0.0.1 --port 8443 --ssl-certfile "$env:DOCUMENTS_TLS_CERT" --ssl-keyfile "$env:DOCUMENTS_TLS_KEY"
.\.venv\Scripts\python.exe -m app.ingest.txt_worker
```

Tên txt_worker được giữ để tương thích. Khi format_meta đã cài, nó chạy pipeline bốn định dạng. Khi chưa migration, TXT cũ vẫn chạy, định dạng khác trả 503 formats_migration_required. API không chạy migration lúc khởi động. /ready kiểm DB và S3 hiện có, không thay kiểm định môi trường triển khai.

## Hợp đồng và quan sát job

Upload POST /v1/kbs/{kb}/documents hoặc POST /v1/documents/{doc}/versions. Cookie phiên IT, X-CSRF-Token và Idempotency-Key bắt buộc. Multipart đúng hai trường file và metadata JSON. Tên file không được làm đường dẫn đối tượng.

```json
{"title":"Chính sách đổi trả","domain_id":"returns","kind":"guide","valid_from":"2026-12-01"}
```

Thêm phiên bản cần base_revision, có thể thêm reason và valid_to. Không gửi tenant hay object_key. Nhóm đọc cũ không quyết định quyền Documents.

| API | Kết quả bổ sung |
|---|---|
| GET /v1/jobs/{job} | state, attempts, error, error_info gồm code/pages/remediation; report gồm reader, format, source_count, chunk_count, new_vectors, reused_vectors khi ready |
| GET /v1/kbs/{kb}/documents?format=pdf | Lọc txt/md/pdf/docx, active_revision tách revision mới nhất đang xử lý |
| GET /v1/documents/{doc}/versions/{rev}/preview | Từng body có locator gồm source_id, trang/đoạn/bảng/hàng/dòng, section_path, start/end |
| GET /v1/documents/{doc}/versions/{rev}/sources/{source_id} | IT mở source_text canonical, kiểm source_text[start:end] == body; trả asset_id nếu canonical có |
| GET /v1/documents/{doc}/versions/{rev}/file | IT tải bản gốc bất biến sau khi kiểm quyền/hash và ghi audit. |
| GET /v1/documents/{doc}/versions/{rev}/assets/{asset_id}/file | IT mở asset gốc/dẫn xuất được canonical khai báo; kiểm lại version/profile/scope/hash. |
| POST /v1/search | Thành viên đọc đúng khoảng hiệu lực, nhận locator; as_of chọn ngày nội bộ trong quyền hiện tại |
| GET /v1/citations/{chunk_id}?as_of=2027-01-01 | Mở đúng revision ở ngày đã chọn, thu hồi/xóa vẫn chặn |
| API public chat/citation | Chỉ revision/site đã duyệt và còn hiệu lực; locator tên trang/mục, không có endpoint nguồn thô hoặc file gốc cho khách |

202 chỉ được trả sau khi tệp quarantine được xác minh và job commit. Gửi lại cùng khóa/nội dung trả cùng job, khác byte/tên/metadata trả 409. Lỗi envelope trả 413/415/422 trước tiếp nhận, lỗi parser sau 202 nằm trong job. Lỗi tạm thử tối đa ba lượt, lỗi định dạng kết thúc ngay. Tệp quarantine lỗi được dọn, sweeper chỉ dọn khóa do DB/profile hiện tại sinh sau 24 giờ.

Revision mới không thay byte cũ. Trong lúc queued/running/failed, bản cũ còn hợp lệ vẫn được dùng. Khi ready, đóng khoảng cũ và gắn bản mới nguyên tử. Khoảng [valid_from,valid_to), ngày nghiệp vụ UTC+7, lịch tương lai xung đột làm failed. Bản thay thế chưa duyệt công khai không làm khách quay lại bản cũ. Worker mất lease hoặc tài liệu đã xóa không được ghi chunk/cache hoặc hồi sinh nguồn.

## Chia đoạn và tái sử dụng

Bản đọc documents-structure-v1 giữ nguồn Unicode trước normalize, parent theo đường dẫn mục và địa chỉ riêng từng revision. Bảng lưu hàng kèm header/đơn vị. Bảng/code quá dài làm structural_block_limit thay vì cắt mất cấu trúc. Tiêu đề ngang cấp đóng phạm vi trước, kể cả nhảy cấp Heading.

Pipeline hiện dùng structure-900-v1, 900 ký tự, không overlap và FeatureHash 384 chiều hiện có. Cache gồm tenant/KB/document/profile/hash của đầu vào thực, bao gồm title, đường dẫn mục và body. Đổi 3 trong 100 đầu vào cùng profile tạo 3 vector, dùng lại 97. Đổi tiêu đề/ngữ cảnh làm tính lại phần bị ảnh hưởng. Đổi thứ tự trang vẫn lập locator mới dù dùng lại vector.

Cấu hình này chưa phải HybridChunker/384 token theo tokenizer BGE hoặc chất lượng RAG sản phẩm. Docling và model/tokenizer mới chưa được cài. Phần đó thuộc M6, xem [ADR-004](decisions/ADR-004-document-readers.md). Không dùng kết quả kiểm chức năng để khẳng định Recall/MRR hay độ chính xác trả lời.

## Kiểm chứng và hoàn tác

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -X utf8 -m scripts.check_documents
.\.venv\Scripts\python.exe -B -X utf8 -m scripts.check_repo
```

check_documents dùng Compose đã có, PostgreSQL/pgvector tạm, MinIO Community chỉ dữ liệu giả theo Q-007, HTTPS loopback và role bị giới hạn. Mỗi lần tạo dự án txt-<id>, dừng container khi xong và giữ volume synthetic objects. Không dùng khóa hoặc dữ liệu thật. Có thể đặt TEST_OPENSSL nếu chưa có openssl trên PATH.

[Bằng chứng T-007](../artifacts/T-007/api.documents.formats/verification.md) ghi lệnh và giới hạn thực. Khi cần dừng tiếp nhận, dừng API Documents/worker, giữ DB và volume, điều tra trước khi tiếp tục. Không xóa bảng/cột để quay lui. Trước rollback mã cần kiểm phiên bản cũ có chấp nhận schema mới và chặn nhận binary nếu chỉ chạy worker TXT. API 1.0 có địa chỉ/DB riêng.

T-009 theo Q-022 bổ sung [Markdown AST và bảng mã TXT](native-text.md): migration native_text cộng thêm, capabilities và UI chọn encoding; original/revision cũ giữ nguyên. DI-02 còn phần DOC chưa triển khai.


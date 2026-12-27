# Document Intelligence · Architecture audit

25/12/2026 · Q-020 · Phase 0. Nguồn đích [MASTER_SPEC](MASTER_SPEC.md), mục 41 yêu cầu audit và task độc lập đầu tiên, không triển khai toàn bộ phase trong một execution. Bảo toàn API 1.0 theo Q-001 và năm vai trò theo Q-016/Q-017.

## Hiện trạng có bằng chứng

| Thành phần | Phân loại | Bằng chứng và hướng |
|---|---|---|
| app.main, DB API1, OpenAPI cũ | KEEP | Địa chỉ/DB riêng, suite hồi quy hiện có; không trỏ UI mới vào API cũ |
| app.knowledge, knowledge_access/membership | REUSE | Cookie HTTPS, CSRF, IT/tenant/KB, revoke. Không tạo auth hoặc role khác |
| ObjectStore/boto3/MinIO | REUSE | 9 nhóm PostgreSQL/S3 T-007, SHA byte nguyên gốc và recreate volume |
| jobs, TxtWorker lease/retry/purge | REUSE | SQL durable queue cùng transaction đã là cơ chế dispatch bền vững, không thêm Celery/Redis |
| document_formats, parser_process | REFACTOR | Bốn native reader có giới hạn; cần processor registry và canonical contract |
| document_pipeline, sources/evidence/cache | REUSE | Promote nguyên tử, vị trí Unicode và reuse97/100; chưa human review |
| FeatureHash384, lexical+cosine | KEEP tạm | Mốc chức năng; chưa model/tokenizer và BM25/reranking sản phẩm |
| UI Next15.5.31/React19 hiện có | REUSE | Design system hiện tại, IT upload/jobs/preview; thêm dữ liệu thực từ API |
| OCR/VLM/layout/ảnh/DOC/Markdown AST | ADD theo phase | Chưa có runtime, model hoặc converter, không khai báo đã hỗ trợ |
| Human Review/correction/approval | ADD P0 trước rollout DI | Chưa có canonical content revision/quality issues/review queue hoặc approval durable |
| Destructive migration hoặc rewrite | Không chọn | Chỉ schema cộng thêm, không migrate dữ liệu thật |

## Phần cứng đã đo

Ryzen7 5800H, 8 lõi/16 luồng. Windows chỉ thấy 6.29GB RAM, còn khoảng 0.8GB tại audit. GPU RTX3050Ti4GiB, khoảng3977MiB trống, driver546.30, cùng AMD Radeon tích hợp. Ổ D còn9.12GB. Không thấy LibreOffice/tesseract trong PATH. Docker Desktop có PostgreSQL16/pgvector và MinIO image thử đã ghim.

Không tải model lớn vào môi trường này. OCR/VLM cần lựa chọn bản/model, giấy phép, dung lượng, serving compatibility và benchmark theo phần cứng thực, không suy từ tên GPU là chạy đạt. Chưa có dữ liệu doanh nghiệp ẩn danh hoặc ngưỡng chất lượng được duyệt.

## Dependency audit và P9/P17

Pydantic2.13.4 MIT, FastAPI0.141.1 MIT, pypdf6.21.4 BSD-3-Clause, python-docx1.2.0 MIT, boto3 1.45.8 Apache2 và psycopg3.3.11 LGPL3. Metadata cài đặt là căn cứ phiên bản, không coi là quét CVE. Không có PyMuPDF/Docling/PaddleOCR/torch/transformers/markdown-it-py/charset-normalizer/Pillow trong .venv. Không nâng cấp hoặc cài mới.

Registry PyPI và [LICENSE Pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE) đã được kiểm, chọn schema framework sẵn có. Không tự viết framework validation khác. [ADR-004](../decisions/ADR-004-document-readers.md) ghi lựa chọn parser. Skill audit19/19, giữ lockfile. Chưa có dependency vulnerability scan riêng, không khẳng định không có lỗ hổng.

## Đích và ranh giới

```mermaid
flowchart TD
 U[IT upload] --> Q[Quarantine và job SQL]
 Q --> P[Registry native và OCR/VLM theo phase]
 P --> C[Canonical machine revision]
 C --> V[Quality và review policy]
 V --> H[Human correction và approval theo revision]
 H --> A[Approved canonical revision]
 A --> I[Chunk, embedding, staging index]
 I --> R[Activate nguyên tử]
 R --> S[Retrieval theo quyền hiện hành]
 S --> F[Source citation có kiểm quyền]
```

Các bước quality/review/OCR trong sơ đồ là đích, chưa phải capability hiện có. T-008 chỉ chuẩn hóa, lưu canonical machine extraction và đưa vào UI xem thật. Không gọi canonical machine extraction là đã được human approval. Pipeline cũ còn nguyên hành vi đã kiểm T-007, chỉ chạy trong môi trường thử trong lượt này. Không phát hành Document Intelligence cho production trước khi các gate P0/phase3,5 hoàn tất.

## Module và dữ liệu

Processors chỉ trích và chuẩn hóa, không được chạm DB/index. Schema canonical Pydantic nằm app/ingest. Worker gắn tenant/KB/document/revision/hash từ job đã xác thực. Bảng canonical_documents lưu immutable machine artifact theo revision, FK tới doc_versions, cascade khi purge. RLS đọc dựa doc_versions, API route kiểm manage độc lập. Canonical không thay original byte.

Queue, source_units, chunk_evidence, vector_reuse, publications, membership giữ nguyên. Quality issues/correction/approved revision sẽ thêm sau khi contract review được kiểm, không tạo bảng rỗng cho mọi entity của SPEC.

## Migration và rollback

T-008 migration do owner chạy riêng trên DB Documents, trước API/worker mới. Không tự backfill/reparse dữ liệu cũ. Revision cũ chưa có canonical trả404 rõ ràng, không giả tạo snapshot. Worker cũ không ghi canonical, còn đọc/search bản cũ như trước. Rollback mã giữ bảng và byte nguyên vẹn; không drop cột/bảng. Kiểm schema allow-list để mã cũ nhận DB có bảng mới trước khi quay lui. Dừng nhận upload khi worker/API không cùng capability.

Chưa có production deployment, destructive migration, di chuyển S3 hoặc chạy migration dữ liệu thật. Rollout tương lai cần approval riêng.

T-009 theo Q-022 thêm owner migration native_text metadata, Markdown AST và TXT đa bảng mã trong pipeline hiện có. Canonical envelope1.0 mở rộng trường/enum, consumer strict cũ không bảo đảm đọc được; giữ bộ đọc mới khi rollback, không drop hoặc backfill. [Hợp đồng](../native-text.md), [ADR-006](../decisions/ADR-006-native-text.md). UI chọn encoding theo capability, nguồn chỉ là text. Không thay machine snapshot thành approved layer.


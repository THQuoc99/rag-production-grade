# SPEC làm việc · đối chiếu repo với RAG Documents v2

**T-015/Q-038 · 28/12:** Người dùng cho Gemini Embedding fake trial, giữ embedding cũ. Đã có profile token-aware riêng trên approved canonical, parent/source refs, schema strict, cache/model isolation và active SQL pointer/reindex có kiểm quyền. Chưa hoàn tất verify/production; xem [ADR-015](decisions/ADR-015-approved-token-index.md), [audit](document-intelligence/T-015-verification.md). Quyền mới cho T-015 đi độc lập theo contract hiện hành, không đóng upstream/Master hoặc gửi dữ liệu doanh nghiệp thật.

**28/12 · T-014:** Người dùng duyệt chart có đáp án và một luồng ảnh→VLM→review, chưa T-015. Lát cắt dev chỉ PNG/JPEG một frame, tenant allowlist, giữ OCR, nguồn/hash/model và bắt người review trước index; không tự bật gọi API ngoài trên dữ liệu doanh nghiệp. [Bằng chứng hiện hành](document-intelligence/T-014-image-review.md).

**Q-037 · 28/12:** Gemini hỗ trợ danh sách key dự phòng khi lỗi xác thực, giới hạn một lần/key/lượt; không chuyển theo quota/safety/network. Giữ local và single-key tương thích. [Hợp đồng](document-intelligence/gemini-vision-trial.md).

**Checkpoint hybrid-v4 · 26/12/2026:** T-013 đã sửa late filled-paint che text trong luồng hybrid dev; targeted30/30 actual VI OCR/review/index/citation và preview trắng, không canary. Chỉ fallback bảo thủ, không geometry proof; default native chưa được guard. [Evidence](../artifacts/T-013/pdf-occlusion/verification.md). Q-030 giữ chốt; Q-029 đang chờ quyết định, không tải runtime VLM. Các checkpoint sau giữ lịch sử tại thời điểm ghi.

**Checkpoint Q-030 · 26/12/2026**

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.

Các checkpoint bên dưới giữ lịch sử tại thời điểm ghi; trạng thái hiện tại theo mục này.

Checkpoint26/12 T-013: Q-026 đã cài/kiểm; ảnh và PDF hybrid→canonical/source→quality/mandatory review→approved-index→citation và UI source/upload đã kiểm ở dev opt-in. Mặc định không bật production. [Bằng chứng](../artifacts/T-013/image-workflow/verification.md). Model hiện tại thiếu bảng ký tự Việt, Q-030/ADR-013 cần quyết định mới; Q-029/ADR-012 chuẩn bị VLM. T-013/Master chưa hoàn tất, không coi cài engine hoặc số test là nghiệm thu accuracy. Giữ Q-025 local.

T-012 native hiện dùng DOCX reader v6/OMML v2, bảo toàn cấu trúc/field cache/ký tự gạch nối và gắn header/footer với section reference/inheritance. Nội dung revision/compatibility/glyph chưa chắc chắn bị chặn trước index. [Hợp đồng](decisions/ADR-010-native-structure.md). Đây chưa là hoàn tất DOC/DOCX/formula/visual. Q-027 Office XSL tùy chọn vẫn chờ; không tự cài runtime ngoài nhóm đã duyệt.

[Q-001](questions.md) xác nhận đích sản phẩm và cách chuyển đổi. Người dùng đã duyệt [kế hoạch 0.2](roadmap.md) và giao T-001 theo Q-002, T-002 theo Q-005 và T-003 theo Q-006.

| Trường | Giá trị |
|---|---|
| Phiên bản SPEC | Nguồn 2.0 · bản đối chiếu 0.13 |
| Tài liệu hoặc ý tưởng gốc | [RAG Documents v2](RAG_Documents_v2_SPEC.md), ngày 24/12/2026 |
| Trạng thái phạm vi | ĐÃ CHỐT |
| Căn cứ xác nhận | Q-001: người dùng xác nhận chuyển dần trong repo này và giữ API 1.0; Q-002 xác nhận kế hoạch 0.2 |
| Người phụ trách | Chưa xác định |
| Mốc cập nhật | 25/12/2026 |

[Q-013](questions.md) giữ SPEC 2.0 và Next.js. Dùng giao diện hiện có làm chuẩn chức năng M4, bỏ yêu cầu giống bản PDF. Kiểm hành trình IT, Admin, nhân viên và khách, phân biệt dữ liệu minh họa với phiên thật. Không thay API hoặc triển khai thật.

Q-014 chốt Không gian (KB) → Chủ đề (domain) → Tài liệu. Giữ ID kỹ thuật. Mỗi không gian giới hạn quyền riêng, chức danh và quyền dashboard không tự cấp quyền đọc. UI hiển thị quyền tài khoản tại /spaces. Q-015 bổ sung API/UI Thành viên. Q-016 hợp nhất vào Quản trị IT doanh nghiệp, giữ đúng năm vai trò. Ban điều hành là không gian. Admin vận hành không có /spaces.

Q-017 thay phân quyền theo nhóm tài liệu bằng tư cách thành viên không gian. Thành viên có chat và lịch sử cơ bản, chỉ Quản lý tài liệu là quyền bổ sung. Tài liệu nội bộ không còn trạng thái draft suy từ nhóm rỗng. Khách vẫn cần công bố riêng từng phiên bản.

Q-018 bổ sung biểu đồ hai đường theo ngày cho khách và nhân viên từ dữ liệu overview.daily. Tải tài liệu mới cho phép chọn không gian có quyền quản lý cùng chủ đề tương ứng.

Q-019 giao M5 qua T-007, backend TXT/MD/DOCX/PDF có chữ, parser giới hạn tài nguyên, nguồn và cache có phạm vi. Giữ API 1.0 và quyền Q-017. [Hướng dẫn](document-upload.md) và [ADR-004](decisions/ADR-004-document-readers.md) ghi giới hạn bộ đọc, bộ chia 900 ký tự và model baseline. Docling/HybridChunker/tokenizer thật và chất lượng RAG chưa được nghiệm thu M6.

Q-020 bổ sung [Master Document Intelligence](document-intelligence/MASTER_SPEC.md) làm đích mở rộng. [Kế hoạch theo phase](document-intelligence/IMPLEMENTATION_PLAN.md) giữ API1, role và design system hiện có. Mục41 chốt audit và task độc lập đầu tiên T-008 trong lượt này, UI thật và bàn giao/shutdown. Chưa tuyên bố hoàn tất toàn bộ phase hoặc production-ready.

Q-024 giao lập kế hoạch và triển khai hoàn chỉnh phần còn lại của Master: [T-010–T-018](document-intelligence/REMAINING_PLAN.md), [truy vết từng mục](document-intelligence/REQUIREMENTS.md). Giữ đầy đủ phạm vi bắt buộc, không coi nhận thêm đuôi file là hoàn tất. Q-025 chốt chạy local trên máy hiện tại, tối ưu native/region-first/lazyload/cache/bounded concurrency; không externalAI, deploy/destructive migration/shutdown hoặc tự cài tất cả candidate.

## 1. Vấn đề và kết quả

- Người dùng: IT quản lý tài liệu, nhân viên hỏi trong quyền nội bộ, khách hỏi công khai, Admin theo dõi vận hành; xem mục 1–2 của SPEC gốc.
- Luồng đầu: IT tải TXT → worker lập chỉ mục → nhân viên tìm → IT công bố → khách hỏi có nguồn → IT thu hồi → Admin xem thống kê.
- Nghiệm thu mục tiêu: T01–T24 trong mục 10 SPEC gốc. Đã kiểm một phần qua T-002 đến T-006, chưa kết luận toàn bộ ma trận.
- Chưa thuộc checkpoint DI-01: OCR/VLM/review đầy đủ là phase sau của Master mới. Excel/CSV/HTML/PPTX là hướng mở rộng, GraphRAG/bộ nhớ nhiều lượt/vai trò tùy chỉnh chưa giao trong lượt này.

## 2. Yêu cầu có thể kiểm chứng

| ID | Nguồn hoặc mã Q | Vai trò | Hành vi và quy tắc | Ưu tiên | Tiêu chí nghiệm thu |
|---|---|---|---|---|---|
| REQ-001 | SPEC 2.0 mục 2, 5, 10 | Khách/nhân viên | Chỉ truy xuất tài liệu đúng quyền và bản đã duyệt | P0 | AC-001 |
| REQ-002 | SPEC 2.0 mục 3–4, 10 | IT | Lưu file gốc, nạp và thay revision an toàn | P0 | AC-002 |
| REQ-003 | SPEC 2.0 mục 2, 8, 10 | Admin | Thấy số liệu thật, phân biệt chưa đo | P1 | AC-003 |
| REQ-004 | Q-001 · trả lời người dùng | Client hiện có | Giữ API 1.0 đến khi có tiêu chí thay thế được duyệt | P0 | AC-004 |

| Tiêu chí | Với điều kiện | Khi | Kết quả phải thấy | Trường hợp biên hoặc lỗi | Test hoặc feature ID |
|---|---|---|---|---|---|
| AC-001 | Hai tenant, khách và nhân viên | Hỏi, công bố rồi thu hồi | Không lộ bản nội bộ hoặc bản đã thu hồi | T09, T15, T16 | T-002, T-004 và `web.nextjs.ui` |
| AC-002 | TXT/MD/DOCX/PDF có chữ và file gốc | Nạp, lặp, đổi revision/ngày hiệu lực, khởi động lại | Job idempotent, nguồn Unicode đúng vị trí, hash nguyên vẹn, giữ bản tốt khi lỗi | T01–T08, T10, T17–T20 | T-007 · test_document_formats và check_documents · nghiệm thu checkpoint Q-034; DI/production còn mở |
| AC-003 | Có lượt hỏi và lần đánh giá | Lọc dashboard | Chỉ số đúng tenant, thiếu dữ liệu hiện “Chưa đo” | T24 | T-005, T-006 kiểm số liệu và trạng thái chưa đo |
| AC-004 | Client API 1.0 hiện có | Chuyển dần sang SPEC 2.0 | Hợp đồng cũ được kiểm hồi quy; mọi khác biệt có phương án tương thích và điểm dừng | Đường dẫn trùng nhưng quyền/schema khác không tự ghi đè | T-001 và kiểm hồi quy xuyên các task |

## 3. Dữ liệu, quyền và giao tiếp

- Đích SPEC: tenant, KB, domain, document, revision, chunk, job, quyền và trạng thái công bố; PostgreSQL/pgvector cùng MinIO lưu byte gốc.
- Hiện trạng code: tenant, collection, document revision, API key và ACL trong `app/db/`; SQLite mặc định, PostgreSQL tùy chọn. T-002 thêm KB/domain/site trong DB Documents riêng. T-003 dùng MinIO thử riêng theo Q-007.
- API hiện tại `/v1` trong `app/api/`, OpenAPI lưu ở `docs/openapi.json`; Next.js trong `web/` dùng proxy riêng tới Documents. SPEC 2.0 mục 7 là hợp đồng đích riêng. Đã thử phần phiên, KB và domain theo [ADR-002](decisions/ADR-002-knowledge-access.md).
- Dữ liệu nội bộ không gửi ra provider ngoài khi chưa có chính sách; SPEC 2.0 mục 5 và 9.

## 4. Ràng buộc và cách kiểm

| Ràng buộc | Mục tiêu đã chốt hoặc giả thuyết | Cách đo | Nguồn |
|---|---|---|---|
| Stack, nền tảng và môi trường | Hiện có Python 3.12, FastAPI, SQLite/PG; Next.js, MinIO cho môi trường thử | Test và Compose thử | `pyproject.toml`, `compose.yaml`, SPEC mục 9 |
| Quy mô, độ trễ và độ tin cậy | Quy mô chưa chốt | Đo theo bậc tải | SPEC mục 8 |
| Quyền riêng tư và bảo mật | Cách ly tenant/KB và công bố từng revision | T09, T15, T16 | SPEC mục 2, 5, 10 |
| Nhân lực, thời hạn và ngân sách | Chưa xác định | Cần xác nhận trước kế hoạch thực thi | SPEC mục 12 |

## 5. Việc cần quyết định

- Q-001 đã CHỐT: SPEC 2.0 là đích, chuyển dần trong repo hiện có và giữ API 1.0 đến khi có tiêu chí thay thế. Người dùng xác nhận trong chat ngày 24/12/2026.
- Q-002 đã chốt phạm vi tài liệu T-001. [Ma trận tương thích](api-compatibility.md) ghi các hành vi cần bảo toàn.
- Q-008–Q-010 đã nghiệm thu M2–M3. Q-011–Q-013 giao M4. Xem [phiếu giao diện](tasks/T-006.md).
- Q-001 thay cách thực hiện quyết định 2A “kho mã mới” trong SPEC gốc. Giữ tài liệu gốc để truy vết; không tự đổi prefix API sang `/v2` vì số SPEC là 2.0.
- Q-003 đã duyệt phương án A của [ADR-001](decisions/ADR-001-api-compatibility.md). Hai API dùng địa chỉ gốc riêng và giữ `/v1` trong cùng repo. Chưa quyết định ngừng API 1.0.

Sau khi chốt phạm vi, đối chiếu REQ và AC với [kế hoạch](roadmap.md) hoặc từng [task](backlog.md). Yêu cầu thay đổi dùng P25.

## 6. Lịch sử

| Phiên bản | Nguồn xác nhận | Thay đổi | Yêu cầu, test và quyết định bị ảnh hưởng |
|---|---|---|---|
| 0.1 | SPEC 2.0 và khảo sát repo ngày 24/12/2026 | Lập bảng đối chiếu, chờ Q-001 | REQ-001–003, AC-001–003 |
| 0.2 | Trả lời Q-001 của người dùng ngày 24/12/2026 | Chốt đích và chuyển dần, giữ API 1.0; kế hoạch còn nháp | REQ-004, AC-004; T-001–T-005 |
| 0.2 · bàn giao | Q-002 ngày 24/12/2026 | Duyệt kế hoạch. Đã lập ma trận và ADR, chờ Q-003 | REQ-004 / AC-004 · T-001 |
| 0.2 · nghiệm thu | Q-003 ngày 24/12/2026 | Người dùng duyệt phương án A, hoàn tất tài liệu T-001 | REQ-004 / AC-004 · ADR-001 |
| 0.2 · T-002 | Q-005 ngày 24/12/2026 | Đã thử quyền trên DB riêng, chờ duyệt | REQ-001, REQ-004 · ADR-002 |
| 0.2 · T-003 | Q-006, Q-007 ngày 24/12/2026 | Nghiệm thu T-002. Giao T-003, dùng boto3 và MinIO Community trong Docker thử | REQ-002, REQ-004 · ADR-003 |
| 0.3 · M4 | Q-011–Q-013 ngày 24/12/2026 | Dùng UI hiện có, kiểm theo vai trò và ngừng so mẫu PDF | REQ-001–003, AC-001–003 · T-006 |
| 0.9 · M5 | Q-019 ngày 25/12/2026 | Backend upload bốn định dạng, nguồn, lịch và cache; giữ quyền Q-017 | REQ-001/002/004, AC-001/002/004 · T-007, ADR-004 |
| 0.10 · DI-01 | Q-020 ngày25/12/2026 | Master theo phase, audit/canonical/UI và checkpoint/shutdown theo mục41 | T-008, ADR-005, API1 giữ nguyên |
| 0.11 · DI-02 một phần | Q-021/Q-022 ngày25/12/2026 | Duyệt T-009, skill UI và đúng ba dependency parser; giữ API1 và snapshot cũ | T-009, ADR-006, AC-002/004 |
| 0.11 · nghiệm thu T-009 | Q-023 ngày25/12/2026 | Người dùng duyệt kết quả sau khi làm rõ các định dạng/giới hạn; DOC/OCR/ảnh và production chưa được nghiệm thu | T-009 Hoàn tất; không mở rộng REQ/AC |

T-009 đã được nghiệm thu theo Q-023: Markdown AST và TXT UTF-8/UTF-16/Windows-1258, triển khai theo Q-021/Q-022 và ADR-006. TXT chọn encoding rõ khi không có BOM; nguồn mới NFC/LF, original bytes giữ nguyên, revision cũ không backfill. UI đọc capabilities và chỉ hiển thị văn bản đã escape. Phần DOC cần converter/sandbox riêng; DI-02 chưa hoàn tất khi chỉ có Markdown/TXT.



# Cập nhật phạm vi VLM · 28/12/2026

Theo yêu cầu người dùng: hỗ trợ cả local và API ngoài, ưu tiên thử Gemini. Giữ API 1.0, OCR riêng và bắt buộc người kiểm chứng mô tả trước RAG. Quyết định mới mở rộng giới hạn chỉ local của Q-025 cho thử nghiệm; chưa cho phép gửi tự động dữ liệu doanh nghiệp. [Hợp đồng thử và giới hạn triển khai](document-intelligence/gemini-vision-trial.md). Các checkpoint bên dưới giữ làm lịch sử.


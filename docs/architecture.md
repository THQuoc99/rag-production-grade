# Kiến trúc và lệnh của sản phẩm

**T-013 PDF hybrid-v9 · 27/12/2026:** `pdf_text_trust.py` gắn near-white DeviceGray/RGB/CMYK text là nguồn không tin cậy ở dev opt-in, renderer/OCR quyết định nguồn; reader v9 tách cache. Default native/API1 giữ hợp đồng cũ. [Bằng chứng](../artifacts/T-013/pdf-near-white/verification.md). Heuristic màu không là redaction hoặc production gate.

**T-012 DOCX web view · 27/12/2026:** Guard từ chối `w:webHidden` bật trong content/style đang dùng do khác biệt nguồn giữa web/paginated view. Reader native v9/pictures v5 tách cache; snapshot cũ giữ nguyên, chỉ reprocess/review theo chính sách riêng. [Bằng chứng](../artifacts/T-012/docx-web-hidden/verification.md). Không là Word render/production clearance.

**T-012 DOCX hidden text · 27/12/2026:** `docx_guards.py` kiểm `w:vanish` trong content, defaults và style được tham chiếu/kế thừa; reader native v8/pictures v4 tách cache trước canonical. Style ẩn không dùng không làm hỏng tài liệu hợp lệ. [Bằng chứng](../artifacts/T-012/docx-hidden-text/verification.md). Snapshot cũ cần reprocess/review theo chính sách; chưa suy Word fidelity hay production.

**T-013 PDF hybrid-v8 · 27/12/2026:** parser child kiểm PDFium text bounds trên mọi trang chữ OCR opt-in trước khi giữ nguồn native; origin trong trang không đủ nếu glyph tràn visible box. Bounds quá giới hạn/không rõ chuyển rendered OCR, reader v8 tách cache. [RED/GREEN actual OCR/ASGI](../artifacts/T-013/pdf-edge/verification.md). Native API 1.0 không đổi; full Docker/corpus/production còn mở.

**T-012 DOCX guard · 27/12/2026:** `docx_guards.py` chặn `w:contentPart` chưa có projection trước canonical thay vì cho tài liệu có paragraph khác đi tiếp với nguồn thiếu. Reader native structure-v7 và pictures-v3 tách cache identity; snapshot cũ giữ nguyên và cần reprocess/review theo chính sách nếu bị ảnh hưởng. [Bằng chứng](../artifacts/T-012/docx-content-part/verification.md). Không thêm parser, dependency, migration hay mở DOC public.

**T-013 hybrid-v7 · 27/12/2026:** audit PDF giữ trạng thái clipping path `W`/`W*` qua `q`/`Q` và Form để không tin chữ pypdf trích dù raster PDFium không hiển thị. Reader v7 tách cache; test targeted36/36 gồm OCR thật trên ảnh nằm ngoài clip, ASGI review→approved search/citation và ca trắng không tải model. [Bằng chứng](../artifacts/T-013/pdf-crop/verification.md). Default API 1.0 native không đổi; Docker converter/full v7, corpus và production còn mở. Đoạn v6 bên dưới là lịch sử.

PDF development hybrid-v5 dùng `pdf_content.py`/`pdf_text_trust.py` trong bounded parser child để audit render mode/fill/graphics/optional content và paint chronology v4. `pdf_overlap.py` dùng object order/bounds PDFium có trần để phân biệt image/stroke chồng chữ với hình nằm riêng. Hybrid-v6 bổ sung kiểm chữ ngoài CropBox/MediaBox, fallback khi hai parser bất đồng, bỏ model load trên trang render trắng và phát hiện chữ vẽ trùng tọa độ pypdf; actual OCR/ASGI33/33 và backend không converter290/284đạt/6skip, full v6 với Q-028 converter còn chờ tài nguyên. Trang đáng ngờ dùng rendered OCR→canonical/review, không mask chữ bị che. Default native không chạy audit và vẫn có thể trích chữ bị che. [V5 full lịch sử](../artifacts/T-013/pdf-geometry/verification.md), [v6 partial](../artifacts/T-013/pdf-crop/verification.md).

Ghi đường dẫn và lệnh đã kiểm tra trên repo. Nếu chưa biết, ghi “chưa xác minh”. Thay các hàng mẫu bằng dữ liệu thật.

| Thành phần | Vị trí | Chịu trách nhiệm | Được gọi | Cấm phụ thuộc vào | Kiểm tra ranh giới |
|---|---|---|---|---|---|
| API | `app/main.py`, `app/api/` | HTTP, xác thực, điều phối | `/v1`, `/live`, `/ready` | Chưa có quy tắc cấm được kiểm riêng | `tests/integration/test_api.py` |
| Documents | `app/knowledge.py`, `app/db/knowledge*.py` | Phiên, KB, domain, site | Host riêng, `/v1`, `/live`, `/ready` | Không dùng DB hay Bearer 1.0 | `tests/integration/test_knowledge.py` |
| Web | `web/src/`, `web/next.config.mjs` | Next.js, điều hướng theo quyền và phiên | `/api/documents/v1/` qua proxy | Không trỏ vào API 1.0 hoặc tự dùng dữ liệu mẫu khi API lỗi | [Kiểm UI](../artifacts/T-006/web.nextjs.ui/enterprise/verification.md) |
| Dữ liệu | `app/db/`, `app/ingest/` | Revision, ACL, queue, worker | `Database`, `Session` | Chưa có quy tắc cấm được kiểm riêng | `tests/integration/test_worker.py` |
| RAG | `app/retrieval/`, `app/services/`, `app/providers/` | Tìm, xếp hạng, trả lời | `RAG` và provider ports | Không bỏ qua kiểm quyền | `tests/unit/`, `tests/integration/test_api.py` |

## Document Intelligence bổ sung Q-020

T-012 ảnh dev: `docx_structure.py` giữ vị trí segment/context và gọi `docx_images.py` cho ảnh nội bộ; decode/OCR/preview vẫn trong parser child. `services/document_sources.py` resolve canonical-declared asset đúng version/scope; API chỉ truyền block locator từ canonical, không nhận ZIP path. Original/derived object không sao chép ảnh ra kho khác. Profile picture v2 thêm crop/flip/góc xoay có budget, profile v1 vẫn đọc; default native v6/API1 giữ nguyên. Chưa mở production, chưa thay recognizer Q-026; Q-030 là quyền riêng.

[Audit và thiết kế hiện hành](document-intelligence/ARCHITECTURE.md), [plan](document-intelligence/IMPLEMENTATION_PLAN.md), [progress](document-intelligence/PROGRESS.md). T-007 hỗ trợ bốn native format; T-008 thêm registry/canonical snapshot và UI có nguồn/provenance. Original là bằng chứng bất biến, canonical machine không là approval. Không thêm DB/service/queue, không tự migration thật. Mã API1 không đổi. T-010/T-011 đã có quality/review gate và approved index; OCR/VLM và nghiệm thu production còn thiếu.

T-009 theo Q-022 bổ sung Markdown AST và TXT đa bảng mã, [hợp đồng/migration](native-text.md), giữ pipeline/quyền hiện có. Cài frontend-ui-engineering theo Q-021, audit20/20. Reader v2 tách cache; canonical mới mở rộng trường/enum, cần bộ đọc mới khi rollback. Chưa chạy migration dữ liệu thật.

Q-028/T-012 đã build image DOC sandbox pin; DOC giả chạy thật qua parser child, worker và review capture, kiểm original/derived hash và authorized source asset. Upload vẫn chỉ nhận TXT/MD/PDF/DOCX. DOC API tiếp tục bị từ chối cho tới T-017 tách executor khỏi API/parser trust domain. Docker daemon là ranh giới mạnh; main API1 OpenAPI giữ 15 paths.

DOCX reader v6 dùng `app/ingest/docx_sections.py` để giải header/footer reference kế thừa và cấu hình variant; `docx_structure.py` giữ bounded source locator và ordered native walk. Cấu hình bị tắt không phát text phục vụ. Không suy trang render, không tạo settings part hoặc fetch URL; canonical optional fields giữ khả năng đọc snapshot cũ. OMML v2 tiếp tục sở hữu visibility toàn subtree. [ADR-010](decisions/ADR-010-native-structure.md), [bằng chứng hiện hành](../artifacts/T-012/api.documents.docx/verification.md).

## Một luồng xuyên hệ thống

HTTP vào `app/api/` → quyền trong `app/api/deps.py` và `app/db/access.py` → `app/services/rag.py` → truy xuất ở `app/retrieval/` → phản hồi có nguồn. Đường nạp qua `app/api/documents.py`, `app/ingest/worker.py` và `app/db/`. SPEC 2.0 đòi thêm KB/domain/site, công bố từng revision, MinIO và web; Q-001 đã chốt chuyển dần; xem roadmap và T-001 về hợp đồng tương thích.

## Tương thích trong thời gian chuyển đổi

[Ma trận 1.0](api-compatibility.md) mô tả từng thao tác hiện có. [ADR-001](decisions/ADR-001-api-compatibility.md) đã được duyệt theo Q-003. Giữ địa chỉ cũ và tách địa chỉ cho hợp đồng mới, cả hai dùng `/v1`. [T-002](knowledge-api.md) thêm phiên, KB và domain trên DB riêng. Site chỉ được tra nội bộ.

Không thể dùng trực tiếp vai trò Admin cũ để cấp quyền IT hoặc coi tài liệu không nhóm là bản nháp trong chung bảng cũ. Trước khi dùng dữ liệu theo SPEC, phải kiểm quyền riêng cho KB và cô lập dữ liệu khỏi truy vấn cũ, kể cả connector, graph và đoạn trích. Kiểm cả thời điểm thay bản vì API cũ ẩn bản trước ngay lúc nhận cập nhật.

## Hợp đồng vận hành

| Việc | Lệnh đã kiểm tra | Điều kiện và kết quả mong đợi |
|---|---|---|
| Dựng môi trường | README: Python 3.12 và `requirements.txt` | Đã tạo `.venv` theo `requirements-postgres.txt` |
| Chạy app trong môi trường thử | README: `python -m app init`, rồi Uvicorn | API cũ thử qua ASGI. Documents qua Uvicorn HTTPS với DB tạm |
| Test ứng dụng | `python -m unittest discover -s tests -v` | T-009 full96ca95pass1skipDSN và lượt cuối19/19, DockerPG/S3 riêng12nhóm; xem Progress DI/bằng chứng T-009 |
| Kiểm repo | `python -m scripts.check_repo` | Đạt trên `.venv` |
| Verify bộ khung | `python tools/vibe.py check` | Tách khỏi kiểm ứng dụng |
| CI | `.github/workflows/checks.yml` | SQLite/Python 3.12–3.13 và PostgreSQL; chưa có kết quả CI tại máy |

**Đề xuất nối verify sau khi được giao sửa cấu hình.** Trong nhóm `test` của `vibe.json`, chạy lần lượt `{python} -m unittest discover -s tests -v`, `{python} -m app.evaluation.run` và `{python} -m scripts.check_repo` bằng các mảng đối số. CI hiện đã chạy ba lệnh này trong job SQLite. Giữ báo cáo đánh giá và job PostgreSQL riêng. Chỉ dùng verify làm bước kiểm chung khi các nhóm bắt buộc của GĐ 1 đã có lệnh thật và đã đối chiếu kết quả với CI.

## Thành phần rủi ro cao

| Vùng và chủ sở hữu | Dữ liệu và ranh giới tin cậy | Bất biến | Contract hoặc mô hình | Property test và chứng cứ | Cách phục hồi |
|---|---|---|---|---|---|
| Tenant/ACL và công bố; chủ sở hữu chưa xác định | Tài liệu nội bộ và kênh khách | Không lộ qua tìm, trích dẫn, log hoặc bản đã thu hồi | SPEC T09, T15, T16 | Đã thử API key, phiên và RLS theo kho | Cần kế hoạch tương thích và kiểm dữ liệu |

## Hiện trạng nếu là repo cũ

Thư mục này không có `.git`, nên không có SHA, diff Git hoặc PR để đối chiếu. README mô tả khung backend 1.0; SPEC 2.0 mô tả đích khác đáng kể. T-002 dùng DB riêng, xem [ADR-002](decisions/ADR-002-knowledge-access.md).

## Review có approval · T-011

Documents DB giữ thêm immutable content revisions/approvals/policies/audit, durable SQLreview_events và approved source/chunks với activepointer. Không sửa machine/source_units hoặc PK legacy. Retrieval/citation adapter của tenant enroll dùng pointer/policy hiện tại; publication pin đúng bản được duyệt. API1 vẫn dùng DB/factory riêng. [Contract/rollout](review-api.md) và [thiết kế](document-intelligence/REVIEW_DESIGN.md). Các tenant legacy chưa chuyển giữ luồng cũ, cần inventory/review trước rollout thật.

## Từ yêu cầu đến file

| REQ và AC | Quyết định hoặc mã Q | File hoặc module | Tạo, sửa, giữ hay hoãn | Lý do | Kiểm thử và bằng chứng |
|---|---|---|---|---|---|
| REQ-001/AC-001 | Q-005 | `app/knowledge.py`, `app/db/knowledge*.py` | Thêm riêng | Phiên và quyền theo kho | `tests/integration/test_knowledge.py`, `tests/integration/test_publications.py` và M4 |
| REQ-002/AC-002 | Q-001 | `app/ingest/`, `app/db/`, `compose.yaml` | T-003 và T-006 | MinIO đã thử riêng, web kiểm với kho trong bộ nhớ | T01, T07, T08, T20 |
| REQ-003/AC-003 | Q-010, Q-013 | `app/knowledge.py`, `web/src/app/admin/` | M3 và M4 | Overview và evaluations | T24, `tests/integration/test_admin.py` |
| REQ-004/AC-004 | Q-001 | `app/api/`, `app/core/types.py`, `docs/openapi.json`, `tests/` | Giữ hợp đồng cũ | T-001 đối chiếu thay đổi trước khi mở rộng | Kiểm hồi quy ở T-002 đến T-005 |

Đối chiếu [quy trình khởi tạo](../playbook/codebase-initialization.md). Đánh dấu riêng phần chưa chạy trên máy sạch, CI hoặc hạ tầng bên ngoài.

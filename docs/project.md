# Hồ sơ dự án · GĐ 0

**T-015/Q-038 · 28/12:** Gemini Embedding2 version2/countTokens/768chiều, chỉ fake trial được duyệt. Coexist FeatureHash384, không tự reindex dữ liệu cũ. [Kiến trúc/quyết định](decisions/ADR-015-approved-token-index.md), [hợp đồng](document-intelligence/CHUNKING.md), [bằng chứng](document-intelligence/T-015-verification.md). Đang kiểm chứng, chưa merge/deploy hoặc dữ liệu thật.

**28/12 · T-014:** Đã thử chart Gemini thật đúng3cặp nhãn/số; triển khai và kiểm luồng PNG/JPEG một frame→OCR giữ nguyên→VLM→canonical→UI review→approved index trong hạ tầng dev opt-in. Chưa bật dữ liệu thật hoặc chuyển T-015. [Bằng chứng và giới hạn](document-intelligence/T-014-image-review.md).

**Q-037 · 28/12:** Gemini thử nghiệm hỗ trợ danh sách key dự phòng khi lỗi xác thực, giữ local và cấu hình single-key cũ. Không chuyển theo quota/safety/network; chưa gọi Gemini thật hoặc tích hợp worker/UI. Xem [hợp đồng](document-intelligence/gemini-vision-trial.md).

**28/12 · Q-036:** Giữ VLM local và bổ sung API ngoài, ưu tiên Gemini cho thử nghiệm. Adapter/CLI chưa nối worker/UI, chưa gọi API thật; model/key cần cấu hình cục bộ. Không thêm dependency. [Phạm vi và đánh đổi](document-intelligence/gemini-vision-trial.md).

**Q-034 · 27/12/2026:** T-006 và T-007 đã được người dùng nghiệm thu checkpoint kỹ thuật; không suy production-ready hoặc deploy. Các mô tả “chờ duyệt” cũ bên dưới là lịch sử trước quyết định này.

**Checkpoint hybrid-v4 · 26/12/2026:** T-013 đã sửa late filled-paint che text trong luồng hybrid dev; targeted30/30 actual VI OCR/review/index/citation và preview trắng, không canary. Chỉ fallback bảo thủ, không geometry proof; default native chưa được guard. [Evidence](../artifacts/T-013/pdf-occlusion/verification.md). Q-030 giữ chốt; Q-029 đang chờ quyết định, không tải runtime VLM. Các checkpoint sau giữ lịch sử tại thời điểm ghi.

## Checkpoint Q-030 · 26/12/2026

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.

Các checkpoint bên dưới giữ lịch sử tại thời điểm ghi; trạng thái hiện tại theo mục này.

Hybrid-v3 cập nhật: T-013 sửa thêm alpha0/white/optional-OFF bên cạnh Tr; actual API→review→index/citation và native controls đạt21/21,0skip. [Bằng chứng](../artifacts/T-013/pdf-layer-quality/verification.md). Default native/API1 và nhóm model Q-026 giữ nguyên; Q-030/Q-029 vẫn chờ quyết định, toàn Master chưa hoàn tất.

Checkpoint26/12 mới: T-012 ảnh nhúng original/derived DOCX đã nối OCR/review/citation/viewer trong dev,16/16 targeted và Edge8nhóm; [bằng chứng](../artifacts/T-012/docx-pictures/verification.md). T-013 ảnh/PDF hybrid đã end-to-end dev nhưng thiếu alphabet Việt trong model Q-026. Q-030/ADR-013 đề xuất2file recognizer/dict7.70MiB; Q-029/ADR-012 là VLM riêng. Cả hai chưa duyệt/tải/chạy; không suy goal active là phê duyệt. Toàn Master vẫn chưa hoàn tất; mặc định native và API1 giữ nguyên.

Q-026 đã duyệt đúng 19 wheel/3 model OCR, chỉ phát triển/benchmark cô lập. Runtime cài trong .venv và model hash đã kiểm, T-013 đang làm; [evidence](../artifacts/T-013/runtime/verification.md). Smoke không chứng minh accuracy tiếng Việt hoặc production; Q-027 vẫn mở. Các ghi chú Q-026 pending ở checkpoint cũ dưới đây là lịch sử.

Checkpoint T-011 ngày25/12/2026: review/index gate và UI IT đã kiểm trên SQLite/HTTP/PostgreSQL/MinIO/Edge; [bằng chứng](../artifacts/T-011/api.documents.review/verification.md). Q-024 active, T-012 phần DOCX/native tiếp theo; Q-026 nhóm OCR local mới chờ duyệt trong ADR-008, chưa cài. Không suy checkpoint là production-ready.

Đây là bản tóm tắt của [SPEC](spec.md). Ghi quyết định và nguồn trong [sổ câu hỏi](questions.md). Kiểm tra thông tin đã có trước khi hỏi và kèm đề xuất cho từng câu.

| Trường | Giá trị |
|---|---|
| Tên sản phẩm | rag-fastapi |
| Bối cảnh | Repo có sẵn, chưa kiểm chứng đầy đủ lúc chạy |
| Người có quyền chốt phạm vi | Người dùng đã chốt hướng Q-001; chưa gán người nghiệm thu |
| Stack dự kiến hoặc đã chốt, ghi rõ trạng thái | Hiện có: Python 3.12, FastAPI, Pydantic v2, SQLite mặc định, PostgreSQL/pgvector qua Compose. Documents có tích hợp MinIO thử, Next.js App Router, TypeScript, React và Tailwind CSS trong `web/` |
| Ràng buộc chi phí, thời hạn, dữ liệu, thiết bị | Chưa xác định |
| Trạng thái | Kế hoạch 0.2 đã duyệt · T-001–T-005 đã nghiệm thu · [T-006](tasks/T-006.md) và [T-007](tasks/T-007.md) đã nghiệm thu checkpoint kỹ thuật Q-034; Master còn task mở. |

## Mục tiêu trong tối đa 5 câu

1. SPEC 2.0 nhắm đến IT quản lý tài liệu, nhân viên hỏi nội bộ, khách hỏi công khai và Admin theo dõi vận hành.
2. Repo giữ API 1.0, có ứng dụng Documents riêng và bảy đường dẫn web với năm vai trò. Xem [bằng chứng M4](../artifacts/T-006/web.nextjs.ui/enterprise/verification.md).
3. Luồng mẫu SPEC: IT nạp TXT, nhân viên tìm, khách chỉ xem sau công bố, IT thu hồi, Admin xem thống kê.
4. Ma trận T01–T24 đã có kiểm chức năng một phần, còn thiếu dataset/model/hạ tầng để nghiệm thu toàn bộ và production.
5. SPEC 2.0 hoãn OCR, Excel/CSV, GraphRAG, bộ nhớ nhiều lượt và quản lý vai trò tùy chỉnh.

## Phạm vi và tiêu chí nghiệm thu

| ID luồng | Ưu tiên | Với bối cảnh | Khi làm | Kết quả quan sát được | Trường hợp lỗi hoặc biên |
|---|---|---|---|---|---|
| F-01 | MVP đề xuất | IT được giao KB | Nạp TXT/MD/DOCX/PDF có chữ | Job và tài liệu có nguồn đúng trang/đoạn/hàng/dòng | Tệp hỏng không được công bố |
| F-02 | MVP đề xuất | Bản đã nạp, quyền phù hợp | Hỏi và công bố/gỡ | Khách chỉ thấy bản đã duyệt | Thu hồi khi đang hỏi không lộ nội dung |

## Trước khi thiết kế

- Dữ kiện và nguồn: `docs/RAG_Documents_v2_SPEC.md`, README, `pyproject.toml`, `app/`, `tests/`, `compose.yaml`.
- Quyết định Q-001 đã chốt: SPEC 2.0 là đích chuyển dần trong repo này; giữ API 1.0 đến khi tiêu chí thay thế được duyệt.
- Rủi ro cao: phân quyền tenant/KB, công bố tài liệu cho khách, thay revision và lưu file gốc. Chủ sở hữu chưa rõ.
- T-002 đã thử API riêng qua HTTPS, SQLite và PostgreSQL. Q-006 duyệt T-002 và giao T-003.

## M5 · Backend upload theo Q-019

T-007 mở rộng pipeline Documents, dùng thư viện đã cài. 81/82 ca backend đạt, một ca PG theo DSN bỏ qua; harness Docker riêng đạt 9 nhóm PostgreSQL RLS/S3, gồm bốn nguyên bản sau tạo lại MinIO. TypeScript, 7 ca web và build đạt. Chưa dùng Docling/model thật hoặc OCR; bộ chia 900 ký tự và FeatureHash384 là mốc chức năng. Xem [hướng dẫn](document-upload.md), [ADR-004](decisions/ADR-004-document-readers.md) và bằng chứng T-007. M6 chưa giao, T-006 chưa tự nghiệm thu. Chưa thay dữ liệu thật.

Q-020 mở rộng target sang Document Intelligence theo phase. Audit và tracking tại docs/document-intelligence, T-008 chuẩn hóa canonical source và UI. GPU4GiB, RAM hệ điều hành~6.29GB/free~0.8GB và diskD~9.12GB tại audit. Không tải OCR/VLM/model, cần chốt tài nguyên/dataset/license ở phase sau. Không triển khai thật.

Checkpoint Q-020/DI-01 đã kiểm88ca87pass1skip,10nhómPG/S3,7caweb và UI livePDF/DOCX desktop/mobile. T-008 Chờ duyệt, đọc docs/document-intelligence/PROGRESS.md để tiếp tục. Shutdown sau bàn giao theo quyền người dùng, chưa production-ready.

Ngày25/12/2026 Q-021/Q-022 đã chốt: cài frontend-ui-engineering đã đọc/hash và đúng ba gói parser ADR-006. T-008 hoàn tất checkpoint kỹ thuật, T-009 đã triển khai/kiểm chứng Markdown AST/TXT đa bảng mã/UI và được người dùng nghiệm thu theo Q-023. DOC/OCR/VLM chưa được triển khai. Trạng thái hiện tại ở docs/status.md; không lặp shutdown cũ.

Q-024 ngày25/12/2026 giao triển khai phần còn lại của Master theo kế hoạch T-010–T-018, không giới hạn ở DOC. Q-025 chốt xử lý trên máy hiện tại sau dọn disk. RAM/VRAM phải đo và chạy bounded; engine/model còn thẩm định. Mục tiêu đầy đủ active, chưa production-ready; không cần hỏi lại quyền viết code hoặc đích local.






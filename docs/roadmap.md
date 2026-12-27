# Lộ trình và các mốc bàn giao

**Q-034 · 27/12/2026:** Người dùng nghiệm thu checkpoint kỹ thuật M4/T-006 và M5/T-007. Trạng thái hiện hành hai mốc là Hoàn tất; các đoạn “chờ duyệt” cũ bên dưới là lịch sử. Master/T-012–018 và điều kiện production vẫn còn mở.

## Checkpoint Q-030 · 26/12/2026

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.

Các checkpoint bên dưới giữ lịch sử tại thời điểm ghi; trạng thái hiện tại theo mục này.

[Q-001](questions.md) xác nhận chuyển dần trong repo này. Giữ API 1.0 cho đến khi có tiêu chí thay thế. [SPEC 2.0](RAG_Documents_v2_SPEC.md) vẫn là nguồn sản phẩm, riêng quyết định 2A về kho mã mới được thay bởi Q-001.

| Thuộc tính | Giá trị |
|---|---|
| Phiên bản kế hoạch | 0.10 · Master Document Intelligence theo Q-020, kế hoạch gốc 0.2 · Người dùng duyệt ngày 24/12/2026 theo Q-002 |
| Bản đối chiếu | [SPEC làm việc](spec.md) và rag-fastapi 1.0.0 theo pyproject.toml. Không có Git SHA |
| Mục tiêu đợt đầu | Kiểm tra luồng TXT qua API với dữ liệu giả, từ nạp nội bộ đến công bố, thu hồi và xem số liệu |
| Phạm vi đã giao | M0 đến M5 đã nghiệm thu checkpoint kỹ thuật; T-006/T-007 theo Q-034. Q-024 đã giao phần Master còn lại trong T-012–018; M6–M8 gốc giữ truy vết lịch sử. |

Q-020 bổ sung [lộ trình Document Intelligence](document-intelligence/IMPLEMENTATION_PLAN.md) theo Master. T-008 là DI-01, độc lập trên nền T-007 đã có bằng chứng. M5/M6 gốc vẫn truy vết được, không đổi API1 hoặc coi những phase mới đã hoàn thành.

## Các mốc

| Mốc | Kết quả bàn giao | Mã yêu cầu | Phụ thuộc | Điều kiện đạt và cách kiểm | Task | Trạng thái |
|---|---|---|---|---|---|---|
| M0 | Phương án giữ API cũ | REQ-004 | — | Mỗi đường dẫn có đối chiếu hành vi, quyền, cách kiểm và điều kiện thay thế | [T-001](tasks/T-001.md) | Hoàn tất |
| M1 | Quản lý quyền theo doanh nghiệp, KB và site | REQ-001 | M0 | Kiểm hai doanh nghiệp trùng ID và từ chối truy cập ngoài KB trong T09 | [T-002](tasks/T-002.md) | Hoàn tất |
| M2 | IT nạp TXT và mở đúng bản gốc | REQ-002 | M1 | T01 phần nạp, T07, T08, T20. Lặp không tạo job mới, khởi động lại giữ nguyên tệp | [T-003](tasks/T-003.md) | Hoàn tất |
| M3 | Nhân viên tìm được nguồn, khách chỉ hỏi được sau công bố, Admin xem số liệu API | REQ-001, REQ-003 | M2 | T01, T09, T15, T16, T22 và phần API của T24. Thu hồi chặn cả tham chiếu cũ | [T-004](tasks/T-004.md) → [T-005](tasks/T-005.md) | Hoàn tất |
| M4 | UI doanh nghiệp với 5 vai trò | REQ-001–004 | M3 | Kiểm từ nạp TXT tới thu hồi, số liệu, quyền và responsive | [T-006](tasks/T-006.md) | Hoàn tất · Q-034 |
| M5 | Backend upload bốn định dạng cơ bản | REQ-001, REQ-002, REQ-004 | M2, M3 | Nguồn, hiệu lực, lease, reuse, PostgreSQL RLS/MinIO và API 1.0 | [T-007](tasks/T-007.md) | Hoàn tất · Q-034 |

T-001 đã đối chiếu [17 thao tác của API 1.0](api-compatibility.md). [ADR-001](decisions/ADR-001-api-compatibility.md) đã được duyệt qua Q-003. Hai hợp đồng giữ `/v1` và dùng địa chỉ gốc riêng.

**T-002** dùng `app/knowledge.py` và `app/db/knowledge*.py` theo [ADR-002](decisions/ADR-002-knowledge-access.md), giữ module xác thực 1.0. Việc xác định ai được đọc kho nào là điều kiện để thử nạp và công bố an toàn. Mỗi task sau M0 phải kiểm hồi quy AC-004 và giữ đường quay lại API cũ. Xem [backlog](backlog.md) để biết ưu tiên, rủi ro và phụ thuộc.

## Đối chiếu phạm vi

| Yêu cầu | Tiêu chí | Bằng chứng hiện có | Phần còn thiếu |
|---|---|---|---|
| REQ-001 | AC-001 | `app/db/access.py`, `tests/integration/test_api.py` có kiểm tenant và nhóm | T-002 và T-004 bổ sung KB, site, quyền từng bản và thu hồi |
| REQ-002 | AC-002 | `app/ingest/worker.py` đã xử lý job. Theo RUNBOOK, nhận revision mới ẩn bản cũ ngay | T-003 giữ bản hợp lệ khi nạp lỗi và lưu bản gốc bền. M5 bổ sung lịch hiệu lực |
| REQ-003 | AC-003 | `app/main.py` có thống kê job và câu trả lời | T-005 bổ sung số liệu qua API, M4 kiểm giao diện, M6 kiểm báo cáo đánh giá thật |
| REQ-004 | AC-004 | `docs/openapi.json`, `app/api/`, `tests/integration/` | T-001 lập bảng tương thích. Các task sau phải kiểm lại trước khi nghiệm thu |

## Phần còn lại theo mục 11 của SPEC

M4 và backend M5 đã giao. M6–M8 giữ ở mức đề xuất. Chia phiếu khi có hợp đồng API, lựa chọn giao diện, dữ liệu đánh giá và hạ tầng tương ứng. T01–T24 là ca nghiệm thu của SPEC, còn T-001–T-007 là ID công việc.

| Mốc | Phụ thuộc | Kết quả và điều kiện nghiệm thu | Ưu tiên và rủi ro |
|---|---|---|---|
| M4 | Q-011–Q-013 · Next.js | T-006 đã được người dùng nghiệm thu checkpoint kỹ thuật theo Q-034; không là duyệt production | P0 · Cao |
| M5 | T-003/T-004, Q-019 | T-007 đã kiểm backend PDF/DOCX/MD/TXT, nguồn, lịch và cache; người dùng nghiệm thu checkpoint kỹ thuật theo Q-034 | P0 · Cao |
| M6 | M4, dữ liệu M5 để kết luận | Đo mốc A–C trước khi thử D–F theo mục 8. Kiểm T19, quyền, chi phí, truy xuất và chất lượng theo từng nhóm | P1 · Cao |
| M7 | M6, chính sách dữ liệu từng doanh nghiệp | Kiểm câu trả lời, dự phòng, trích dẫn và dữ liệu đi ra ngoài theo T11–T13, T22–T23 | P1 · Cao |
| M8 | M7, môi trường thí điểm và ngưỡng đã duyệt | Diễn tập khôi phục và chuyển kho T14, T21. Kiểm đủ T01–T24, tải và hoàn tác trước thí điểm | P1 · Cao |

Backend M5 dùng pypdf/python-docx đã cài, chưa có Docling/HybridChunker hoặc tokenizer thật. ADR-004 ghi chênh lệch này. M6 cần đánh giá cấu trúc/tokenizer/model trên dữ liệu đối chứng trước mở rộng.

## Lịch sử điều chỉnh

| Ngày | Phiên bản | Lý do | Chênh lệch và tác động | Nguồn quyết định |
|---|---|---|---|---|
| 24/12/2026 | 0.1 nháp | Tiếp nhận repo và đối chiếu SPEC 2.0 | Chưa mở task vì Q-001 | SPEC gốc, yêu cầu lượt này |
| 24/12/2026 | 0.2 nháp | Người dùng chốt hướng chuyển dần | Thêm M0 bảo toàn API. Tách quyền nội bộ ở M1 khỏi công bố sau khi có file ở M3. Chi tiết hóa 5 phiếu | Q-001 |
| 24/12/2026 | 0.2 được duyệt | Người dùng chọn A | Giao T-001, giữ thứ tự các mốc và ID | Q-002 |
| 24/12/2026 | 0.2 · M0 hoàn tất | Người dùng duyệt A tại Q-003 | Hoàn tất T-001, giữ T-002 ở trạng thái nháp | Q-003 |
| 24/12/2026 | 0.2 · M1 chờ duyệt | Giao T-002 | Đã thử trên hai DB riêng, chờ review quyền và phiên | Q-005 |
| 24/12/2026 | 0.2 · M1 hoàn tất | Người dùng nghiệm thu | Mở T-003 trên môi trường thử | Q-006 |
| 24/12/2026 | 0.2 · M2 hoàn tất | Người dùng nghiệm thu T-003 | Hoàn tất T-003, mở T-004 trên dữ liệu TXT giả | Q-008 |
| 24/12/2026 | 0.2 · M3 hoàn tất | Người dùng nghiệm thu T-004 và T-005 | Hoàn tất M3, chuẩn bị kế hoạch M4 (giao diện web) | Q-009, Q-010 |
| 24/12/2026 | 0.3 · M4 chờ duyệt | Ưu tiên UI đang chạy và luồng doanh nghiệp | Giữ ID T-006, bỏ đối chiếu mẫu PDF, chưa mở M5 | Q-011–Q-013 |
| 25/12/2026 | 0.9 · Backend M5 chờ duyệt | Người dùng giao upload cơ bản | T-007, bốn định dạng, nguồn, lịch, cache; M6 chưa giao | Q-019 |
| 25/12/2026 | 0.10 · DI-01 chờ duyệt | Master41 giao audit/task đầu và UI | T-008, canonical snapshot/RLS/UI, chưa OCR/VLM/review/production | Q-020 |

Q-021/Q-022 ngày25/12/2026 duyệt cài frontend-ui-engineering và triển khai T-009 với đúng ba dependency ADR-006. T-008 hoàn tất checkpoint kỹ thuật; T-006/T-007 chờ duyệt riêng. T-009 hoàn tất theo Q-023 người dùng nghiệm thu; DI-02 còn phần DOC chưa được giao triển khai. Không tự triển khai DI-03 hoặc shutdown lại.

## Q-024 · Hoàn thiện phần còn lại Master

Người dùng giao cả lập kế hoạch và triển khai, [T-010–T-018](document-intelligence/REMAINING_PLAN.md) và [truy vết](document-intelligence/REQUIREMENTS.md). T-010 quality → T-011 review/index gate; T-012 DOC/DOCX và T-013 image/PDF/OCR → T-014 VLM/reconstruction → T-015 approved chunks/index → T-016 orchestration/UI → T-017 hardening → T-018 benchmark/audit. Các phê duyệt cũ giữ nguyên; Q-025 chốt local. Đây không phải quyền deploy, externalAI hoặc tải mọi candidate chưa thẩm định. Hoàn thành checkpoint không đóng mục tiêu toàn bộ Master.





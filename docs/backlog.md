# Danh sách công việc

**T-012/T-013 · 27/12/2026:** DOCX picture v6 giữ đúng thứ tự chữ/ảnh trong ô bảng và ID nguồn duy nhất; ảnh trong ô gộp dọc không bị bỏ. Hồi quy PDF hybrid review/citation đạt trong bộ tập trung 40/40; không đổi PDF reader. [Evidence](../artifacts/T-012/docx-table-order/verification.md). Hai task vẫn Đang làm.

**T-013 → T-016 · 27/12/2026:** PDF giả 9 trang OCR nay có job error/remediation cụ thể, không tạo canonical; targeted2/2 và module PDF OCR15/15 đạt. Giới hạn parser giữ nguyên; xử lý tài liệu dài theo trang là phần T-016 còn mở. [Evidence](../artifacts/T-013/pdf-ocr-budget/verification.md).

**T-013 hybrid-v9 · 27/12/2026:** Near-white PDF glyphs render trắng nhưng native trích chữ nay được fallback raster; targeted17/17, backend không converter305/299đạt/6skip, 6 SHA khớp. [Evidence](../artifacts/T-013/pdf-near-white/verification.md). T-013 còn Đang làm; Docker converter/corpus/production chưa nghiệm thu v9.

**T-012 checkpoint 27/12/2026 · web view:** Guard `w:webHidden` trong run/style đang dùng trước canonical do khác biệt chế độ hiển thị, reader native v9/pictures v5. Targeted55/55, backend không converter303/297đạt/6skip, 6 SHA khớp. [Evidence](../artifacts/T-012/docx-web-hidden/verification.md). T-012 vẫn Đang làm; checkpoint v8 bên dưới là lịch sử.

**T-012 checkpoint mới 27/12/2026:** DOCX `w:vanish` trực tiếp và style đang dùng nay fail-closed trước canonical, reader native v8/pictures v4; targeted 54/54, backend không converter 302 ca (296 đạt, 6 skip), 6 SHA khớp. [Evidence](../artifacts/T-012/docx-hidden-text/verification.md). T-012 vẫn Đang làm; các số v7 bên dưới là lịch sử.

**T-013 hybrid-v8 · 27/12/2026:** kiểm chữ tràn mép trang dù gốc text vẫn bên trong; RED→GREEN targeted38/38 có OCR thật/ASGI, backend không converter299/293đạt/6skip với fingerprint khớp và reader v8 tách cache. [Evidence](../artifacts/T-013/pdf-edge/verification.md). Full Docker/corpus/production còn mở.

**T-012 source fidelity 27/12/2026:** chặn DOCX `w:contentPart` chưa hỗ trợ trước canonical, reader native v7/pictures v3; unit49/49, ASGI+fidelity8/8, backend không converter297/291đạt/6skip với 5 SHA khớp. [Evidence](../artifacts/T-012/docx-content-part/verification.md). T-012 vẫn Đang làm; không tự reprocess snapshot cũ.

**Checkpoint T-013 mới · hybrid-v7 (27/12/2026):** clipping path `W`/`W*` và Form kế thừa nay buộc hybrid dùng rendered OCR; targeted **36/36** gồm OCR thật/ASGI, backend không converter **296/290đạt/6skip** với fingerprint khớp, [evidence](../artifacts/T-013/pdf-crop/verification.md). Hàng T-013 bên dưới ghi số v6 lịch sử; full Docker v7 và corpus/production còn thiếu. Không đóng task hay Master.

Theo [Q-001](questions.md), giữ API 1.0 trong suốt quá trình chuyển sang SPEC 2.0. [Lộ trình](roadmap.md) giải thích các mốc và phần chưa chia task. Người dùng duyệt kế hoạch 0.2 và giao T-001 theo Q-002, T-002 theo Q-005 và T-003 theo Q-006. Q-009 và Q-010 đã nghiệm thu M3. Q-011–Q-013 giao M4 và điều chỉnh chuẩn thiết kế.

P25/Q-033: shutdown máy là bước sau khi hoàn tất và kiểm đủ toàn Master/T-018, không phải mốc thay cho nghiệm thu. Q-031 RAM local và Q-032 corpus đang mở; giữ các task, ID và phụ thuộc bên dưới.

## Task

| ID | Mốc | Yêu cầu | Kết quả | Ưu tiên | Rủi ro | Phụ thuộc | Trạng thái | Căn cứ hoặc điểm chặn |
|---|---|---|---|---|---|---|---|---|
| T-001 | M0 | REQ-004 | [Bảng tương thích và tiêu chí thay thế API 1.0](tasks/T-001.md) | P0 | Vừa | — | Hoàn tất | [Ma trận](api-compatibility.md) và [ADR-001](decisions/ADR-001-api-compatibility.md) · Q-003 đã duyệt A |
| T-002 | M1 | REQ-001, REQ-004 | [Cách ly doanh nghiệp, kho và site](tasks/T-002.md) | P0 | Cao | T-001 | Hoàn tất | Q-006 · Đã thử SQLite, PostgreSQL và HTTPS. Đã nghiệm thu [ADR-002](decisions/ADR-002-knowledge-access.md) và quyền |
| T-003 | M2 | REQ-002, REQ-004 | [Nạp TXT và tải lại bản gốc qua MinIO](tasks/T-003.md) | P0 | Cao | T-002 | Hoàn tất | Q-008 · Đã chạy `test_txt`, `check_txt` trên Docker MinIO và nghiệm thu |
| T-004 | M3 | REQ-001, REQ-004 | [Công bố, hỏi và thu hồi theo phiên bản](tasks/T-004.md) | P0 | Cao | T-003 | Hoàn tất | Q-009 · Đã chạy `test_publications` (2/2), 60 ca (59 ok, 1 skipped PG DSN) |
| T-005 | M3 | REQ-003, REQ-004 | [Số liệu Admin theo kho, kênh và thời gian](tasks/T-005.md) | P1 | Cao | T-004 | Hoàn tất | Q-010 · Đã chạy `test_admin` (1/1), 61 ca (60 ok, 1 skipped PG DSN) |
| T-006 | M4 | REQ-001, REQ-002, REQ-003 | [Hoàn thiện UI doanh nghiệp trên Next.js](tasks/T-006.md) | P0 | Cao | T-005 | Hoàn tất | Q-034 nghiệm thu checkpoint kỹ thuật; Q-018 biểu đồ và không gian tải tài liệu · [Ảnh và kiểm luồng](../artifacts/T-006/web.nextjs.ui/enterprise/verification.md) |
| T-007 | M5 | REQ-001, REQ-002, REQ-004 | [Backend nạp tài liệu cơ bản](tasks/T-007.md) | P0 | Cao | T-003, T-004 | Hoàn tất | Q-034 nghiệm thu checkpoint kỹ thuật; Q-019 giao phạm vi · 81/82 ca backend, 1 skipped; 9/9 nhóm PostgreSQL/MinIO · [Bằng chứng](../artifacts/T-007/api.documents.formats/verification.md) |

| T-008 | DI-01 | REQ-002, REQ-004 | [Canonical extraction và UI thật](tasks/T-008.md) | P0 | Cao | T-003, T-004 | Hoàn tất | Q-022 duyệt checkpoint kỹ thuật và tiếp T-009; không production-ready |

| T-009 | DI-02 | REQ-002, REQ-004 | [Markdown AST và TXT đa bảng mã](tasks/T-009.md) | P1 | Cao | T-008 | Hoàn tất | Q-023 người dùng nghiệm thu ngày25/12/2026; Q-021/Q-022 đã triển khai; PostgreSQL/MinIO12nhóm và browser8nhóm đạt · [Bằng chứng](../artifacts/T-009/api.documents.native-text/verification.md) |

| T-010 | DI-05a | REQ-002, REQ-004 | [Chất lượng canonical và quyết định review](tasks/T-010.md) | P0 | Cao | T-009 | Hoàn tất | Q-024 · 9ca mới/106suite/HTTPS/PostgreSQL16nhóm · [Bằng chứng](../artifacts/T-010/api.documents.quality/verification.md); scope quality/rules, gate ở T-011 |
| T-011 | DI-05b | REQ-002, REQ-004 | [Review revision và chặn active index trước approval](tasks/T-011.md) | P0 | Cao | T-010 | Hoàn tất | [T-011 evidence](../artifacts/T-011/api.documents.review/verification.md),121suite/15PGcases/browser; Q-024 giao toàn bộ Master còn lại; theo [kế hoạch](document-intelligence/REMAINING_PLAN.md), chưa tự nghiệm thu |
| T-012 | DI-02 | REQ-002, REQ-004 | [DOC conversion sandbox và DOCX structural](tasks/T-012.md) | P1 | Cao | T-010 | Đang làm | Native v9/pictures v5 chặn `w:webHidden` mơ hồ theo display mode, `w:vanish` và `w:contentPart` trước canonical; targeted55/55, backend không converter303/297đạt/6skip, 6 SHA khớp. OMMLv2, converter pin/link/macro, lifecycle PG/S3 và ảnh nhúng có bằng chứng trước. Chưa đóng: Word fidelity/layout/corpus/executor và các edge. [Evidence web view](../artifacts/T-012/docx-web-hidden/verification.md), [hidden](../artifacts/T-012/docx-hidden-text/verification.md), [contentPart](../artifacts/T-012/docx-content-part/verification.md), [ảnh](../artifacts/T-012/docx-pictures/verification.md) |
| T-013 | DI-03 | REQ-002, REQ-004 | [Shared image service và PDF region OCR](tasks/T-013.md) | P0 | Cao | T-010 | Đang làm | Hybrid-v9 near-white text: targeted17/17 actual OCR/ASGI và blank no-model, backend không converter305/299đạt/6skip, 6 SHA khớp. Full converter v9 chờ RAM, corpus/edge/production chưa đủ. [V9 partial](../artifacts/T-013/pdf-near-white/verification.md), [v8 lịch sử](../artifacts/T-013/pdf-edge/verification.md) |
| T-014 | DI-04 | REQ-002, REQ-004 | [Visual understanding và reconstruction](tasks/T-014.md) | P1 | Cao | T-011, T-013 | Bị chặn | Checkpoint ảnh độc lập được người dùng duyệt đã có chart Gemini đúng A40/B65/C25 và worker/UI review dev. Toàn task còn chờ T-013; chưa PDF/DOCX VLM, durable retry, corpus hoặc nghiệm thu. [Evidence](document-intelligence/T-014-image-review.md) |
| T-015 | DI-06 | REQ-002, REQ-004 | [Approved token-aware chunking và versioned index](tasks/T-015.md) | P0 | Cao | T-011 | Chờ duyệt | Q-038 fake trial Gemini thật đạt; legacy giữ nguyên. Code/schema/cache/reindex/source và ACL/context có test; local full364ca và related cuối52ca không lỗi. Draft PR vào dev/CI và review độc lập trước merge. [Audit](document-intelligence/T-015-verification.md) |
| T-016 | DI-07a | REQ-002, REQ-004 | [Orchestration, quota, retry và UI processing](tasks/T-016.md) | P0 | Cao | T-011, T-012, T-013, T-014, T-015 | Nháp | Nhánh `feature/T-016-orchestration-ui` (checkpoint dev, chờ T-012..T-015): schema additive `orchestration_meta` (RLS PG+SQLite), page-level PDF OCR checkpoint/batch/resume (`<=8` trang/lượt), cancel fencing, `POST /v1/jobs/{job}/cancel` & `retry`, `GET /v1/kbs/{kb}/jobs`, `POST /v1/kbs/{kb}/documents/bulk`, `GET/PUT /v1/kbs/{kb}/quotas`, UI `/jobs` + `/it` bulk/multi-upload. Integration 3/3 + frontend `next build` + `check_repo` đạt. |
| T-017 | DI-07b | REQ-002, REQ-004 | [Hardening và vận hành Document Intelligence](tasks/T-017.md) | P0 | Cao | T-016 | Nháp | Q-024 giao toàn bộ Master còn lại; theo [kế hoạch](document-intelligence/REMAINING_PLAN.md), chưa tự nghiệm thu |
| T-018 | DI-08 | REQ-002, REQ-004 | [Benchmark và nghiệm thu toàn bộ Master](tasks/T-018.md) | P0 | Cao | T-017 | Nháp | Q-024 giao toàn bộ Master còn lại; theo [kế hoạch](document-intelligence/REMAINING_PLAN.md), chưa tự nghiệm thu |

## Cách cập nhật

Mỗi dòng có một [phiếu](tasks/README.md). Đồng bộ trạng thái và bằng chứng trong bảng và phiếu, giữ ID khi chỉnh phạm vi. Chạy `python tools/plan.py check` để kiểm tra phụ thuộc. Lệnh `python tools/plan.py next` chỉ xét việc sẵn sàng hoặc đang làm.

## Checkpoint tiếp nhận ngày 28/12/2026

T-013 đã có detector-reuse, helper tự lấy vùng ảnh PDF và pending_visual qua canonical/review; backend315test (309pass/6skip), CI tại e10872c xanh. Chưa hoàn tất ảnh thuần không chữ, lựa chọn visual, durable queue hay VLM thật. T-014 model thật đã chạy3lượt nhưng lỗi cấp phát; Q-035 chờ quyền thử trần commit3GiB, giữ trần2GiB khi chưa chốt. T-012 đang có worktree riêng `D:\cun\rag-fastapi-t012`; phiên này không sửa phần việc bên đó. T-015–018 giữ phụ thuộc đã ghi, không tự coi sẵn sàng. DOC converter đã bỏ khỏi yêu cầu hiện hành; các hàng/checkpoint converter và “chưa inference” cũ là lịch sử.

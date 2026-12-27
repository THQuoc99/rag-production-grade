# T-013 · Ảnh và PDF hybrid qua pipeline thật

26/12/2026 · Q-026, dữ liệu giả, CPU local. Tự code/security review, chưa review độc lập hoặc production acceptance. Không có Git tại project root; fingerprint chỉ có phạm vi được liệt kê, không phải Git diff hay baseline toàn repo.

## Đã chứng minh

- PNG/JPEG/WEBP/TIFF hai frame đi qua API/worker/parser child thật → canonical OCR → quality/mandatory review → approval → index → search/citation. Original trả đúng bytes/hash; giữ frame/EXIF coordinate space, polygon và ba model hash. Corrupt/signature/MIME bị chặn đúng tầng; revision lỗi không thay citation của bản đang phục vụ.
- Native PDF thuần giữ nguyên reader/payload và không tạo engine OCR. Scanned/mixed/rotation90 và Unicode layer lỗi có test thực. Mixed giữ chữ native, che vùng native theo rectangle thật trước OCR, không đưa native đó vào OCR output. PDF OCR có page/polygon/render dimensions/affine transform thật, không tạo page cho ảnh standalone. OCR page budget kiểm trước engine.
- Preview ảnh/frame/trang PDF dùng child có giới hạn; đúng scope quản lý, kiểm SHA, kiểm lại quyền sau render; private/no-store/nosniff. Cross-tenant, reader, quyền quản lý bị thu hồi và frame/page thiếu bị từ chối.
- Viewer Edge qua HTTPS API + production Next build: bản gốc PNG/PDF, polygon đúng vùng, zoom bằng Enter, rà soát/correction/resolve/approval/index/history, keyboard Tab và không tràn ngang tại320/768/1024/1440. Upload ảnh thực từ UI qua proxy đã đạt. Ảnh chụp trong image-ui/ và pdf-ui/; xem browser-check.json của từng lượt.
- Sweeper nhận đúng tên generated image staging/original đã hết hạn; giữ file mới và đường dẫn ngoài mẫu. Ba ca contract chặn polygon quá biên/NaN, sai coordinate space, thiếu transform/frame giả.

## Lệnh và kết quả

| Lệnh | Kết quả |
|---|---|
| `.venv/Scripts/python -m unittest discover -s tests -v` với converter image đã pin | 219 test,218 pass/1 skip PostgreSQL DSN,163.438s,exit0; checkpoint chức năng OCR/routing trước chỉnh lint cuối |
| `python -m unittest tests.unit.test_source_regions tests.integration.test_image_workflow.ImageWorkflow.test_image_sweep_only_removes_expired_generated_orphans -v` | 4/4,0.471s; bổ sung sau full suite, không tính là đã chạy trong219 |
| `python -m unittest tests.unit.test_canonical tests.unit.test_txt_structure tests.unit.test_source_regions tests.integration.test_knowledge -v` | Sau dọn lint pairwise/filter/import:19ca,18pass/1skip DSN,1.443s; không gọi là full suite mới |
| `python -m scripts.check_image_workflow` | 5/5,0 skip; integration.log, integration-result.json, image_evidence.json, pdf_evidence.json |
| `python -m unittest tests.unit.test_pdf_ocr -v` | 4/4 lúc checkpoint; ca Unicode lỗi mới chạy riêng1/1,6.775s, sau đó có trong full219 |
| `TEST_OPENSSL=... python -m scripts.check_image_ui` | image-ui/browser-check.json:8 nhóm đạt gồm upload UI thật; production build/check types đạt |
| `RAG_TEST_REVIEW_PDF=1 ... python -m scripts.check_image_ui` | pdf-ui/browser-check.json ghi chính xác nhóm đã đạt; không coi screenshot đơn lẻ là proof upload |
| `python -m scripts.benchmark_ocr_synthetic` | 2 mẫu, thực engine/Job Windows; synthetic-benchmark.json, không là acceptance |
| `python -m scripts.export_documents_openapi`, `python -m scripts.check_repo` | Export từ model thật; check54 lessons/links/15 API1paths/canonical schema đạt |
| Ruff/Black/TypeScript/khung/kế hoạch | Kết quả cuối trong checks.log; phân biệt lint phạm vi mới với lint cũ của file có sẵn |

Không chạy lại PostgreSQL/S3: không thêm migration, queue/storage schema hoặc SDK; suite mới chủ yếu chạy SQLite/in-memory. Bằng chứng PG/S3 checkpoint trước giữ nguyên, không gọi là kiểm lại bản mới. CI từ xa, screen reader/axe và production chưa chạy.

## Lỗi đã sửa và giới hạn đo

TIFF nhiều frame trước sửa trả parser_failed; chẩn đoán bounded child cho thấy ONNX `bad allocation`. RapidOCR detector mặc định `limit_type=min` phóng ảnh ngang vượt mức cạnh dài global. Đổi thành `max`/1600 trong profile image-ocr-v2, không tăng trần1GiB hoặc đổi model; TIFF hai frame chạy đạt. Raw red output ở lịch sử tool và mô tả này; không bịa log đỏ đã lưu trước đó.

Viewer lượt đầu kế thừa height18px của SVG icon toàn cục; đã thêm CSS riêng height:auto, border/token màu, chụp lại và đối chiếu ảnh. Driver kiểm bàn phím cần CDP Enter có text; rà soát nhiều trang phải đi hết warnings và so count chính xác, không dò chuỗi '0 cảnh báo' có thể khớp10/20. Build giới hạn cpus1 để tránh worker tự mở theo số lõi trên máy ít RAM.

Benchmark cuối chỉ hai fixture cold child: PNG3.922s/peak job committed614,047,744byte; mixedPDF5.406s/873,381,888byte. Query counter Job Windows bao gồm cả launcher và interpreter con, không phải RSS/VRAM. Dò RSS riêng venv launcher cho số khoảng4MB sai phạm vi, đã bỏ khỏi report cuối. Không suy throughput/p95 từ hai mẫu.

English mẫu0/34 ký tự sai; Vietnamese5/37 (CER13.51%), còn thiếu dấu/chữ. Đây là lỗi thật, chưa đạt chất lượng doanh nghiệp hoặc holdout. Giữ mandatory review, không dùng engine score thay accuracy.

Kiểm model metadata thật sau benchmark xác định thiếu các chữ ệ/ồ/ề/ế/ọ và tổ hợp NFD trong alphabet, không thể sửa bằng resize đơn thuần. recognition-alphabet.json là bằng chứng. Q-030/ADR-013 đề xuất đúng weights/dictionary khác7.70MiB để gỡ T-013, chưa tải/chạy weights mới; card khai báo Apache-2.0 nhưng training provenance/accuracy chưa độc lập, chỉ xin thử dữ liệu giả. Q-029 là nhóm VLM khác, không dùng thay lý do xử lý lỗi OCR.

## Còn thiếu, không tự đóng Master

T-013 vẫn cần đo/tuning/corpus chất lượng và các edge routing; chưa tuyên bố hỗ trợ mọi PDF mixed hoặc layout. Text layer hai reader khớp không chứng minh nó luôn đúng với hình nhìn thấy. Thứ tự hybrid native trước OCR chưa là reconstruction nhiều cột. Embedded DOCX/visual classification/VLM/crosspage/table reconstruction ở T-012/T-014, cache/admission/per-region retry ở T-016, OS network sandbox/advisory clearance ở T-017 và benchmark/ngưỡng/người nghiệm thu ở T-018.

Python socket block không là OS egress isolation. Pillow advisory chưa clear; chỉ dùng dữ liệu giả/dev theo Q-026. Factory API và worker phải được cấu hình dev rõ ràng; không thêm env activation, không mở production từ việc đã cài model. Q-029 là nhóm VLM khác, mới đề xuất trong ADR-012, chưa được tải/chạy. API1, dependency/skill/lockfile hiện có được giữ; không commit/push/deploy/migrate dữ liệu thật.

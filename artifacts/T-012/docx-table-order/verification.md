# T-012 · Thứ tự nguồn ảnh trong bảng DOCX

Ngày 27/12/2026. Chỉ dùng DOCX/PDF tổng hợp; không dùng dữ liệu thật.

## RED và thay đổi

- Trước sửa, đoạn `Cell-before` → ảnh → `Cell-after` trong cùng ô thành một nguồn `Cell-beforeCell-after` rồi mới đến ảnh. Ca đỏ được lưu trong `red.log`.
- Picture reader v6 phát text/image theo thứ tự XML trong từng ô bảng. Nguồn chữ có `table`, `row`, `column`, `paragraph_segment`; ID gồm chỉ số child để phân biệt nhiều đoạn văn trong cùng ô.
- Ảnh trong ô tiếp nối gộp dọc không có chữ vẫn được phát; ca unit dùng OOXML `vMerge` tổng hợp. `SourceLocation` cho phép `column` và `paragraph_segment` trên nguồn bảng. Native DOCX v9 và PDF hybrid v9 không đổi.

## Kiểm chứng

- `.venv\\Scripts\\python.exe -m unittest tests.unit.test_docx_structure tests.unit.test_docx_images tests.integration.test_docx_images.DocxImages.test_table_header_and_note_pictures_keep_part_context_and_visibility tests.integration.test_image_workflow.ImageWorkflow.test_pdf_hybrid_review_preview_and_citation -q`: **40/40 đạt**, kiểm cuối 23.287 giây, exit 0. Ca DOCX đi qua API/worker/OCR/review thật với fixture; ca PDF hybrid kiểm luồng OCR/review/preview/citation dùng chung.
- `python -m black --check` trên 5 file code/test: đạt; cảnh báo công cụ đang chạy Python 3.12 với target 3.13. `python -m ruff check` sau sửa thứ tự import: đạt.
- `.venv\\Scripts\\python.exe -m scripts.check_repo`: đạt, 54 lessons/link nội bộ/15 API/schema. `tools/vibe.py check`: đạt phần khung và 20 skill lock. `tools/plan.py check`: 18 task hợp lệ về cấu trúc. Đây không thay thế kiểm ứng dụng.

## Giới hạn

Đây là checkpoint cục bộ, chưa chạy toàn bộ backend hoặc full DOC converter Docker. Chưa kiểm corpus tiếng Việt, Word layout fidelity, PG/S3, browser hay production. T-012/T-013 vẫn mở. Không thêm dependency, model, skill, lockfile hoặc migration.

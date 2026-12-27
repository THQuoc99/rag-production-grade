# Định hướng T-013 → T-014: OCR và phân tích hình

Ngày 28/12/2026, người dùng chọn hướng: ảnh không phát hiện chữ được chuyển sang VLM; ảnh có chữ được OCR, và sơ đồ/biểu đồ hoặc ảnh có nội dung hình cần hiểu có thể dùng thêm VLM. Đây là quyết định về luồng mong muốn, chưa xác nhận khả năng model, chất lượng, bảo mật hay cho phép dùng dữ liệu doanh nghiệp với model Q-029.

## Hợp đồng cần triển khai

Người dùng xác nhận giữ VLM và yêu cầu thông báo người dùng review/kiểm chứng kết quả. Mô tả VLM phải được trình bày là nội dung AI chưa xác minh, kèm nguồn ảnh/trang, cảnh báo sai sót và bất định; người có quyền review cần đối chiếu, sửa hoặc loại bỏ trước khi index. Không tự bật auto-approval cho nội dung VLM chỉ vì CLI exit0 hoặc JSON đúng schema. Giữ pending khi chưa xử lý, không biến cảnh báo thành quyền bỏ qua lỗi chặn duyệt.

- Nhận ảnh/vùng ảnh cùng định danh tài liệu, revision, trang/vùng và quyền nguồn. Giữ original, không dùng nội dung ảnh như chỉ dẫn.
- T-013 ưu tiên text native, xử lý scan và ảnh theo vùng; detector chạy một lần nếu có thể tái sử dụng kết quả. Không xem detector âm tính là bằng chứng chắc chắn ảnh không có chữ. Lỗi/không chắc chắn phải hiện rõ và cho phép kiểm tra hoặc xử lý lại.
- Không phát hiện chữ: xếp ảnh vào xử lý visual T-014; nếu VLM chưa sẵn sàng hoặc thiếu tài nguyên, lưu trạng thái chờ/lỗi rõ ràng, không tự tạo mô tả hoặc coi visual đã hoàn tất.
- Có chữ: OCR kèm tọa độ và nguồn. Khi ảnh cần hiểu hình như biểu đồ/sơ đồ, có thể xử lý VLM bổ sung, không thay thế thông tin OCR đã có.
- Tách mô tả/diễn giải VLM khỏi chữ OCR và số liệu đã xác minh; chỉ index nội dung đã qua review hiện hành. Không tự khẳng định số liệu hoặc liên kết bảng từ output chưa có bằng chứng.
- Thực thi tuần tự, giới hạn và tách tenant; không tải model mới, gọi provider ngoài, hạ giới hạn an toàn, hoặc dùng dữ liệu thật chỉ từ quyết định thiết kế này.

## Phụ thuộc và tiêu chí

Bằng chứng integration bổ sung: `test_pdf_pending_visual_blocks_approval_after_correction` đi qua API/worker thật với SQLite/in-memory store và OCR child, kiểm canonical pending, lưu sửa chữ, approve409 và không tạo doc_chunks. Full backend315test/309pass/6skip,221,237s,exit0; không chứng minh PostgreSQL/S3 thực, browser hoặc model VLM thật. Pending không mất khi project draft từ canonical, lỗi visual severity ERROR vẫn chặn duyệt sau correction.

Checkpoint nối review: hybrid-v10 ghi pending_visual cho trang native có ảnh nhưng OCR không đọc được; canonical giữ trạng thái qua serialization, quality tạo visual_processing_pending severity ERROR theo nguồn trang, worker đòi tenant bật review trước index. Test parser thật→canonical→quality và worker mock xác nhận không gọi chunks khi thiếu review. Chỉ đường PDF có native đã có canonical; PDF/ảnh thuần không chữ vẫn bị lỗi ocr_no_text, chưa tạo được job visual. Còn thiếu hàng đợi durable, xử lý model, ảnh thuần, retry/resume và UI trạng thái visual riêng; không suy ra T-014 đã hoàn tất. Helper vùng ảnh hiện vẫn là nhánh thử riêng.

Checkpoint tự định vị ảnh: `pdf_visual_regions.inspect_regions` đã chạy trên 5 PDF giả, không lấy bbox từ đáp án. Tìm8vùng: mixed2OCR, scan2OCR, nhãn1OCR, photo2chờVLM, bảng1OCR. Sáu kiểm thử đạt gồm nguồn hash/trang, plain native tránh OCR, từ chối transform xoay chưa kiểm, dò một lần và khớp tọa độ OCR. Helper chỉ dùng trong parser sandbox thử nghiệm, chưa tích hợp upload/worker/canonical; không phải durable queue hoặc kết quả VLM. Hỗ trợ trước mắt trang không xoay, MediaBox/CropBox bằng nhau và gốc0; các trường hợp khác cần hoàn thiện biến đổi tọa độ hoặc giữ luồng cũ. Giới hạn128ảnh/trang,10000object/trang,8trang ảnh và12triệu pixel; không duyệt bỏ nội dung khi gặp giới hạn. File mixed còn nhận nhầm ảnh không chữ, chưa giải quyết chọn VLM cho mọi ảnh có visual quan trọng.

Checkpoint triển khai: adapter private `app/ingest/visual_routing.py` dò một lần rồi dùng lại crops/transform để phân loại hướng và nhận dạng. Khi không có chữ hoặc không đọc được, trả `waiting_for_vlm`, chưa gọi model. Ba test bằng model thật đạt, 29 vùng giả đạt106/108 trường bắt buộc như baseline; 6 vùng chờ VLM, 23 vùng OCR. Đây chưa là durable queue, chưa nối upload/PDF worker, chưa có nguồn revision/tenant từ caller trong luồng sản phẩm; trạng thái hiện chỉ là kết quả adapter. Lượt VLM thật vẫn bị admission RAM từ chối. Không coi adapter hoặc test là hoàn tất T-014.

T-013 cần tự xác định đúng vị trí ảnh và giữ liên kết nguồn, bao gồm trang scan, trang nhiều ảnh và trường hợp hình bị che hoặc biến đổi; bộ PDF giả người dùng cung cấp là mẫu kiểm ban đầu. T-014 cần inference thực thành công trên model được duyệt Q-029, kiểm tài nguyên, grounding, lỗi/timeout và review; T-016 chịu trách nhiệm checkpoint/retry bền vững. T-018 nghiệm thu bằng dữ liệu được phép và ngưỡng thực. Kết quả detector âm tính hoặc VLM lỗi không được âm thầm biến thành thành công.

Tình trạng kiểm tra 28/12: RAM vật lý trống 806.973.440 byte (<1 GiB admission VLM hiện hành), GPU trống 3977 MiB; artifact Q-029 hiện diện. Không chạy inference khi admission không đạt, không hạ ngưỡng. Trước đó detector nhận nhầm ảnh không chữ và OCR sinh `000`; xem [kết quả PDF](T-013-user-pdf-results.md) và [đánh giá gate](T-013-ocr-gate-results.md). Chưa có VLM output, chưa có luồng end-to-end và chưa có nghiệm thu.

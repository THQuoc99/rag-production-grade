# T-013 · Thử detector OCR độc lập

Ngày 28/12/2026, chạy `.venv\Scripts\python.exe -m scripts.probe_ocr_detection` với model Q-026 đã có, ảnh giả được tạo trong bộ nhớ và PDF scan giả render bằng PDFium. RapidOCR 3.10.1 chấp nhận `use_det=True, use_cls=False, use_rec=False`; sau lượt chạy chỉ detector được tải, classifier và recognizer chưa tải. Không đổi luồng xử lý ứng dụng.

| Mẫu | Số vùng phát hiện | Thời gian detector |
|---|---:|---:|
| Hình tròn và tam giác, không chữ | 2 | 0,400 s |
| Chữ đen rõ, cỡ 40 | 1 | 0,148 s |
| Chữ đen nhỏ, cỡ 10 | 1 | 0,147 s |
| PDF scan giả render 2x, chữ cỡ 40 | 1 | 1,410 s |

Lấy mẫu RAM khi chạy: RAM trống thấp nhất quan sát 478 MiB; tổng working set các tiến trình Python cao nhất quan sát 317 MiB. Đây là lấy mẫu, không phải peak tuyệt đối hay phép đo riêng detector; thời gian PDF không tính tạo/render PDF. Chữ Latin tổng hợp, một font, chưa có chữ Việt, ảnh thực, đo tỷ lệ bỏ sót, độ chính xác, ảnh hưởng quyền, thứ tự đọc hoặc so sánh thời gian với pipeline hiện tại. Hình không chữ bị báo nhầm hai vùng, do đó detector không đảm bảo bỏ qua ảnh minh họa; detector không phát hiện cũng không chứng minh ảnh không có chữ.

Đề xuất tiếp: xây tập giả đa dạng và một bộ được phép dùng có nhãn, đo bỏ sót/dương tính giả và so sánh nguyên pipeline. Chỉ áp dụng chính sách bỏ qua khi có ngưỡng và đường xử lý lại đã kiểm chứng; không âm thầm loại thông tin hoặc tự kết luận production-ready. T-013 tiếp tục mở.

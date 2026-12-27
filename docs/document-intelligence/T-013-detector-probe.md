# T-013 · Thử detector OCR độc lập

## Bộ OCR_Gate_Testset_27 do người dùng cung cấp

Chạy `.venv\Scripts\python.exe -m scripts.probe_ocr_gate_dataset D:\cun\OCR_Gate_Testset_27` với dữ liệu giả theo README. Tổng 29 vùng: 22 TP, 5 TN, 2 FP (N03 và N05), 0 FN; recall phát hiện theo nhãn vùng 22/22, FPR 2/7, gate dương 24/29. Hai ảnh PDF âm tính tái dùng ảnh độc lập nên các mẫu không độc lập. Tổng thời gian detector 20,575 giây, không gồm render PDF, giải mã ảnh, khởi tạo engine hoặc OCR; không so sánh hiệu suất với OCR-all.

Vùng PDF được cắt theo bbox đáp án ở scale 2, vì thế phép thử này giả định đã biết vị trí ảnh; chưa chứng minh pipeline tự tìm đúng vùng. Phát hiện ít nhất một vùng trên ảnh có chữ không chứng minh phát hiện đủ từng chữ, đọc đúng tiếng Việt, số hoặc bảng. Không đo RAM lượt này, không chạy nhận dạng hoặc CER/key-field recall, không chứng minh production. Không sửa dataset; chưa thay chính sách OCR trong ứng dụng.

Ngày 28/12/2026, chạy `.venv\Scripts\python.exe -m scripts.probe_ocr_detection` với model Q-026 đã có, ảnh giả được tạo trong bộ nhớ và PDF scan giả render bằng PDFium. RapidOCR 3.10.1 chấp nhận `use_det=True, use_cls=False, use_rec=False`; sau lượt chạy chỉ detector được tải, classifier và recognizer chưa tải. Không đổi luồng xử lý ứng dụng.

| Mẫu | Số vùng phát hiện | Thời gian detector |
|---|---:|---:|
| Hình tròn và tam giác, không chữ | 2 | 0,400 s |
| Chữ đen rõ, cỡ 40 | 1 | 0,148 s |
| Chữ đen nhỏ, cỡ 10 | 1 | 0,147 s |
| PDF scan giả render 2x, chữ cỡ 40 | 1 | 1,410 s |

Lấy mẫu RAM khi chạy: RAM trống thấp nhất quan sát 478 MiB; tổng working set các tiến trình Python cao nhất quan sát 317 MiB. Đây là lấy mẫu, không phải peak tuyệt đối hay phép đo riêng detector; thời gian PDF không tính tạo/render PDF. Chữ Latin tổng hợp, một font, chưa có chữ Việt, ảnh thực, đo tỷ lệ bỏ sót, độ chính xác, ảnh hưởng quyền, thứ tự đọc hoặc so sánh thời gian với pipeline hiện tại. Hình không chữ bị báo nhầm hai vùng, do đó detector không đảm bảo bỏ qua ảnh minh họa; detector không phát hiện cũng không chứng minh ảnh không có chữ.

Đề xuất tiếp: xây tập giả đa dạng và một bộ được phép dùng có nhãn, đo bỏ sót/dương tính giả và so sánh nguyên pipeline. Chỉ áp dụng chính sách bỏ qua khi có ngưỡng và đường xử lý lại đã kiểm chứng; không âm thầm loại thông tin hoặc tự kết luận production-ready. T-013 tiếp tục mở.

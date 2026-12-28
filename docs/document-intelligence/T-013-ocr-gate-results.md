# T-013 · Kết quả OCR bộ 27 file giả

Lệnh: `.venv\Scripts\python.exe -m scripts.benchmark_ocr_gate D:\cun\OCR_Gate_Testset_27 artifacts/T-013/ocr-gate-27/benchmark.json`. Chạy trên CPU với detector Q-026 và recognizer Việt Q-030 đã pin; 29 vùng theo `ocr_units.csv`, ảnh PDF render scale 2 và cắt theo bbox đáp án. Đọc bộ mẫu tại chỗ; output là văn bản giả và phép đo, không đưa ground truth vào RAG.

| Nhóm | Vùng | Trường bắt buộc khớp / tổng |
|---|---:|---:|
| Ảnh không chữ | 5 | Không áp dụng |
| Chữ rõ | 5 | 20/21 |
| Chữ khó | 5 | 20/21 |
| Bảng và biểu mẫu | 4 | 26/26 |
| Sơ đồ và biểu đồ | 4 | 23/23 |
| Vùng PDF | 6 | 17/17 |
| Tổng | 29 | 106/108 |

So khớp là chuỗi con chính xác sau chuẩn hóa NFC và khoảng trắng, giữ dấu, chữ hoa/thường và dấu phân cách. C01 thiếu `WH-ĐN-03`: OCR trả `Ɛ0-NG-HM`. H01 thiếu `48,7 °C`: dòng nhiệt độ bị đọc sai. Kết quả không chứng minh đúng ô bảng, quan hệ sơ đồ, toàn bộ văn bản hoặc độ chính xác số liệu thực; không phải benchmark chất lượng production.

Gate phát hiện ít nhất một vùng trên 22/22 mẫu có chữ và 2/7 mẫu không chữ (nhận nhầm N03, N05). OCR-all trong lượt này cộng thời gian gọi OCR 18,334 s. Phương án hiện thử gọi detector trước rồi gọi OCR đầy đủ trên 24 vùng dương: detector 13,074 s + OCR trên vùng dương 17,140 s = **30,214 s ước tính từ cùng lượt**, chưa gồm decode/render/khởi tạo. OCR đầy đủ tự gọi detector lần nữa, nên đây là hai lần dò và không phải benchmark tối ưu tái dùng kết quả detector; các phép đo nối tiếp, cùng engine nóng, không phải p95 hoặc so sánh độc lập. Gate không tiết kiệm thời gian ở cấu hình thử này, vì bỏ được 5 ảnh không chữ và thêm một lượt dò cho mọi ảnh.

Kết quả chi tiết từng vùng và OCR output ở `artifacts/T-013/ocr-gate-27/benchmark.json` (nội dung giả). Lượt này không đo RAM, không test browser/ứng dụng, không OCR-all theo luồng upload thật, không xác minh tự tìm bbox trong PDF, CER, cấu trúc ô hay corpus doanh nghiệp. Hai PDF âm tính tái sử dụng ảnh độc lập. Chưa tích hợp gate hay thay chính sách xử lý.

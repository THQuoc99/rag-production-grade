# T-013 · Kiểm reader với bộ PDF giả của người dùng

Chạy `.venv\Scripts\python.exe -m scripts.probe_user_pdfs D:\cun\pdftesst artifacts/T-013/user-pdf-test/results.json` với reader hybrid v9, profile OCR Việt và parser child hiện có. Năm PDF đều parse thành công; nguồn đầu ra chi tiết trong JSON. Đây là kiểm reader, không phải kiểm upload, index, tìm kiếm hay citation thực.

| File | Thời gian | Nhận xét |
|---|---:|---|
| PDF_TEXT_PHOTO | 4,02 s | Chữ native đúng các giá trị mẫu; hai trang có ảnh không chữ đi nhánh native+image-no-text, vẫn render và thử OCR. |
| PDF_TEXT_IMAGE_TEXT | 3,11 s | Trang 2 OCR đọc SP-ĐN-027, 15/03/2026, 48,7 °C; trang 1 đọc 864. |
| PDF_TEXT_TABLE_IMAGE | 3,49 s | Có các giá trị DD-B052, 152, 84.500, PC-3552, 18.450 và tên hàng; chưa chứng minh liên kết hàng/cột. |
| PDF_MIXED_IMAGES | 3,59 s | Đọc 2,8 mm/s, CV-5521 và TB-HK-418 / 6,35 bar; OCR còn sinh `000` từ hình và tiêu đề thẻ bị đọc sai. |
| PDF_SCANNED | 5,16 s | Hai trang OCR, có 08 bộ, 67,5 dB và 19/08/2028. |

Đối chiếu thủ công 13 câu trong ground truth: các chuỗi đáp án có mặt trên đúng trang nguồn; hai câu về quan hệ ô bảng chỉ có từng chuỗi, chưa chứng minh nối đúng hàng/cột. Không gọi đây là 13/13 câu trả lời RAG, chưa kiểm index, quyền, citation hoặc UI. Thời gian từng file gồm parser child/model, không đo RAM hoặc benchmark lặp. Ảnh giả/nhãn giả, không đại diện chất lượng doanh nghiệp. T-013 vẫn mở.

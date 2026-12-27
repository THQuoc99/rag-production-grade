# Tự code/security review · hybrid-v3

Phạm vi: pdf_content/pdf_text_trust/pdf_ocr, caller _pdf_sources, canonical provenance/cache profile, unit/fixture và API workflow mới. Không có Git tại project root; đối chiếu phạm vi file và checkpoint hash, không tuyên bố Git diff hoặc review độc lập.

- Audit chỉ bật khi nhánh hybrid dev truyền text_risks. Không thêm API, quyền, cấu hình provider hoặc schema. Profile mới đi vào cả machine canonical và approved indexing profile hiện có.
- Màu giữ theo q/Q và kế thừa Form; child không làm rò trạng thái sang cha. Có native controls cho nền trắng, unused state, opaque state và indirect resources.
- Recursion16/operator budget cũ giữ nguyên; stack audit giới hạn128, color/alpha phải finite và trong nhóm hỗ trợ. Lý do rủi ro là tập mã cố định, không chép chữ native bị loại vào canonical hoặc log của audit.
- Không mở URL/tệp/model theo tài liệu. Object/resource resolution dùng pypdf có sẵn trong bounded child; OCR/render vẫn qua adapter đã duyệt. Không coi socket patch là OS sandbox hoặc audit này thay T-017.
- Lỗi enum membership với dictionary PDF đã sửa và có RED/GREEN; không nới canonical extra_forbidden để đọc API pagination envelope. Canary bị loại đến review/index/citation bằng actual OCR và preview pixels, không chỉ kiểm hàm audit trả flag.

Trong phạm vi hành vi đã công bố, không phát hiện thêm lỗi chặn sau sửa và kiểm targeted21/21. Các giới hạn occlusion/duplicate/custom glyph/advanced composition/corpus và thiếu alphabet Việt còn mở ở verification.md/Master; không xem đó là đã giải hoặc chứng nhận production. Full regression và kiểm cuối chỉ được ghi theo kết quả thực tế trong log. Người review độc lập/CI/acceptance vẫn chưa có.

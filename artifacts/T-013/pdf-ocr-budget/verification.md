# T-013 · Giới hạn OCR PDF và hướng dẫn lỗi (27/12/2026)

Parser hiện giới hạn 8 trang cần OCR và 12 triệu pixel render mỗi lượt để giữ ngân sách child; giới hạn này không được nâng trong checkpoint này. API trước đây trả remediation chung khi vượt giới hạn. Nay `error_info.remediation` nêu đúng giới hạn và cách chia tài liệu, giữ thứ tự trang và kiểm trước duyệt.

PDF giả 9 trang ảnh qua upload → worker → job failed trả `pdf_ocr_page_limit`, remediation có “8 trang cần OCR”, không phát canonical. Unit xác nhận lỗi xảy ra trước khởi tạo OCR model. `targeted.log`: 2/2 đạt; module `test_pdf_ocr` đã chạy 15/15 đạt trước lượt lưu log này. Black/Ruff 3 file đạt; `result.json` ghi SHA có phạm vi.

Chưa giải quyết PDF nhiều trang trong một document/revision. T-016 cần xử lý theo trang với checkpoint/retry, giữ thứ tự nguồn và gate duyệt trước khi bỏ giới hạn một lượt. Không có bằng chứng corpus, Docker converter hay production trong checkpoint này.

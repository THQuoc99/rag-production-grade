---
name: implement-feature
description: Dùng khi đã có tiêu chí nghiệm thu cho một tính năng hoặc thay đổi hành vi và được giao viết code trong repo.
---
# Triển khai một tính năng

1. Đọc AGENTS.md, task, SPEC, quyết định và test gần nhất. Nêu AC, giới hạn file, dữ liệu liên quan và rủi ro. Khi cần làm rõ, hỏi kèm đề xuất.
2. Chạy `python tools/vibe.py skills route feature --text "mô tả ngắn"`, chọn các skill có sẵn sát nhiệm vụ. Trước thiết kế, kiểm tra tái sử dụng theo P9, lưu kết luận hoặc căn cứ miễn trong task.
3. Giữ một thay đổi quan sát được. Nối đầu vào → kiểm tra dữ liệu và quyền → nghiệp vụ → đầu ra. Dùng hợp đồng hiện có, giữ API tương thích. Đừng cài gói hoặc thay schema ngoài quyết định đã chốt.
4. Với bug hoặc logic rõ, viết ca thất bại có ý nghĩa trước. Hoàn thiện lát cắt, kiểm cả biên và lỗi. Cập nhật feature map theo hành vi đã xác nhận.
5. Giao diff và bằng chứng cho review. Sửa lỗi theo mức độ rồi chạy lại verify và app. Báo AC nào đạt, lỗi hoặc chưa chạy. Không tự ký thay reviewer.

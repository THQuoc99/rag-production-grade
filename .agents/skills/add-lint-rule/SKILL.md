---
name: add-lint-rule
description: Dùng khi một lỗi agent tái diễn lần hai hoặc khi dự án cần cấm một pattern có thể phát hiện tĩnh.
---
# Biến lỗi thành kiểm tra

1. Đọc `playbook/recurrence.md`. Liên kết hai lần mắc lỗi. Ưu tiên sửa type hoặc API nếu có thể loại hẳn cách dùng sai. Nếu là lỗi hành vi, dùng test hồi quy hoặc property test thay cho regex.
2. Viết ví dụ sai và đúng, thêm ca alias hoặc ngoại lệ hợp lệ. Chứng minh kiểm tra cũ còn bỏ lọt.
3. Viết luật hẹp nhất theo AST hoặc trình phân tích tương ứng. Thông báo nêu cách sửa và trỏ tới `docs/rules/<id>.md`.
4. Chạy fixture, ghi ví dụ sai bị bắt đúng lý do và ví dụ đúng qua. Thử trên vùng nhỏ, dọn vi phạm cũ rồi chạy toàn repo. Không tự sửa ngoài phạm vi được giao.
5. Ghi phạm vi và nợ còn lại vào `docs/rules/README.md`. Nối vào verify và CI. Đính lệnh, kết quả và liên kết luật vào PR.

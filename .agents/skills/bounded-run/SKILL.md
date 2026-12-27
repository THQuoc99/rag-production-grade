---
name: bounded-run
description: Dùng khi lập kế hoạch hoặc bàn giao phiên dài có giới hạn. Không tự khởi động lịch, cấp quyền, tạo agent hay triển khai.
---
# Phiên có giới hạn

1. Đọc templates/run-contract.md và playbook/agent-workflow.md. Phân biệt việc soạn kế hoạch và quyền chạy. Nếu thiếu đích đo được, giới hạn, nơi chạy hoặc quyền, chỉ soạn nháp kèm đề xuất.
2. Xác nhận đã quan sát một lần chạy đúng. Khoanh một task, một vùng ghi riêng và lệnh được phép. Giữ một người hoặc agent chịu trách nhiệm ghi. Không dùng dữ liệu thật hoặc bí mật không cần thiết.
3. Nếu được giao chạy, kiểm hạn mức trước mỗi vòng. Mỗi vòng thử một thay đổi nhỏ, đo kết quả theo tiêu chí cố định và ghi một dòng quyết định. Không tự thay ngân sách, nới test hoặc nhân số agent.
4. Dừng khi đạt, hết hạn, mất khả năng kiểm chứng, cần quyền mới, gặp xung đột hoặc chạm điều kiện dừng. Không đẩy mã, tạo PR, merge, deploy, gửi tin hoặc gọi nguồn tính phí theo mặc định.
5. Bàn giao bằng Prompt 21. Ghi bản mã, phần chưa đạt, lựa chọn cần người quyết định, tài nguyên đã dùng và cách tiếp tục. Không gọi một bản nháp là đã phát hành.

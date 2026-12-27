---
name: verify-app
description: Dùng sau thay đổi hành vi, khi cần chứng minh một feature hoạt động hoặc trước khi báo hoàn thành thay đổi ứng dụng.
---
# Xác minh một luồng thật

1. Đọc `AGENTS.md`, `docs/architecture.md` và `docs/feature-map.yaml`. Chọn task, ID luồng liên quan và kỳ vọng trước khi chạy. Nếu thiếu, ghi phần còn thiếu và đối chiếu với tiêu chí đã xác nhận.
2. Chạy lệnh verify chuẩn của repo. Nếu lỗi, ghi bước và mã thoát, dừng kết luận thành công. Lệnh kiểm bộ khung chưa đủ.
3. Khởi chạy app ở môi trường thử đã được duyệt. Theo `reach` bằng driver hoặc thao tác thật. Thử ca chính, ca biên và lỗi. Chỉ chạy lệnh đã kiểm tra nguồn.
4. So từng `expect` với kết quả. Lưu bằng chứng đã che dữ liệu theo `artifacts/<task>/<feature-id>/<run>/`. Đính ảnh trước/sau hoặc video cho thay đổi giao diện và luồng. Dọn tiến trình thử của mình.
5. Báo lệnh, commit, kỳ vọng, thực tế, đường dẫn và phần chưa kiểm. Không sửa feature map để hợp thức hóa lỗi. Theo `playbook/verify.md` và yêu cầu riêng từng mức trong `playbook/task.md`.

---
name: docker-development
description: Dùng khi xây image, chỉnh Compose hoặc thay cách đóng gói ứng dụng.
---
# docker-development

1. Đọc manifest, lockfile, yêu cầu runtime, cổng, biến cấu hình, volume và trạng thái sẵn sàng.
2. Thu hẹp build context. Kiểm user chạy app, phiên bản image, dữ liệu ghi và cách cấp biến môi trường thử. Không đóng gói khóa.
3. Kiểm cấu hình, build, chạy smoke test, đọc log đã lọc và dừng đúng tài nguyên do phiên tạo. Giữ volume có dữ liệu.
4. Ghi môi trường, lệnh, phiên bản, phần chưa chạy và cách quay lại image trước.

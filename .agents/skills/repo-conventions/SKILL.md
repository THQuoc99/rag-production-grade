---
name: repo-conventions
description: Dùng khi thêm module, tạo file hoặc thay đổi ranh giới phụ thuộc trong repo đang mở.
---
# Đặt code đúng chỗ

1. Từ gốc repo, đọc `docs/project.md`, `docs/architecture.md`, `docs/rules/README.md` và hướng dẫn gần file đích nhất.
2. Tìm một ví dụ còn được dùng, test của nó và nơi gọi. Loại mẫu cũ đã bị cấm. Nếu sơ đồ chưa có, đối chiếu import, manifest, lệnh CI và code thực trước khi bổ sung.
3. Xác định chủ sở hữu dữ liệu, giao diện công khai nhỏ nhất, đầu vào cần schema, hướng import và nơi đặt test. Module mới chỉ khi chưa có nơi phù hợp.
4. Với phụ thuộc mới, dùng `prior-art-research` trước. Nếu xung đột quy ước, ghi quyết định thay vì nhân đôi pattern.
5. Sau khi triển khai, cập nhật sơ đồ nếu thay đổi ranh giới. Chạy lệnh chuẩn theo AGENTS.md. Trả đường dẫn module, lý do, test và kết quả.

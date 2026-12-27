---
name: write-tests
description: Dùng khi thêm ca nghiệm thu, kiểm tra thay đổi logic, sửa lỗi hoặc cần chứng minh một lỗi sẽ không tái diễn.
---
# Thiết kế và chạy kiểm thử

1. Đọc tiêu chí và hợp đồng, không suy ra kỳ vọng chỉ từ code mới. Với mỗi AC ghi đầu vào, hành vi quan sát được, tác dụng phụ và lớp kiểm tra.
2. Chọn ca đúng, biên và lỗi. Với quyền hoặc dữ liệu, dùng fixture cục bộ kiểm chủ sở hữu, người khác và đường bị từ chối. Dùng dữ liệu giả.
3. Với bug hoặc logic rõ, ghi nhận test đỏ đúng lý do trước khi sửa. Không dùng lỗi import làm bằng chứng tái hiện. Giữ ca hồi quy sau sửa.
4. Ưu tiên integration cho ranh giới và E2E cho đường người dùng. Cố định đồng hồ, seed và fixture khi cần. Không gọi dịch vụ thật nếu chưa được phép.
5. Báo lệnh, số ca đạt, lỗi và bị bỏ qua, bằng chứng trước và sau, giới hạn của fake. Chạy lại suite liên quan và verify sau lần sửa cuối.

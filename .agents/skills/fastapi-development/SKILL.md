---
name: fastapi-development
description: Dùng khi thêm hoặc sửa endpoint FastAPI và cần kiểm hợp đồng HTTP.
---
# fastapi-development

1. Đọc router, dependencies, schemas và test hiện có. Ghi method, path, mã trạng thái, quyền và schema đầu ra. Không đưa nghiệp vụ vào router.
2. Xác thực ở biên, ánh xạ lỗi rõ ràng. Tách chỗ mở transaction hoặc gọi dịch vụ ngoài. Xem tác vụ chặn luồng trong đường async.
3. Thử dữ liệu đúng, biên, dữ liệu không hợp lệ, quyền và tác dụng phụ. Kiểm OpenAPI nếu thay hợp đồng. Kiểm thêm HTTP thật theo feature map.
4. Báo hợp đồng cũ và mới, lệnh, phản hồi đã che thông tin và thay đổi client cần thiết.

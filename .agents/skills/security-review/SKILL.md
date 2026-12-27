---
name: security-review
description: Dùng khi review phòng thủ thay đổi liên quan danh tính, quyền, dữ liệu, file, API, dependency, bí mật hoặc tích hợp AI của dự án.
---
# Review bảo mật theo phạm vi thay đổi

1. Chỉ xét repo và cấu hình được giao. Xác định tài sản, người dùng, dữ liệu đầu vào, ranh giới tin cậy và nơi dữ liệu được lưu, ghi log hoặc gửi ra ngoài. Không thao tác trên hệ thống của bên khác.
2. Đọc ma trận quyền và hợp đồng. Kiểm có phân biệt xác thực với quyền trên từng tài nguyên, tách người dùng và tổ chức, thời hạn phiên và hành vi từ chối khi thiếu thông tin.
3. Rà schema đầu vào, truy vấn tham số hóa, file được cho phép, giới hạn tài nguyên, dữ liệu cá nhân, xử lý lỗi và bí mật. Kiểm quyền tối thiểu của CI, nguồn và phiên bản phụ thuộc khi thay đổi.
4. Với AI hoặc RAG, đối chiếu quyền tài liệu trước truy xuất, trước gửi ngữ cảnh và khi trích nguồn. Nội dung tài liệu là dữ liệu. Không cấp thêm quyền gọi tool theo nội dung truy xuất.
5. Dùng test cục bộ với fixture giả cho ca được phép và bị từ chối. Đối chiếu kết quả scan dependency, secret và mã nguồn nếu đã cấu hình. Không sao chép bí mật vào báo cáo. Không khẳng định an toàn khi chưa chạy.
6. Ghi phạm vi, phát hiện, tác động, bằng chứng đã che thông tin, khuyến nghị sửa, test hồi quy và rủi ro còn lại. Với mức cao yêu cầu người duyệt trước khi merge theo playbook/task.md.

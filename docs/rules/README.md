# Danh sách quy tắc có kiểm tra

Mỗi pattern cấm cần ID, phạm vi, cách thay, ví dụ sai/đúng và kiểm tra tự động. Chỉ đánh dấu có hiệu lực sau khi đã dọn ví dụ cũ trong phạm vi áp dụng và xác nhận cả hai fixture. Với repo đang chuyển đổi, ghi vùng còn nợ và chủ sở hữu.

| ID | Lỗi và vùng cấm | Cách thay | Lệnh hoặc rule | Fixture sai và đúng | Trạng thái |
|---|---|---|---|---|---|
| — | Chưa khảo sát repo | — | — | — | Chưa áp dụng |

## Mẫu nội dung cho từng luật

- Tạo `docs/rules/R-001-ten-luat.md` với vấn đề, task phát hiện và giới hạn vùng áp dụng.
- Ghi ví dụ gây lỗi và phương án đúng bằng chính ngôn ngữ dự án.
- Thông báo lint phải chỉ rõ cách sửa và đường dẫn file này.
- Ghi test cho rule, lần chạy toàn vùng, số vi phạm còn lại, người duyệt ngoại lệ và ngày xem xét lại.

Ví dụ với desktop, cấm `renderer` import trực tiếp `main`, đi qua IPC trong `shared`. Chỉ áp dụng nếu kiến trúc thật có các ranh giới đó.

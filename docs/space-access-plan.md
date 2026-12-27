# Không gian tri thức và quyền theo năm vai trò

Q-016 ngày 25/12/2026 thay phần tách vai trò ở Q-015. Cấu trúc tài liệu giữ Không gian → Chủ đề → Tài liệu.

| Vai trò | Phạm vi giao diện |
|---|---|
| Quản trị vận hành | Tổng quan vận hành và Đánh giá chất lượng |
| Quản trị IT doanh nghiệp | Tài liệu, Tiến trình xử lý, Không gian & quyền, Thành viên và chat trong phạm vi được đọc |
| Khách hàng | Chat với nguồn đã công bố trên site |
| Nhân viên | Chat theo không gian và nhóm tài liệu được cấp |
| Chưa cấp quyền | Thông báo chưa có quyền nội bộ |

Ban điều hành là một không gian, không phải vai trò. Không còn vai trò riêng Quản lý truy cập. IT chọn không gian trong Thành viên rồi cấp/sửa/thu hồi quyền của tài khoản. Theo Q-017, thành viên được chat và xem lịch sử mặc định, không còn lớp nhóm đọc. Tài khoản không thể tự thay quyền chính mình qua API.

## Tài khoản IT thật

Giữ capability can_manage_access và bảng access_managers từ Q-015 làm biểu diễn nội bộ tương thích. Giao diện ánh xạ capability này vào IT. Đổi nhãn không tự cấp thêm quyền cho tài khoản đang có. Tài khoản quản lý một vài KB cũ vẫn giữ quyền giới hạn đó, muốn thiết lập Thành viên cần được chủ DB cấp đủ quyền IT.

Chủ DB chạy `python -m scripts.provision_access` với DOCUMENTS_DATABASE là DSN owner, DOCUMENTS_ACCESS_TENANT và DOCUMENTS_ACCESS_USER xác định tài khoản đã tạo. Công cụ cấp capability IT, bật quản lý tài liệu trên các không gian hiện có trong cùng tenant, giữ dữ liệu nhóm cũ nhưng không dùng để hạn chế đọc. Thành viên có quyền đọc/chat và lịch sử cơ bản theo Q-017. Chưa chạy trên DB thật trong lượt Q-016. Không nhập DSN owner vào web.

## API và bằng chứng

Ứng dụng Documents dùng GET /v1/access, GET /v1/kbs/{kb}/members, PUT và DELETE /v1/kbs/{kb}/members/{user}. Theo Q-017, PUT chỉ nhận can_manage. Thành viên luôn có can_read và can_history; groups cũ không còn quyết định quyền. DELETE thu hồi toàn bộ quyền tại không gian đó. Máy chủ kiểm tenant, phiên và CSRF. Nhật ký trước/sau ghi cùng transaction.

Thu hồi áp dụng ở yêu cầu API tiếp theo, gồm phiên đang mở. Danh sách không gian từ session có thể cũ đến khi đăng nhập lại, máy chủ vẫn kiểm quyền thật. Nội dung đã đọc trước đó không thể lấy lại khỏi bộ nhớ người dùng.

Mô hình cũ Q-014/Q-015 được lưu trong sổ câu hỏi và bằng chứng tương ứng. Migration PostgreSQL của Q-015 vẫn cần kiểm trực tiếp trước rollout. Chưa review độc lập hoặc triển khai thật.



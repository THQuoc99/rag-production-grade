# T-006 · Q-017 · Thành viên và quyền Quản lý tài liệu

## Thay đổi đã xác nhận

Thành viên trong không gian mặc định có quyền đọc/chat và lịch sử. Form chỉ có checkbox Quản lý tài liệu. Thêm thành viên không cần bật checkbox này. Bỏ chọn quản lý khi sửa không xóa thành viên. Thu hồi toàn bộ quyền bằng nút Thu hồi và DELETE.

Không dùng nhóm đọc trong search/citation nội bộ, bỏ trường nhóm trên form tải tài liệu và thông tin tài liệu. Bản mới không có nhóm vẫn được lập chỉ mục và tra cứu đúng hiệu lực. Tài liệu từng có nhóm rỗng không còn bị phân loại draft chỉ vì nhóm rỗng. Khách vẫn cần công bố riêng, không tự thấy tài liệu nội bộ.

Cột groups_json, kb_groups, can_read và can_history được giữ để bảo toàn dữ liệu/schema, nhưng nhóm và cờ lịch sử cũ không còn chặn thành viên Documents. Profile và membership hiển thị quyền cơ bản đã chuẩn hóa. PUT membership chỉ nhận can_manage. Không sửa API 1.0 hoặc đổi dependency.

## Kiểm chứng ngày 25/12/2026

- TypeScript noEmit và Next build đạt, 10/10 trang tĩnh.
- Toàn bộ 64 ca backend có 63 đạt, một ca PostgreSQL bỏ qua do thiếu DSN thử. Kiểm mới cập nhật theo Q-017, gồm TXT không nhóm, đọc trong cùng KB bất kể nhóm cũ, lịch sử cơ bản, thu hồi trong phiên đang mở, tenant và CSRF.
- Web đạt 7/7 ca. Cảnh báo Node về transform types/ESM như trước.
- Edge trên bản build tại cổng 3000 kiểm modal chỉ có một checkbox quyền, thêm employee vào Ban điều hành không chọn quản lý, nhân viên tìm thấy nguồn. Bật rồi bỏ quản lý vẫn giữ thành viên. Thu hồi khiến chat không còn nguồn. Tải TXT không chọn nhóm và nhân viên tìm được nội dung.
- [Form mới](ui-simple-members-form.png). Tự rà soát service, DTO, client, thời gian hiệu lực, quyền quản lý và công bố khách.
- Chưa chạy trên DB thật, chưa có review độc lập hoặc kiểm PostgreSQL trực tiếp. Không có Git, so SHA-256 nguồn đầu/cuối phiên. Giữ lịch sử Q-014–Q-016 để truy vết, áp dụng Q-017 khi mâu thuẫn.

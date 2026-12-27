# T-006 · Q-016 · Năm vai trò · 25/12/2026

## Kết quả

Menu tài khoản có đúng Quản trị vận hành, Quản trị IT doanh nghiệp, Khách hàng, Nhân viên và Chưa cấp quyền. Quản lý truy cập không còn là vai trò riêng, Ban điều hành là tên không gian. Chỉ IT có menu Không gian & quyền, gồm Thành viên, cùng Tài liệu và Tiến trình.

Mã vai trò IT và capability can_manage_access hiện có được giữ để tương thích. Tài khoản bootstrap IT nhận quyền quản lý tài liệu trên các không gian hiện có trong tenant. Quyền đọc và nhóm cũ được giữ, không tự tăng quyền đọc chat. Tài khoản cũ chỉ quản lý theo KB không tự nhận quyền quản lý thành viên tenant. Chưa chạy bootstrap trên dữ liệu thật.

## Kiểm chứng

- TypeScript noEmit đạt, Next build đạt 10/10 trang tĩnh.
- Web tests roles.test.mjs và documents.test.mjs đạt 7/7. Kiểm đúng năm nhãn, capability ánh xạ vào IT và Admin/nhân viên/chưa cấp quyền không tự có quyền IT. Node còn cảnh báo transform types và tự nhận module như trước.
- Backend test_membership và test_knowledge đạt 9 ca, bỏ qua 1 ca PostgreSQL thiếu DSN thử. Kiểm bootstrap IT quản lý các không gian trong tenant, không tự thêm đọc chat, CSRF, tenant, thu hồi và giữ hợp đồng cũ.
- Edge kiểm bản build trên cổng 3000, IT mở Thành viên, cấp employee nhóm executive trong không gian Ban điều hành, nhân viên chat thấy nguồn. IT thu hồi và nhân viên hỏi lại không có nguồn. Admin không có menu tài liệu/quyền và bị từ chối khi vào /spaces. Điện thoại 390 px không tràn ngang.
- [Ảnh IT](ui-five-roles-it.png) · [Điện thoại](ui-five-roles-mobile.png).

Tự rà soát phạm vi UI, capability và bootstrap. Không đổi dependency, lockfile, skill hoặc schema. Không có Git để lấy diff, đối chiếu nội dung đầu/cuối phiên. Migration PostgreSQL Q-015 chưa kiểm trực tiếp, chưa review độc lập và chưa deploy.

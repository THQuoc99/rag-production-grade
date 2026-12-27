# T-006 · Q-015 · Thành viên theo không gian

## Phạm vi

Thêm app/db/knowledge_membership.py, app/api/knowledge_membership.py và scripts/provision_access.py. Bổ sung Profile.can_manage_access, menu Quản lý truy cập, thành phần SpaceMembers trong /spaces, cấp/sửa/thu hồi quyền, nhóm tài liệu đọc. Quản trị vận hành không có menu /spaces và truy cập trực tiếp bị chặn. Giữ API 1.0.

Quyền quản lý truy cập được chủ DB cấp qua bootstrap riêng. Không tự gán quyền này cho Admin báo cáo hoặc IT quản lý tài liệu. Không cho tự đổi quyền chính mình qua membership API. Nhóm đọc rỗng bị từ chối khi bật chat. Nhật ký ghi cùng transaction. Không chạy migration trên DB thật.

## Bằng chứng

- Ba ca tests.integration.test_membership đạt. Kiểm quyền, CSRF, tenant, tự sửa, schema, nhật ký, cấp và xóa. Có ca dùng TXT và worker thật trong fixture, phiên người đọc vẫn mở nhưng sau thu hồi search không còn hits và không mở được citation cũ.
- Bộ backend trước khi bổ sung ca search cuối đạt 63 ca, một ca PostgreSQL bỏ qua. Sau bổ sung và tự rà, chạy lại ba ca membership đạt.
- Kiểm trình duyệt Edge qua Next dev và FastAPI với SQLite tạm/kho trong bộ nhớ. Chủ DB fixture chỉ định it1 làm manager, UI thêm newreader, đăng nhập reader thấy không gian, manager thu hồi, reader đăng nhập lại bị chặn. Admin không có menu và /spaces từ chối. [Ảnh lúc cấp quyền](ui-members-live.png).
- TypeScript --noEmit đạt. Bộ web cũ trước thay đổi đạt 4/4. Không có dependency hoặc skill mới.
- Tự rà quyền ở API và RLS migration. Chưa kiểm chính sách migration mới trực tiếp trên PostgreSQL, chưa review độc lập. Cần chạy trên DB PostgreSQL thử với documents_api và xác nhận rollout trước triển khai thật.

## Cách thử

Bản minh họa tại /spaces. Chọn tài khoản → Quản lý truy cập → Thành viên, chọn không gian, thêm tài khoản mẫu, bật Tra cứu bằng chat, điền nhóm và xác nhận. Đổi sang vai trò tương ứng để thử. Thay đổi minh họa đặt lại khi tải trang.

Với DB thật, người quản trị hạ tầng thực hiện bootstrap theo [hướng dẫn](../../../../docs/space-access-plan.md). Khởi động web với DOCUMENTS_API_URL của Documents riêng, đăng nhập tài khoản được chỉ định. Tính năng không tạo tài khoản mới hoặc cung cấp credential qua UI.
Build cuối đạt 10/10, TypeScript và 4/4 test web đạt. Mục Thành viên được đưa lên đầu trang cho người có quyền quản lý truy cập. [Minh họa](ui-members-demo.png) · [Điện thoại](ui-members-mobile.png).
Kiểm lại bản build minh họa đạt cấp quyền employee vào Ban điều hành, hỏi thấy nguồn, thu hồi rồi hỏi không còn nguồn. Admin ẩn menu, điều hướng nội bộ trực tiếp /spaces bị từ chối. Điện thoại 390 px không tràn ngang.



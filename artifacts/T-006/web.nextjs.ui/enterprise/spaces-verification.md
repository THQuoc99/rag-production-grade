# T-006 · Q-014 · Không gian tri thức

Người dùng duyệt cấu trúc Không gian → Chủ đề → Tài liệu. Tiếp tục cùng T-006, P25 ghi Q-014 và SPEC 0.4, P23 tiếp tục phần UI đã giao.

## Kết quả

- Đổi nhãn Kho thành Không gian trong picker, chat, job, đánh giá và báo cáo. Kho lưu trữ vẫn giữ tên vì chỉ dịch vụ lưu tệp.
- /spaces hiển thị quyền hiện tại. Minh họa IT có ba không gian, nhân viên có hai, Ban điều hành có Toàn công ty và Ban điều hành, Admin báo cáo không được đọc.
- Chat minh họa lọc theo danh sách không gian có can_read, kể cả khi chọn tất cả. Ban điều hành tìm thấy tài liệu mẫu điều hành khi chọn đúng không gian, nhân viên hỏi cùng câu không có nguồn.
- Nút Tra cứu của từng không gian chuyển chat với phạm vi đã chọn. Vì vậy hỏi tài liệu Ban điều hành trong Toàn công ty trả thiếu căn cứ đúng hành vi.
- Ẩn loại tài liệu, gửi guide cho tài liệu mới và giữ loại cũ khi sửa phiên bản.
- Phiên thật vẫn dùng session.kbs, không có vai trò CEO tự nâng quyền. Không có ghi quyền hoặc tạo không gian thật trong thay đổi này. [Kế hoạch phần API còn thiếu](../../../../docs/space-access-plan.md).

## Ảnh

[IT](ui-spaces-it.png) · [Ban điều hành](ui-spaces-executive.png) · [Chat Ban điều hành](ui-spaces-executive-chat.png) · [Điện thoại](ui-spaces-mobile.png)

## Kiểm chứng

TypeScript --noEmit đạt. npm.cmd run build đạt trên Next 15.5.31, 10/10 trang tĩnh. node --experimental-transform-types --test tests/documents.test.mjs đạt 4/4, còn cảnh báo Node về transform types và module như trước. Edge chạy bản build loopback để kiểm các vai trò, tra cứu ngoài quyền, trang mobile và ẩn trường loại tài liệu. vibe.py check, plan.py check và scripts.check_repo đạt. Không chạy lại toàn bộ backend vì không thay file app.

Tự rà soát các nhánh quyền, đổi vai trò, lựa chọn không gian và giữ hợp đồng. Chưa review độc lập hoặc kiểm backend cấp/thu hồi thành viên vì chưa có API. Repo không có Git, đối chiếu SHA-256 đầu và cuối lượt xác nhận không thay app, package.json, package-lock.json hoặc skill-lock.json.

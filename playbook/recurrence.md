# Lỗi quay lại lần hai

**Nguồn** · P3, mục 7, 8.3, 11 · trang 5, 14–17.

Mỗi lỗi đã sửa cần test hồi quy. Khi lỗi cùng loại lặp lần thứ hai, liên kết hai lần xảy ra vào [task](../templates/task.md), tái hiện bằng ví dụ nhỏ, chọn tầng can thiệp và ghi kiểm tra mới trước khi tiếp tục. Tìm cả những chỗ có thể mắc cùng lỗi.

| Dấu hiệu | Câu hỏi tìm nguyên nhân | Thay đổi ưu tiên | Bằng chứng mong đợi |
|---|---|---|---|
| Dùng sai API | API cần nhớ quá nhiều điều kiện? | Thu hẹp API, chỉ mở sau adapter. | Gọi trực tiếp bị chặn. |
| Import sai tầng | Ranh giới có hiện trong thư mục? | Đặt lại vị trí, kiểm đồ thị import. | Import sai thất bại, gọi interface qua. |
| Timer, cờ tạm | Hai mô hình trạng thái xung đột? | Sửa nguồn sở hữu trạng thái rồi cấm workaround ở vùng đó. | Test thứ tự sự kiện không dùng chờ tùy tiện. |
| Comment biện minh | Đang tạo ví dụ xấu cho agent? | Loại workaround, đưa cách sửa vào lint. | Fixture không hợp lệ có chỉ dẫn sửa. |
| Báo xong nhưng app hỏng | Đã kiểm đường người dùng đi? | Thêm E2E và bằng chứng PR. | Tái hiện đỏ trước, xanh sau. |
| Sai logic lặp | Tính chất luôn đúng nào bị phá? | Property test, contract hoặc mô hình hóa. | Lưu phản ví dụ làm hồi quy. |
| Hiểu sai yêu cầu | Chuyển trạng thái nào chưa rõ? | Viết lại mục tiêu, statechart và tiêu chí. | Người phụ trách xác nhận và đối chiếu app. |
| Muốn thêm một dòng vào AGENTS.md | Tool nào có thể kiểm? | Dùng type, lint, test trước. Phần phán đoán mới xét eval. | Rule/test có tác dụng hoặc A/B cải thiện. |

## Quy ước comment

Giới hạn comment trong mã sản phẩm. Cho phép tài liệu API công khai, tiền tố `SAFETY:` giải thích bất biến và `TODO(TICKET-123):` gắn việc có người phụ trách. Ghi danh sách cho phép của dự án vào bảng luật. Cách sửa lỗi nằm trong thông báo lint. Không dùng disable hay nới cấu hình để làm xanh khi chưa được duyệt.

## Mười dấu hiệu cần xử lý

| Dấu hiệu | Hành động ngay |
|---|---|
| Dán lỗi rồi thử sửa ngẫu nhiên | Khóa đầu vào gây lỗi và tạo ca tái hiện. |
| Hướng dẫn dài và mâu thuẫn | Audit từng dòng, đo eval rồi rút gọn. |
| Điều phối nhiều agent trước khi ổn định | Đo lại GĐ 1–6, giảm phạm vi song song. |
| Còn ví dụ API cũ | Dọn bằng AST theo vùng rồi chặn mẫu cũ. |
| Tự viết lại thư viện hoặc thêm gói tùy hứng | Kiểm sổ quyết định và chi phí sở hữu. |
| Coverage cao nhưng lỗi vẫn lọt | Bổ sung E2E, property và mutation test. |
| Chấp nhận lời “xong” | Kiểm log, ảnh, video và commit. |
| Disable lint để vượt kiểm tra | Loại đường né, xử lý nguyên nhân. |
| Reviewer chỉ đọc diff | Bắt đầu từ hành vi, ưu tiên vùng rủi ro cao. |
| Đổi model làm mất quy trình | Đặt phép kiểm trong repo, CI và driver dùng lại được. |

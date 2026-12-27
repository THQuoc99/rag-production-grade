# Hai hội thoại minh họa

Các ví dụ dưới đây dùng dữ liệu giả. Không sao chép kết luận vào dự án thật.

## A · Đã có SPEC nhưng thiếu một quyết định

**Người dùng** — Đây là SPEC v0.4. Sinh viên tải PDF lên web để hỏi đáp bằng tiếng Việt, mỗi câu trả lời phải dẫn trang. Dùng FastAPI và PostgreSQL. Chưa cần chia sẻ.

**AI** — Mình đã ghi nhận nền tảng web, FastAPI, PostgreSQL và yêu cầu trích dẫn. SPEC chưa nêu thời điểm xóa tài liệu.

> **Q-001 · P0 · Tài liệu có cần dùng lại sau khi kết thúc phiên không?**  
> **Đề xuất A** — Xóa file và chỉ mục sau phiên vì bản thử chỉ cần hỏi đáp một lần. Cách này giảm dữ liệu phải lưu, nhưng lần sau phải tải lại.  
> **B** — Giữ theo tài khoản nếu cần lịch sử. Phải bổ sung phân quyền, thời hạn lưu và thao tác xóa.  
> Lựa chọn này quyết định cách quản lý file, chỉ mục và quyền truy cập. Bạn có thể chọn A, B hoặc mô tả cách khác.

**Người dùng** — Chọn A. Xóa sau 30 phút không hoạt động.

**AI cập nhật** — Q-001 được chốt theo câu trả lời trên. REQ-003 quy định xóa sau 30 phút không hoạt động. AC-003 dùng đồng hồ giả để thử ngay trước và khi hết hạn, kiểm tra cả file, chỉ mục và truy vấn lại. Ghi phần còn thiếu về cách nhận diện phiên nếu ảnh hưởng thiết kế. Không hỏi lại stack.

## B · Chỉ có ý tưởng

**Người dùng** — Chưa có SPEC. Tôi muốn làm app hỗ trợ ôn TOEIC.

**AI** — Mình sẽ viết SPEC nháp từ hai quyết định đầu tiên.

> **Q-001 · P0 · Bản đầu phục vụ người tự học hay lớp có giáo viên?**  
> **Đề xuất A** — Người tự học, vì có thể thử một bài luyện ngay mà chưa cần phân lớp.  
> **B** — Lớp có giáo viên nếu giao và chấm bài là mục tiêu chính. Cần thêm tài khoản và quyền.  
> **Q-002 · P0 · Kết quả đầu tiên người học cần thấy là gì?**  
> **Đề xuất A** — Hoàn thành 10 câu từ vựng, xem điểm và từ sai, vì dễ đo kết quả trên một phiên.  
> **B** — Một bài nghe có đáp án nếu ưu tiên nghe. Cần tệp âm thanh được phép sử dụng và trình phát.

**Người dùng** — Q-001 A, Q-002 A nhưng chỉ 5 câu. Tôi chưa chắc có cần tài khoản.

**AI cập nhật** — Chốt người tự học và 5 câu, không dùng số 10 đã đề xuất. Viết REQ-001 “làm 5 câu, xem điểm và từ sai”. AC-001 “đúng 3 câu thì hiện 3/5 và đúng 2 câu sai”. Tài khoản còn mở.

> **Q-003 · P0 · Có cần xem lại kết quả từ thiết bị khác không?**  
> **Đề xuất A** — Chỉ hiển thị kết quả trong phiên để demo luồng 5 câu sớm. Đóng phiên thì mất kết quả.  
> **B** — Lưu theo tài khoản nếu cần đồng bộ. Tăng phạm vi xác thực và quản lý dữ liệu.

## Mẫu ghi một dòng sau khi nhận câu trả lời

| ID | Mức | Câu hỏi | Đề xuất và lý do | Lựa chọn khác và đánh đổi | Trạng thái | Quyết định và nguồn | Tác động |
|---|---|---|---|---|---|---|---|
| Q-002 | P0 | Kết quả học viên cần thấy? | 10 câu và điểm để đo ngay | Bài nghe cần tệp và trình phát | CHỐT | 5 câu và điểm · phản hồi lượt 2 | REQ-001, AC-001 |

**Bàn giao phiên** — Đã chốt Q-001 và Q-002. Q-003 đang mở. Bước tiếp theo là xác định nhu cầu lưu kết quả. Chưa sinh module đăng nhập hoặc cơ sở dữ liệu.

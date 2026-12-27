# Quy ước kỹ thuật khi sinh code

Áp dụng theo loại ứng dụng. Ghi luật của dự án vào [sổ luật](../docs/rules/README.md) và ưu tiên kiểm tra tự động. Mỗi lựa chọn cần giải quyết một vấn đề quan sát được.

| Mặt kỹ thuật | Cách làm | Ca kiểm tra |
|---|---|---|
| Đặt tên và type | Theo ngôn ngữ và quy ước repo, tên thể hiện mục đích, kiểm kiểu chặt. | Type check bắt đầu vào sai kiểu, formatter giữ diff ổn định. |
| Module | Entry point chỉ ghép thành phần, nghiệp vụ không gọi trực tiếp framework hoặc SDK. | Fixture sai chiều import phải thất bại. |
| Đầu vào | Xác thực schema ở biên. Phân biệt thiếu, rỗng, giá trị 0 và sai kiểu. | Ca đúng, biên và sai kiểu cho từng trường quan trọng. |
| Lỗi | Dùng lỗi nghiệp vụ có mã ổn định. Ánh xạ một lần ở biên. Không nuốt exception hoặc lộ stack trace cho client. | Kiểm mã lỗi, nội dung và trạng thái sau lỗi. |
| Log | Ghi sự kiện, mã tương quan, thời gian, kết quả và lý do đủ chẩn đoán. Loại mật khẩu, token, nội dung riêng tư. | Tìm lại một yêu cầu bằng ID và xác nhận log không chứa bí mật giả lập. |
| Quyền | Xác thực danh tính tách khỏi quyền đối với từng tài nguyên. | Kiểm người không đăng nhập, sai chủ sở hữu và đúng quyền nếu có tài khoản. |
| Dữ liệu | Ranh giới transaction theo use case, migration được kiểm và có cách phục hồi. | Thử lỗi giữa chừng, dữ liệu cũ, lặp yêu cầu và cập nhật cạnh tranh khi có. |
| Tích hợp | Timeout rõ ràng. Chỉ thử lại khi an toàn với tác dụng phụ, giới hạn số lần. | Giả lập timeout, phản hồi muộn hoặc trùng, chứng minh không ghi hai lần. |
| UI | Thể hiện chờ, rỗng, lỗi, thử lại, thành công. Hỗ trợ thao tác bàn phím nếu phù hợp. | Kiểm gửi hai lần, hủy thao tác, ảnh ở màn hình mục tiêu. |
| AI | Ghi phiên bản model và dữ liệu đánh giá, theo dõi độ trễ, chất lượng và chi phí. Phân biệt tài liệu truy xuất với chỉ dẫn. | Kiểm thiếu bằng chứng, nguồn sai quyền, nội dung ngoài phạm vi và chất lượng theo bộ ca đã chốt. |

## Ví dụ xử lý lỗi ở biên

Yêu cầu không đúng kiểu phải bị từ chối trước khi ghi dữ liệu. Nếu nhà cung cấp tạm thời không phản hồi, trả mã lỗi ổn định đã quy ước, cho phép tra log theo mã tương quan và không trả chi tiết nội bộ. Dùng test riêng cho hai tình huống vì cách xử lý khác nhau.

Xem [bảy lớp kỹ thuật](quality.md), [quy trình lỗi lặp](recurrence.md) và [verify](verify.md) để kết nối thành kiểm tra chạy được.

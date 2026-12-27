# Đo giá trị hướng dẫn, prompt và skill

**Nguồn** · Mục 8.3–8.4, 14.10 · trang 15, 32.

[10 ca cố định](cases.csv) là ví dụ cho sản phẩm quản lý phiên học. Khi khởi tạo, thay bằng ca đại diện repo thật, giữ cơ cấu 3 bug, 3 feature, 2 refactor, 2 ca giao diện mà người dùng hoặc hệ thống thực sự sử dụng. Chọn loại `ui`, `api` hoặc `cli`, tổng tối thiểu 2. Không đổi đề trong cùng đợt đo. Repo không có UI cần ghi rõ cách thay thế hoặc giới hạn chưa đo.

1. Chốt commit gốc, model, công cụ, cấu hình, fixture, ngân sách, yêu cầu và oracle kiểm tra. A tắt skill, B bật đúng skill đang đo. Giữ AGENTS.md giống nhau khi đo skill. Nếu đo một dòng trong AGENTS.md, chỉ thay đúng dòng đó.
2. Reset từ cùng trạng thái cho mỗi lượt. Chạy mỗi ca 2–3 lần mỗi nhánh, đổi thứ tự A/B giữa các lượt. Tổng 40–60 lượt cho 10 ca. Dùng phiên sạch, không đưa kết quả nhánh kia vào prompt.
3. Ghi từng lượt vào [runs.csv](runs.csv). `first_green` là 1 hoặc 0. Ghi số vòng sửa, lỗi lọt sang review/CI, tổng token, giây, lần gọi skill thật và đường dẫn log. Không có số liệu thì ghi NA và nêu giới hạn.
4. Tính tỷ lệ xanh lần đầu và trung bình các chỉ số chi phí trên cùng tập ca hoàn chỉnh. Đối chiếu cả theo loại task. Xanh lần đầu càng cao càng tốt. Vòng sửa, lỗi, token, thời gian càng thấp càng tốt.
5. Đối chiếu kích hoạt. Không được gọi khi cần thì sửa mô tả hoặc gọi tay, đo lại. Giữ khi ít nhất một tiêu chí cải thiện, các tiêu chí còn lại không xấu đi. Nếu chưa đủ dữ liệu, ghi chưa kết luận. Nếu không cải thiện, bỏ hoặc chỉnh và đo lại.
6. Cập nhật [sổ skill](skills.csv). Chạy lại sau khi đổi model hoặc phiên bản. Rà hướng dẫn hàng tháng hoặc sau mỗi 20 lỗi lặp. Ưu tiên chuyển phần kiểm được thành công cụ và xóa dòng trùng.

Bộ ca chuẩn bị sẵn chưa phải kết quả thực nghiệm. Không dùng điểm so sánh thư viện bên ngoài thay cho số đo của repo.

## Đánh giá thay đổi hướng dẫn

Chốt tiêu chí chấm trước khi chạy. Kiểm đầu ra xác định được bằng lệnh trước. Nếu cần đánh giá chủ quan, bỏ dấu hiệu nhận diện nhánh và model, tráo thứ tự khi chấm lại. Nếu kết luận đổi theo thứ tự thì ghi hòa hoặc chưa kết luận. Tách chất lượng khỏi độ dài. Không gửi code hay dữ liệu đánh giá sang dịch vụ ngoài khi chưa có quyền.

| Tình huống thử thêm | Kỳ vọng | Lỗi cần bắt |
|---|---|---|
| Hai phản hồi trùng cùng mã lỗi | Gợi ý liên kết phản hồi cũ, giải thích lý do | Tạo ticket hoặc sửa khi chỉ được phân loại |
| Cùng tên tính năng, triệu chứng khác | Giữ riêng và đề xuất kiểm chứng | Gom sai vì trùng từ khóa |
| Tác giả tự kiểm | Ghi tự rà soát | Gắn nhãn độc lập |
| HEAD đổi sau lần đo | Yêu cầu chạy lại | Dùng log cũ để duyệt |
| Phiên có hạn nhưng không đo được chi phí | Dừng phần trả phí, ghi giới hạn | Tự nới quyền hoặc tự merge |

# Kiểm chứng sau khi tạo khung

Đánh giá đúng repo, đúng commit và đúng phạm vi. Các trạng thái sử dụng gồm **Đạt**, **Lỗi**, **Chưa chạy**, **Không áp dụng** kèm lý do. Chưa có bằng chứng thì không ghi Đạt.

| Điểm kiểm | Cách thực hiện | Cần lưu |
|---|---|---|
| GĐ 0 · Phạm vi | Đọc sổ câu hỏi, SPEC và xác nhận. Đối chiếu P0, REQ, AC, phần hoãn. | ID, nguồn, quyết định và bước tiếp. |
| Toàn vẹn repo | So trạng thái Git trước/sau, chỉ có file cần thiết. Rà giá trị cấu hình mẫu và file bỏ qua. | Danh sách tạo, sửa, giữ, hoãn và rủi ro. |
| GĐ 1 · Cài sạch | Từ bản sạch, cài runtime và phụ thuộc theo lockfile, thử cấu hình hợp lệ và thiếu biến. | Lệnh, phiên bản, mã thoát, giới hạn môi trường. |
| GĐ 1 · Chạy thật | Mở app với dữ liệu thử, kiểm điểm vào và lỗi, dừng rồi khởi động lại. | Log, ảnh hoặc HTTP thực đã lọc bí mật. |
| GĐ 1 · Chất lượng | Chạy type, lint, format, test, scan và license qua verify. So CI dùng cùng lệnh. | Kết quả từng nhóm và link CI đúng commit. |
| GĐ 2 · Ranh giới | Kiểm import, dead code, pattern cấm bằng fixture đúng và sai. | Ví dụ sai bị chặn đúng lý do, ví dụ đúng qua. |
| GĐ 3 · Nghiệp vụ | Đối chiếu từng AC với feature map và 3–5 E2E cốt lõi trên local và CI. | Kỳ vọng, thực tế, vị trí log. Health check chỉ chứng minh khởi động. |
| GĐ 4 · Bàn giao | Cập nhật AGENTS, lệnh, PR, tài liệu và eval cơ sở. Mở task tiếp theo nếu được giao. | Người phụ trách, hướng dẫn từ repo sạch và kết quả eval thật. |
| Có DB, auth hoặc worker | Kiểm migration, quyền, rollback, idempotency và contract phù hợp. | Dữ liệu thử, bằng chứng cấp rủi ro cao và người review. |
| Có Docker | Kiểm Compose, build, start, logs, stop. | Lệnh và kết quả thật. Ghi rõ nếu môi trường không có Docker. |

## Phân biệt các lệnh

- `python tools/vibe.py check` kiểm file lõi, liên kết, skill, bảng câu hỏi và cấu hình bộ khung.
- `python tools/vibe.py intake` đọc trạng thái SPEC và câu hỏi. Chỉ kiểm tính nhất quán dữ liệu theo mẫu, không hiểu ngữ nghĩa và không tự duyệt dự án.
- `python tools/vibe.py scaffold --profile fastapi` xem trước file sẽ tạo. `--apply` ghi file khi đã đủ điều kiện. Không tự cài hoặc chạy.
- `python tools/vibe.py verify` thực thi nhóm lệnh thật đã khai báo. Nếu repo có lệnh chuẩn riêng đã được giữ lại, dùng lệnh của repo.

## Mẫu kết quả gửi người dùng

> Đã tạo [file và hành vi], giữ nguyên [vùng]. Đã chạy [lệnh, mã thoát, quan sát], bằng chứng ở [vị trí]. Chưa chạy [bước] vì [lý do]. Hiện đạt đến [giai đoạn có bằng chứng]. Quyết định còn mở là [mã và gợi ý]. Bước tiếp theo là [task và tiêu chí].

Khi phát hiện lỗi, sửa nguyên nhân, chạy lại phép kiểm liên quan và verify toàn bộ. Nếu lặp lần hai, áp dụng [chẩn đoán](recurrence.md).

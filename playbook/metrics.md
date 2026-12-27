# Đo chất lượng trước khi mở rộng

**Nguồn** · Mục 10 và 13.4 · trang 16, 21.

Điền [bảng theo tuần](../evals/weekly.csv). Dùng cùng định nghĩa và mẫu số để so xu hướng. Nếu chưa có mẫu hoặc mẫu số bằng 0, ghi `NA`. Mốc dưới đây dùng để bắt đầu thảo luận, không phải cam kết hiệu năng.

| Chỉ số | Cách tính | Mục tiêu khởi điểm |
|---|---|---|
| Revert | PR bị hoàn tác / PR đã merge | <1% trong nhiều tuần liên tiếp |
| Sự cố | Số sự cố / số phát hành hoặc PR, chọn một mẫu số ổn định | Không tăng khi tốc độ tăng |
| Verify cục bộ | Phút từ đầu tới kết quả | <5 phút |
| CI | Phút từ push tới kết quả | <15 phút |
| Xanh lần đầu | PR verify xanh lần đầu / tổng PR | Ổn định hoặc tăng |
| Tự merge | PR thấp tự merge / tổng PR thấp | Chỉ tăng khi revert thấp |
| Mutation | Mutant bị test phát hiện / mutant hợp lệ | Theo dõi xu hướng |
| Tái diễn | Số lỗi cùng loại sau khi thêm check | Về 0 |
| Khảo sát | Tính năng lạ có quyết định / tổng tính năng lạ | Tiến tới 100% |
| Phụ thuộc thiếu quyết định | Đếm phụ thuộc mới chưa ghi lý do | 0 |
| Hướng dẫn và eval | Số dòng AGENTS.md cùng kết quả A/B | Khoảng ≤60 dòng, quy tắc quan trọng có eval |
| Token kiểm chứng | Token cho xác minh / tổng token | Tăng so với thời điểm đầu dự án |

Ghi thêm số PR phải làm lại sau review trên tổng PR được review cho GĐ 5. Bảng mẫu chọn số lần phát hành làm mẫu số sự cố. Đọc cả số lượng và tỷ lệ. Ví dụ 0 lần revert trên 2 PR chưa đủ để khẳng định đã ổn định. Chốt cửa sổ đo, số mẫu tối thiểu có ý nghĩa và người duyệt trước khi thử GĐ 8.

---
name: performance-review
description: Dùng khi có mục tiêu thời gian phản hồi, bộ nhớ hoặc chi phí, nghi ngờ chậm hoặc cần so hiệu năng trước và sau.
---
# Đo trước khi tối ưu

1. Định nghĩa một hành trình, dữ liệu thử, giới hạn máy, phiên bản và chỉ số có ý nghĩa. Chọn ngưỡng theo yêu cầu, chưa có thì đề xuất cách đo.
2. Ghi kết quả cơ sở trước thay đổi trên môi trường thử, tách lượt làm nóng. Không tạo tải lên hệ thống đang vận hành.
3. Dùng trace hoặc profiler để xác định điểm tốn thời gian. Phân biệt thời gian tính toán, DB, mạng, hàng đợi và model.
4. Nếu chỉ được review, dừng ở phương án và test đề xuất. Nếu được giao tối ưu, thay một yếu tố, giữ hợp đồng đúng và so lại trên cùng bộ dữ liệu.
5. Báo số lần đo, độ biến thiên, giới hạn, chi phí đổi lại và test chống hồi quy. Không khẳng định tăng tốc khi chưa đo.

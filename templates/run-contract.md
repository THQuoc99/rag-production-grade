# Kế hoạch và nhật ký phiên có giới hạn

**NHÁP · Chưa cấp quyền chạy.** Chỉ đổi trạng thái khi có xác nhận thật cho phạm vi cụ thể. Giữ phiếu trong nơi làm việc riêng được phép, tách khỏi bản mã dùng để đo.

| Điều khoản | Điền trước khi chạy |
|---|---|
| Mục tiêu | Một kết quả, mã task, thao tác người dùng và đầu ra kiểm tra được. |
| Bản nền | Base SHA, môi trường thử, worktree riêng và người giữ quyền ghi. |
| Phạm vi | Thư mục cho phép, vùng cấm, lệnh đã xem, quyền mạng, commit, công cụ, dịch vụ và thao tác cần người. |
| Ngân sách | Bắt đầu và hạn cuối có múi giờ, số vòng, chi phí tối đa, giới hạn dịch vụ và cách đo. Không đo được thì không dùng dịch vụ tính phí. |
| Điều kiện dừng | Đạt tiêu chí, hết ngân sách, không tiến bộ […] vòng, mất tín hiệu, cần bí mật/quyền, thay đổi ngoài vùng hoặc xung đột. Điều kiện tới trước có hiệu lực. |
| Khôi phục | Cách dừng tiến trình riêng, giữ công việc dở, gì được phép hoàn nguyên và cách kiểm tra. |
| Xác nhận | Người giao, tham chiếu, thời điểm và phạm vi. Để trống khi chưa có. |

## Mỗi vòng ghi một dòng

| Giờ | SHA hoặc diff | Giả thuyết và quyết định | Lý do | Phép kiểm và bằng chứng | Kết quả | Chi phí lũy kế |
|---|---|---|---|---|---|---|
| […] | […] | […] | […] | […] | […] | […] |

## Khi bàn giao

- Trạng thái và lý do dừng […] · Bản cuối […] · Thay đổi còn dở […]
- Phần đã kiểm, lỗi, mục chưa chạy, tài nguyên đã dọn […]
- Chênh lệch giữa kế hoạch với việc đã làm, rủi ro cần chú ý […]
- Việc cần người quyết định, khuyến nghị, lệnh tiếp theo và điều kiện chạy lại […]

**Giới hạn** · Phiếu này không tự hẹn giờ, không đo tiền, không cấp quyền và không ngắt tiến trình. Muốn chạy không giám sát, cần môi trường thực thi có hạn mức và cơ chế dừng tương ứng.

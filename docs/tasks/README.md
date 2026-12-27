# Sổ tác vụ

Chạy `python tools/vibe.py task T-001 "Tên việc" --risk medium` hoặc sao chép [mẫu](../../templates/task.md) vào `docs/tasks/T-001.md`. Mỗi file dành cho một thay đổi, ID không tái sử dụng. Ghi task đang làm vào [trạng thái](../status.md). Lệnh tạo file không tự xác nhận phạm vi.

Quy ước trạng thái đề xuất là **Nháp → Sẵn sàng → Đang làm → Đang kiểm chứng → Chờ duyệt → Hoàn tất**. Khi bị chặn, ghi trạng thái trước đó, phần còn thiếu và điều kiện tiếp tục. Tách việc mới sang ID khác nếu khác tiêu chí nghiệm thu.

## Tiếp nhận và chia việc từ v1.6

Theo [P22–P25](../../playbook/planning.md), kiểm tra ID hiện có trước khi tạo. Sau khi tạo, điền phiếu và đồng bộ [backlog](../backlog.md). Trạng thái trong bảng và phiếu phải trùng nhau. Ngoài chuỗi trạng thái trên, dùng **Bị chặn**, **Hoãn** hoặc **Thay thế** khi có lý do và ghi điều kiện xem lại. Một task cũ bị thay thế vẫn được giữ để truy vết.

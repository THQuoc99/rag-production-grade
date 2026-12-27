# Kiểm chứng T-006 · web.nextjs.ui · 24/12/2026

Windows, Node.js `v24.6.0`, Next.js `15.5.31`, React `19`, Tailwind CSS `3.4`, font `Be Vietnam Pro`. Repo không có Git.

## Kết quả kiểm tra

| Lệnh | Quan sát |
|---|---|
| `npm.cmd install` trong `web/` | Thoát 0 (`137 packages`) |
| `.\node_modules\.bin\tsc.cmd --noEmit` trong `web/` | Thoát 0 (không có lỗi TypeScript trên toàn bộ 6 route và `AppShell`) |
| `python tools/plan.py check` | Đạt (`6 task` hợp lệ) |

## Đối chiếu Design Tokens & 13 ảnh thiết kế Knowledge AI

- **Typography**: `Be Vietnam Pro` (`vietnamese`, `latin`), Page title `24–28px / Semibold`, Section title `18–20px / Semibold`, Body `13–14px`.
- **Phân quyền hiển thị độc lập theo 4 đối tượng người dùng (SPEC 2.0 mục 2)**:
  1. **IT Quản trị kho**: Sidebar chỉ hiển thị `Tài liệu`, `Kho tri thức`, `Tiến trình xử lý`, `Trợ lý tri thức` (kiểm thử nội bộ); bị chặn `403` nếu truy cập `/admin` hoặc `/evaluations`.
  2. **Admin vận hành**: Sidebar chỉ hiển thị `Tổng quan vận hành` và `Đánh giá chất lượng` (chỉ xem số liệu và mã sự cố, không mở nội dung tệp gốc của IT); bị chặn `403` nếu truy cập `/it`, `/storage`, `/jobs`, `/chat`.
  3. **Nhân viên hỗ trợ**: Sidebar chỉ hiển thị `Trợ lý tri thức` kèm phạm vi quyền đọc (`Kho Hỗ trợ`, `CSKH, Bán hàng`); màn hình chính chỉ hiển thị `Knowledge Assistant` nội bộ (không trộn widget khách hàng); bị chặn `403` trên mọi đường dẫn quản trị.
  4. **Khách hàng (Không đăng nhập)**: Ẩn hoàn toàn khung `Knowledge AI` và Sidebar nội bộ; chỉ hiển thị cổng chat công khai `Trợ lý May An` căn giữa màn hình; chặn `401/403` nếu gõ trực tiếp URL nội bộ.
- **Tối ưu gọn trong 1 khung màn hình (`h-screen` viewport fit)**:
  - Header `56px`, Sidebar `240px`, nội dung chính từng vai trò có chiều cao tổng `~480–565px` (`≤ 640px` khả dụng trên laptop 1080p scaling 125%), hiển thị bao quát toàn bộ KPI, biểu đồ, bảng tài liệu + lịch sử phiên bản hoặc khung chat mà không bị cắt phần thao tác phía dưới.
- **Đầy đủ 16 tình huống Production UX**:
  1. Đang tải dữ liệu (`Skeleton loading`)
  2. Chưa có tài liệu (`Empty state` + hướng dẫn tải lên)
  3. Không tìm thấy tài liệu (`Đặt lại bộ lọc`)
  4. PDF chỉ chứa ảnh (`OCR_REQUIRED` báo trang 4 và 7 + cách khắc phục)
  5. Upload quá dung lượng (kiểm tra `> 6 MiB` trước khi gửi)
  6. Upload bị trùng (thông báo `job_id` đã tồn tại)
  7. Worker xử lý thất bại (lý do, mã lỗi `OCR_REQUIRED`, `Request ID` và nút `Tải bản đã sửa`)
  8. Hai IT cập nhật cùng lúc (`409 STALE_REVISION` xung đột phiên bản)
  9. Phiên đăng nhập hết hạn (modal `Đăng nhập lại`)
  10. Không có quyền (`Access Denied` 403 theo vai trò)
  11. Nguồn bị thu hồi (ẩn ngay trích dẫn đã bị gỡ, không hiển thị lại)
  12. Chat vượt hạn mức (`429` thông báo thời gian `Retry-After`)
  13. Chat bị gián đoạn (`Hủy chờ` và `Thử lại`)
  14. Dashboard chưa có số liệu (hiển thị `"Chưa đo"`, không hiện `0%` giả)
  15. Mất kết nối (banner cảnh báo dữ liệu có thể không còn mới và khóa ghi)
  16. Xóa tài liệu (modal xác nhận chặn đọc ngay + tiến trình `purge job`)

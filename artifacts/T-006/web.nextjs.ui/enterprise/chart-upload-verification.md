# T-006 · Q-018 · Hai đường lượt hỏi và chọn không gian tải

## Kết quả

Biểu đồ ngày dùng hai đường Khách hàng (xanh ngọc) và Nhân viên (xanh lam), có trục lượt hỏi/ngày, điểm, số liệu khi rê chuột và focus. Bàn phím Tab và mũi tên chuyển điểm. ResizeObserver giữ kích thước chữ và biểu đồ theo khung, không thêm thư viện.

Overview Documents bổ sung daily gồm day, guest, staff. Dữ liệu lấy từ chính sự kiện đã lọc theo tenant, không gian, kênh và ngày. Không tính lỗi hệ thống vào số lượt hỏi thành công, không tổng hợp từ dữ liệu demo. UI bù ngày không có sự kiện bằng 0 trong kỳ đã chọn. API cũ chưa có daily vẫn hiện biểu đồ tổng kỳ như trước.

Hộp thoại tải mới có select không gian được cấp quản lý. Chủ đề đổi theo không gian, tệp đã chọn được giữ khi đổi đích. Không gian không có chủ đề, lỗi hoặc đang tải chủ đề sẽ chưa gửi được. Gửi thành công chuyển danh sách về đúng không gian và tài liệu mới. Thêm phiên bản không có select để chuyển tài liệu sang không gian khác.

## Bằng chứng

- [Biểu đồ desktop](ui-two-lines.png) · [Điện thoại](ui-two-lines-mobile.png).
- [Chọn không gian tải](ui-upload-space.png) · [Kết quả đúng không gian](ui-upload-space-result.png) · [Modal điện thoại](ui-upload-space-mobile.png).
- TypeScript noEmit và Next build đạt 10/10 trang tĩnh.
- 9 ca test_admin và test_txt đạt. Kiểm daily tổng theo kênh, ngày, loại lỗi hệ thống, cách ly tenant và hồi quy tải TXT.
- 7/7 kiểm thử web đạt. Node có cảnh báo transform types và tự nhận ESM như lượt trước.
- Edge kiểm hai polyline, số liệu hover, focus và mũi tên trên trang đang được focus, chế độ một ngày, không tràn ngang tại 320/390/768/1440 px. Đã sửa CSS icon toàn cục làm SVG ban đầu bị thu nhỏ.
- Kiểm UI minh họa tải TXT từ Kinh doanh & CSKH sang Kỹ thuật & Sản xuất, chủ đề đúng đích, file giữ nguyên, sau gửi picker chính chọn k03 và tài liệu mới hiện đúng. Modal bản mới không cho chuyển không gian. Đổi tiếp sang Toàn công ty lấy đúng chủ đề general.
- Rà đường gọi API tải dùng kb được chọn, cache chủ đề theo đích và chỉ đổi trang sau khi máy chủ trả thành công. Backend upload kiểm quyền hiện có giữ nguyên. Chưa chạy lại luồng upload qua proxy với backend thật trong lượt này, đã chạy API test và kiểm UI demo.

Không đổi schema, dependency, lockfile hoặc skill. Không có Git, so sánh nguồn đầu/cuối phiên. Tự rà soát, chưa có review độc lập, chưa deploy hoặc thay dữ liệu thật.

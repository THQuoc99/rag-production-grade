# T-006 · Kiểm giao diện doanh nghiệp ngày 24/12/2026

Q-013 thay chuẩn hình ảnh của Q-011 và Q-012. P25 giữ ID, các hành vi nghiệp vụ và backend. P23 tiếp tục M4. Tự kiểm trên máy người dùng, chờ người duyệt. Các tệp ảnh bắt đầu bằng `ui-` thuộc lượt này. Giữ nguyên ảnh cũ và hồ sơ lần trước.

## Xem nhanh

Mở theo thứ tự IT → tiến trình → công bố → trợ lý → Admin. Trang `/` mở màn theo vai trò hoặc đăng nhập. Ảnh thu nhỏ từ Edge, khung 1440 × 940 và 390 × 844.

| Màn hình | Trước | Sau | Trước trên điện thoại | Sau trên điện thoại |
|---|---|---|---|---|
| `/it` | [Trước](ui-before-it.png) | [Sau](ui-after-it.png) | [Trước](ui-before-it-mobile.png) | [Sau](ui-after-it-mobile.png) |
| `/jobs` | [Trước](ui-before-jobs.png) | [Sau](ui-after-jobs.png) | [Trước](ui-before-jobs-mobile.png) | [Sau](ui-after-jobs-mobile.png) |
| `/chat` | [Trước](ui-before-chat.png) | [Sau](ui-after-chat.png) | [Trước](ui-before-chat-mobile.png) | [Sau](ui-after-chat-mobile.png) |
| `/admin` | [Trước](ui-before-admin.png) | [Sau](ui-after-admin.png) | [Trước](ui-before-admin-mobile.png) | [Sau](ui-after-admin-mobile.png) |
| `/evaluations` | [Trước](ui-before-evaluations.png) | [Sau](ui-after-evaluations.png) | [Trước](ui-before-evaluations-mobile.png) | [Sau](ui-after-evaluations-mobile.png) |

[Xem nguồn](ui-source.png) · [Kênh khách](ui-guest.png) · [Đăng nhập](ui-login.png) · [Tài liệu từ API](ui-live-it.png) · [Số liệu từ API](ui-live-admin.png)

## Những gì thay đổi

| Điểm cần xử lý | Sửa trong web | Kiểm chứng và giới hạn |
|---|---|---|
| Điều hướng theo vai trò và không gian làm việc | Thu gọn thanh bên, menu điện thoại, bảng tài khoản, tiêu điểm bàn phím, phân biệt minh họa với phiên thật | Trang gốc, khách, người chưa cấp quyền, Admin mở IT bị chặn. Backend vẫn quyết định quyền |
| Quản lý kho | Danh sách và lịch sử cạnh nhau, trên điện thoại chuyển sang chi tiết có đường về. Tách trạng thái xử lý, hiệu lực và công bố | Thử lọc và xóa lọc, chọn chủ đề, văn bản gốc, thêm bản, gửi thiếu xác nhận và nhập sai tên khi xóa. Thống kê nhanh chỉ có ở minh họa vì API phân trang |
| Tiến trình | Theo dõi job thật mỗi 4 giây khi đang chạy hoặc chờ, ghi nhớ kho và tài liệu của job trong phiên | Thử từ tải lên tới sẵn sàng rồi quay lại tài liệu. Có thể tra theo mã. Chỉ có liên kết về tài liệu khi biết kho tương ứng. Sửa bản lỗi thử bằng minh họa |
| Chat | Tách nội bộ và công khai, nguồn riêng, hủy tra cứu, xác minh lại trước khi xem nguồn hoặc sao chép, ẩn nội dung khi không xác minh được | Đã mở nguồn ở cả hai kênh và kiểm sau thu hồi. Nội bộ hiển thị trích đoạn. Không tuyên bố có model sinh câu trả lời. Không tự đẩy thông báo thu hồi tới tab khác |
| Báo cáo | Bộ lọc kho dùng chung với đánh giá, số liệu thiếu hiển thị “Chưa đo”. Minh họa có biểu đồ ngày và cơ cấu kết quả | Admin thử có 2 lượt hỏi, 2 đủ căn cứ, chưa có lần đánh giá. API chỉ trả tổng kỳ nên bản thật dùng thanh tỷ lệ, không nội suy chuỗi ngày |

## Cách kiểm lại

1. Từ `web/` đã có dependency, chạy `npm.cmd run dev` rồi mở địa chỉ loopback trên cổng 3000. Không đặt `DOCUMENTS_API_URL` cho minh họa. Dữ liệu ngày 24/12/2026 đặt lại khi tải trang. Dùng nút tình huống và tài khoản để đổi vai trò.
2. Vào IT, chọn Cần kiểm tra → Quy định giao hàng → Tiến trình → Tải bản đã sửa. Chọn TXT UTF-8 và nhập lý do. Đảm bảo cần xác nhận trước khi công bố. Thử gỡ, nhập sai tên khi xóa và dùng Escape để quay lại. Trên điện thoại thử đi vào chi tiết, quay về danh sách và mở menu.
3. Chọn câu hỏi về áo thêu trong chat, mở nguồn, đổi sang khách. Nguồn hướng dẫn nội bộ không xuất hiện cho khách. Kiểm tra role không quyền. Ở Admin chọn kho rồi mở Đánh giá và kiểm kho vẫn được chọn, thử tình huống chưa đo.
4. Với API, đặt `DOCUMENTS_API_URL` là địa chỉ gốc của ứng dụng Documents riêng, không kèm `/v1`. Đặt `NEXT_PUBLIC_SITE_SLUG` và `NEXT_PUBLIC_WORKSPACE` trước khi khởi động Next hoặc build lại. Thiếu site sẽ tắt công bố và hỏi công khai. Dùng HTTPS cho triển khai có phiên. Không đặt thông tin bí mật trong biến công khai. Không trỏ proxy về API 1.0.
5. Lượt thử này dùng Next dev và Uvicorn trên loopback, ứng dụng từ `tests.integration.test_admin.AdminMetrics.asyncSetUp`, SQLite tạm, `Store` trong bộ nhớ, `TxtWorker.once()` sau thao tác ghi. Đăng nhập IT, tạo chủ đề, gửi TXT, chờ job sẵn sàng, lọc rỗng và bỏ lọc, xem nội dung, công bố, hỏi nội bộ, đăng xuất rồi hỏi khách, mở nguồn ở hai kênh. Đăng nhập Admin kiểm KPI, đánh giá và chặn IT. IT thu hồi, khách hỏi lại không còn đoạn “48 giờ” hoặc thẻ nguồn, IT xóa dữ liệu thử. Kết quả đạt trên Edge điều khiển qua DevTools. Đây là lần kiểm cục bộ, chưa có bộ chạy trình duyệt trong CI.

## Kiểm kỹ thuật và đánh đổi

- Trong `web/`, `.\node_modules\.bin\tsc.cmd --noEmit --incremental false` đạt. `npm.cmd run build` với Next 15.5.31 đạt, sinh đủ 9/9 trang tĩnh theo log, gồm sáu route nghiệp vụ. Build này ở chế độ minh họa.
- `node --experimental-transform-types --test tests/documents.test.mjs` trên Node 24.6.0 đạt 4/4. Có cảnh báo biến đổi TypeScript thử nghiệm và tự nhận dạng ESM. Không thay cấu hình module của ứng dụng chỉ để bỏ cảnh báo.
- Bàn phím Escape đã thử với hộp thoại. Ở 320 px thanh tài khoản bị cắt tại [Admin](ui-narrow-admin.png) và [đánh giá](ui-narrow-evaluations.png). Thu gọn nhãn, kiểm lại [Admin](ui-fixed-admin.png) và [đánh giá](ui-fixed-evaluations.png). Đo chiều rộng tài liệu so với vùng hiển thị ở 320, 390, 768, 1024, 1440 px cho sáu route minh họa, không còn tràn ngang.
- P9 giữ thành phần và thư viện đã khóa trong `web/package-lock.json`. [Next](https://www.npmjs.com/package/next), [React](https://www.npmjs.com/package/react) và [Tailwind](https://www.npmjs.com/package/tailwindcss) theo MIT, [Lucide](https://github.com/lucide-icons/lucide) theo ISC với phần kế thừa MIT. Các control gốc, CSS và icon có sẵn đủ cho phạm vi này, tránh thêm bộ UI và thư viện đồ thị khi API chưa có chuỗi ngày. Đề xuất skill ở [nhật ký](../../../../docs/skill-audit.md).
- Tự rà mã về kiểm quyền, xác nhận ghi, tách dữ liệu mẫu, cookie và lỗi API. Không ghi mã đăng nhập, cookie hay token vào ảnh. Chưa có review độc lập, đánh giá WCAG đầy đủ, Safari, thiết bị thật, tải lớn, nhà cung cấp AI hoặc thử web trên hạ tầng PostgreSQL + MinIO thật.
- Đề xuất tiếp theo sau khi duyệt giao diện là để API trả trạng thái công bố theo site và revision. Cần mở rộng hợp đồng và test quyền. Trong phạm vi hiện tại, UI hiển thị trạng thái chưa rõ hoặc kết quả thao tác trong phiên. Cách này giữ API nhưng không đồng bộ được thay đổi ở phiên khác.

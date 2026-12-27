# Chọn công nghệ có căn cứ

Đọc công nghệ đã chốt trong SPEC, khả năng đội, máy chạy, thời hạn và ngân sách. Không hỏi lại lựa chọn đã rõ. Nếu repo có sẵn, kiểm phiên bản trong manifest, lockfile và CI. Khi lời mô tả khác repo, nêu tác động và phương án xử lý trong sổ câu hỏi.

## So sánh nhất quán

1. Ghi điều kiện bắt buộc như runtime tại nơi triển khai, xử lý offline, dữ liệu không được gửi ra ngoài, bộ nhớ, ngân sách và giấy phép. Loại lựa chọn vi phạm trước khi chấm ưu điểm.
2. Chọn 1–3 hướng thực tế phù hợp. Khi khảo sát thư viện, áp dụng [reuse-first](reuse-first.md) với tối đa năm ứng viên mỗi quyết định.
3. So cùng các tiêu chí về độ khớp yêu cầu, kinh nghiệm đội, hỗ trợ kiểm thử, vận hành, chi phí, tương thích, bảo trì và cách thay. Ghi nguồn kiểm chứng. Nội dung chưa kiểm để **chưa xác minh**.
4. Đề xuất một lựa chọn, nêu lý do theo bối cảnh và một nhược điểm quan trọng. Khi còn quyết định thuộc người dùng, thêm câu hỏi kèm đề xuất. Ghi lựa chọn cuối cùng và bằng chứng vào ADR.
5. Ghim phiên bản sau khi kiểm tra tương thích. Ghi runtime, package manager, nguồn lockfile, công cụ CI và phiên bản model nếu có vào [sổ phiên bản](../docs/versions.md).

## Tránh thêm thành phần trước khi có nhu cầu

| Cần giải quyết | Có thể bắt đầu bằng | Khi nên bổ sung |
|---|---|---|
| API Python có schema | FastAPI nếu đội đã chọn Python và có kinh nghiệm | Xét framework khác nếu repo đã có quy ước hoặc cần chức năng quản trị tích hợp. |
| Giao diện | Dùng framework và bộ component hiện có | Thêm frontend riêng khi hành trình người dùng đòi hỏi tương tác độc lập. |
| Lưu dữ liệu | Không lưu với phép tính tức thời, SQLite cho thử nghiệm một tiến trình khi phù hợp | PostgreSQL khi cần quan hệ, dữ liệu bền vững và nhiều phiên ghi đồng thời. |
| Tăng tốc | Đo đường chậm và tối ưu truy vấn trước | Xét Redis khi cần dùng chung trạng thái tạm hoặc cache có chiến lược hết hạn. |
| Công việc nền | Đồng bộ với thời hạn chờ đã chốt nếu đủ | Queue và worker khi cần xử lý dài, thử lại hoặc giới hạn tải. |
| Tìm kiếm tài liệu | Đo mức cơ sở trên tập truy vấn thật đã cho phép | Thêm vector, hybrid search hoặc reranking nếu kết quả đo cho thấy lợi ích. |
| Đăng nhập | Tận dụng nhà cung cấp hoặc thư viện đã kiểm toán nếu cần danh tính | Chỉ thêm quyền và phiên theo vai trò thực, không tự viết mật mã. |
| Hạ tầng | Một cách chạy cục bộ tái lập được | Docker hoặc Compose khi cần đóng gói hoặc nhiều dịch vụ, orchestration khi có nhu cầu vận hành rõ. |

## Mẫu tóm tắt cho người dùng

> **Đề xuất** dùng [A] vì [hai điều kiện của dự án]. Đổi lại [chi phí hoặc giới hạn]. [B] phù hợp hơn khi [điều kiện khác]. Với mục tiêu [MVP], mình đề xuất chốt [A] và đánh giá lại khi [tín hiệu đo được]. Bạn muốn chọn A, B hay hướng khác?

Khi công nghệ đã được giao cho AI tự chọn, lưu quyết định và lý do, không xin lại cùng một xác nhận.

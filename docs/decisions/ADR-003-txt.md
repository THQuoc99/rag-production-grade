# ADR-003 · Tệp TXT của Documents

24/12/2026 · [T-003](../tasks/T-003.md) · Q-006 · Bản thử chờ nghiệm thu

## Phạm vi và lựa chọn

Tiếp nhận một TXT vào vùng cách ly riêng, chỉ trả 202 sau khi ghi được tệp và commit job. SHA-256 tính trên byte gốc. Khóa gửi lặp thuộc người dùng, tenant và KB, có dấu vết nội dung, metadata chuẩn hóa và thao tác. Khóa giao dịch PostgreSQL và ràng buộc duy nhất bảo vệ gửi đồng thời. Kiểm lại quyền sau khi gọi kho. Không giữ giao dịch khi chờ mạng.

Dùng lại `Worker` của `app/ingest/worker.py` cho nhận việc, retry và chạy nền. Giữ bảng jobs riêng trong DB Documents vì queue 1.0 có tác dụng ẩn bản cũ khi vừa nạp. Worker riêng đọc UTF-8 có giới hạn, không thực thi dữ liệu. Dùng `split_pages` và `FeatureHash` nội bộ làm mốc thử, lưu đoạn, offset Unicode, chỉ mục và trạng thái trong một giao dịch. Không gửi nội dung ra ngoài. Lượt giữ hết hạn hoặc khác chủ không được ghi. Bản mới lỗi giữ nguyên bản đang phục vụ. Chặn ID ngay lúc xóa, dọn từng khóa trong job riêng.

Quyền IT phải đúng tenant và KB trên mọi đường dẫn. API giữ cookie và CSRF của [ADR-002](ADR-002-knowledge-access.md). Vai trò PostgreSQL `documents_worker` tách khỏi `documents_api`. Không cấp quyền sở hữu schema cho hai role. Bản có nhóm chỉ dành cho nội bộ, bản thiếu nhóm là nháp. Chưa đưa vào chat hoặc công bố. Không đổi API 1.0.

## P9 và hạ tầng

Repo có multipart, SQL, worker, httpx và kiểm quyền. Thiếu adapter S3. [Q-007](../questions.md) chọn [boto3 1.45.8](https://pypi.org/project/boto3/1.45.8/) của AWS ([nguồn và giấy phép Apache-2.0](https://github.com/boto/boto3/blob/develop/LICENSE)). Cài riêng qua `extras/documents.txt` và khai báo extra documents. SDK có bản phát hành trên PyPI và [ghi có điều kiện](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/put_object.html). Đã đối chiếu registry và mã nguồn dự án, chưa xác minh được URL tag GitHub riêng cho phiên bản này. Không chép mã. Thử nghiệm đầu dùng curl, đã thay bằng SDK để giảm quản lý tiến trình và tệp tạm. Ứng dụng chỉ nhập SDK khi bật adapter. Cố định phiên bản trực tiếp, chưa khóa toàn bộ dependency bắc cầu, chưa kiểm toán lỗ hổng.

[MinIO Community](https://github.com/minio/minio) theo AGPL-3.0 đã lưu trữ chỉ đọc. [MinIO AIStor](https://docs.min.io/aistor/installation/container/install/) yêu cầu giấy phép. Q-007 giới hạn Community trong Docker với dữ liệu giả. Registry Docker Hub và Quay của dự án cũ không trả được manifest đã thử, nên dùng [image Chainguard](https://images.chainguard.dev/directory/image/minio/overview) cho linux/amd64, ghim digest trong [Compose riêng](../../compose.documents-test.yaml). Phiên bản do binary báo là RELEASE.2026-12-21T00-09-29Z, AGPLv3. Chưa kiểm toán bản dựng hoặc duyệt vận hành. Không dùng cho triển khai thật. Trước vận hành thật cần kiểm giấy phép và điều kiện bảo trì, quyền truy cập, mã hóa, sao lưu và khôi phục. Không chấp nhận điều khoản thay người dùng hoặc đăng ký dịch vụ.

## Quay lui

Dừng nhận upload và worker mới, tắt cấu hình kho ở factory Documents. Giữ DB, volume, trạng thái job và tệp. Không xóa bảng khi quay lui. API 1.0 vẫn dùng factory, DB và khóa riêng. Không tự phục hồi bản đã xóa. Muốn dùng dữ liệu thật cần thử trên bản sao và duyệt riêng.

# ADR-004 · Bộ đọc tài liệu cơ bản tái sử dụng thư viện hiện có

Ngày 25/12/2026 · T-007 · Q-019. Triển khai trong phạm vi backend đã giao; người dùng nghiệm thu checkpoint kỹ thuật theo Q-034 ngày 27/12/2026. Điều này không mở DOC/OCR/production hoặc quyền deploy.

## Vấn đề và lựa chọn

SPEC 2.0 mục 4 yêu cầu bốn định dạng và bất biến nguồn. Repo đã ghim pypdf 6.21.4 và python-docx 1.2.0, đang có ObjectStore/lease/queue riêng cho Documents. Quyền hiện hành Q-017 thay lớp nhóm đọc trong SPEC gốc. Không thêm dependency hoặc tải model trong lượt này.

| Phương án | Nguồn và giấy phép | Giá trị và đánh đổi | Quyết định |
|---|---|---|---|
| pypdf đã cài + python-docx đã cài + bộ đọc TXT/MD nhỏ | Metadata distribution trong .venv, pypdf BSD-3-Clause, python-docx MIT; requirements.txt ghim phiên bản | Tái dùng runtime, chạy offline, kiểm trang/đoạn/bảng đơn giản. Bố cục PDF phức tạp, bảng gộp và hình bị từ chối | Dùng cho M5 |
| Docling/HybridChunker theo hướng tham chiếu SPEC | Chưa có trong requirements/runtime; chưa duyệt phiên bản, model hoặc ngân sách tải | Có thể đọc bố cục tốt hơn và dùng tokenizer thật, cần đánh giá dữ liệu và dependency mới | Chưa cài, xem lại M6 |
| Tự giải mã PDF/DOCX từ đầu | Không cần gói ngoài nhưng tăng mã parser và rủi ro định dạng | Khó kiểm độ đúng, bảo mật và bảo trì | Loại |

P9 khảo sát repo trước. Không tuyển gói mới nên không cần chọn bản mới từ registry hoặc GitHub. Đã đối chiếu API tài liệu chính thức cho [pypdf extraction](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) và [python-docx Document](https://python-docx.readthedocs.io/en/latest/api/document.html). Tài liệu stable pypdf hiện chỉ bản mới hơn runtime, API dùng trong repo được kiểm bằng test trên 6.21.4 đã cài, không suy ra đã nâng cấp. pypdf nêu giới hạn OCR/vị trí bố cục phức tạp, python-docx iter_inner_content giữ thứ tự đoạn/bảng trong thân. Không sao chép code thư viện, không tải hoặc chạy mã mẫu bên ngoài.

## Thiết kế đã chọn

- API giữ envelope nhẹ, stage byte nguyên gốc trước 202. Worker chạy parser child với giới hạn RAM/CPU/wall time, không mang credential và không mở URL.
- Reader xuất source canonical và locator có version. Bảng chỉ hỗ trợ cột/hàng đơn giản, không bảo toàn được thì fail cả job.
- Pipeline chia theo source/mục, lưu source, chunk, parent, input hash và report. Cache chỉ dùng trong tenant/KB/document cùng profile, commit cùng lượt promote. Lease/đầu tài liệu được khóa lại trước khi ghi.
- PostgreSQL thêm RLS theo doc_versions/doc_chunks đã xác thực. Chỉ worker đọc cache. API source thô chỉ dành IT, khách chỉ có trích dẫn đã duyệt.
- Thêm policy ghi metric theo phiên nội bộ và sửa join revision tường minh trên PostgreSQL. Không mở SELECT metric nội bộ cho người dùng thường.

## Giới hạn và điều kiện xem lại

Bộ chia 900 ký tự và FeatureHash384 hiện tại là mốc chức năng, không thực hiện cấu hình 384 token BGE/HybridChunker trong SPEC. Giữ profile tách biệt để thay sau khi M6 đánh giá và có quyền dependency/model. Không so vector khác profile.

Giới hạn tiến trình không thay sandbox OS hoặc phần mềm quét mã độc. DOCX chỉ hỗ trợ thân tài liệu, PDF ảnh kể cả logo bị từ chối bảo thủ. Không chứng nhận đọc đủ mọi bố cục PDF. Cần bộ tài liệu doanh nghiệp đã ẩn dữ liệu và mẫu đối chứng trước khi tuyên bố tương thích thực tế. OCR và bảng phức tạp vẫn ngoài phạm vi. Khi đổi reader/splitter/model, lập chỉ mục riêng và kiểm lại nguồn, quyền, chất lượng trước chuyển.

Bằng chứng gồm test bốn định dạng, offset Unicode, header bảng, title/heading, reorder trang, vector reuse, lease/xóa, lịch hiệu lực, PostgreSQL RLS và MinIO restart. Xem [T-007](../tasks/T-007.md) và [hướng dẫn](../document-upload.md).

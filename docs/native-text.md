# T-009 · Markdown và bảng mã TXT

Q-021/Q-022 đã duyệt [ADR-006](decisions/ADR-006-native-text.md). Giữ API 1.0 và DB riêng. Chỉ bổ sung ba gói đã khóa trong requirements.txt, không cài OCR/DOC/model.

Owner dùng `python -m app.db.native_text` với DOCUMENTS_DATABASE trỏ DB Documents thử đã được phép. Migration gọi canonical/formats/ingestion cần thiết, thêm cột doc_versions.text_encoding nullable và marker, chạy lặp an toàn, không backfill hoặc sửa revision cũ. Không chạy trên DB thật chỉ từ hướng dẫn này. API và worker dùng cùng bản code/dependency; cài dependency trước khi chạy worker.

GET /v1/document-capabilities cần phiên, trả text_encodings gồm auto/utf-8/utf-16le/utf-16be/windows-1258 khi marker đã cài; trước đó chỉ công bố utf-8. Metadata multipart có trường text_encoding tùy chọn, default auto. Trường này chỉ áp dụng TXT; MD luôn UTF-8 (auto hoặc utf-8), PDF/DOCX không gửi. TXT không BOM mặc định UTF-8, UTF-16 thiếu BOM hoặc Windows-1258 cần chọn rõ. BOM trái lựa chọn, UTF-32, malformed bytes, C0/C1 hoặc ký tự thay thế bị từ chối, không đoán thống kê hay errors=replace.

Byte gốc/SHA được giữ nguyên. Nguồn mới chuẩn hóa NFC và CRLF/CR thành LF trước khi đóng băng; source offsets là Unicode code points trên source_text đã lưu, không phải vị trí byte. Download dùng charset đúng revision; metadata cũ thiếu bảng mã không được gán lại trong DB, download legacy mặc định UTF-8 theo hợp đồng cũ. UTF-8 giữ fingerprint cũ để replay request trước upgrade. Encoding khác UTF-8 tham gia fingerprint; thay nội dung/encoding với cùng key trả409.

Markdown dùng markdown-it-py4.4.0, mdit-py-plugins0.8.0, mdurl0.1.2 trong parser child có giới hạn hiện có. Giữ heading path, paragraph, nested lists, blockquote, code, từng hàng bảng kèm header, front matter, footnotes, math, link/image refs và HTML như dữ liệu nguồn. Không render HTML, chạy code/YAML/math hoặc tải URL/image. Bảng thiếu/thừa cột, fence chưa đóng hoặc khối cấu trúc vượt900 ký tự làm lỗi nguyên job; không công bố kết quả bị cắt. Tối đa6MiB/1triệu ký tự/3000chunks và parser timeout/CPU/memory vẫn áp dụng.

Canonical giữ envelope1.0, thêm text_encoding optional và block_type mới; reader_version v2 tách cache. Code mới đọc snapshot cũ, không giả định binary strict cũ đọc được snapshot mới. Rollback giữ dữ liệu và bộ đọc mới cho revision mới, dừng nhận job nếu code/dependency không đồng bộ. Không hạ binary hoặc drop/rebuild schema để rollback. Xem ADR-006 cho giới hạn contract.

UI giữ design system/menu/quyền đang có: IT mở Tải tài liệu, chọn TXT thì có Bảng mã TXT theo capabilities. File mới đặt lại lựa chọn; form thay đổi đặt lại idempotency key, retry không thay dữ liệu giữ key. Markdown không có selector, chỉ hiện hướng dẫn UTF-8. Xem bản gốc hiển thị bảng mã, loại khối, nguồn và nội dung text đã escape; không thay checkbox công bố thành chứng nhận human review.

Kiểm tại HTTP/worker/canonical/source/download bằng tests.integration.test_native_text, schema/reader bằng tests.unit.test_canonical và test_document_reader, client decoder bằng web/tests/text-encoding.test.mjs. Harness `python -m scripts.check_documents` dùng PostgreSQL restricted roles/MinIO trong Compose riêng với dữ liệu giả; TEST_OPENSSL cần trỏ executable đã có. DOCUMENTS_UI_CHECK=1 giữ server tối đa900s cho browser, không lưu credential vào artifact.

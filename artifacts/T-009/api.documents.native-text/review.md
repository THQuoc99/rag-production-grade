# T-009 · Tự rà soát code và bảo mật

Đã viết thay đổi nên đây là tự rà soát, không phải reviewer độc lập hoặc phê duyệt. Không có Git; so phạm vi file với checkpoint T-008 và đọc nơi gọi, test, migration, API/UI. Danh sách/hash cuối ở source-changes.json.

Phạm vi đọc: text_decoding, markdown_reader, document_processors/formats/parser child/process, canonical/pipeline/txt, native_text migration và knowledge allow-list, knowledge_files upload/capability/download; TextFileInput/textEncoding/DocumentAction/CanonicalExtracted; tests native/canonical/reader/client và harness PostgreSQL. Đối chiếu ADR-006, T-009, ma trận tenant/KB/publication và dependency license thực.

Tài sản là original bytes, machine source/snapshot/offset, quyền tenant/KB, receipt/idempotency và embedding cache. Đầu vào file/frontmatter/HTML/URL là dữ liệu không tin cậy; không được đổi metadata doanh nghiệp, gọi mạng hoặc render HTML. Parser vẫn subprocess bounded/no credential/network, output được validate Pydantic trước transaction. Các trường hợp lỗi không ghi snapshot một phần.

Đã đối chiếu truy vấn parameterized, trường SQL dynamic chỉ từ tên hằng trong code; marker không có dữ liệu người dùng, API/worker chỉ SELECT. Migration cộng thêm nullable/CHECK, khóa và transaction; không sửa snapshot cũ. Quyền download/canonical được kiểm lại qua phiên/KB, cross-tenant/revoke có ca HTTP và PostgreSQL RLS.

Các điểm đã xử lý: SQLite Row không có get nên đọc encoding qua dict(row); fingerprint loại default mới để giữ replay UTF8; download không tự gắn UTF8 cho UTF16; cache profile dùng reader thực sau parse; raw Markdown giữ indent/hardbreak, escaped pipe qua AST/library; fence một dòng không coi đã đóng; split source lines theo LF để không lệch map khi có U+2028. Ca Unicode separator bổ sung sau fullsuite, chạy riêng đạt.

Giới hạn có chủ ý: khối cấu trúc >900 ký tự bị lỗi nguyên job; chưa tokenizer/chunking phase4. Envelope canonical1.0 mở rộng enum/field: code cũ strict không bảo đảm đọc được dữ liệu mới, đã ghi ADR/rollback và yêu cầu nâng API/worker/UI cùng nhau. Không backfill DB hoặc rewrite original. Chưa có CVE scanner, benchmark doanh nghiệp, screen reader/axe hoặc review độc lập. MinIO Community chỉ dùng cô lập với dữ liệu giả theo quyền đã chốt; không triển khai thật.

Sau sửa đã chạy fullsuite96ca95đạt1skipDSN cũ; ca Unicode separator riêng đạt; node9ca và TypeScript đạt. Kết quả PostgreSQL/browser/build cuối được ghi riêng trong verification.md, không lấy kiểm khung làm kiểm ứng dụng. Không có phát hiện P0/P1 còn mở trong phạm vi tự rà; điều này không thay review độc lập trước triển khai.

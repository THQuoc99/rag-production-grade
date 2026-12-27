# T-012 · DOC/DOCX source coverage và chuyển đổi

**Checkpoint 27/12/2026 · picture v6:** Reader phát nguồn chữ/ảnh theo XML trong từng ô bảng khi có picture, giữ table/row/column và element path; ID segment gồm chỉ số child để không trùng qua nhiều đoạn. Ảnh trong ô tiếp nối gộp dọc rỗng chữ vẫn được phát. Native structure v9 giữ nguyên; [bằng chứng](../../artifacts/T-012/docx-table-order/verification.md). Chưa chứng minh toàn bộ Word layout.

**Checkpoint 27/12/2026 · `w:webHidden`:** Thuộc tính này khác giữa web và paginated view; trước khi có hợp đồng display mode, reader từ chối giá trị bật trong content/style đang dùng thay vì phát text như nguồn chắc chắn. Style không dùng được giữ; native v9/pictures v5 tách cache. [RED/GREEN và ASGI](../../artifacts/T-012/docx-web-hidden/verification.md). Chưa là so sánh render Word hoặc reprocess snapshot cũ.

**Checkpoint 27/12/2026 · hidden text:** Guard từ chối `w:vanish` có hiệu lực trong content/default/style đang dùng hoặc kế thừa trước canonical. Style ẩn không dùng và giá trị tắt vẫn đọc được. Native v8/pictures v4 tách cache; [RED/GREEN, ASGI và hồi quy](../../artifacts/T-012/docx-hidden-text/verification.md). Chưa bao phủ mọi cơ chế ẩn của Word; snapshot cũ cần đánh giá reprocess/review có chủ đích.

**Checkpoint mới 27/12/2026:** `w:contentPart` từng bị reader bỏ qua khi DOCX vẫn có paragraph khác. Reader native structure-v7 và pictures-v3 nay chặn `unsupported_docx_content` trước canonical; [RED/GREEN và ASGI](../../artifacts/T-012/docx-content-part/verification.md). Snapshot cũ không bị sửa; cần chính sách reprocess/review riêng trước khi thay bản đã duyệt. Đây là chặn mất nguồn, chưa là hỗ trợ contentPart hoặc production. Các profile v6/pictures-v2 bên dưới là lịch sử.

Checkpoint26/12 ảnh nhúng: dev worker có nhánh `documents-docx-pictures-v2/ocr-v2`, giữ native v6 nguyên khi không có ảnh; factory API dev mới mở picture preview. [ADR-014](../decisions/ADR-014-docx-picture-sources.md) và [bằng chứng](../../artifacts/T-012/docx-pictures/verification.md). Không đổi package/model/skill/lockfile/migration; Q-029/Q-030 vẫn chờ. Toàn T-012 chưa đóng hoặc production.

`docx_image_region` gắn original/derived DOCX asset, part/element path/rId/image SHA, frame, vùng crop/flip/rotation và polygon thật theo picture pixels; không tạo trang Word. Native trước/ảnh/native sau trong paragraph được segment theo XML. Table/cell/header inheritance/note giữ context; first-page header đang tắt không phát nội dung. Crop bị cắt không vào OCR/index, crop âm padding trắng có budget, góc bất kỳ có v2 raster profile; v1 vẫn đọc/preview được và không đổi int thành float khi deserialize. Image-only hyperlink giữ target như dữ liệu, không truy cập URL.

Parser vẫn chặn external image relationships, tag/quan hệ cha-con sai, hiệu ứng/shape chưa triển khai và ảnh không thuộc nhóm Q-026. Preview chỉ nhận block ID, resolve part trong child rồi kiểm lại quyền/hash/manifest sau render; không nhận ZIP path/URL từ client. DOC giả từ converter pin thật đã đi qua derived asset preview và chặn tamper manifest; không mở DOC upload public. Khả năng hiểu ảnh/đọc thứ tự trang/Word render fidelity vẫn ở T-014 và T-018, OCR Việt hiện thiếu alphabet trong weights chờ Q-030.

Q-024 giao triển khai; Q-025 local. T-011 đã xong kỹ thuật. T-012 bắt đầu bằng phần DOCX/native không cần dependency mới; DOC converter phải thẩm định và được phép trước cài/chạy. Chưa gọi phần đang viết là đã hỗ trợ đầy đủ.

## P9 và giữ hiện trạng

Tái dùng python-docx1.2.0 đã có, ZIP/XML preflight, canonical/review/index source contract hiện có. [python-docx document order](https://python-docx.readthedocs.io/en/latest/api/document.html) cung cấp iterator paragraph/table nhưng paragraph trong revision wrapper không xuất hiện trong danh sách thông thường. [Merged cell analysis](https://python-docx.readthedocs.io/en/latest/dev/analysis/features/table/cell-merge.html) mô tả grid access có thể trả cùng origin cho nhiều vị trí. Vì vậy không nối row.cells mà bỏ origin/span, cũng không giả đọc .paragraphs là bao phủ mọi phần.

Không thêm parser/model/skill; phần XML bổ sung chỉ đi qua preflight bound/noDTD/noENTITY/noactivecontent. Không dùng Word COM hoặc macro, không gọi hyperlink/relationship URL. Thư viện/thành phần không có API high-level được đối chiếu OOXML và lưu source location phần tử thật. Không đổi snapshot/readerprofile cũ; reader mới có version riêng.

## Hợp đồng DOCX

- SourceLocation bổ sung trường tùy chọn: package part, element path/ID, role, note links, numbering metadata, table/cell grid spans. Giá trị mặc định None giữ serialized hash canonical cũ. Không tạo page/bbox từ thứ tự XML.
- Duyệt body theo thứ tự thật; heading/style kế thừa, list/numbering metadata, cached field display và hyperlink label. Không thực thi instruction/field/URL.
- Header/footer chỉ phần được tài liệu tham chiếu, ghi part/role rõ, không đánh đồng thành nội dung body. Footnote/endnote ghi ID/part/reference thật; separator không là nội dung.
- Table grid origin/rowspan/colspan, explicit header, một hàng/no header, nested tables và multiline. Không gọi ô rỗng là mất dữ liệu, không tự sáng tạo tên cột hoặc lặp merged text như nhiều giá trị. Nested structure có quan hệ nguồn.
- Công thức OMML cơ bản được chiếu tuyến tính có source cho phân số, số mũ/chỉ số, căn, hàm, tổng/tích phân, delimiter, matrix và một số wrapper; không tính công thức hoặc bịa LaTeX/layout. Cấu trúc lạ fail-closed với mã riêng. Content controls/textbox/revision cần policy và cảnh báo rõ trước phục vụ.
- Ảnh/chart/diagram phải đi shared image service T-013/T-014; trước khi có engine thật vẫn báo cần xử lý visual, không tự bỏ ảnh để ready. Mọi phần chưa được xử lý đầy đủ phải hiện thiếu/chặn thích hợp, không công bố tài liệu đầy đủ chỉ vì có text.
- Bảo toàn source IDs cũ trong snapshot; reparse mới dùng readerprofile mới, không tái ghi phiên bản đã ingest. Bản gốc nguyên byte/hash và API1 giữ nguyên.

## DOC và nguồn dẫn xuất

Converter LibreOffice/UNO 26.8.3.1 đã pin/build theo [ADR-011](../decisions/ADR-011-doc-converter.md)/Q-028, chỉ dùng DOC giả trong sandbox. Parser child trả DOCX bytes/hash/provenance; một integration test chạy converter thật qua worker và review capture, giữ original/derived riêng, canonical source trỏ asset dẫn xuất và route recheck quyền/SHA. API vẫn từ chối .doc; T-017 executor boundary chưa xong. Broad formula/layout, embedded image T-013 và corpus còn thiếu.

Worker lưu riêng DOC gốc và DOCX dẫn xuất cùng hash/metadata; converter-through-worker/review synthetic test xác nhận flow. Test storage/review/purge và PostgreSQL+MinIO vẫn dùng parser mock; không thay bằng chứng harness parser. API vẫn từ chối .doc; executor T-017, visual, failure/recovery và real corpus còn mở.

Cập nhật hiện hành: [reader-v6-pg-s3](../../artifacts/T-012/api.documents.docx/reader-v6-pg-s3/verification.md) thêm converter thật trên PostgreSQL/S3 qua HTTPS. Original/derived, review gate, section/phantom, approved search/citation, MinIO recreate và denied download đều có ca trực tiếp. Ca purge/recovery asset với converter thật và failure injection đầy đủ chưa được kiểm trong lượt này; không suy từ phần lưu/tải thành toàn bộ vòng đời. Các mô tả store-mock bên trên giữ scope của checkpoint cũ.

Lượt lifecycle sau đó đã kiểm thêm hai revision DOC qua engine thật trên PostgreSQL/S3: purge mọi original/derived, giữ manifest khi provider failure, retry từ worker instance mới và thu gom orphan DOC nội bộ. Scope 13 nhóm/29 test PG, chưa chứng minh crash hoặc daemon recovery đầy đủ. Tệp test mới `test_asset_lifecycle.py` dùng parser stub cho contract nhanh, harness S3 dùng converter pin thật; không đánh đồng hai lớp bằng chứng. Không thay schema/reader để sửa lỗi operational này.

## Kiểm chứng

Reader v4 giữ noBreakHyphen/softHyphen bằng Unicode phân biệt, đồng bộ field projection; không nối mất dấu mã tài liệu. Header/footer locator giữ part/element path cùng section và variant reference tường minh. Table-row annotations chỉ lấy paragraph trực tiếp của cell; nested table có source độc lập. Tracked move/property revisions, AlternateContent và font-encoded symbols chưa có projection chắc chắn sẽ bị chặn bằng mã riêng, không trộn/âm thầm bỏ nội dung. [Quyết định native](../decisions/ADR-010-native-structure.md). Không suy linked-header inheritance hoặc first/even-page rendering chỉ từ part reference.

Reader v5/OMML linear v2 bổ sung visibility của phantom theo m:show: không đưa nội dung ẩn vào canonical/review/index; không tạo source formula cho công thức hoàn toàn ẩn. Walker không đọc lại Word run bên trong subtree math, và math budget tính cả nhánh ẩn. Canonical vẫn đọc profile v1 và snapshot cũ; JSON Schema xuất sẵn được kiểm khớp runtime qua check_repo. Chi tiết và nguồn ở ADR-010.

Reader v6 giải header/footer reference kế thừa theo section/role/variant, ghi inherited_from_section và enabled_by_settings. First/even part bị tắt ở mọi section không phát text; part rỗng tường minh dừng kế thừa. Không tạo settings part còn thiếu. Flags phản ánh cấu hình nguồn, chưa chứng minh header/footer đã xuất hiện trên trang cụ thể. Có giới hạn số section, reference và metadata lặp; snapshot cũ đọc được với các trường optional. Chi tiết trong ADR-010; các hạn chế explicit-only của reader v4 bên trên là lịch sử.

RED cho merged/nested/note/header source gap trước viết parser; GREEN cùng trường hợp, original/canonical/source offsets và strictreview thực. Bổ sung malformed ZIP/XML/relations/oversize/field/image/unsupported namespaces không silent drop; legacy native/other format regression, PostgreSQL/S3 và API1 schema khi checkpoint. Converter/visual chưa có môi trường sẽ ghi còn thiếu, không đóng T-012 chỉ vì DOCX tests đạt.

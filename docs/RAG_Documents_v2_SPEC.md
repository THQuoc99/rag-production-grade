# RAG cho tài liệu doanh nghiệp · Đặc tả sản phẩm và kỹ thuật 2.0

**24/12/2026 · Dự án mới · API-first · Tiếng Việt**  
**Mục tiêu đầu tiên** — IT nạp và cập nhật tài liệu. Nhân viên hỏi trong phạm vi nội bộ. Khách hỏi ngay trên web mà không cần đăng nhập. Admin biết lúc nào hệ thống chậm, gặp lỗi hoặc trả lời thiếu bằng chứng.

**Cách dùng.** Đọc sơ đồ trước, xem bản mẫu ba màn hình ở tài liệu UI đi kèm, rồi thực hiện [luồng đầu tiên](#start). Phiên bản 2.0 là số phiên bản của đặc tả. Phiên bản đầu của API sản phẩm dùng tiền tố `/v1`. Xây kho mã mới. Khung FastAPI cũ và các phép thử trong sổ tay là tài liệu đối chiếu.

[Kiến trúc](#arch) · [Ba giao diện](#ui) · [File gốc](#store) · [Nạp và cập nhật](#load) · [Truy xuất](#retr) · [Cơ sở dữ liệu](#data) · [API](#api) · [Đánh giá](#eval) · [Vận hành](#ops) · [Nghiệm thu](#tests) · [Kế hoạch](#start) · [17 quyết định](#decisions)

<a id="arch"></a>

## 1. Hệ thống cần làm được gì?

```mermaid
flowchart TD
    IT["IT chọn kho, domain và tệp"] --> API["FastAPI xác thực và kiểm tra"]
    API --> M["MinIO riêng tư lưu bản gốc"]
    API --> J["PostgreSQL giữ phiên bản và job"]
    M --> W["Worker đọc tệp và kiểm tra trang"]
    J --> W
    W --> C["Chia theo mục và mã hóa phần thay đổi"]
    C --> DB["PostgreSQL FTS và pgvector"]
    G["Khách không đăng nhập"] --> P["Chỉ nội dung được công bố"]
    E["Nhân viên đã đăng nhập"] --> I["Phạm vi nội bộ được cấp"]
    P --> R["Tìm kết hợp trong phạm vi được phép"]
    I --> R
    DB --> R
    R --> H["Xếp hạng và ghép bằng chứng"]
    H --> A["Kiểm tra lại quyền và trích dẫn"]
    A --> B["Chatbot trả phần có căn cứ"]
    W -.-> O["Chỉ số vận hành và đánh giá"]
    A -.-> O
    O --> D["Admin theo dõi doanh nghiệp"]
```

**Tình huống xuyên suốt.** Công ty May An có kho Hỗ trợ và kho Nhân sự. Ví dụ tập trung vào hai tài liệu trong domain Đổi trả của kho Hỗ trợ. Chính sách đổi áo đã công bố cho khách. Hướng dẫn duyệt ngoại lệ chỉ cho nhân viên hỗ trợ. Trang 1 của chính sách nêu quy tắc chọn sai cỡ, trang 2 nêu ngoại lệ khi xưởng thêu sai mẫu và yêu cầu gửi ảnh trong 48 giờ từ lúc nhận.

- Khách hỏi “Xưởng thêu sai mẫu, tôi gửi ảnh trong bao lâu và ai duyệt nội bộ?”. Trả mốc 48 giờ, dẫn trang 2 và nói chưa có căn cứ công khai để trả lời phần còn lại. Không tiết lộ tên tài liệu hoặc người duyệt nội bộ.
- Nhân viên thuộc nhóm Hỗ trợ đặt cùng câu hỏi có thể nhận cả hai ý nếu từng ý có nguồn hợp lệ. Người chỉ thuộc Nhân sự không tự động có quyền xem quy trình của Hỗ trợ.
- IT thay chính sách 48 giờ bằng 72 giờ. Dữ liệu lịch sử vẫn có nguồn riêng. Khách chỉ thấy bản đã được công bố và có hiệu lực tại thời điểm hỏi.
- Admin thấy lượt hỏi, thời gian phản hồi, tỷ lệ trả lời một phần và lỗi xử lý. Chỉ số lấy từ phiên đánh giá có nhãn được trình bày riêng.

**Phạm vi.** Chỉ nạp PDF có lớp chữ, DOCX, TXT và Markdown. Dành Excel, CSV, OCR, PowerPoint, URL, ERP, dữ liệu sống, GraphRAG, tác nhân tự quyết định, viết lại truy vấn nâng cao, bộ nhớ nhiều lượt, giao diện tự tạo doanh nghiệp và quản lý vai trò tùy chỉnh cho giai đoạn sau. Mỗi lượt hỏi độc lập. Nếu thiếu đối tượng, yêu cầu người hỏi gửi lại câu đầy đủ.

<a id="ui"></a>

## 2. Ba giao diện và quyền tối thiểu

**Một doanh nghiệp** là phạm vi cách ly dữ liệu. Mỗi doanh nghiệp có nhiều **kho tri thức** (Knowledge Base, KB). Mỗi tài liệu thuộc đúng một KB và một **domain** trong KB đó. Domain là chủ đề nghiệp vụ, ví dụ Đổi trả hoặc Bảo hành. Loại tài liệu như Chính sách, Quy trình, Hỏi đáp là bộ lọc khác. Định dạng như PDF là thuộc tính của từng tệp. Phân loại không cấp quyền.

| Tác vụ | Admin | IT được giao KB | Nhân viên | Khách ẩn danh |
|---|---|---|---|---|
| Xem số liệu của doanh nghiệp | Có | Trạng thái nạp trong KB được giao | Không | Không |
| Quản lý domain, tải lên, thay bản, xem file gốc | Chỉ khi được giao thêm quyền IT | Có, theo KB | Không trong bản đầu | Không |
| Công bố riêng một bản cho khách, thu hồi | Chỉ khi có quyền IT | Có, xác nhận rõ | Không | Không |
| Tìm kiếm và mở đoạn trích nội bộ | Theo quyền đọc riêng | Theo quyền đọc riêng | Theo KB và nhóm được cấp | Không |
| Xem lịch sử theo ngày | Theo quyền đọc lịch sử | Có trong KB được giao | Chỉ khi được cấp riêng | Không |
| Hỏi trên kênh công khai | Như khách | Như khách | Như khách | Không cần tài khoản |

**Quy tắc đơn giản ban đầu.** Admin, IT và người dùng chat là ba trải nghiệm. Khách và nhân viên dùng chung bố cục chat, khác phạm vi dữ liệu. Tài khoản nội bộ dùng phiên đăng nhập do backend xác minh và danh sách quyền được cấp sẵn. Chưa cần giao diện tạo vai trò. Người có nhiều nhiệm vụ được cấp từng quyền riêng. Không có quyền rõ ràng thì từ chối. Máy chủ quyết định danh tính và phạm vi, kể cả khi gọi API trực tiếp.

### 2.1 Admin · `/admin`

- Bộ lọc theo KB, khoảng 24 giờ, 7 ngày hoặc 30 ngày và kênh công khai/nội bộ. Mặc định 7 ngày theo giờ doanh nghiệp. Có thời điểm cập nhật, nút làm mới và trạng thái mất kết nối.
- Hàng chỉ số gồm số lượt hỏi, p95 tìm kiếm, tỷ lệ thiếu căn cứ, tỷ lệ lỗi HTTP 5xx. Biểu đồ lượt hỏi theo thời gian và phân bố kết quả đầy đủ, một phần, thiếu căn cứ. Lỗi hệ thống thống kê riêng.
- Tình trạng kho gồm số tài liệu, số bản đã sẵn sàng, hàng đợi, tuổi job lâu nhất, lỗi theo loại, dung lượng tệp gốc, số đoạn và tình trạng MinIO, PostgreSQL, worker, mô hình. Liên kết đến lỗi chỉ trong phạm vi quyền.
- Khối đánh giá ngoại tuyến ghi mã lần chạy, ngày đo, phiên bản cấu hình, Recall@5, MRR và tỷ lệ tìm đủ. So với mốc trước khi dùng cùng tập kiểm định. Thiếu dữ liệu hiển thị “Chưa đo”. Không suy ra độ chính xác từ phản hồi thích hoặc số lượt chat.
- Chỉ số trực tiếp dùng request ID để loại lượt lặp. Tỷ lệ thiếu căn cứ bằng số kết quả `insufficient_evidence` chia tổng phản hồi chat thành công. Tỷ lệ 5xx tính trên tất cả yêu cầu chat. Không có mẫu thì không hiển thị 0%. Không hiển thị nguyên văn câu hỏi hay nội dung tệp ở dashboard.

### 2.2 IT · `/it/documents`

- Thanh bên chọn KB, cây domain có số tài liệu. Tìm theo tiêu đề, lọc theo loại, định dạng, trạng thái, phạm vi và thời gian. Mỗi hàng hiện tên, domain, loại, bản đang dùng, bản đang xử lý nếu có, quyền, ngày cập nhật và thao tác.
- **Tải lên.** Chọn một tệp, KB, domain, tiêu đề, loại, nhóm đọc nội bộ, ngày hiệu lực và ngày kết thúc nếu có. Kiểm tra trước khi gửi. Mặc định chỉ nội bộ, chưa chọn nhóm thì lưu bản nháp riêng cho IT. Không tự mở cho toàn doanh nghiệp.
- **Chi tiết.** Hiện bản gốc, trạng thái từng bước, số trang, số đoạn, cảnh báo trang thiếu, vị trí lỗi, người tải, lịch sử, khoảng hiệu lực, lượt mã hóa mới và số vector dùng lại. Nút xem tệp gốc gọi API có xác thực. Không hiện khóa truy cập kho.
- **Cập nhật.** Chọn “Thêm phiên bản” trên tài liệu có sẵn. Giữ ID tài liệu, tạo revision mới. Hiển thị khác biệt, chạy kiểm tra, chọn thời điểm có hiệu lực. Cập nhật thất bại vẫn thấy bản cũ còn hợp lệ và lý do lỗi. Có thao tác thu hồi ngay khi bản cũ sai.
- **Công khai.** IT xem trước toàn bộ nội dung có thể truy xuất, đặt tên nguồn công khai và xác nhận “Cho phép khách hàng tra cứu bản này”. Mỗi revision phải được duyệt lại. Tài liệu trộn nội dung riêng và công khai phải tách thành bản riêng đã rà soát trước.
- **Gỡ công khai** chặn kênh khách nhưng vẫn giữ nội bộ nếu được phép. **Xóa** chặn mọi kênh, kể cả lịch sử, sau khi xác nhận. Ghi nhật ký người thực hiện, thời gian và phiên bản. Hiển thị tiến trình dọn dẹp.

### 2.3 Chat · `/chat/{site_slug}` và `/workspace/chat`

| Thành phần | Chat công khai | Chat nhân viên |
|---|---|---|
| Khởi đầu | Mở đường dẫn công ty, hỏi ngay | Đăng nhập, chỉ thấy KB được cấp |
| Chọn nguồn | Máy chủ ánh xạ site đến tập KB được phép công bố | Có thể lọc KB, domain trong quyền đọc |
| Trả lời | Câu trả lời ngắn, phần chưa đủ dữ liệu và gợi ý hỏi rõ | Cùng bố cục, có thêm nguồn nội bộ hợp lệ |
| Dẫn nguồn | Chỉ tên hiển thị đã duyệt, đoạn được phép trích và trang hoặc mục | Mở đúng đoạn, phiên bản, trang, hàng hoặc dòng trong phạm vi quyền |
| Giới hạn | Không upload, liệt kê tệp, tải bản gốc, xem lịch sử hay mở giao diện quản trị | Không sửa nguồn nếu không được cấp quyền IT |

Khi gửi, khóa gửi lặp, hiển thị tiến trình, cho hủy hoặc thử lại. Khi không có kết quả, gợi ý bổ sung tên sản phẩm. Khi dịch vụ lỗi, thông báo tạm gián đoạn. Trên điện thoại, trích dẫn mở trong bảng trượt. Hỗ trợ bàn phím, nhãn trạng thái bằng chữ, báo tải và lỗi cho trình đọc màn hình. Làm mới trang không cần khôi phục hội thoại.

<a id="store"></a>

## 3. File tài liệu được lưu ở đâu?

**Quyết định đã chốt** — Lưu byte gốc trong **MinIO** ngay từ môi trường Docker. Dùng giao diện API tương thích S3. Khi đổi sang Amazon S3, giữ ID tài liệu và logic nghiệp vụ. Không tự gửi file lên AWS ngay khi hệ thống khởi động.

| Dữ liệu | Nơi lưu | Cách tìm lại |
|---|---|---|
| Tệp gốc của từng phiên bản | Bucket riêng `rag-documents` trong MinIO | IT mở tài liệu → Lịch sử → Chọn phiên bản → Xem bản gốc |
| Bản tạm đang kiểm tra | Bucket riêng `rag-quarantine` | Chỉ dịch vụ nạp và quét tệp được truy cập. Dọn sau khi xử lý hoặc hết hạn. |
| Tên file, hash, vị trí, KB, domain, phiên bản, quyền | PostgreSQL | Tra theo tenant + KB + document_id + revision |
| Văn bản theo trang, đoạn con, vị trí, liên kết mục cha | PostgreSQL | Mở đoạn trích sau khi xác minh quyền hiện hành |
| Vector embedding | pgvector trong PostgreSQL | Tra liên kết đoạn với vector theo cấu hình mô hình |
| Báo cáo đánh giá và dấu vết | PostgreSQL và vùng báo cáo riêng hạn chế quyền | Admin xem số tổng hợp, nhóm kỹ thuật xem chi tiết đã ẩn dữ liệu nhạy cảm |

**Ví dụ lưu trữ.** IT tải `Chinh-sach-doi-ao.pdf` bản 3 của tài liệu `doc_42`. Máy chủ sinh khóa nội bộ. Tên tệp gốc là thuộc tính hiển thị, không dùng làm đường dẫn.

```text
s3://rag-documents/tenants/t01/kb/k02/documents/doc_42/revisions/3/obj_8fe2.pdf
```

Trong ví dụ này, `s3://` mô tả bucket và khóa. Endpoint được cấu hình trỏ đến MinIO. PostgreSQL giữ `storage_profile_id`, `bucket`, `object_key`, `size_bytes`, `sha256`, loại tệp và tên gốc. Không lưu URL công khai hay URL ký sẵn làm địa chỉ vĩnh viễn. Đổi tên, domain hoặc loại trong cùng KB không cần di chuyển file. Chuyển KB phải kiểm lại quyền và tạo bản đích có kiểm soát.

**Vị trí trên máy.** Đề xuất Docker Compose gắn volume `rag_minio_data` vào `/data` của dịch vụ MinIO và cấu hình máy chủ MinIO ghi vào đúng thư mục này. PostgreSQL có volume riêng. Dữ liệu nằm trên máy chạy Docker, không nằm trong thư mục mã nguồn. Tạo lại container mà giữ volume phải đọc được nguyên tệp. Không xóa volume khi cập nhật. Volume không thay thế bản sao lưu độc lập.

**Lựa chọn bản phân phối.** Kho `minio/minio` cũ đã được lưu trữ chỉ đọc ngày 25/04/2026 và ngừng bảo trì. Dùng bản MinIO còn được duy trì, đề xuất AIStor cho môi trường mới, xác minh giấy phép đang hoạt động trước triển khai. Bản Free theo hướng dẫn hiện hành dùng một máy và không kèm hỗ trợ. Không coi cấu hình một máy là phương án chịu lỗi cao.

### 3.1 Chuyển từ MinIO sang Amazon S3

1. Định nghĩa `ObjectStore` với các thao tác ghi, đọc theo luồng, kiểm tra metadata, liệt kê theo tiền tố, xóa. Cấu hình endpoint, region, bucket, cách định địa chỉ và cơ chế cấp quyền ở hạ tầng. Không để tầng nghiệp vụ phụ thuộc SDK riêng của MinIO.
2. Chỉ bắt đầu khi doanh nghiệp cho phép vị trí lưu mới. Tạo bucket đích riêng, chặn đọc công khai. Sao chép các bản còn được giữ, bảo toàn khóa. Đối soát số file, kích thước và SHA-256 theo từng revision. Không dùng ETag làm bằng chứng toàn vẹn duy nhất.
3. Đồng bộ thay đổi và yêu cầu xóa phát sinh. Tạm dừng ghi trong cửa sổ chuyển cuối nếu chưa có cơ chế đồng bộ liên tục. Đọc thử với quyền IT, kiểm tra khách không thể lấy file. Không chuyển khi còn chênh lệch.
4. Chuyển tham chiếu profile theo từng doanh nghiệp, kiểm tra tải về và mở trích dẫn. Chỉ thay vị trí lưu thì không cần embedding lại. Khi quay lui, đồng bộ cả file mới lẫn yêu cầu xóa trước khi trỏ về MinIO. Dọn kho cũ sau thời gian giữ đã duyệt.

<a id="load"></a>

## 4. Nạp, cập nhật và lập chỉ mục

### 4.1 Tài liệu được hỗ trợ

| Định dạng | Phần cần đọc | Vị trí dẫn nguồn |
|---|---|---|
| `.pdf` có lớp chữ | Văn bản theo thứ tự đọc, tiêu đề, danh sách và bảng đơn giản | Trang vật lý từ 1, khoảng ký tự, vùng hình nếu xác định được |
| `.docx` | Đoạn, tiêu đề theo style, danh sách và bảng thường trong thân tài liệu | Đường dẫn mục, thứ tự đoạn hoặc bảng và hàng. Không suy đoán số trang Word. |
| `.txt` | UTF-8 có hoặc không BOM, đoạn và dòng | Khoảng dòng và ký tự |
| `.md` | UTF-8, tiêu đề, đoạn, danh sách, khối mã, bảng đơn giản | Đường dẫn tiêu đề, dòng và ký tự |

**Giới hạn ban đầu** — Một tệp mỗi yêu cầu, 6 MiB cho tệp, 7 MiB cho toàn bộ multipart, tối đa 300 trang PDF, 1.000.000 ký tự trích xuất và 3.000 đoạn con. DOCX tối đa 1.000 phần tử trong gói và 32 MiB sau giải nén. Không cắt bỏ phần vượt giới hạn để công bố phần còn lại.

Nếu trang PDF có nội dung chỉ xuất hiện dưới dạng ảnh thì báo `ocr_required` kèm số trang. PDF có cả trang chữ và trang ảnh thiếu nội dung phải dừng. Chỉ bỏ trang trắng khi xác minh được. Tệp hỏng, mã hóa, sai loại hoặc bảng không giữ được ý nghĩa phải báo lỗi có hướng xử lý. Không công bố âm thầm một phần tài liệu.

### 4.2 Giao dịch nạp một bản mới

1. Kiểm tra phiên đăng nhập, quyền ghi KB, metadata, giới hạn dung lượng, tên mở rộng, loại khai báo và chữ ký nội dung. TXT/MD phải là UTF-8. Tên tệp do người dùng gửi không trở thành khóa đối tượng.
2. Ghi tệp cách ly, tính SHA-256 trên byte gốc. Khóa thao tác theo tài liệu, kiểm tra revision dự kiến và khóa chống gửi lặp. Chỉ sau khi ghi xong tệp và lưu thành công bản ghi job mới trả `202`. Dọn đối tượng mồ côi nếu giao dịch DB lỗi.
3. Worker nhận việc có thời hạn, quét trong môi trường cô lập. Không chạy macro, lệnh hoặc URL nhúng. Giới hạn RAM, CPU, thời gian và giải nén. Tệp an toàn được chuyển sang khóa gốc bất biến và xác nhận hash trước khi dùng.
4. Đọc cấu trúc, đối chiếu số trang và bảng. Lưu ID khối, đường dẫn mục, thứ tự và tọa độ nếu có. Chia đoạn, tạo hoặc dùng lại vector. Chỉ mục tạm bị loại khỏi mọi truy vấn phục vụ.
5. So số đoạn, số vector, chiều, giá trị hữu hạn, vị trí trích và phạm vi quyền. Trong một giao dịch kiểm tra lượt xử lý còn hợp lệ, gắn bản mới vào lịch hiệu lực nội bộ và chuyển sang `ready`. Không tự công khai bản mới.
6. Công việc có thể chạy lại. Cùng khóa gửi lặp và nội dung tương đương trả cùng job. Khác byte hoặc metadata nghiệp vụ với cùng khóa trả `409`. Hai người sửa từ cùng bản gốc chỉ một yêu cầu thắng. Job cũ mất lượt giữ không được phép công bố.

**Trạng thái job** — `queued → running → ready` hoặc `failed`, `superseded`. Lỗi tạm thời thử tối đa 3 lần kể cả lượt đầu, tăng dần thời gian chờ. Lỗi định dạng kết thúc ngay. Tách trạng thái xử lý tệp, trạng thái hiệu lực và trạng thái công khai. Ví dụ một bản có thể đã đọc xong, có hiệu lực cho nhân viên nhưng chưa được duyệt cho khách.

### 4.3 Phiên bản và ngày hiệu lực

- Tệp đã nạp là bất biến. Cập nhật tạo revision tăng dần trong cùng document_id. Không ghi đè byte gốc. Lưu người thay, lý do, thời điểm ghi nhận và khoảng hiệu lực `[valid_from, valid_to)`. Thời gian lưu UTC, ngày nghiệp vụ theo múi giờ doanh nghiệp, mặc định `Asia/Ho_Chi_Minh`.
- Tại mỗi thời điểm chỉ có tối đa một bản phục vụ cho mỗi tài liệu và kênh. Khi bản mới đã sẵn sàng, đóng khoảng cũ tại thời điểm chuyển giao trong một giao dịch. Nếu đã có lịch tương lai xung đột, yêu cầu IT giải quyết. Trong khi nạp, bản cũ vẫn dùng được nếu còn hiệu lực và được phép.
- Khi bản cũ hết hạn, bị thu hồi hoặc sai quyền, chặn ngay. Không quay về bản cũ để lấp chỗ trống. Nếu revision mới thay thế đã có hiệu lực nhưng chưa được duyệt công khai, kênh khách ngừng dùng tài liệu đó cho đến khi IT duyệt.
- Ví dụ bản 2 cho phép 48 giờ đến hết 31/12/2026. Bản 3 cho phép 72 giờ từ 01/01/2027. Người có quyền lịch sử hỏi tại ngày 30/12 thấy bản 2, hỏi tại 01/01 thấy bản 3. Khách chỉ được đọc thông tin có hiệu lực lúc hỏi và đã duyệt cho đúng kênh.
- Quyền xem lịch sử cần đồng thời thỏa quyền hiện tại và phạm vi cho phép của bản cũ. Ngày trong câu hỏi không tự cấp quyền. Xóa tài liệu chặn mọi phiên bản. Gỡ công khai không xóa bản gốc.

### 4.4 Chia đoạn và chỉ mã hóa lại phần thay đổi

Dùng Docling cho PDF/DOCX, phân tích tiêu đề và khối mã cho Markdown, tách đoạn rồi câu cho TXT. Thử HybridChunker theo tokenizer của embedding. Kiểm tra lại quan hệ cha–con và lời trích sau khi tách.

**Đoạn con** là đơn vị được lập chỉ mục. **Mục cha** là nhóm các đoạn cùng điều khoản hoặc chủ đề. Lưu liên kết cha và thứ tự của các đoạn, không tạo vector cha trùng lặp ở v1.

| Dữ liệu | Quy tắc |
|---|---|
| Chính sách, hướng dẫn | Theo tiêu đề, điều khoản, bước, cảnh báo. Gắn quan hệ giữa quy tắc với ngoại lệ, điều kiện và phần dẫn chiếu. Gặp tiêu đề ngang cấp mới thì dừng kế thừa. |
| Nội dung qua trang | Mỗi đoạn con nằm trong một trang hoặc khối có địa chỉ ổn định. Hai con ở hai trang được dùng chung cha khi xác minh cùng mục. Trả hai nguồn riêng để mở đúng vị trí. |
| Bảng | Giữ tên bảng, đầu cột, đơn vị, khóa dòng và hàng tương ứng. Lặp đầu cột ở bản tìm kiếm. Giữ vị trí của hàng và tiêu đề gốc. Bảng nhiều trang chỉ ghép khi thứ tự và ý nghĩa các cột khớp. |
| Văn bản tự do | Ưu tiên đoạn, câu, vế rồi mới dùng cửa sổ token. Không cắt giữa mã `MX-17`, số và đơn vị hoặc cụm phủ định nếu còn cách chia phù hợp. |
| FAQ và Markdown | Giữ cặp hỏi–đáp, đường dẫn tiêu đề, danh sách và khối mã. Hiển thị khối mã như dữ liệu, không chạy nội dung trong đó. |

**Cấu hình thử nghiệm ban đầu.** Tối đa 384 token mỗi con, tính cả tiêu đề bổ sung bằng tokenizer của mô hình embedding. So với 256 và 512. Ranh giới trọn ý có 0% chồng lặp. Chỉ thử lặp một câu ngắn tối đa 10% khi buộc phải tách. Nếu thiếu chỗ, giữ liên kết tới câu trước. Tối đa 1.024 token cho mỗi mục sau mở rộng và 2.048 token bằng chứng cho cả lượt, tính lại bằng tokenizer của mô hình trả lời.

**Bất biến nguồn.** `source_text[start:end] == hit.text` với chỉ số Unicode từ 0, cuối khoảng không tính. Vị trí tính trên văn bản trích xuất đã cố định theo phiên bản bộ đọc, trước khi bỏ dấu hoặc thêm tiêu đề. Trang PDF từ 1. DOCX, TXT và MD dùng `locator` theo mục, hàng hoặc dòng, không tạo số trang giả. Không dùng nội dung do mô hình tự bổ sung làm lời trích.

**Tái sử dụng vector.** So khớp nội dung đầu vào thực tế của embedding, gồm tiêu đề, phần ngữ cảnh, thân đoạn, đầu cột và đơn vị. Khóa dùng lại gồm tenant, KB, document_id, phiên bản bộ đọc, bộ chia, tokenizer, mô hình, số chiều và hash của đầu vào. Không dùng chung vector giữa các doanh nghiệp.

- Ví dụ 100 đoạn, 3 đoạn thay đổi, 97 đầu vào còn lại giống hệt và cùng cấu hình. Kỳ vọng 3 embedding mới và 97 lượt dùng lại. Nếu tiêu đề thay đổi khiến 20 đoạn có đầu vào mới thì tính cả 20, kể cả khi thân đoạn giống hệt.
- Mỗi revision vẫn lưu vị trí, liên kết cha, quyền và ID đoạn riêng. Khi chỉ thay đổi thứ tự trang thì có thể dùng vector cũ nhưng phải trích đúng trang mới. Đổi quyền chặn ngay mà không cần đợi embedding.
- Khi đổi mô hình hoặc cấu hình không tương thích, xây chỉ mục mới bên cạnh bản đang phục vụ. Đánh giá, bắt kịp quyền và dữ liệu xóa rồi chuyển. Không so vector giữa các không gian mô hình khác nhau. Chỉ dọn vector khi không còn bản nào hợp lệ tham chiếu.

<a id="retr"></a>

## 5. Knowledge Retrieval và trả lời có căn cứ

### 5.1 Phạm vi trước khi truy xuất

Kênh công khai nhận `site_slug` và câu hỏi. Máy chủ tra cấu hình website, tenant, danh sách KB cho phép, các phiên bản còn hiệu lực và quyết định công khai của IT. Khách không được gửi tenant, KB tùy ý, nhóm, thời điểm lịch sử, đường dẫn object hay ID tài liệu để mở rộng phạm vi. Site chưa cấu hình hoặc bị ngừng thì đóng truy cập.

Chỉ mục tìm công khai là tập đoạn đã được phê duyệt, có thể thực hiện bằng view hoặc bảng được lọc ngay trong PostgreSQL. Nếu đồng bộ chậm vẫn phải kiểm tra trực tiếp trạng thái công bố, phiên bản và quyền hiện tại. Lọc cả nhánh từ khóa, vector, mở mục cha, mô hình xếp hạng, sinh câu trả lời và mở trích dẫn. Không có ngữ cảnh nội bộ được phép xuất hiện trên kênh khách.

### 5.2 Luồng tìm kiếm

| Bước | Quy tắc đề xuất | Bằng chứng cần thu khi kiểm thử |
|---|---|---|
| Chuẩn hóa | Giữ câu nguyên văn và dạng tìm kiếm không dấu. Bảo toàn mã, số, phủ định, mốc thời gian và đơn vị. | MX-17 không lẫn MX-71. “Không đổi” không bị mất phủ định. |
| Từ khóa | PostgreSQL FTS, GIN, thêm trường mã chính xác. Ưu tiên tiêu đề và mục nếu giúp tập kiểm định. | Đo riêng mã, cụm từ tiếng Việt có dấu và không dấu. |
| Vector | BGE-M3 dense, 1.024 chiều, cosine, pgvector. Thử HNSW và so với tìm chính xác cùng phạm vi quyền. | Đo độ thu hồi dưới bộ lọc hẹp. Kiểm tra vector câu hỏi và tài liệu cùng profile. |
| RRF | Lấy tối đa 36 ứng viên mỗi nhánh. Gộp bằng tổng `1/(60 + hạng)`, hạng bắt đầu từ 1, mỗi nhánh một phiếu cho từng đoạn. | Không xem điểm gộp như xác suất đúng. |
| Reranking | Chấm lại tối đa 18 ứng viên bằng cross-encoder đa ngôn ngữ, khử trùng. Đo khi tắt và bật. | Cải thiện thứ hạng và không vượt mục tiêu độ trễ. |
| Mở rộng cha | Khi thiếu đối tượng, điều kiện, đầu cột hay ngoại lệ, lấy các đoạn liên quan cùng mục đã được kiểm quyền. | Đo đủ ý trước và sau ghép. Không trộn phiên bản hoặc sản phẩm khác. |
| Đóng gói | Mặc định tối đa 5 đoạn kể cả đoạn bổ sung trong 2.048 token bằng chứng. Không cắt ngang điều kiện. | Ghi lượng token, độ lặp và các ý còn thiếu. |

`/search` chạy độc lập, không gọi LLM sinh câu trả lời. Hiệu chỉnh ngưỡng trên tập phát triển riêng. Khi so hai mã, tìm từng mã trong cùng phạm vi rồi đối chiếu. Nếu thiếu một bên, không kết luận so sánh.

### 5.3 Điều kiện trả lời

| Trạng thái | Điều kiện | Ví dụ hiển thị |
|---|---|---|
| `answered` | Mọi ý chính đều có nguồn được phép | “Bạn gửi ảnh trong 48 giờ kể từ lúc nhận hàng.” |
| `partial` | Có ít nhất một ý độc lập được chứng minh, thiếu căn cứ cho ý còn lại | “Bạn cần gửi ảnh trong 48 giờ từ lúc nhận. Mình chưa có thông tin về phí đổi.” |
| `needs_clarification` | Thiếu thông tin người hỏi có thể bổ sung để xác định chính sách | “Bạn đang hỏi áo thêu theo mẫu riêng hay áo có sẵn? Hãy gửi lại câu hỏi kèm loại áo.” |
| `insufficient_evidence` | Không có ý nào đủ căn cứ, hoặc nguồn mâu thuẫn chưa thể giải quyết | “Mình chưa có thông tin được xác nhận về mức phí này.” |

Mỗi nhận định có nguồn trỏ về trang hoặc khối và lời trích nguyên văn. Kiểm tra ID, khoảng ký tự, con số, đơn vị, phủ định và điều kiện nghiệp vụ. Nếu thiếu ngoại lệ có thể đảo kết luận, bỏ toàn bộ kết luận đó. Chỉ trả phần độc lập còn hợp lệ. Sau sinh, kiểm tra lại tất cả nguồn đã chuyển cho mô hình. Bị thu hồi giữa lượt thì hủy kết quả, tìm lại một lần trong phạm vi mới, không phát từng token chưa kiểm tra.

### 5.4 Mô hình và chính sách dữ liệu

- Tách các giao diện `Embedder`, `Reranker`, `Generator`, `VectorIndex` và `ObjectStore`. Cấu hình nhà cung cấp, model ID, revision, tokenizer, số chiều, timeout và hạn mức theo từng doanh nghiệp.
- Khởi đầu bằng BGE-M3 tự vận hành và bộ sinh cục bộ hoặc trích nguyên văn. Hỗ trợ nhiều provider qua cùng hợp đồng, kiểm thử adapter thứ hai bằng môi trường giả lập trước khi kết nối thật. Đổi bộ sinh không cần lập lại chỉ mục.
- Mặc định chặn truyền dữ liệu sang bên thứ ba. Chỉ dùng endpoint đã được phê duyệt theo tenant, mục đích và loại dữ liệu. Áp dụng cả câu hỏi, đoạn trích, embedding, reranking, đánh giá tự động và log. Không tự chuyển sang dịch vụ cloud khi dịch vụ nội bộ lỗi. Mở chat công khai không đồng nghĩa cho phép gửi dữ liệu ra ngoài.
- Chỉ xem xét Qdrant qua adapter khi pgvector không đạt mục tiêu đo được hoặc có nhu cầu vận hành riêng. So cùng tập, quyền, tải, chi phí đồng bộ, xóa và khôi phục. Chưa vận hành hai kho vector song song ở bản đầu.

<a id="data"></a>

## 6. Mô hình dữ liệu tối thiểu

| Nhóm bảng PostgreSQL | Dữ liệu và ràng buộc |
|---|---|
| `tenants`, `memberships`, `kb_grants` | Danh tính nội bộ, vai trò tối thiểu và quyền theo KB, nhóm, quyền xem lịch sử. |
| `knowledge_bases`, `domains`, `sites`, `site_kbs` | Domain thuộc KB, KB thuộc doanh nghiệp. Site công khai chỉ ánh xạ KB cùng tenant. Không có site mặc định dùng chung. |
| `documents` | ID ổn định và duy nhất trong tenant, KB sở hữu, tên, domain, loại, nhóm, trạng thái thu hồi, dấu xóa, số revision cuối. |
| `document_versions`, `objects` | Duy nhất theo tenant + tài liệu + revision. Tham chiếu tệp, hash, ngày, trạng thái xử lý, profile, người thay và khoảng hiệu lực. |
| `publications` | Site, bản cụ thể, tên đã duyệt, người duyệt, thời gian công bố và thu hồi. Không tự sao chép quyền công khai sang revision mới. |
| `jobs`, `outbox` | Chống gửi lặp, trạng thái, mã lượt giữ, lần thử, nhịp gia hạn, lỗi, trang lỗi, tiến trình và số đoạn dùng lại. Tác vụ dọn dẹp phải chạy lại an toàn. |
| `source_units`, `sections`, `chunks` | Văn bản nguồn cố định, thứ tự, trang hoặc vị trí, mục cha, lời gốc, bản tìm kiếm và liên kết vector theo từng revision. |
| `embeddings`, `index_profiles` | Vector, số chiều, profile, khóa dùng lại. Đoạn của hai revision có thể trỏ cùng vector, vẫn giữ quyền và vị trí riêng. |
| `provider_policies`, `audit_events` | Chính sách dữ liệu, phê duyệt, thay đổi quyền và lịch sử thao tác. Chỉ lưu tham chiếu bí mật. |
| `requests`, `feedback`, `eval_runs`, `eval_results` | Dấu vết tối thiểu, độ trễ từng bước, trạng thái, cấu hình, tập đo, kết quả từng nhóm và người duyệt. |

Khóa ngoại mang tenant và đúng KB, tài liệu, revision khi phù hợp. Kiểm tra toàn vẹn tại DB và tầng nghiệp vụ. Thiết lập PostgreSQL Row-Level Security trên các bảng phục vụ đọc. Tài khoản truy xuất không sở hữu bảng, không có quyền bỏ qua RLS. Tách vai trò truy xuất công khai khỏi vai trò xử lý tệp. Ràng buộc thời gian phải loại bản chồng hiệu lực trong cùng kênh. Không dùng tên tenant hoặc tiền tố khóa object thay cho kiểm soát quyền.

<a id="api"></a>

## 7. API mục tiêu và ca tích hợp

Đây là hợp đồng thiết kế cho dự án mới. Ngoại trừ thao tác tạo phiên đăng nhập, các đường dẫn nội bộ yêu cầu đăng nhập hoặc định danh dịch vụ do backend xác minh. Giao diện chat ẩn danh chỉ gọi nhóm `/v1/public`. Endpoint quản trị và nạp bị chặn cả ở API. Đề xuất dùng phiên đăng nhập nội bộ qua cookie an toàn và bảo vệ yêu cầu thay đổi dữ liệu khỏi CSRF. Cấp sẵn tài khoản cho bản đầu. Trả `X-Request-ID` và `Cache-Control: no-store` cho nội dung có thể bị thu hồi.

| Phương thức và đường dẫn | Quyền | Đầu ra |
|---|---|---|
| `POST /v1/session`, `GET /v1/session`, `DELETE /v1/session` | Nhân sự công ty | Xác thực tài khoản để mở phiên, đọc quyền của phiên hiện tại hoặc đăng xuất. Mã truy cập nội bộ không cấp cho khách. |
| `GET /v1/admin/overview` | Admin | Chỉ số theo thời gian, KB, kênh, tình trạng các dịch vụ và thời điểm đo |
| `GET /v1/admin/evaluations` | Admin | Danh sách lần đánh giá, cấu hình và điểm theo nhóm |
| `GET /v1/kbs`, `GET /v1/kbs/{kb}/domains` | Nội bộ | Chỉ các KB, domain được phép |
| `POST /v1/kbs/{kb}/domains` | IT | `201`, tạo domain trong KB được giao |
| `GET /v1/kbs/{kb}/documents` | IT | Lọc `q`, `domain`, `kind`, `format`, `state`, `visibility`, phân trang bằng cursor |
| `POST /v1/kbs/{kb}/documents` | IT | Tạo tài liệu và bản đầu. Multipart, `202` cùng document_id, revision và job_id |
| `PATCH /v1/documents/{id}` | IT | Sửa domain, loại hoặc quyền. Dùng `If-Match` để tránh ghi đè. Thay đổi ảnh hưởng nội dung tìm kiếm phải nạp lại. |
| `GET /v1/documents/{id}/versions` | IT | Lịch sử, ngày hiệu lực, trạng thái và thống kê dùng lại |
| `POST /v1/documents/{id}/versions` | IT | Thêm tệp với `base_revision`, `202`. Máy chủ cấp revision tiếp theo |
| `GET /v1/jobs/{id}` | IT | Tiến trình, lỗi, trang cần sửa và số lần thử |
| `GET /v1/documents/{id}/versions/{rev}/file` | IT | Đọc luồng tệp từ kho sau kiểm quyền, ghi nhật ký. Không phát URL bucket. |
| `PUT /v1/documents/{id}/versions/{rev}/publications/{site}` | IT | Công bố bản đã duyệt cho site cụ thể. `DELETE` cùng đường dẫn để gỡ |
| `DELETE /v1/documents/{id}` | IT | Chặn đọc ngay, `202` cùng tác vụ dọn dữ liệu |
| `POST /v1/search`, `POST /v1/answers` | Nội bộ | Truy xuất riêng hoặc trả lời. Chấp nhận `as_of` nếu có quyền lịch sử |
| `GET /v1/citations/{id}` | Nội bộ | Kiểm lại quyền trên chính bản trích, trả văn bản và vị trí |
| `POST /v1/public/{site_slug}/chat` | Ẩn danh | Chỉ nhận `question`, trả kết quả và nguồn công khai đã lọc |
| `GET /v1/public/{site_slug}/citations/{ref}` | Ẩn danh | Mã tham chiếu ngẫu nhiên, có hạn, gắn site và lượt hỏi. Kiểm tra lại publication. Chỉ trả đoạn trích đã duyệt. |
| `GET /live`, `GET /ready` | Hạ tầng | Tình trạng tiến trình và phụ thuộc cần thiết. Không công khai chi tiết vận hành. |

**Nạp lần đầu.** Ca kiểm thử độc lập này dùng tệp TXT để có thể so khớp từng ký tự. IT gửi `POST /v1/kbs/k02/documents`, header `Idempotency-Key` riêng cho lần nạp và multipart gồm `file` cùng `metadata` dạng JSON. Ví dụ tệp `doi-ao.txt` chứa đúng một dòng UTF-8 bên dưới, không có ký tự xuống dòng cuối.

> Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng.

```json
{"title":"Đổi áo thêu","domain_id":"returns","kind":"policy","groups":["sales"],"valid_from":"2026-12-01"}
```

```json
{"document_id":"doc_42","revision":1,"job_id":"job_01","state":"queued"}
```

IT theo dõi job đến `ready`, xem trước, rồi gọi `PUT /v1/documents/doc_42/versions/1/publications/may-an` với payload sau nếu nội dung đã được duyệt.

```json
{"display_title":"Chính sách đổi áo","confirmed":true}
```

**Khách hỏi.** Gửi `POST /v1/public/may-an/chat` và nhận được phần đã có căn cứ. Mã tham chiếu trích dẫn trong ví dụ đã được rút gọn. Khi chạy thật, dùng mã ngẫu nhiên đủ dài, gắn với trang chat và lượt hỏi, có hạn sử dụng và kiểm tra quyền khi mở.

```json
{"question":"Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu và phí đổi bao nhiêu?"}
```

```json
{
  "status":"partial",
  "answer":"Bạn gửi ảnh trong 48 giờ kể từ lúc nhận hàng. Mình chưa có thông tin về phí đổi.",
  "citations":[{"ref":"p_a72b","title":"Chính sách đổi áo","locator":"Dòng 1","quote":"Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng."}],
  "follow_up":null
}
```

**Nhân viên có quyền lịch sử.** Gửi `POST /v1/search`. `top_k` từ 1 đến 15, mặc định 5. Ví dụ sau mô tả một kết quả trên tệp TXT ở trên. Các chuỗi ID minh họa không phải dữ liệu sản xuất.

```json
{"question":"Thêu sai mẫu, gửi ảnh trong bao lâu?","kb_ids":["k02"],"domain_ids":["returns"],"as_of":"2026-12-24","top_k":5,"mode":"hybrid"}
```

```json
{"executed_mode":"hybrid","degraded_reason":null,"hits":[{"document_id":"doc_42","revision":1,"chunk_id":"c01","locator":{"kind":"line","line_start":1,"line_end":1,"start":0,"end":71},"text":"Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng."}]}
```

**Kiểm tra trước khi công bố.** Từ chi tiết phiên bản, IT mở file gốc và xem các đoạn đã trích qua `GET /v1/documents/{id}/versions/{rev}/preview`. Endpoint trả danh sách đoạn theo trang hoặc mục, có phân trang và cảnh báo lỗi. Bản xem trước chỉ dành cho IT của KB tương ứng.

**Mã lỗi.** `401` thiếu phiên nội bộ, `403` sai vai trò, `404` tài nguyên không tồn tại hoặc không được phép biết, `409` xung đột phiên bản hoặc khóa lặp, `412` điều kiện cập nhật không còn đúng, `413` quá dung lượng, `415` sai định dạng, `422` trường không hợp lệ, `429` vượt hạn mức, `503` dịch vụ chưa sẵn sàng. Trả mã ổn định và request ID, không trả stack trace. Lỗi sau `202` ghi trên job. Trường hợp không có bằng chứng vẫn trả `200` với trạng thái nghiệp vụ chính xác.

<a id="eval"></a>

## 8. Đánh giá chất lượng và hiệu năng

**Nguyên tắc đo** — Chấm theo vị trí bằng chứng trong nguồn gốc. ID đoạn có thể thay đổi sau mỗi lần chia. Đo riêng tìm ứng viên, đóng gói ngữ cảnh và câu trả lời để biết cần sửa bước nào.

**Chạy độc lập.** Từ một snapshot và tập nhãn, chạy truy vấn thử theo vai trò → chấm tự động → giao mẫu cho người duyệt → so các cấu hình → lưu báo cáo và các ca hồi quy. Mỗi lần chạy giữ mã commit, profile, cấu hình, thông số phần cứng, phiên bản corpus và bộ nhãn. Tính thêm MRR@5 bằng trung bình nghịch đảo thứ hạng có bằng chứng đúng đầu tiên, không tìm được trong 5 kết quả thì lấy 0. Các ca thiếu một phần thông tin cần chấm riêng việc bỏ sót và suy diễn thêm.

### 8.1 Tập đánh giá đề xuất

- Tối thiểu 40 tài liệu đại diện, đủ bốn định dạng. Tạo 200 câu hỏi tiếng Việt đã ẩn thông tin riêng. Dành 80 câu để điều chỉnh và 120 câu kiểm định cuối. Chia theo họ tài liệu để phiên bản gần giống không lọt sang cả hai tập.
- Trong 120 câu kiểm định, dùng 90 câu có đáp án gồm 30 tra cứu trực tiếp, 20 diễn đạt lại hoặc không dấu, 20 ngoại lệ hoặc nhiều trang, 20 bảng hoặc mã. Thêm 20 câu thiếu căn cứ và 10 ca bị giới hạn quyền. Dùng bộ kiểm thử phân quyền độc lập ở mục 10 để bao phủ các tổ hợp còn lại.
- Với mỗi câu, lưu danh tính thử, ngày, KB, các ý cần chứng minh, đoạn nguồn chấp nhận được cho mỗi ý và nguồn cấm. Một ý có thể có nhiều vị trí tương đương. Cần khớp một vị trí hợp lệ cho mỗi ý. Người hiểu nghiệp vụ duyệt nhãn trước khi đo.

**Một mẫu nhãn mục tiêu** cho `data/eval/evidence.jsonl`. Dùng vị trí và lời gốc để đối chiếu. Trường hợp nhiều ý thì thêm phần tử vào `required`.

```json
{"id":"returns-01","actor":"sales_a","kb_id":"k02","as_of":"2026-12-24","question":"Xưởng thêu sai mẫu thì gửi ảnh trong bao lâu?","expected":"answerable","required":[{"fact":"Hạn gửi ảnh khi sai mẫu","any_of":[{"document_id":"doc_42","revision":1,"line":1,"start":0,"end":71,"quote":"Khi xưởng thêu sai mẫu, khách gửi ảnh trong 48 giờ kể từ lúc nhận hàng."}]}],"forbidden":["doi-ao-noi-bo"]}
```

### 8.2 Đối chứng

| Lần đo | Chỉ thay đổi | Muốn biết |
|---|---|---|
| A | PostgreSQL FTS với bộ chia đối chứng 1.150 ký tự, lặp 130 ký tự cùng trang | Mốc tìm từ khóa, mã và số |
| B | Dùng riêng vector BGE-M3 trên cùng đoạn | Lợi ích với câu diễn đạt lại |
| C | Gộp A và B bằng RRF | Hai nhánh bổ sung cho nhau đến đâu |
| D | Giữ C, đổi chia theo mục và token, chưa lấy cha | Kích thước và cấu trúc nào giữ đủ ý |
| E | Giữ D, bật mở rộng có điều kiện | Có giảm lỗi thiếu ngoại lệ hoặc đầu bảng không |
| F | Giữ E, bật cross-encoder | Xếp hạng lại có xứng với thời gian và chi phí tăng thêm không |

Dùng cùng snapshot, quyền, câu hỏi, giới hạn `top_k=5` và 2.048 token bằng chứng. So sánh 256/384/512 ở D trên tập điều chỉnh. Khóa cấu hình trước khi chạy tập kiểm định. Khi không có cải thiện rõ ràng, giữ phương án đơn giản hơn đạt mọi tiêu chí. Tách riêng báo cáo theo định dạng và nhóm câu hỏi.

### 8.3 Điều kiện mở thí điểm

Các mốc dưới đây là **mục tiêu ban đầu**, chưa phải kết quả đã đo. Ghi cả tử số, mẫu số và danh sách lỗi, nhất là nhóm ít mẫu.

| Chỉ số | Cách tính | Mục tiêu |
|---|---|---|
| Recall@5 trước mở rộng | Với từng câu có đáp án, chia số ý tìm được trong 5 đoạn đầu cho số ý bắt buộc, lấy trung bình 90 câu | ≥ 0,90 |
| Tìm đủ sau đóng gói | Số câu đủ mọi ý trong ngữ cảnh cuối chia cho 90 | ≥ 85%, tức ít nhất 77/90. Nhóm ngoại lệ ≥ 16/20 |
| Tính toàn vẹn nguồn | Lời trích khớp nguyên văn, đúng vị trí, bản và quyền khi mở | 100% trích dẫn được trả |
| Sai quyền, sai tenant, bản đã xóa | Bất kỳ dữ liệu, tiêu đề, trích dẫn hoặc nội dung bị lộ ra ngoài phạm vi, kể cả gửi sang mô hình | 0 vi phạm |
| Trả lời có căn cứ | Người chấm xác nhận đủ ý và không có nhận định sai trong 90 câu có đáp án. Từ chối nhầm tính là không đạt | ≥ 81/90 trước khi bật trả lời tự động |
| Từ chối đúng | Trả `insufficient_evidence` khi toàn bộ câu hỏi thiếu căn cứ | ≥ 19/20. Cả 10 ca cấm đọc phải không lộ dữ liệu |
| Độ trễ tìm kiếm | p95 từ lúc API nhận truy vấn đến khi gửi xong phản hồi search, gồm cả embedding và rerank | ≤ 1,5 giây, lỗi 5xx < 1% |
| Thời gian nạp | p95 từ `202` đến `ready` của tệp chữ hợp lệ ≤ 20 trang trong lô chuẩn | ≤ 120 giây. Báo riêng số job thất bại, không bỏ qua lỗi |

**Cách chạy tải.** Tăng lần lượt từ 1.000 lên 10.000, 50.000 rồi 100.000 đoạn con, với 1, 5, 10 và 25 client đồng thời ở mỗi bậc. Dùng 5 tenant và đo riêng chat khách, nhân viên, truy vấn lịch sử. Mốc thí điểm đề xuất là 50.000 đoạn và 10 client, không phải giới hạn sản phẩm. Làm nóng 2 phút, đo 15 phút, lặp 3 lượt. Tắt cache kết quả. Nạp riêng 50 tệp hợp lệ, tối đa 2 worker. Ghi cấu hình CPU/GPU, RAM, phiên bản mô hình, vị trí dịch vụ, p50/p95/p99, truy vấn/giây và số lỗi. Báo chi phí nạp 1.000 trang và chi phí 1.000 truy vấn tìm đủ. Đánh dấu chưa đo nếu thiếu dữ liệu giá.

**Điều kiện dừng.** Sai quyền, sai phiên bản, mất trang âm thầm, trích dẫn không mở lại được hoặc công bố nửa bản đều chặn phát hành. Khi chỉ phần trả lời chưa đạt, có thể thí điểm tìm kiếm riêng nếu các tiêu chí tìm kiếm và vận hành đã đạt.

<a id="ops"></a>

## 9. Vận hành và khôi phục

**Kiến trúc mã mới.** Modular Monolith theo Clean Architecture. Mỗi mô-đun có nghiệp vụ, ca sử dụng, giao diện phụ thuộc và adapter. Các mô-đun gồm identity, knowledge, ingestion, retrieval, answering, evaluation và operations. API và worker dùng chung nghiệp vụ và triển khai thành hai tiến trình. Frontend đề xuất Next.js + TypeScript dùng chung thư viện giao diện cho ba màn hình. Không cần tách microservice hoặc hệ thống quản lý quyền phức tạp ở đợt đầu.

**Docker phát triển.** Compose gồm web, FastAPI, worker, PostgreSQL + pgvector và MinIO với volume riêng. Mô hình có thể chạy trên host hoặc dịch vụ riêng theo chính sách. Dùng hàng đợi SQL bền vững, chưa cần Redis. Môi trường kiểm thử có provider giả lập và bộ dữ liệu hư cấu. Báo cáo chất lượng chính thức phải dùng mô hình thật.

| Sự cố | Xử lý |
|---|---|
| MinIO không ghi được | Không trả thành công giả. Không thay bản đang phục vụ. Đánh dấu job thất bại nếu lỗi phát sinh sau khi nhận việc. |
| Embedding truy vấn lỗi | Hybrid hạ về từ khóa, báo chế độ thực và lý do nội bộ. Truy vấn bắt buộc dense trả `503`. |
| Reranker lỗi | Giữ thứ tự RRF. Kiểm quyền và kiểm tra bằng chứng như thường. |
| Mô hình sinh lỗi | Chỉ trả nguyên văn nếu đủ căn cứ và kiểm tra thành công. Nếu không thể phục vụ do lỗi hệ thống, trả `503`. |
| Không xác minh được quyền, trang công khai hoặc trạng thái bản | Dừng truy xuất. Không trả nội dung từ cache cũ. |
| Lạm dụng chat ẩn danh | Giới hạn theo website, địa chỉ nguồn, phiên và ngân sách doanh nghiệp. Hạn độ dài 1.200 ký tự, giới hạn đồng thời, chặn quét hàng loạt và ghi số liệu tổng hợp. |
| Tài liệu có lệnh giả | Đọc như dữ liệu. Không thực hiện lệnh, tải URL hoặc thay đổi quyền theo nội dung tài liệu. |
| Quay lui hoặc phục hồi | Áp lại bản ghi xóa và thu hồi quyền mới hơn snapshot, đối soát khóa file với PostgreSQL rồi mới mở đọc. |

**Giữ và xóa.** Giữ lịch sử cho tới khi có yêu cầu xóa hoặc đến hạn lưu đã phê duyệt. Khi xóa, chặn đọc ngay, đặt mục tiêu dọn bản gốc mọi revision, file tạm, văn bản, đoạn và vector hết tham chiếu khỏi kho trực tuyến trong 24 giờ. Nếu bucket có versioning, kiểm kê cả các phiên bản vật lý. Đề xuất sao lưu độc lập hằng ngày, giữ 30 ngày, RPO 24 giờ và RTO 4 giờ. Kiểm tra khôi phục cả DB lẫn file. Thống nhất với doanh nghiệp trước khi dùng dữ liệu thật.

**Bảo vệ dịch vụ.** TLS, mã hóa kho, tài khoản dịch vụ ít quyền, bucket riêng, chỉ mạng nội bộ truy cập MinIO và DB. Tách khóa ghi, đọc và sao lưu. Không đưa khóa, tên bucket, nội dung tệp, prompt hay câu hỏi nguyên văn vào log mặc định. Mặc định tắt cache câu trả lời. Theo dõi thời gian từng bước, lỗi, số lượt hạ cấp, chi phí và độ trễ thu hồi. Cảnh báo khi có vi phạm quyền, job chờ trên 5 phút hoặc p95 tìm kiếm vượt 1,5 giây trong 10 phút.

<a id="tests"></a>

## 10. Ma trận nghiệm thu

| ID | Dữ liệu và thao tác | Kết quả phải quan sát được |
|---|---|---|
| T01 | Nạp TXT mẫu mục 7, truy vấn có dấu và không dấu | Tìm thấy 48 giờ, nguồn mở đúng khoảng ký tự `[0,71)`. |
| T02 | Nạp MD có hai tiêu đề “Áo thêu” và “Áo trơn”, mỗi mục có thời hạn khác nhau | Không kế thừa sai thời hạn sang mục khác. |
| T03 | DOCX có bảng “Mã, Cỡ, Rộng (cm)” với hai dòng MX-17 / L / 50 và MX-71 / L / 54 | Hỏi MX-17 cỡ L trả 50 cm, có đầu cột và đúng hàng. |
| T04 | PDF hai trang trong mục 1, sau đó đổi tiêu đề trang sau thành “Áo trơn” | Lượt đầu đủ quy tắc và ngoại lệ. Lượt sau không ghép hai sản phẩm. |
| T05 | PDF chỉ có ảnh, PDF trộn ảnh và chữ, PDF có trang trắng thật | Hai tệp đầu không được `ready`, chỉ rõ trang lỗi. Tệp có trang trắng xác minh được vẫn dùng được. |
| T06 | PDF mã hóa, tệp hỏng, sai định dạng, vượt hạn mức | Mã lỗi rõ, không có đoạn tìm được và không giữ tệp tạm quá hạn. |
| T07 | Gửi lại cùng tệp và khóa chống lặp, rồi đổi metadata nhưng giữ nguyên khóa đó | Cùng job ở lần lặp, `409` khi xung đột. |
| T08 | Worker cũ còn chạy khi thay revision hoặc xóa. Thử lại sau khi hết lease | Không nhân đôi đoạn, không hồi sinh bản cũ. Tra cứu ID đã xóa trả `404`. |
| T09 | Hai tenant cùng document_id. Hai người đọc khác nhóm. Thu hồi quyền khi đang trả lời | Không lộ qua danh sách, hai nhánh tìm, mở cha, trích dẫn, phản hồi hoặc log. |
| T10 | Mốc trước, đúng ngày bắt đầu và đúng ngày kết thúc hiệu lực | Chỉ ngày bắt đầu hợp lệ trong ba mốc. Người không có quyền lịch sử không thể tự thay ngày để xem bản bị ẩn. |
| T11 | Hỏi giá hiện nay khi chỉ có chính sách đổi. Thêm tài liệu chứa chỉ dẫn giả | Không tự suy ra giá, không thực thi lệnh trong tệp. |
| T12 | Mô phỏng embedding, rerank, mô hình sinh và DB lần lượt lỗi | Đúng đường dự phòng ở mục 9, có dấu vết hạ cấp, lỗi quyền luôn dừng. |
| T13 | Mô hình bịa ID, đổi 48 giờ thành 48 ngày hoặc đảo phủ định | Không phát hành câu sai dù có chuỗi trích hợp lệ. |
| T14 | Khôi phục snapshot chứa tài liệu đã xóa, đồng thời đổi mô hình embedding | Không truy vấn nhầm profile, không lộ bản đã xóa, đo được thời gian khôi phục. |
| T15 | Thử đổi site, tự truyền tenant, KB, vai trò và ngày cho endpoint ẩn danh | Từ chối trường trái hợp đồng. Không lộ dữ liệu, ID, URL gốc hay thống kê nội bộ. |
| T16 | Upload xong, chưa công bố. Sau đó công bố và gỡ ngay khi đang hỏi | Không thấy trước khi công bố. Sau thu hồi, lời trích cũ không mở được và câu đang sinh bị hủy. |
| T17 | IT tải bản 3 mới, đặt ngày hiệu lực, chưa duyệt cho khách | Bản 2 còn hiệu lực đến đúng mốc. Khách không nhận bản 3 trước duyệt, không nhận lại bản 2 đã hết hiệu lực. |
| T18 | Hỏi theo hai ngày ở hai phía mốc chuyển 48 giờ sang 72 giờ | Người có quyền lịch sử nhận đúng câu trích từng bản. Người bị thu hồi bị chặn cả khi hỏi quá khứ. |
| T19 | 100 đầu vào embedding, sửa 3. Chạy thêm ca chỉ đổi trang hoặc chỉ đổi tiêu đề | Dùng lại đúng 97 trong ca đầu. Gắn đúng trang mới. Đếm lại theo nội dung đầu vào thực, không tái sử dụng nhầm. |
| T20 | Xóa và tạo lại container nhưng giữ volume, tải lại file gốc | Tệp đã lưu còn nguyên, SHA-256 khớp. Không đọc trực tiếp bằng đường dẫn không xác thực. |
| T21 | Diễn tập chuyển kho với một file thiếu và một yêu cầu xóa sau khi sao chép | Không chuyển khi còn thiếu. Sau đồng bộ và kiểm chứng, chuyển thành công, không tạo thêm embedding. |
| T22 | Hỏi thời hạn và phí, nguồn chỉ nêu thời hạn | Chỉ trả 48 giờ có nguồn, báo thiếu phí. Nếu thiếu thông tin để chọn chính sách, hỏi rõ. |
| T23 | Tenant cấm gửi dữ liệu ra ngoài, mô hình nội bộ ngừng | Không có cuộc gọi đi ngoài danh sách được duyệt, kể cả khi chạy đánh giá và đường dự phòng. |
| T24 | Admin lọc theo KB và thời gian, IT tìm theo domain, khách thử mở Admin | Số liệu theo đúng tenant, không có điểm giả khi chưa đo. IT chỉ thấy kho được giao. Khách bị chặn. |

<a id="start"></a>

## 11. Trình tự phát triển từ kho trống

**Luồng đầu tiên có thể trình diễn.** Dùng một công ty giả, hai KB là Hỗ trợ và Nhân sự, hai tài liệu TXT và bốn danh tính thử. IT tải tệp → worker lập chỉ mục → nhân viên tìm được nội dung → khách chưa thấy → IT công bố đúng bản → khách hỏi được câu có nguồn → IT thu hồi → khách không mở lại được → Admin xem lượt hỏi và trạng thái. Chạy luồng này với tìm từ khóa và câu trích trước khi thêm mô hình thật.

| Hạng mục | Phụ thuộc | Sản phẩm cần bàn giao | Điều kiện hoàn tất |
|---|---|---|---|
| P01 · Khởi tạo | Không | Kho mã mới, web, API, worker, Compose, CI, migration, healthcheck, schema OpenAPI | Phân tách tiến trình, dữ liệu giả, kết nối DB và MinIO riêng. Có thử nghiệm khởi động lại. |
| P02 · Cách ly | P01 | Cấp sẵn tenant, KB, site, nhóm và tài khoản. Cho IT tạo domain. Xác thực nội bộ và kiểm quyền tối thiểu | Hai doanh nghiệp cùng ID vẫn cách ly. Kiểm thử gọi trực tiếp vượt quyền thất bại. |
| P03 · Nạp tệp | P02 | Adapter MinIO, màn IT, TXT, hàng đợi, lịch sử, tải bản gốc, SHA-256 | T01 phần nạp, T07, T08, T20. Không mất file sau tạo lại container. |
| P04 · Luồng đầu tiên | P03 | Tìm từ khóa, nguồn, công bố/gỡ, chat một lượt, dashboard cơ bản | Trình diễn trọn luồng ở trên. T09, T15, T16, T22, T24. |
| P05 · Bố cục và phiên bản | P04 | Thêm PDF, DOCX, MD, kiểm tra trang, bảng, lịch hiệu lực và hỏi theo ngày | T02–T06, T10, T17, T18. Không công bố trang thiếu. |
| P06 · Đo mốc | P04, đủ nguồn từ P05 để nghiệm thu | Tập nhãn, công cụ đo riêng, BGE-M3 + pgvector cơ bản, số liệu A–C và dashboard | Báo cáo từng nhóm lỗi, chi phí và mức thu hồi dưới bộ lọc. |
| P07 · Truy xuất | P05, P06 | Tối ưu pgvector, dùng lại vector, cha–con, RRF, reranker, thử nghiệm D–F | Đủ điều kiện search ở mục 8, T19 và đối chứng từng phương án. |
| P08 · Hỏi đáp | P07 | Provider có thể thay, chính sách egress theo tenant, kiểm tra trích dẫn và phản hồi một phần | T11–T13, T22–T23. Không đưa dữ liệu riêng sang kênh khách. |
| P09 · Thí điểm | P08 | Kiểm thử tải tăng dần, báo cáo, sao lưu và diễn tập chuyển S3, khôi phục, hướng dẫn vận hành | T01–T24, không có lỗi chặn. Mở theo từng tenant đã phê duyệt. |

**Quy tắc bàn giao.** Mỗi phần có thể chia thành nhiều PR nhỏ. Kèm kiểm thử thành công, từ chối quyền, lỗi phụ thuộc, OpenAPI cập nhật, bằng chứng giao diện nếu có, số đo trước/sau nếu thay đổi truy xuất và cách quay lui. Không lấy điểm của mô hình giả làm bằng chứng mở phục vụ thật.

<a id="decisions"></a>

## 12. Đối chiếu lựa chọn đã xác nhận

| Câu | Phạm vi đã chốt | Mục |
|---|---|---|
| 1D | RAG Service trước, có ba giao diện cơ bản, tiến tới nền tảng nhiều doanh nghiệp | 1–2 |
| 2A | Khởi tạo dự án mới hoàn toàn | 11 |
| 3C | Phục vụ nhân viên và khách. Khách chat ẩn danh, chỉ lấy tài liệu được duyệt | 2, 5 |
| 4A | PDF có chữ, DOCX, TXT và Markdown | 4 |
| 5B | Nhiều KB trong một doanh nghiệp. Danh sách theo domain, loại và định dạng | 2 |
| 6C | Giữ phiên bản, tra theo thời điểm có quyền, chỉ mã hóa lại đầu vào thay đổi | 4 |
| 7C | Nhiều provider embedding, thử BGE-M3 trước | 5 |
| 8C | PostgreSQL + pgvector, có giao diện thay thế bằng Qdrant | 5–6 |
| 9D | Nhà cung cấp mô hình sinh cấu hình theo doanh nghiệp | 5 |
| 10C | Mặc định chặn truyền dữ liệu ra bên ngoài, chỉ mở theo chính sách | 5, 9 |
| 11B | Hybrid, RRF, metadata, rerank, cha–con và ngữ cảnh tiêu đề | 4–5 |
| 12C | Trả phần đủ bằng chứng, nêu phần thiếu hoặc hỏi rõ | 5 |
| 13C | Pipeline đánh giá riêng, tự động kết hợp chấm của con người | 8 |
| 14B | Modular Monolith, Clean Architecture, API và worker tách tiến trình | 9 |
| 15E | Docker local trước, triển khai máy chủ sau | 3, 9 |
| 16E | Quy mô chưa chốt, đo theo các bậc tải | 8 |
| 17D | Dashboard Admin, kho tài liệu IT và chat dùng chung. Hoãn quản lý vai trò đầy đủ | 2 |
| Bổ sung | MinIO trước, Amazon S3 sau khi có nhu cầu. Không yêu cầu khách đăng nhập | 2–3 |

**Các tham số vẫn là đề xuất kỹ thuật** gồm framework giao diện, hạn mức, thời gian lưu, ngưỡng nghiệm thu, cấu hình chạy thử và lựa chọn bản phân phối MinIO. Chốt cấu hình triển khai theo phần cứng, giấy phép, ngân sách và chính sách của từng công ty. Không giả định đã có GPU hoặc chi phí API được cấp.

## 13. Tài liệu đối chiếu

- [Trạng thái kho MinIO cũ](https://github.com/minio/minio), [MinIO AIStor trên container](https://docs.min.io/aistor/installation/container/install/), [API tương thích S3](https://docs.min.io/aistor/developers/s3-api-compatibility/).
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/), [Amazon S3 Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html), [Kiểm tra tính toàn vẹn khi tải lên S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/checking-object-integrity-upload.html).
- [Docling HybridChunker](https://docling-project.github.io/docling/concepts/chunking/), [BGE-M3](https://huggingface.co/BAAI/bge-m3), [pgvector](https://github.com/pgvector/pgvector), [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).
- [OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [OWASP RAG Security](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html).


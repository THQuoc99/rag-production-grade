# ADR-001 · Giữ API 1.0 trong lúc chuyển sang SPEC 2.0

24/12/2026 · [T-001](../tasks/T-001.md) · REQ-004 / AC-004 · **Đã duyệt phương án A**  
Người dùng xác nhận “duyệt A” tại [Q-003](../questions.md). Quyết định này xác định cách tách hai hợp đồng. Các cổng 8000 và 8001 chỉ minh họa cho môi trường phát triển. Việc chuyển dữ liệu và ngừng API 1.0 chưa được duyệt.

## Quyết định

Giữ nguyên địa chỉ gốc, Bearer key, OpenAPI và dữ liệu của API 1.0. Cho client mới dùng một địa chỉ gốc khác với các đường dẫn `/v1` đúng [SPEC mục 7](../RAG_Documents_v2_SPEC.md#api). Trong cùng repo, tách cấu hình định tuyến, xác thực và schema công bố cho hai hợp đồng. Dùng lại các thành phần xử lý khi đầu vào, quyền và tác dụng phụ phù hợp. Có thể dùng hai cổng trên máy thử. Chưa cần chọn tên miền hay tách dịch vụ.

Ví dụ dưới đây dùng hai biến chỉ địa chỉ giả định. [Ma trận](../api-compatibility.md) bao phủ cả 17 thao tác cũ.

| Yêu cầu | Điều kiện | Kết quả phải giữ hoặc đạt |
|---|---|---|
| `DELETE {legacy_base}/v1/documents/d1?revision=3` | Admin cũ, revision hợp lệ | 204 trống, gửi lại cùng revision vẫn 204. Không tạo job cho hệ mới |
| `DELETE {documents_base}/v1/documents/d1` | IT có quyền trong KB tương ứng | 202 và tác vụ dọn dữ liệu, chặn mọi kênh ngay. Admin chỉ có quyền xem số liệu bị từ chối |
| `POST {legacy_base}/v1/search` | Reader hợp lệ gửi collection | Giữ hits, mode, reranker. kb_ids dư bị từ chối theo schema cũ |
| `POST {documents_base}/v1/search` | Phiên nội bộ gửi kb_ids, domain_ids | Kiểm từng KB và quyền lịch sử. Ca hợp lệ có vị trí nguồn và chế độ thực thi theo SPEC |

## Lựa chọn và đánh đổi

| Phương án | Lợi ích | Chi phí và điều kiện |
|---|---|---|
| A · Hai địa chỉ gốc, cùng tiền tố /v1 | Giữ URL cũ và đường dẫn đích. Phân biệt rõ OpenAPI, danh tính và luồng dọn dữ liệu | Quản lý thêm cấu hình tuyến, cookie, client và giám sát. Đã chọn vì hai hợp đồng xử lý xóa và truy xuất khác nhau |
| B · Cùng địa chỉ, thêm tiền tố riêng cho hợp đồng mới | Dùng chung địa chỉ, triển khai thử đơn giản hơn | Phải sửa cách gọi ở client mới và ghi ngoại lệ đối với mục 7 hoặc đặt lớp định tuyến chuyển tiền tố. Cần kiểm cookie và tách schema |
| C · Cùng địa chỉ và đường dẫn, chọn hành vi qua dữ liệu gửi lên | Ít thay đổi URL | Loại vì một câu hỏi chỉ có question có thể hợp lệ ở cả hai hợp đồng. Không thể dùng trường vắng mặt hay quyền cao hơn để suy ra ý định xóa |

Không tự chuyển sang /v2 theo số phiên bản của tài liệu. Không tự động thử lại ở API còn lại khi gặp lỗi quyền, timeout hoặc kết quả trống.

## Những khác biệt phải xử lý

Đây là rủi ro khi kết nối hai hệ thống dựa trên mã đang có. Chưa quan sát sự cố trên môi trường thực.

| Mức và vị trí | Tình huống và tác động | Kiểm soát đề xuất và cách thử |
|---|---|---|
| Cao · [permitted](../../app/db/access.py) và [RLS](../../app/db/rls.py) | Reader cũ đọc được tài liệu không có ACL nhóm và Admin cũ bỏ qua lọc nhóm. Nếu dùng chung bảng, bản nháp IT có thể hiện qua tìm kiếm, danh sách, graph hoặc chunks cũ | Tách phạm vi lưu và quyền DB ngay từ M1. Dữ liệu mới không xuất hiện trong truy vấn cũ. Không suy ra quyền IT, đọc hoặc lịch sử từ vai trò Admin. Thử hai tenant trùng ID, KB khác, nhóm trống và thu hồi giữa lượt theo T09/T15/T16 |
| Cao · [schema](../../app/db/schema.py), [enqueue và delete](../../app/db/documents.py), [sync](../../app/connectors/sync.py) | Một hàng hiện tại cho mỗi tenant/document_id. Nhận revision mới xóa ACL và đoạn cũ ngay. Đích cần lịch sử và bản hợp lệ vẫn phục vụ khi bản mới lỗi | Một nơi ghi có thẩm quyền cho từng tài liệu tại một thời điểm, kể cả connector. Thử T07/T08/T17/T18, cập nhật đồng thời, xóa lặp và worker mất lease. Không ghi song song bằng hai quy tắc |
| Cao · [upload](../../app/api/documents.py) và [worker](../../app/ingest/worker.py) | Hash hiện tại tính từ trang đã phân tích và metadata. Payload job bị bỏ sau xử lý. Không suy được byte gốc hoặc lịch sử hoàn chỉnh | Chỉ chuyển file từ nguồn gốc đã kiểm, đối chiếu kích thước và SHA-256 từng revision. Thiếu file thì giữ ở hệ cũ và ghi ngoại lệ. Thử T20/T21, không tạo bản giả từ chunk |
| Cao · [RagService](../../app/services/rag.py) và [Index](../../app/retrieval/index.py) | Kiểm khóa và nguồn cũ chưa xét site, publication hoặc chính sách provider từng tenant. as_of lọc ngày, không cấp quyền lịch sử mới | Chặn mặc định nếu thiếu phạm vi. Xét quyền trước mỗi nhánh tìm, trước gửi cho provider, trước trả lời và khi mở ref. T16 phải hủy kết quả đã thu hồi, chỉ tìm lại một lần theo SPEC. T23 kiểm không gọi ra ngoài khi bị cấm |
| Cao · [check_repo](../../scripts/check_repo.py) | Hiện mọi thao tác /v1/ cần security. Dùng chung kiểm tra cho API mới sẽ loại cả chat ẩn danh. Bỏ kiểm chung có thể làm mất bảo vệ đường nội bộ | Giữ nguyên kiểm 1.0. Ở schema mới kiểm chính xác POST tạo phiên và hai thao tác public cho phép không có phiên trước đó. Mọi thao tác nội bộ còn lại cần định danh. Kiểm trực tiếp cả ca không có quyền và sai KB |
| Vừa · [responses](../../app/db/schema.py) và [stats](../../app/main.py) | Trạng thái cũ ghi cách sinh, thiếu chiều KB, kênh và request ID để tính chỉ số mới | Giữ báo cáo cũ độc lập. Ghi sự kiện mới có nguồn rõ ràng, không suy ra answered từ generated. T24 kiểm tập rỗng và khử trùng |

## Trình tự chuyển và quay lại

1. **Trước thay đổi**, lưu bản OpenAPI 1.0 tương ứng với mã phát hành, liệt kê client, người phụ trách, phương thức, phạm vi dữ liệu và phương án quay lại. Các ví dụ trong repo chỉ là danh sách tối thiểu. Chưa có danh sách client thực tế.
2. **Thử riêng**, dùng dữ liệu giả và hai địa chỉ cô lập. Xác minh khóa cũ không đăng nhập được hệ mới, phiên mới không cấp quyền cũ và không tự chuyển tiếp thông tin xác thực. Không dùng lưu lượng ghi thật để đối chiếu. Ghi kết quả theo từng thao tác và mã yêu cầu đã lọc.
3. **Trước chuyển từng kho**, đối chiếu ánh xạ tenant, collection, KB, document, revision, nhóm và ngày nghiệp vụ. Mặc định không công khai. Chốt nguồn file, quyền hiện hành và cách đồng bộ thay đổi. Nếu còn client ghi cũ chưa chuyển hoặc chưa có lớp tương thích được duyệt, giữ kho ở hệ cũ. Không để hai hệ cùng nhận ghi cho kho đã chuyển.
4. **Khi có sai lệch**, dừng ghi và đóng đọc phần bị ảnh hưởng nếu chưa xác minh được quyền. Giữ bằng chứng và đối soát tác vụ đang chạy. Chỉ khôi phục tuyến cũ sau khi đồng bộ thay đổi mới, nhất là xóa, thu hồi và ngày hiệu lực. Nếu hệ cũ không biểu diễn được quyền hoặc lịch sử mới, giữ phần đó đóng và phục hồi phía mới. Kiểm lại T09/T14/T16/T18/T21 trước mở đọc.
5. **Trước ngừng 1.0**, đối chiếu các điều kiện bên dưới với người dùng. Không có ngày ngừng mặc định.

## Tiêu chí đề xuất để thay thế API 1.0

| Điều kiện | Bằng chứng cần có | Hiện trạng |
|---|---|---|
| Hành vi client cũ được bảo toàn trong thời gian chuyển | Đủ 17 thao tác qua kiểm HTTP, gồm lỗi, header, SSE, phân trang và ghi lặp. Có diff OpenAPI đã giải thích, CI SQLite và PostgreSQL trên cùng bản mã | Có đối chiếu tĩnh, chưa có kết quả chạy đầy đủ |
| Mỗi client có đích chuyển | Danh sách client và người phụ trách xác nhận đã chuyển hoặc thôi sử dụng. Với graph, memory, chat nhiều lượt, SSE và feedback cần phương án cụ thể nếu còn người dùng | Chưa kiểm kê ngoài repo |
| Quyền và dữ liệu đúng sau chuyển | Ma trận quyền, file và hash, số revision, job, trường hợp thiếu dữ liệu, xóa và thu hồi đã đối soát. T01–T24 đạt theo phạm vi thí điểm mục 11, có kết quả với model thật theo mục 8 | Chưa triển khai |
| Quay lui và vận hành đã được thử | Biên bản diễn tập có ghi mới, xóa và thu hồi sau snapshot. Tải, độ trễ và lỗi đạt ngưỡng được chốt. Không còn lưu lượng cũ chưa giải thích trong khoảng theo dõi đã thỏa thuận | Chưa đo |
| Ngừng dịch vụ được xác nhận | Người dùng duyệt đối tượng, thời điểm, cách thông báo và người thực hiện hoàn tác | Chưa duyệt |

**Căn cứ P9.** T-001 đối chiếu hợp đồng riêng của dự án với router, code gọi, schema và test hiện hữu. Đây là lựa chọn kiến trúc ở mức tài liệu, chưa chọn thư viện hay xây cơ chế xác thực. Không có gói, mã bên ngoài hoặc giấy phép mới cần đánh giá trong phiếu này. Khi chọn thành phần cho T-002, thực hiện khảo sát P9 theo phạm vi thực tế.

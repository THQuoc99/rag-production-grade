# API 1.0 và SPEC 2.0 · Ma trận tương thích

[T-001](tasks/T-001.md) · REQ-004 / AC-004 · 24/12/2026 · [ADR-001 đã duyệt](decisions/ADR-001-api-compatibility.md)

**Giữ địa chỉ và hành vi của client cũ.** Hai hợp đồng đều dùng `/v1`. Bốn thao tác nghiệp vụ trùng phương thức và mẫu đường dẫn nhưng khác quyền, dữ liệu hoặc cách trả kết quả. Hai thao tác hạ tầng cũng trùng đường dẫn. Theo Q-003, API mới dùng địa chỉ gốc riêng trong cùng repo. T-002 thêm factory riêng cho phiên, KB và domain.

Bảng dưới ghi nhận [OpenAPI 1.0.0](openapi.json) trong repo và mã tại thời điểm rà soát. Tên test là bằng chứng có ca kiểm trong mã. T-002 đã chạy các test HTTP cũ trong môi trường riêng. Đích lấy từ [SPEC](RAG_Documents_v2_SPEC.md) mục 2, 4, 5, 7, 9–11. Các mã T01–T24 là ca nghiệm thu sản phẩm.

## Cách đọc

- **Admin** là Bearer key có vai trò `admin` của API cũ. **User** là bất kỳ khóa còn hiệu lực, gồm cả Admin. [Dependencies](../app/api/deps.py) xác thực, lấy tenant và nhóm từ máy chủ rồi tính hạn mức theo khóa. [Quyền đọc](../app/db/access.py) yêu cầu đúng tenant, collection, trạng thái `ready` và ngày trong khoảng [valid_from, valid_to). Ngày mặc định theo UTC. Admin cũ bỏ qua lọc nhóm. Reader đọc được khi tài liệu không có ACL nhóm hoặc có nhóm trùng. `as_of` lọc hiệu lực của bản hiện có, không khôi phục bản cũ.
- [Kiểu dữ liệu](../app/core/types.py) loại trường JSON dư. `SearchIn` nhận `question` 2–1.200 ký tự, `collection` mặc định `default`, `as_of`, `top_k` 1–15 mặc định 5 và `mode` lexical, dense, hybrid mặc định hoặc graph. `Hit` có chunk_id, document_id, revision, title, page, start, end, text và channels. `JobOut` có job_id, document_id, revision, state, attempts và error. Xem schema đầy đủ trong OpenAPI.
- Lỗi chung từ [FastAPI](../app/main.py) gồm 401 kèm `WWW-Authenticate: Bearer`, 403 khi thiếu vai trò Admin, 422 khi sai dữ liệu, 429 kèm `Retry-After: 60`. `Problem` trả `error`. Lỗi xác thực schema trả `invalid_request` và tối đa 8 mục `issues` gồm location/type. [Giới hạn body](../app/security/limits.py) là 7 MiB với PUT/POST/PATCH, có thể trả 413 trước khi vào router. [Middleware](../app/observability/runtime.py) thêm X-Request-ID, Cache-Control no-store và X-Content-Type-Options nosniff vào phản hồi đi qua nó. Kiểm cả mã HTTP, header và nội dung lỗi. OpenAPI chưa mô tả đầy đủ các lỗi này.
- Các ca `test_…` nằm trong [test API](../tests/integration/test_api.py). Ký hiệu **W** chỉ [test worker và service](../tests/integration/test_worker.py). Cột cuối nêu cả phần cần bổ sung. Mọi thao tác cũ giữ nguyên trên địa chỉ hiện tại kể cả khi SPEC chưa có chức năng tương ứng.

## Bốn thao tác nghiệp vụ trùng đường dẫn

| Phương thức và đường dẫn cũ | Quyền | Đầu vào và kết quả hiện tại | Tác dụng phụ và lỗi riêng | Đích và cách giữ tương thích | Bằng chứng và kiểm tiếp |
|---|---|---|---|---|---|
| `DELETE /v1/documents/{doc}` | Admin | Query `revision` dương bắt buộc → 204 trống | Ghi dấu xóa kể cả khi chưa có bản, hủy job liên quan và bỏ chỉ mục khi có. Lặp cùng bản đã xóa → 204, bản cũ hoặc xung đột → 409 | SPEC dùng IT được giao KB, chặn mọi bản ngay rồi trả 202 kèm tác vụ dọn. Dùng hai bộ xử lý riêng, không gọi cả hai cho một yêu cầu | `test_revision_and_tombstone`, W `test_delete_in_flight`. Thử thêm sai vai trò và xóa lặp ở cả hai hợp đồng |
| `GET /v1/jobs/{job_id}` | Admin | ID job → 200 JobOut | Chỉ đọc trong tenant, ngoài phạm vi hoặc không tồn tại → 404 | IT chỉ xem job trong KB được giao, thêm tiến trình và trang lỗi ở API mới. Giữ trường cũ và cách client thăm dò | `test_sources_feedback_and_health`, W `test_retry_and_recovery`. Thêm hai KB trong cùng tenant, job lỗi và quyền IT bị gỡ |
| `POST /v1/search` | User | SearchIn → 200 SearchOut gồm hits, mode, reranker | Có thể gọi embedding, chỉ mục và cache vector. Không sinh đáp án. Nguồn đổi → 409, lỗi provider → 503 | SPEC nhận kb_ids, domain_ids và yêu cầu quyền lịch sử cho as_of. Mẫu trả executed_mode, degraded_reason, locator. Giữ collection và cấu trúc Hit cũ, không tự chuyển collection thành KB | Đã bổ sung `test_legacy_contract_during_documents_rollout`. W `test_delete_in_flight` kiểm service. Thêm request cũ, trường mới bị từ chối ở API cũ, T01/T09/T10/T12 ở API mới |
| `POST /v1/answers` | User | SearchIn → 200 AnswerOut gồm answer_id, status, claims và sources | Gọi tìm kiếm, có thể sinh, kiểm lại nguồn, ghi responses theo khóa. Thiếu chứng cứ → 200, nguồn đổi → 409, lỗi provider → 503 | Giữ extracted/generated/insufficient_evidence cùng claim và quote. Đích phân biệt answered/partial/needs_clarification/insufficient_evidence. Không suy ra mức đầy đủ từ cách sinh. Mục 7 chưa nêu trọn schema trả lời nội bộ | `test_auth_and_validation`, `test_acl_and_revocation_while_reindexing`, W `test_delete_during_generation`. Thêm T13/T22 và thu hồi ngay khi sinh |

Tên biến đường dẫn `{doc}` và `{id}`, `{job_id}` và `{id}` cùng khớp một URL thực. Giữ cả tên tham số cũ trong tài liệu dùng sinh client. Không đăng ký hai handler cùng phương thức và đường dẫn trong một router rồi dựa vào thứ tự khai báo.

## Nạp, liệt kê và đọc nguồn

| Phương thức và đường dẫn cũ | Quyền | Đầu vào và kết quả hiện tại | Tác dụng phụ và lỗi riêng | Đích và cách giữ tương thích | Bằng chứng và kiểm tiếp |
|---|---|---|---|---|---|
| `PUT /v1/documents/{doc}` | Admin | DocumentIn có title, revision, text và metadata → 202 JobOut | Ghi job. Bản mới ẩn bản cũ ngay. Cùng bản hiện hành và cùng nội dung chuẩn hóa → cùng job, xung đột → 409 | Giữ JSON và revision do client cấp. SPEC nạp tệp theo KB, máy chủ cấp revision, không tự tạo file gốc cho JSON cũ | `test_revision_and_tombstone`, W `test_concurrent_enqueues`. Thử cập nhật khi đang lập chỉ mục và kiểm không lộ bản cũ |
| `PUT /v1/files/{doc}` | Admin | Multipart file và chuỗi JSON metadata có title, revision → 202 JobOut | Phân tích trước khi xếp hàng. Rỗng hoặc quá 6 MiB → 413, sai định dạng → 415, metadata hoặc nội dung không hợp lệ → 422. Job chứa trang và metadata | API mới nhận POST với Idempotency-Key, giữ byte gốc và bản đang phục vụ nếu còn hợp lệ. Duy trì đường cũ cho nơi dùng multipart hiện tại | `test_upload_and_bad_file`. Thêm T05–T08, T20 và MinIO lỗi. Kiểm hai tệp khác byte cho cùng văn bản |
| `GET /v1/documents` | User | collection, as_of, after, limit 1–100 mặc định 50 → 200 mảng DocumentOut gồm document_id, revision, title, collection, state, updated | Đọc theo quyền, sắp theo document_id sau after. Không có kết quả → mảng rỗng | Danh sách IT theo KB, bộ lọc và cursor là API mới. Giữ mảng, giới hạn và phạm vi reader cũ, không cấp danh sách cho khách | `test_revision_and_tombstone` chỉ kiểm danh sách rỗng sau xóa. Thêm phân trang, hai nhóm và biên ngày |
| `GET /v1/chunks/{chunk_id}` | User | chunk_id, collection, as_of → 200 Hit | Kiểm lại quyền, không thấy → 404 | Đích mở citation nội bộ theo phiên bản. Khách chỉ dùng ref có hạn gắn site/lượt hỏi, không nhận chunk_id nội bộ | `test_sources_feedback_and_health`. Thêm T09/T16, hết hạn và sai site |
| `GET /v1/graph/communities` | User | collection, as_of, limit 1–1.000 mặc định 250 → 200 truncated và communities gồm entities, sources | Đọc cạnh sau lọc quyền, sources chứa ID đoạn. Tham số sai → 422 | SPEC hoãn đồ thị. Giữ chức năng 1.0 và ngăn dữ liệu mới xuất hiện qua đồ thị cũ | `test_scoped_community`. Thêm cắt ở ngưỡng limit và hai tenant trùng ID |

## Hội thoại và phản hồi

| Phương thức và đường dẫn cũ | Quyền | Đầu vào và kết quả hiện tại | Tác dụng phụ và lỗi riêng | Đích và cách giữ tương thích | Bằng chứng và kiểm tiếp |
|---|---|---|---|---|---|
| `POST /v1/answers/stream` | User | SearchIn → 200 text/event-stream. progress rồi final với AnswerOut hoặc error | Cùng xử lý và ghi phản hồi như answers khi thành công. Sau mở stream, lỗi thể hiện trong sự kiện, không đổi mã HTTP | Giữ SSE cũ. Không chuyển trực tiếp sang chat công khai hoặc phát token chưa kiểm | `test_stream_and_chat` kiểm progress/final. Thêm lỗi sau mở luồng, nguồn bị thu hồi và từ chối trước mở |
| `PUT /v1/answers/{answer_id}/feedback` | User | Vote có rating up/down → 204 trống | Cập nhật phản hồi theo khóa sở hữu, không khớp → 404 | Giữ quyền theo khóa. SPEC không quy định thay thế. Không dùng lượt thích làm điểm đánh giá chất lượng | `test_sources_feedback_and_health`. Kiểm sửa phiếu lặp, khác khóa cùng tenant và T09 |
| `POST /v1/chat` | User | TurnIn gồm question, collection, thread_id, version, follow_up → 200 TurnOut gồm thread_id, version, result | Ghi phản hồi và lưu câu gần nhất theo khóa, phiên 30 phút. Thiếu phiên bắt buộc → 422, sai chủ/hết hạn → 404, sai version → 409 | Giữ hội thoại cũ. SPEC hỏi từng lượt độc lập. Không nạp thread hoặc sở thích cũ vào kênh mới | `test_stream_and_chat`. Thêm hết hạn, hai cập nhật đồng thời và kiểm không mang ngữ cảnh sang chat khách |
| `PUT /v1/memory` | User | Preference có name, value, source, ttl_days 1–90 mặc định 30 → 204 trống | Ghi đè search_mode hoặc result_count theo khóa. Sai cặp tên/giá trị → 422 | Giữ riêng cho 1.0, không áp dụng mặc định cho danh tính mới | `test_stream_and_chat`. Thêm sai cặp và sở thích hết hạn |
| `DELETE /v1/memory` | User | Query thread_id tùy chọn → 204 trống | Có ID thì xóa phiên thuộc khóa. Không có ID thì xóa mọi phiên và sở thích của khóa. Cả hai đều xóa cache vector cục bộ của khóa. ID sai định dạng → 422 | Giữ nguyên phạm vi xóa. Không mở sang danh tính, tài liệu hay lịch sử khác | `test_stream_and_chat` kiểm xóa toàn bộ. Thêm xóa riêng, lặp và khác chủ |

## Vận hành

| Phương thức và đường dẫn cũ | Quyền | Đầu vào và kết quả hiện tại | Tác dụng phụ và lỗi riêng | Đích và cách giữ tương thích | Bằng chứng và kiểm tiếp |
|---|---|---|---|---|---|
| `GET /live` | Hạ tầng | Không có tham số → 200 live=true | Không truy vấn DB | Cùng đường dẫn ở cả hai địa chỉ. Giữ kiểm tiến trình, giới hạn ở mạng vận hành | `test_sources_feedback_and_health` kiểm 200. Thêm kiểm body và tình huống DB gián đoạn |
| `GET /ready` | Hạ tầng | Không có tham số → 200 database=ready | Đọc trạng thái DB, lỗi → 503 database_unavailable | Giữ ý nghĩa cũ. Đánh giá thêm phụ thuộc cần thiết trên địa chỉ mới, không tiết lộ chi tiết ra ngoài | `test_sources_feedback_and_health` kiểm 200. Thêm 503 và kiểm các phụ thuộc mới |
| `GET /v1/stats` | Admin | Không có tham số → 200 jobs theo state và answers theo status | Đếm theo tenant qua jobs, responses và api_keys. Reader → 403 | Giữ cấu trúc cũ. Tách overview và evaluations theo quyền Admin mới. Không gộp số liệu thiếu chiều KB hoặc kênh như thể đã đo | `test_sources_feedback_and_health` chỉ kiểm 403. Thêm Admin hợp lệ, tập rỗng, hai tenant và T24 |

Hai probe không yêu cầu Bearer ở tầng ứng dụng. Chưa kiểm tra cấu hình mạng thực tế. `GET /docs` và `GET /openapi.json` là tiện ích theo `cfg.docs` ở [app/main.py](../app/main.py), nằm ngoài 17 thao tác nghiệp vụ và vận hành trong OpenAPI. Khi đổi cấu hình cần kiểm bật/tắt đúng địa chỉ. Giữ riêng schema dùng sinh client.

## Những đường dẫn mới theo mục 7

Đây là đường dẫn tương đối trên địa chỉ gốc riêng của API đích. Chưa có trong OpenAPI 1.0. Các biến trong ngoặc nhọn cần kiểm quyền theo tài nguyên sau khi định danh.

| Nhóm | Phương thức và đường dẫn | Phạm vi và ca cần chứng minh |
|---|---|---|
| Phiên | `POST /v1/session`, `GET /v1/session`, `DELETE /v1/session` | Tạo, xem và kết thúc phiên. Xác minh tài khoản khi tạo. Phiên hết hạn không được dùng tiếp, thao tác thay đổi dùng cookie cần bảo vệ CSRF |
| Kho và domain | `GET /v1/kbs`, `GET /v1/kbs/{kb}/domains`, `POST /v1/kbs/{kb}/domains` | Chỉ thấy kho đã cấp, IT tạo domain trong kho của mình nhận 201. T09 |
| Danh mục và nạp | `GET /v1/kbs/{kb}/documents`, `POST /v1/kbs/{kb}/documents`, `PATCH /v1/documents/{id}` | IT lọc danh sách, nạp trả 202 sau lưu file và job, kiểm If-Match khi sửa, sai điều kiện trả 412. T01, T07, T24 |
| Phiên bản | `GET /v1/documents/{id}/versions`, `POST /v1/documents/{id}/versions` | IT xem lịch sử và thêm bản với base_revision. Máy chủ cấp revision. Kiểm T08, T17–T19 |
| Bản gốc và xem trước | `GET /v1/documents/{id}/versions/{rev}/file`, `GET /v1/documents/{id}/versions/{rev}/preview` | Chỉ IT đúng kho được tải hoặc xem trước, có nhật ký tải và kiểm vị trí trích. T02–T06, T20 |
| Công bố | `PUT /v1/documents/{id}/versions/{rev}/publications/{site}`, `DELETE /v1/documents/{id}/versions/{rev}/publications/{site}` | Xác nhận rõ bản đã duyệt, khi gỡ phải chặn đọc công khai ngay và giữ quyền nội bộ hợp lệ. T16–T17 |
| Nguồn nội bộ | `GET /v1/citations/{id}` | Kiểm phiên bản, quyền hiện hành và quyền lịch sử. T09, T10, T18 |
| Kênh khách | `POST /v1/public/{site_slug}/chat`, `GET /v1/public/{site_slug}/citations/{ref}` | Câu hỏi chỉ có question. Máy chủ quyết định phạm vi theo site. Ref gắn lượt và có hạn. Kiểm T15, T16, T22, T23 |
| Quản trị | `GET /v1/admin/overview`, `GET /v1/admin/evaluations` | Admin xem dữ liệu tổng hợp đúng doanh nghiệp. Thiếu mẫu báo chưa đo. T24 |

## Đối chiếu và kiểm hồi quy

| Bằng chứng trong repo | Kiểm tra cần thực hiện trước chuyển đổi |
|---|---|
| [quickstart.py](../examples/quickstart.py) | Dùng môi trường cô lập, nạp JSON, lấy job_id, chờ ready rồi hỏi. Kiểm cả failed và superseded |
| [backend.mjs](../examples/backend.mjs) | Client dùng collection và mode, đọc answer_id, status, claims và sources. Nhánh lỗi cần x-request-id |
| [graph.py](../examples/graph.py) và [load_local.py](../scripts/load_local.py) | Kiểm reader còn liệt kê, hỏi đồ thị và tìm kiếm với payload cũ. Chỉ dùng fixture nội bộ |
| [connectors/sync.py](../app/connectors/sync.py) | Đường ghi đi thẳng vào DB qua enqueue/delete. Kiểm W `test_checkpoint` và ngăn connector ghi sang kho mới ngoài ánh xạ |
| [Kiểm repo](../scripts/check_repo.py) và [CI](../.github/workflows/checks.yml) | So schema sinh từ app với file lưu và với mốc 1.0 độc lập. Kiểm quyền thực tế kể cả khi schema chỉ mô tả Bearer. Không tự chấp nhận đổi hợp đồng bằng cách sinh đè file |

**Mốc so sánh.** SHA-256 của `docs/openapi.json` là `6e8c138bd957ed0cae959c8c969c602b456aace7599ac188cbb41ba864ed9334`. Đối chiếu tĩnh decorator của [router tài liệu](../app/api/documents.py), [router hỏi đáp](../app/api/answers.py) và [app](../app/main.py) với 15 đường dẫn và 17 cặp phương thức/đường dẫn của file. Kiểm thêm quyền theo [deps](../app/api/deps.py), [xử lý revision](../app/db/documents.py), [worker](../app/ingest/worker.py), [truy xuất](../app/retrieval/index.py), [dịch vụ trả lời](../app/services/rag.py) và [hội thoại](../app/chat/memory.py). Các schema trả về của graph, stats và hai probe không nêu chi tiết trong OpenAPI. Luồng SSE cũng cần kiểm thứ tự, loại và nội dung sự kiện bằng HTTP.

**Điều kiện chạy lại.** Cần Python 3.12 hoặc 3.13 với thư viện dự án, SQLite tạm và provider cục bộ theo [fixture](../tests/support.py). Không dùng dữ liệu thật. Các lệnh chạy tại gốc repo.

| Lệnh | Phạm vi và kết quả cần thu |
|---|---|
| `python -m unittest tests.integration.test_api tests.integration.test_worker -v` | Hành vi HTTP qua ASGI, phân quyền và vòng đời job. Lưu từng ca đạt, lỗi và ca còn thiếu nêu trong bảng |
| `python -m unittest discover -s tests -v` | Toàn bộ unit, integration, contract cả provider giả. Không có lỗi import hoặc bỏ qua ca liên quan |
| `python -m scripts.check_repo` | Schema do FastAPI sinh khớp OpenAPI lưu, xác thực 1.0 được giữ, liên kết và MAP_54 hợp lệ |
| `python -m app.evaluation.run` | So kết quả fixture cục bộ với mốc trước khi thay retrieval, không dùng số này để kết luận chất lượng model thật |
| `python -m scripts.pg_check` | Chỉ trên PostgreSQL CI mới, đã thiết lập vai trò và migration theo workflow. Đo riêng RLS theo KB và công bố vì script cũ chỉ thử phạm vi cũ |

Ở lần tiếp nhận, 4 test unit chạy đạt và 4 module không import được. T-001 kiểm lại Python 3.12.6 vẫn thiếu pydantic_settings và pypdf. T-002 đã kiểm HTTP, OpenAPI sinh lúc chạy và PostgreSQL trong môi trường thử. Xem [kết quả](tasks/T-002.md). Chưa có kết quả CI từ xa hay client bên ngoài. [ADR-001](decisions/ADR-001-api-compatibility.md) ghi điều kiện thay thế và cách xử lý khi chưa đủ bằng chứng.

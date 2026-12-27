# Đối chiếu 54 bài với mã nguồn

Theo mục lục RAG Production Grade VI. Chọn tên bài để đến tệp bắt đầu. Số trang của bài bằng số bài cộng 3.

**Chạy được** là luồng cục bộ. **Thư viện** là hàm có thể gọi từ Python. **Bộ kết nối** và **Cấu hình** cần dịch vụ ngoài để kiểm thử đầy đủ. **Giao diện** là hợp đồng cần bạn cài adapter. **Khung + ví dụ** có một phần hoạt động và một phần cần ghép thêm.

## Khởi động và kiến trúc

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 01 | [Bắt đầu từ một ca hỗ trợ](../examples/quickstart.py) | Chạy được | Nạp một chính sách rồi đối chiếu trích dẫn trả về. |
| 02 | [Nền tảng cần nắm trước khi viết bot](../app/providers/embeddings.py) | Chạy được | So vector n-gram với embedding thật bằng cùng câu hỏi. |
| 03 | [Chọn đúng cách giải cho từng yêu cầu](../app/agents/evidence.py) | Thư viện | Ra quyết định trả lời, hỏi lại, trả một phần hoặc báo xung đột từ dữ kiện đã xác minh. |
| 04 | [Chạy bản đầu tiên trên Windows](../app/__main__.py) | Chạy được | Tạo schema và khóa cục bộ bằng lệnh init trên Windows. |
| 05 | [Theo dấu một lượt hỏi từ đầu đến cuối](../app/observability/runtime.py) | Chạy được | Theo dấu request qua header và các bước trong log. |
| 06 | [Đọc kết quả và sửa ba lỗi đầu tiên](../data/eval/questions.jsonl) | Chạy được | Thêm câu chuẩn, câu cần từ chối và nguồn cấm. |
| 07 | [Chẩn đoán trước khi đổi mô hình](../app/evaluation/run.py) | Chạy được | Đọc ranked và cited để tìm tầng làm mất nguồn. |
| 08 | [Kiến trúc để thay từng thành phần](../app/bootstrap.py) | Chạy được | Đổi provider trong composition root mà không thay HTTP contract. |
| 09 | [Lộ trình thực hành trong 12 tuần](../README.md) | Hướng dẫn | Chọn thứ tự phát triển và các kiểm thử cần giữ. |

## Dữ liệu và vòng đời tri thức

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 10 | [Thiết kế bộ câu hỏi trước khi lập chỉ mục](../data/eval/documents.jsonl) | Chạy được | Đổi fixture, chia tập riêng cho từng miền. Mẫu nhỏ chưa phải benchmark thị trường. |
| 11 | [Hợp đồng dữ liệu cho mọi nguồn](../app/core/types.py) | Chạy được | Định nghĩa payload, phiên bản, khoảng hiệu lực, nhóm và quan hệ. |
| 12 | [Đồng bộ lần đầu và cập nhật liên tục](../app/connectors/sync.py) | Khung + ví dụ | JSONL có checkpoint chạy được. Cài Source cho CDC, outbox, API delta hoặc Drive. |
| 13 | [Đọc PDF, bảng, web và ảnh quét](../app/ingest/parse.py) | Khung + ví dụ | TXT, Markdown, PDF có lớp chữ và DOCX. LayoutParser nhận OCR, tọa độ hoặc dữ liệu bản vẽ. |
| 14 | [Chia đoạn theo đơn vị có nghĩa](../app/ingest/chunking.py) | Chạy được | Chia đoạn theo ranh giới, overlap và offset. Cài Segmenter cho semantic hoặc parent-child. |
| 15 | [Khi một đoạn mất bối cảnh](../app/ingest/context.py) | Thư viện | Tiêu đề Markdown được lập chỉ mục. Late pooling cần encoder xuất vector từng token. |
| 16 | [Phiên bản, hiệu lực và thu hồi quyền](../app/db/documents.py) | Chạy được | Dùng revision chống sự kiện cũ. Muốn tra nhiều khoảng thời gian, cấp ID riêng mỗi bản hiệu lực. |
| 17 | [Worker chịu được lỗi và bản tin lặp](../app/ingest/worker.py) | Chạy được | Queue bền, lease, retry và kiểm tra chủ sở hữu trước khi công bố. |
| 18 | [Chọn embedding và quản lý vòng đời](../app/providers/models.py) | Bộ kết nối | Ollama và API tương thích OpenAI. Đổi profile embedding cần DB mới và lập chỉ mục lại. |

## Tìm kiếm và bằng chứng

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 19 | [BM25 và tìm kiếm tiếng Việt](../app/core/text.py) | Chạy được | Chuẩn hóa tiếng Việt, giữ mã. SQLite dùng BM25, PostgreSQL dùng ts_rank_cd. |
| 20 | [Vector, cosine và chỉ mục gần đúng](../app/retrieval/index.py) | Khung + ví dụ | Cosine chính xác cục bộ. HNSW cho pgvector cần kiểm thử tải và recall có lọc. |
| 21 | [Kết hợp từ khóa và vector bằng RRF](../app/retrieval/rank.py) | Chạy được | RRF theo ID, tối đa một phiếu mỗi nhánh cho một đoạn. |
| 22 | [Xếp hạng lại và chọn đoạn không trùng](../app/retrieval/rank.py) | Khung + ví dụ | Rerank từ vựng và MMR. CrossEncoder cần cài thêm thư viện, trọng số và cấu hình thiết bị. |
| 23 | [Viết lại câu hỏi và tìm nhiều bước](../app/retrieval/planning.py) | Khung + ví dụ | AliasPlanner và kiểm tra mã, số, phủ định. Cài Planner để sinh nhiều truy vấn hoặc giả thuyết HyDE. |
| 24 | [Đóng gói ngữ cảnh và gắn trích dẫn](../app/services/rag.py) | Chạy được | Chọn ngữ cảnh theo ký tự, chỉ cho phép ID và câu trích thực sự có trong nguồn. |
| 25 | [Từ chối, hỏi lại và giải quyết xung đột](../app/agents/evidence.py) | Thư viện | Bộ luật phân biệt thiếu, mâu thuẫn và dữ kiện còn hỏi được. Nối quy tắc miền vào service riêng. |
| 26 | [PostgreSQL và pgvector trong thực tế](../app/db/rls.py) | Bộ kết nối | Role đọc có RLS và phạm vi transaction. Kiểm tra bằng CI PostgreSQL. |
| 27 | [Chọn kho tìm kiếm và đo chi phí đổi kho](../app/plugins/ports.py) | Giao diện | ExternalRetrieval trả ID từ FAISS, Qdrant, Elasticsearch hoặc kho khác, luôn tra lại ACL. |

## Hội thoại và hành động

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 28 | [Bật mô hình cục bộ với Ollama](../app/providers/models.py) | Bộ kết nối | Ollama URL, API embed và JSON Schema, không tự gửi ra cloud khi lỗi. |
| 29 | [Thiết kế lời nhắc thành hợp đồng](../app/providers/models.py) | Chạy được | Sửa SYSTEM, Completion và test contract đồng thời. |
| 30 | [Quản lý hội thoại bằng trạng thái](../app/chat/memory.py) | Chạy được | Khóa phiên theo key, kiểm soát phiên bản và câu trước. Không tự lưu toàn bộ cuộc hội thoại. |
| 31 | [Trí nhớ có nguồn và có thể quên](../app/chat/memory.py) | Chạy được | Sở thích có nguồn, TTL và xóa chủ động. Xem lệnh purge. |
| 32 | [Công cụ đọc và truy vấn dữ liệu sống](../app/agents/workflow.py) | Giao diện | Đăng ký ReadTool cho ERP hoặc dịch vụ đọc. Chỉ định quyền ở backend. |
| 33 | [Công cụ ghi cần xác nhận và biên nhận](../app/agents/workflow.py) | Khung + ví dụ | Chuẩn bị, xác nhận, đối soát. Hệ nghiệp vụ phải lưu trạng thái và bảo đảm idempotency. |
| 34 | [Workflow, agent, MCP và A2A](../app/agents/interoperability.py) | Giao diện | Cổng MCP, A2A và handoff. Vòng đọc có giới hạn trong workflow.py. Chưa có client giao thức thật. |
| 35 | [Truyền phản hồi và chuyển nhân viên](../app/api/answers.py) | Khung + ví dụ | SSE phát tiến độ và kết quả đã kiểm tra. Cài HumanDesk nếu cần chuyển người thật. |
| 36 | [Khi nào cần GraphRAG hoặc ảnh trang?](../app/graph/communities.py) | Khung + ví dụ | Đồ thị hai bước và thành phần liên thông. Dùng ports cho Microsoft GraphRAG, RAPTOR, SPLADE, ColBERT, ColPali. |

## Tích hợp và vận hành

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 37 | [Gắn bot vào ứng dụng đang hoạt động](../examples/backend.mjs) | Chạy được | Client Node phía server, khóa reader riêng cho từng phạm vi và phương án dự phòng. |
| 38 | [Chuyển từ FAISS sang dịch vụ riêng](../app/plugins/ports.py) | Giao diện | Đọc song song chỉ mục cũ. Đồng bộ ID về kho chuẩn và so sai khác trước chuyển đổi. |
| 39 | [Hợp đồng API và tích hợp thử](../docs/openapi.json) | Chạy được | Sinh client v1, kiểm tra sai khác schema với scripts/check_repo.py. |
| 40 | [Danh tính và phân quyền nhiều tổ chức](../app/db/access.py) | Chạy được | API key có thể thu hồi, tenant và nhóm. Thay identity trong deps.py khi nối IdP. |
| 41 | [Phòng vệ trước nội dung không đáng tin](../app/security/limits.py) | Khung + ví dụ | Giới hạn payload và quota, kiểm tra trích dẫn. Bổ sung kiểm tra tệp và phân loại dữ liệu theo hạ tầng. |
| 42 | [Cache đúng quyền và phục hồi sau xóa](../app/retrieval/cache.py) | Chạy được | TTL cache vector câu hỏi theo key, mặc định tắt. Không lưu đáp án hoặc quyết định ACL. |
| 43 | [Từ máy cá nhân lên môi trường thử](../compose.yaml) | Bộ kết nối | Postgres, pgvector, migrate, API và worker. Xem runbook để triển khai trên staging. |
| 44 | [Độ trễ, tải và chi phí mỗi ca](../app/evaluation/metrics.py) | Thư viện | Phân vị, chi phí mỗi ca và khoảng tin cậy. scripts/load_local.py đo tải cục bộ. |
| 45 | [Quan sát, xử lý lỗi và quay lui](../app/observability/runtime.py) | Chạy được | Trace từng bước, thống kê và bộ đếm quota cục bộ. Gắn backend telemetry của đội. |

## Đánh giá và hướng phát triển

| Bài | Điểm vào | Trạng thái | Phạm vi |
|---|---|---|---|
| 46 | [Đánh giá riêng từng tầng truy xuất](../app/evaluation/metrics.py) | Chạy được | Precision, Recall, RR, nDCG và đủ nguồn theo ID tài liệu. |
| 47 | [Chấm câu trả lời và chatbot nhiều lượt](../app/evaluation/quality.py) | Khung + ví dụ | Đảo vị trí với PairJudge. Viết Judge cho Ragas hoặc quy trình chấm của nhóm. |
| 48 | [So sánh cấu hình và quyết định phát hành](../app/evaluation/run.py) | Chạy được | So bốn chế độ cố định cùng corpus. Chạy --configured để đo model khác. |
| 49 | [Đưa bản mới qua CI và mở dần lưu lượng](../.github/workflows/checks.yml) | Cấu hình | CI Python, SQLite và PostgreSQL. Tiêu chí mở canary ở ReleaseGate, vận hành do đội triển khai. |
| 50 | [Học từ phản hồi mà không làm bẩn kho](../app/evaluation/quality.py) | Khung + ví dụ | Lọc cặp đã duyệt, ngăn trùng tập giữ kín. AdapterTrainer là cổng huấn luyện, chưa chạy LoRA. |
| 51 | [Chọn điểm khác biệt có thể kiểm chứng](../examples/graph.py) | Chạy được | Nối mã sản phẩm và địa điểm qua hai nguồn. Đối chiếu ngày hiệu lực trong test API. |
| 52 | [Ba hướng thử nghiệm đến năm 2029](../app/agents/evidence.py) | Khung + ví dụ | Trả danh sách dữ kiện còn thiếu và phụ thuộc vào nguồn, thử điều phối qua cổng tác nhân. |
| 53 | [Thiết kế thử nghiệm cho bot thế hệ sau](../tests/unit/test_agents.py) | Chạy được | Kiểm thử quyết định, xung đột, hạn mức hành động và đối soát. Mở rộng biến thể từng trường. |
| 54 | [Đồ án cuối khóa và kịch bản demo](../docs/RUNBOOK.md) | Hướng dẫn | Dựng lại từ máy sạch, thử lỗi, đánh giá, chuyển lưu lượng và quay lui. |

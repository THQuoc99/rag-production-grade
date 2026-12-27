# Chạy, thay mô hình và tích hợp

## Luồng xử lý

Luồng nạp ghi revision cùng job vào một giao dịch. Chấp nhận revision mới sẽ ẩn và xóa chỉ mục bản cũ ngay. Trong thời gian nạp, tài liệu tạm vắng. Nếu job lỗi hẳn, gửi bản đã sửa với revision cao hơn. Giữ bản gốc ở hệ thống nguồn để dựng lại. Payload job được bỏ sau khi xử lý xong, thất bại hẳn hoặc bị thay thế.

Luồng hỏi xác minh Bearer key, lọc tenant, nhóm, collection và ngày hiệu lực khi truy xuất, sau đó RRF, rerank, MMR, khử trùng, kiểm tra ID và câu trích. Quyền được đọc lại sau khi sinh. Một đoạn nguyên văn hợp lệ chưa chứng minh suy luận của model đúng. Xem [ví dụ verifier](../examples/custom_app.py).

### API chính

| Yêu cầu | Phạm vi | Kết quả |
|---|---|---|
| PUT /v1/documents/{doc} | admin | Nhập JSON. Nhận 202 và job_id |
| PUT /v1/files/{doc} | admin | Multipart gồm file và metadata dạng chuỗi JSON có title, revision |
| GET /v1/jobs/{job_id} | admin | queued, running, ready, failed hoặc superseded |
| DELETE /v1/documents/{doc}?revision=2 | admin | Cần revision cao hơn. Xóa lặp cùng revision là an toàn |
| GET /v1/documents | reader | Danh sách sẵn sàng, phân trang bằng after và limit |
| POST /v1/search | reader | Trả đoạn có ID, offset, trang và nhánh tìm thấy |
| POST /v1/answers | reader | claims kèm quote và nguồn, hoặc insufficient_evidence |
| POST /v1/answers/stream | reader | SSE progress rồi final hoặc error, chỉ phát nội dung đã qua kiểm tra |
| GET /v1/chunks/{chunk_id} | reader | Xem lại với collection và as_of tương ứng |
| GET /v1/graph/communities | reader | Nhóm thực thể theo đồ thị sau lọc, có cờ truncated |
| POST /v1/chat | reader | Gửi câu hỏi, lượt kế tiếp kèm thread_id, version và follow_up |
| PUT /v1/memory | reader | Ghi search_mode hoặc result_count có nguồn và TTL |
| DELETE /v1/memory | reader | Xóa tất cả bộ nhớ của khóa, hoặc thêm thread_id để xóa một phiên |
| PUT /v1/answers/{answer_id}/feedback | reader | rating bằng up hoặc down, chỉ chủ câu trả lời được sửa |
| GET /v1/stats | admin | Thống kê theo tenant |
| GET /live và /ready | nội bộ | Tình trạng process và schema DB. Không thử model bên ngoài |

Ví dụ payload nạp quản trị cho một bản quy định có ngày hiệu lực.

```json
{"title":"Đổi trả","text":"Áo trơn được đổi trong 14 ngày.","collection":"support","revision":1,"groups":["sales"],"valid_from":"2026-07-01"}
```

Ví dụ truy vấn sau khi job ready.

```json
{"question":"Áo trơn được đổi trong mấy ngày?","collection":"support","top_k":5,"mode":"hybrid","as_of":"2026-07-01"}
```

Mỗi ID thuộc về một tenant trên mọi collection. ID khác nhau cho các bản chính sách cần giữ đồng thời. Khoảng ngày là [valid_from, valid_to), mặc định tra ngày UTC. as_of chỉ chọn ngày hiệu lực nội dung, không tái cấp quyền quá khứ. Ngày nằm trong nghiệp vụ phải do backend chủ xác định. Không dùng ngày để bảo vệ bản nháp.

## Mô hình và chỉ mục

Sao chép `.env.example` thành `.env` nếu cần. Các cấu hình dưới đây là ví dụ, chỉ giữ một giá trị cho mỗi biến.

### Ollama

Chạy dịch vụ Ollama cục bộ. Tải model bằng `ollama pull bge-m3` và `ollama pull qwen3:4b`. Đặt cấu hình trước khi tạo DB mới.

```dotenv
RAG_DATABASE=sqlite:///.local-ollama/rag.db
RAG_EMBEDDER=ollama
RAG_EMBED_MODEL=bge-m3
RAG_DIMENSIONS=1024
RAG_GENERATOR=ollama
RAG_CHAT_MODEL=qwen3:4b
RAG_TIMEOUT=90
RAG_LEASE_SECONDS=240
```

Chạy lại init, API và nạp dữ liệu. Dùng khóa cùng thư mục DB qua RAG_TOKEN cho quickstart. Trong Docker, 127.0.0.1 là container. Đặt hai URL trỏ đến dịch vụ được phép truy cập từ container, ví dụ http://host.docker.internal:11434 nếu host cho phép. Đừng mở dịch vụ model ra Internet.

### API tương thích OpenAI

Đặt RAG_EMBEDDER và/hoặc RAG_GENERATOR thành openai. RAG_EMBED_URL và RAG_CHAT_URL cần gồm prefix của dịch vụ, ví dụ https://provider.example/v1. Đặt RAG_EMBED_MODEL, RAG_CHAT_MODEL, RAG_EMBED_KEY, RAG_CHAT_KEY riêng. Adapter gọi /embeddings và /chat/completions có JSON Schema. Cần model hỗ trợ định dạng này. Số chiều cấu hình phải đúng đầu ra model, trong khoảng 32–2000. Đổi model embedding hoặc số chiều phải nạp lại trên DB mới, giữ bản cũ đến khi có thể quay lui. Kiểm tra chính sách gửi dữ liệu trước khi bật nhà cung cấp ngoài.

### Reranking, graph và ngữ cảnh

- Chạy `python -m pip install -r requirements-rerank.txt`, đặt `RAG_RERANKER=cross_encoder`. Model mặc định BAAI/bge-reranker-v2-m3 tải ở lần chấm đầu, cần mạng và bộ nhớ. Dockerfile mặc định chưa cài PyTorch. Thêm dependency vào image riêng nếu dùng.
- Điều chỉnh RAG_TOP_CANDIDATES, RAG_RERANK_N và RAG_MMR_WEIGHT. Đặt MMR bằng 1 để tắt. Chế độ lexical hoặc dense chỉ chọn nhánh truy xuất, bộ rerank vẫn hoạt động. Đặt RAG_RERANKER=off nếu cần đo nguyên bản.
- Chế độ graph thêm tối đa hai bước từ các facts trong từng đoạn. Các thành phần phải xuất hiện trong cùng đoạn. Đây là kiểm tra từ, không xác minh quan hệ. Thành phần liên thông chỉ xét lát cắt sau lọc. Để dùng mô hình đồ thị khác, trả ID qua ExternalRetrieval.
- Số ký tự chỉ là ngân sách gần đúng. Khi dùng LLM, đếm bằng tokenizer của model, chừa chỗ cho schema, câu hỏi và đầu ra. Các file scan cần bộ OCR qua LayoutParser. Với adapter tùy chỉnh, hãy dùng cùng cấu hình encoder và segmenter ở API lẫn tiến trình worker.

## Docker Compose và PostgreSQL

Dùng database mới, Docker Compose v2 và mạng để tải image. Chạy ở thư mục gốc.

```bash
python -m scripts.configure_docker
docker compose up -d --build
docker compose ps
docker compose exec api python -m app issue --tenant demo --role admin
docker compose exec api python -m app issue --tenant demo --role reader --group sales
```

Chỉ dùng khóa admin phía quản trị. Lệnh issue in khóa đúng một lần. Truyền token bằng kho bí mật cho backend. Dùng `python -m app revoke KEY_ID` trong cùng container để thu hồi. Dùng `docker compose down` để dừng, giữ volume. Script cấu hình thêm mật khẩu ngẫu nhiên vào .env. Đổi mật khẩu sau khi tạo volume cần đổi tương ứng trong PostgreSQL.

Compose gồm PostgreSQL + pgvector, migrate, API và worker riêng. SQL tạo role chỉ chạy khi volume mới. Migration do owner chạy, API và worker dùng rag_service. Đường đọc chuyển sang rag_search có RLS. rag_service có quyền ghi trên nhiều tenant. Không cấp tài khoản này cho người dùng hoặc model. Nếu chạy PG ngoài Compose, tạo role trước bằng [00-roles.sql](../deploy/00-roles.sql) với psql và biến RAG_SERVICE_PASSWORD, đặt RAG_PG_READ_ROLE=true cho các tiến trình. Dùng URL owner cho migrate và URL service cho runtime. Với DB lớn, tối ưu pool, kiểm tra execution plan và so recall của ANN có lọc với quét chính xác.

## Quy tắc triển khai

1. Chỉ cho phép backend tin cậy truy cập. Giữ TLS, giới hạn lưu lượng và tổng kích thước đầu vào ở gateway. Quota hiện tại áp dụng cho từng tiến trình. Khi có nhiều replica cần giới hạn dùng chung.
2. Key đại diện cho một danh tính. Không dùng chung khóa giữa người dùng khi bật chat, bộ nhớ và feedback. Nhóm rỗng trên tài liệu nghĩa là mọi người trong cùng tenant đều đọc được. Admin đọc toàn bộ tenant. Gateway SSO nên thay [identity](../app/api/deps.py) bằng ánh xạ danh tính tin cậy tới key_id đã đăng ký trong DB.
3. Chỉ nhận file từ quản trị đã xác minh. Trước khi nhận file lạ, cô lập parser trong sandbox riêng, đặt CPU/RAM/deadline, quét tệp và kiểm tra dữ liệu nhạy cảm. Parser mặc định chạy nội bộ. Tránh ghi nội dung riêng vào log, không render HTML thô từ model.
4. Khi tự tách worker, đặt RAG_INLINE_WORKER=false và chạy `python -m app worker`. Theo dõi jobs, lỗi và backlog. Dùng `python -m app purge` định kỳ để dọn phiên, sở thích hết hạn và metadata phản hồi cũ hơn 30 ngày. Chat chỉ giữ câu gần nhất tối đa 30 phút theo logic đọc. Dữ liệu hết hạn vẫn còn trên đĩa tới khi purge. Cache vector câu hỏi đặt 0 mặc định. Không cache nguồn đã cấp quyền.
5. Sao lưu bản gốc, quyền, phiên bản cấu hình và DB. Kiểm tra restore trên môi trường riêng. Phát lại các lệnh xóa và thu hồi quyền trước khi mở đọc. Thử tắt model, dừng worker, thay quyền giữa lúc sinh và gửi lại webhook.
6. Chạy test, đánh giá và đo tải từ [load_local.py](../scripts/load_local.py). Chạy shadow chỉ đọc trong phạm vi được phép. Mở cho một tenant thử, theo dõi p95, ca trả lời thiếu nguồn, chi phí mỗi ca đúng và lỗi phân quyền. Nếu có sự cố, tắt tuyến RAG, giữ luồng cũ và phục hồi đúng bộ encoder/index/prompt đã kiểm chứng.
7. Các công cụ ghi, cổng giao thức, mô hình thật và hạ tầng bên ngoài cần kiểm thử tích hợp riêng. Mã không tự gửi thư, tạo giao dịch ngoài hoặc tự huấn luyện trên dữ liệu phản hồi.

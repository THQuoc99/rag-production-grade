# RAG FastAPI

> Quy trình Vibecoding v1.6: xem [AGENTS.md](AGENTS.md), [SPEC làm việc](docs/spec.md), [trạng thái](docs/status.md) và [kế hoạch nháp](docs/roadmap.md). Đặc tả sản phẩm gốc là [RAG Documents v2](docs/RAG_Documents_v2_SPEC.md); code hiện tại là khung API 1.0, chưa phải bản hoàn tất của đặc tả đó.

Khung backend RAG để ghép vào hệ thống đang hoạt động. Dùng Python 3.12, FastAPI, Pydantic v2. Khởi động với SQLite ngay trên máy cá nhân. Mỗi tầng có thể thay bằng bộ xử lý hoặc dịch vụ khác qua mã Python.

**Bắt đầu ở [bảng đối chiếu 54 bài](docs/MAP_54.md)** nếu bạn đang đọc tài liệu. [Hợp đồng API](docs/openapi.json) dùng để tạo client. [Runbook](docs/RUNBOOK.md) ghi cấu hình model, Docker, giới hạn vận hành và hướng mở rộng.

Document Intelligence đang chuyển dần theo [Master mới](docs/document-intelligence/MASTER_SPEC.md), [audit và kế hoạch](docs/document-intelligence/IMPLEMENTATION_PLAN.md), [tiến độ](docs/document-intelligence/PROGRESS.md). Backend native bốn định dạng và [hướng dẫn upload](docs/document-upload.md) có bằng chứng thử; các phase OCR/VLM/review/production vẫn còn việc cần hoàn tất.

## Chạy trên Windows

Giải nén và mở chính thư mục có `pyproject.toml` bằng VS Code. Dùng hai cửa sổ PowerShell tại thư mục đó. Lần cài thư viện cần mạng. Không cần khóa dịch vụ AI cho cấu hình ban đầu.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app init
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --no-access-log
```

Cửa sổ thứ hai chạy lần lượt các lệnh sau.

```powershell
.\.venv\Scripts\python.exe -m examples.quickstart
.\.venv\Scripts\python.exe -m examples.sync
.\.venv\Scripts\python.exe -m examples.graph
```

Lệnh đầu tạo một chính sách giả, chờ worker rồi hỏi về hạn đổi áo. Lệnh thứ hai nạp nhật ký thay đổi gồm hai quan hệ. Sau khi worker xử lý xong, ví dụ cuối trả hai đoạn chứng minh mối liên hệ giữa MX-17, Xưởng Sen và Huế. Mở [Swagger](http://127.0.0.1:8000/docs), chọn Authorize và nhập giá trị trong `.local/admin.key` khi thử trên máy cá nhân. Đừng đưa khóa đó vào ứng dụng khách.

## Linux và macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m app init
python -m uvicorn app.main:create_app --factory --no-access-log
```

Chạy `.venv/bin/python -m examples.quickstart` ở terminal thứ hai. Các lệnh sau dùng Python trong môi trường ảo. Cũng có thể cài package bằng `python -m pip install -e ".[postgres]"` hoặc `python -m pip install -e ".[rerank]"`. Cài theo requirements là đủ để triển khai từ mã nguồn.

## Bản đồ repo

| Thư mục | Trách nhiệm |
|---|---|
| [app/main.py](app/main.py), [app/bootstrap.py](app/bootstrap.py) | Tạo FastAPI, vòng đời HTTP client và worker, lắp các thành phần |
| [app/api](app/api/answers.py) | Hợp đồng REST, phân quyền, upload, SSE, trạng thái và phản hồi |
| [app/core](app/core/types.py) | Kiểu dữ liệu, cấu hình, lỗi và chuẩn hóa tiếng Việt |
| [app/connectors](app/connectors/sync.py), [app/ingest](app/ingest/worker.py) | Nguồn dữ liệu, checkpoint, parse, chia đoạn, enrichment, embedding theo lô và queue SQL |
| [app/db](app/db/schema.py) | Migration, tài liệu có phiên bản, ACL và SQLite hoặc PostgreSQL |
| [app/retrieval](app/retrieval/index.py) | Từ khóa, vector, RRF, MMR, rerank, cache, kế hoạch truy vấn |
| [app/graph](app/graph/communities.py) | Quan hệ do nguồn cung cấp, truy xuất hai bước và nhóm liên thông |
| [app/providers](app/providers/models.py) | Trích nguyên văn, Ollama, dịch vụ tương thích OpenAI |
| [app/services](app/services/rag.py) | Điều phối tìm kiếm, đóng gói ngữ cảnh, kiểm tra nguồn và trả lời |
| [app/chat](app/chat/memory.py), [app/agents](app/agents/workflow.py) | Phiên có version, sở thích, điều kiện xác nhận và công cụ nghiệp vụ |
| [app/plugins](app/plugins/ports.py) | Hợp đồng cho OCR, segmenter, planner, kiểm tra claim, chỉ mục ngoài và trích thực thể |
| [app/security](app/security/limits.py), [app/observability](app/observability/runtime.py) | Giới hạn tải, trace, quota và thống kê |
| [app/evaluation](app/evaluation/run.py), [data/eval](data/eval/questions.jsonl) | Bộ câu hỏi, thí nghiệm đối chứng, chất lượng và chi phí |
| [tests](tests/integration/test_api.py), [scripts](scripts/check_repo.py), [deploy](deploy/00-roles.sql) | Kiểm thử, kiểm tra repo, thiết lập PostgreSQL và CI |

## Kiểm thử và so sánh

```bash
python -m unittest discover -s tests -v
python -m app.evaluation.run
python -m scripts.check_repo
```

Đánh giá tạo DB tạm riêng. Mặc định dùng n-gram ký tự, từ khóa và trích nguyên văn. Kết quả đo khả năng lấy đúng nguồn trên fixture nhỏ. Muốn thử cấu hình model của bạn, chạy `python -m app.evaluation.run --configured` sau khi kiểm tra đích gửi dữ liệu.

## Mở rộng và tích hợp

1. **Chọn một hợp đồng.** Ví dụ thay `Planner` bằng bộ viết lại câu hỏi. Xem [custom_app.py](examples/custom_app.py) để gắn planner và bộ kiểm tra số liệu qua `Plugins`. Chạy `python -m uvicorn examples.custom_app:app --no-access-log`.
2. **Nối dữ liệu thật.** Viết `Source.read_after` và dùng `sync`. Dùng ID ổn định, revision nguyên tăng dần, giữ cùng dữ liệu khi retry. Chạy API trong mạng nội bộ, tách khóa quản trị nguồn khỏi khóa đọc.
3. **Nối backend chủ.** Xem [backend.mjs](examples/backend.mjs). Backend xác nhận người dùng và chọn khóa reader riêng theo đúng phạm vi. Xử lý 409 khi quyền hoặc tài liệu vừa đổi. Luôn có nhánh fallback nếu trợ lý lỗi.
4. **Đo trước khi nâng cấp.** Thêm ca thật đã ẩn danh, đặc biệt ca không có đáp án, sai quyền, mã gần giống và khác ngày hiệu lực. Ghi p95, chi phí và độ chính xác theo nhóm.

## Phạm vi

Đây là khung phát triển có lõi chạy được. Mặc định dùng vector băm để thử luồng, chưa hiểu ngữ nghĩa như model embedding đã huấn luyện. Chế độ `graph` dùng quan hệ có nguồn, không phải bản cài Microsoft GraphRAG. OCR chuyên dụng, các client MCP/A2A, huấn luyện LoRA, công cụ ghi nghiệp vụ thật và đánh giá bằng người chấm cần adapter riêng. Xem trạng thái từng bài trong bảng đối chiếu trước khi đưa vào sản phẩm.

Phần Documents T-009 theo Q-022: [Markdown AST và TXT đa bảng mã](docs/native-text.md), [trạng thái](docs/status.md) và [bằng chứng](artifacts/T-009/api.documents.native-text/verification.md). API 1.0 giữ nguyên; đây là môi trường thử, chưa triển khai production.


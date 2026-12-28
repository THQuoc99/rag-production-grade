# Approved token-aware chunking · T-015

Implementation: `app/ingest/approved_chunking.py`, strict records `app/ingest/chunk_contract.py`, exported [chunk.schema.json](chunk.schema.json). Approved/policy/tenant boundary ở `app/review/indexing.py`; nguồn và vector staging kiểm trước activation bằng `app/review/index_validation.py`. Không nhận raw binary hoặc parse lại file để chunk.

## Profiles và ngân sách

| Profile | Sử dụng |
|---|---|
| approved-v1/structure-900-v1/hash-384 | Luồng cũ, không tự thay hoặc re-embed |
| approved-v2/approved-token-v1-fingerprint/Gemini version2/768 | Tenant thử được inject runtime, chỉ dữ liệu giả Q-038 |

Default: child target384/max512, parent2048, overlap48, atomic allowance2048, model8192. Counts là countTokens của đúng Gemini Embedding2 trên toàn input đã format; response usage phải khớp preflight và vector768hợp lệ. Counter/model/prefix/policy fingerprint trong profile, không dùng count ký tự làm token. Context2048 ở đây tính bằng counter embedding hiện có; không tuyên bố đây là tokenizer của một LLM generation khác. Generator Documents hiện vẫn là extractive baseline.

Paragraph/page/unstructured text chia recursive với span Unicode code point, ưu tiên ranh giới đoạn/câu; overlap cũng đếm token. Nhóm đoạn nhỏ chỉ khi cùng section/path/part/role/provenance/kind; không merge qua section. FAQ/clause có heading trong canonical giữ question/article trong heading context, không tự suy đoán cấu trúc pháp lý/FAQ từ nguồn thiếu nhãn. Parent gom ngữ cảnh trong section, dedup spans overlap, không embedding parent riêng.

Table rows/cells giữ nguyên cùng header/unit/cell/merge metadata và địa chỉ hàng trong source refs; nhóm row có thể dùng nhiều source slices. Full structured table vẫn ở canonical snapshot, không mất khi chunk. Không tự tính aggregate toàn bảng hoặc coi snippet là bảng đầy đủ. Formula không bị cắt giữa biểu thức. Code Python có fenced language rõ, <=64KiB được xét AST statement ends, không thực thi; code khác/không parse được dùng full-line boundaries. Unknown syntax không được gọi là đã kiểm chứng semantics.

Atomic/formula/table/code line vượt allowance dùng reference child: source và sparse text giữ full content; dense input chỉ metadata nguồn/heading đã duyệt. `full_block_reference` và `parent.deferred_expansion` nêu rõ, không giả vờ full content đã được embedded. Có thể đọc full source theo quyền, hoặc tăng allowance trong giới hạn model qua cấu hình/reindex được kiểm. Public answer không quote full block vượt context budget. Không silent truncate, không thay nguồn bằng summary AI.

## Schema và nguồn

`ApprovedChunk` giữ child ID, source ID, offsets, text, embedding input/hash, sparse text và parent ID. `ChunkLocator` giữ location gốc cùng source slices, kind/strategy/version, content hash, token count, model/dimensions, child level, structural validation status và parent. Authority tenant/KB/document/document-version/content-revision/policy/profile nằm trong khóa/FK của review_chunks/review_sources/index_heads; không lấy authority từ client locator. Slices trỏ block/location của approved canonical; original source refs vẫn đóng băng, correction layer và full refs đi cùng citation.

Token count đo embedding input, không ngầm tuyên bố content text của reference child vừa model. `quality_status=approved_structural_validation` là contract/approval/source/vector validation, không là điểm chính xác factual do AI tự báo. Stage validate source text, IDs, span/body equality, sparse terms, locator và vector dimensions/finite/equality trước khi SQL head được chuyển. Snapshot cũ đọc được; canonical thêm optional chunking_mode cho capture mới được cấu hình token runtime để bỏ giả định900ký tự ở quality gate.

## Activation, cache và retrieval

Worker dùng existing durable approval event, kiểm approval/revision/policy và lease trước remote request và trước commit. Model count/embedding không giữ SQL transaction mở. Batching <=32item và8192total model tokens, cache đúng scope+profile+input hash. Đổi correction làm lại chunk/parent/source manifest và chỉ infer embedding miss; không parse/OCR lại. Parent/neighbor thay đổi kéo theo đúng input thay đổi, không reuse sai context.

Dense vector và sparse terms cùng row/version, một authoritative head cho mọi mode. New stage fail không thay old head; retry chỉ theo event/approval hợp lệ. `POST /v1/documents/{doc}/versions/{rev}/review/reindex` dùng body kiểu Approve, không nhận model/URL từ client; queued/running bị từ chối chồng build. Active cũ vẫn ready trong lúc indexing và nếu build lỗi. New head thành công làm old chunk citations không còn active. Không tự xóa lịch sử hoặc đổi chỉ mục cũ hàng loạt.

Internal query lấy candidates sau ACL, embedding query ngoài transaction, rồi kiểm lại session/ACL/active snapshot trước trả dữ liệu. Chọn query vector theo đúng profile, không zip/trộn768với384; có thể inject nhiều runtime để phục vụ các profile hợp lệ đang active. Lexical không cần API embedding. Parent contexts có budget/dedup; public dùng chung2048tokens giữa các parent của một câu trả lời, bỏ parent đã có hoặc vượt phần còn lại. Citation endpoint mở lại đúng parent đã chọn nên quote khớp nguồn; legacy path giữ hợp đồng cũ.

## Bật thử và kiểm lại

Không có switch .env tự bật trên toàn repo. Trusted harness dùng `TxtWorker(..., approved_runtime=runtime, approved_tenants=(tenant,), chunk_policy=policy)` và `create_app(db, store=store, approved_runtimes={tenant: runtime})`. Runtime Gemini constructor cần allow_external=True; key dùng biến cục bộ hiện có, không đưa frontend/Git. Chỉ quyền fake corpus đã được duyệt.

```text
.venv\Scripts\python.exe -m scripts.check_token_index --synthetic --allow-external
```

Lệnh gọi Gemini bằng fake corpus và DB/kho dùng một lần; không chạy chỉ để xem báo cáo đã có. Xem [audit](T-015-verification.md) cho bằng chứng và phần chưa kiểm; workload/quota/retention enterprise và partial-stage orchestration tiếp ở T-016–018.

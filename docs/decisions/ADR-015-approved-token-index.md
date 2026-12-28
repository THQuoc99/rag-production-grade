# ADR-015 · Token-aware approved chunks và Gemini Embedding trial

**28/12/2026 · T-015 · Q-038.** Người dùng giao tiếp T-015 và duyệt Gemini Embedding API bằng dữ liệu giả, giữ embedding cũ. Quyết định này không cho phép gửi tài liệu doanh nghiệp thật, đổi model production hoặc cài SDK/dependency. Giữ API1, original và machine snapshot bất biến.

## Bằng chứng trước quyết định

Documents worker/search thực tế dùng FeatureHash384, dù Settings có tên bge-m3. Không có transformers/tokenizers/tiktoken/sentencepiece trong .venv. Không coi tên cấu hình là model thật. Giới hạn cũ là900ký tự, chưa là token budget. T-011 đã có approved revision/policy token, index head, vector cache và giao dịch SQL dùng lại được.

P9 khảo sát một vòng: [docling-core registry](https://pypi.org/project/docling-core/), [mã nguồn](https://github.com/docling-project/docling-core), [HybridChunker](https://docling-project.github.io/docling/concepts/chunking/); [Chonkie registry](https://pypi.org/project/chonkie/), [mã nguồn](https://github.com/feyninc/chonkie); [HF tokenizers registry](https://pypi.org/project/tokenizers/), [mã nguồn](https://github.com/huggingface/tokenizers). Không cài hoặc chép mã từ các dự án này. Canonical/approval/source refs của repo không phải DoclingDocument; cần bảo toàn riêng scope, source slices và approved revisions. Chọn custom chunker trên canonical hiện có theo ngoại lệ được Master17 cho phép, thay vì parse lại PDF hoặc chuyển toàn schema chỉ để dùng thư viện. Chonkie không loại được việc cần adapter; tokenizer BGE/GPT không thay tokenizer Gemini. Không chọn/công bố version cài đặt hay clearance dependency vì không cài các candidate này.

Chọn REST qua httpx/Pydantic sẵn có: [Gemini Embedding2](https://aistudio.google.com/docs/models/gemini-embedding-2), [embedding guide](https://aistudio.google.com/docs/embeddings), [REST embedding](https://aistudio.google.com/api-reference/embeddings), [countTokens](https://aistudio.google.com/api-reference/tokens). Model metadata thật trả name=models/gemini-embedding-2, version=2, inputTokenLimit8192. Preflight19token khớp usage19,768chiều hữu hạn; batch hai câu giả trả2vector768và usage26. Model2 dùng prefix query/document, không dùng taskType của model1. Không dùng tokenizer gần đúng cho acceptance token budget.

## Quyết định

- Runtime Gemini chỉ được inject rõ vào worker/API thử nghiệm và tenant allowlist. Default Documents/API1 và dữ liệu đã index giữ FeatureHash384. Không background reindex tự động; endpoint reindex đòi quyền quản lý, approval/policy/revision hiện hành, xác nhận, lý do và idempotency key.
- Profile tách reader, chunk policy fingerprint, algorithm version, model/version2,768chiều, prefix và countTokens version. Kiểm metadata model trước dữ liệu; nếu name/version/input limit đổi thì dừng, không tự đổi model. API alias không là pin byte của weights; đây là giới hạn nhà cung cấp cần theo dõi ở T-017.
- Count toàn embedding input gồm title/heading/prefix/content và token overhead server. Child384target/512max, parent2048, overlap48; atomic allowance2048 và model limit8192. Không truncate. Full block vượt atomic budget lưu nguyên ở source; dense embedding của reference child dùng metadata đã duyệt, sparse giữ full source, đánh dấu deferred expansion. Không coi reference-only embedding là đã embedding full formula/table.
- Chỉ chunk approved canonical. Dùng source slices/typed schema/hash, nhóm nhỏ cùng section/provenance/table, giữ headers/cells/row refs, code Python AST có giới hạn và line fallback cho code khác, formula atomic, image source refs giữ nguyên. Không sinh summary thay nguồn.
- Parent context dựa trên nguồn đã duyệt, không embedding parent riêng. Dedup overlap và context expansion tối đa2048token. Khối reference vượt context budget không bị cắt rồi đem trả lời; API nguồn vẫn giữ đủ, public answer không bịa phần thiếu.
- Tái dùng cache theo tenant/KB/document/profile/input hash. Correction/title/heading/boundary/model/config thay đổi chỉ tái dùng vector khi embedding input và profile vẫn đúng; không chạy lại parser khi review/reindex.
- Cùng một SQL transaction ghi/kiểm dense, sparse, sources và đổi head. Kiểm count lẫn payload/offset/locator/vector. Failed staging rollback, active cũ giữ nguyên nếu vẫn được phép. History giữ để audit; purge hiện hành xử lý dữ liệu, không tự xóa trong lần nâng cấp này.
- HTTP connection được tái dùng trong operation, call budget hữu hạn, key failover chỉ lỗi xác thực. Counter/embedding requests có lease+approval guard; query embedding chạy ngoài SQL transaction, rồi kiểm lại quyền/active revisions trước trả kết quả. Không log keys, raw vectors hoặc nội dung thật.

## Đánh đổi và giới hạn

API giảm RAM model nhưng có egress/quota/chi phí và phụ thuộc mạng; chỉ dùng fake corpus theo quyền hiện có. Remote token counter cần latency control/cache/connection reuse; không đổi sang ước lượng char/token để có số đẹp. Lượt pilot cùng27logical calls từ119,390s xuống5,750s sau connection reuse, chỉ một cặp dev, chưa p95 hay production benchmark.

Không thêm dependency/skill/lockfile (P17). Chưa thay API1, deploy, migration DB thật, dataset enterprise hoặc toàn upstream T-014. Hợp đồng canonical hiện có đủ cho phần T-015 độc lập được giao; không coi việc này là đóng T-014 hoặc bỏ các format đang làm. Xem [hợp đồng chunking](../document-intelligence/CHUNKING.md) và [audit T-015](../document-intelligence/T-015-verification.md).

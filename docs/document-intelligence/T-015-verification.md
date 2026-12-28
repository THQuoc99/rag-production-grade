# T-015 · Audit triển khai và bằng chứng

**Trạng thái 28/12: triển khai xong phạm vi dev Q-038, Chờ duyệt.** Q-038 cho Gemini Embedding thử dữ liệu giả và giữ embedding cũ. Nhánh feature/T-015-approved-index từ1e9d15c, có phụ thuộc mã PR1 chưa merge. Draft PR vào dev theo quyền GitHub đã chốt; không push trực tiếp dev/main, không merge/deploy hoặc thay working changes phiên khác.

[Draft PR #2](https://github.com/THQuoc99/rag-production-grade/pull/2) vào dev; checkpoint code `65ddc7a`. Kết quả CI hiện hành ở [PR checks](https://github.com/THQuoc99/rag-production-grade/pull/2/checks). Run đầu52269515754: frontend/SQLite3.12/SQLite3.13 xanh, PostgreSQL chỉ lỗi expectation của ca revoke. RLS sau khi xóa grant cuối còn che review_tenants, trả409review_not_enabled; SQLite trả200/hits rỗng. Test đã sửa để kiểm chính xác từng backend và không có nội dung lọt ra; không sửa/nới RLS hoặc bỏ test. Cùng ca SQLite kiểm lại đạt, bản sửa cần CI PostgreSQL xác nhận. Đây là self-review, chưa independent approval.

| Yêu cầu T-015 | Bằng chứng hiện có | Giới hạn/còn kiểm |
|---|---|---|
| Model/tokenizer thực, prefix và token budget | Gemini Embedding2/countTokens thật19token khớp usage, batch2×768; metadata name/version2/input8192. Adapter kiểm metadata/profile/usage/dims; unit chống bad counts/truncation | Pilot không là chất lượng corpus enterprise |
| Approved-only canonical/strict schema | build_plan không parse binary; load_snapshot + approved_context/policy guards; ApprovedChunk/SourceSlice/ParentChunk strict, hashes/spans/refs; zero API calls trước approval | Schema export/check và hồi quy local đạt |
| Structure/parent/table/code/formula/visual | Unit Unicode coverage, section merge, table headers/row refs, Python AST/line strategy, atomic reference giữ nguồn/sparse; parent budget/dedup | Không claim AST cho mọi ngôn ngữ hoặc extraction các format upstream chưa hoàn tất |
| Embedding batching/cache/dim/model isolation | <=32/8192token batches, profile768riêng; integration giữ active FeatureHash384, correction chỉ1newvector và reuse phần khác | Pool/per-operation guard mới chưa performance/load rộng |
| Dense/sparse staging/active pointer | SQL fault injection RED count-only vẫn ready; GREEN validate payload/source/offset/vector giữ old head, rollback failed rows | PG dùng CI restricted roles, không có DSN local; xem PR checks |
| Retry/reindex/config invalidation | Endpoint quyền/revision/policy/confirmed/reason/idempotency; test build fail giữ active, explicit retry switch profile và old citation404 | Không tự migration/reindex dữ liệu thật |
| Retrieval/citation/context/ACL | Test thu hồi grant trong count query trả no hits; parent public quote khớp citation; public shared2048budget/dedup; reader/cross-tenant/unapproved reindex bị từ chối | Related API/review/visual52ca không lỗi; CI nhánh mới ghi riêng |
| API1/data/workflow/verify | API1 OpenAPI15paths/schema/check_repo đạt ngoài sandbox; không dependency/skill/lockfile mới; local full và evaluation đạt | Chưa review độc lập; CI được chạy trên draft PR |

Pilot đầu:119,390s/27logical API calls. Sau tái sử dụng kết nối trong operation:5,750s/cùng27calls/cùngcorpus, API reviewer simulation/SQLite/memory store, all assertions pass. Đây là một cặp dev, không kết luận p95 hoặc mức tăng tốc phổ quát. Summary local: artifacts/T-015/gemini-embedding/1798449069933502200-summary.json và1798449242324893800-summary.json. Không đưa vectors/raw nguồn/key lên GitHub.

Các ca chính: tests/unit/test_gemini_embedding.py, test_approved_chunking.py, test_index_validation.py; tests/integration/test_token_index.py và test_approved_index_integrity.py. Byte-count fixture chỉ kiểm thuật toán, không gọi là tokenizer Gemini. Integration mock dùng FeatureHash768làm vector fixture, không gọi là chất lượng embedding thật. Real harness mới gọi Gemini.

## Kiểm chứng cuối và tự review

- `.venv/Scripts/python.exe -m unittest discover -s tests -q`:364ca trong254,809s,358đạt/6skip/0lỗi. Local log `artifacts/T-015/verification/backend.log`. Sau đó thêm shared public context budget/dedup và ba ca mới; không gọi full local cũ là đã bao phủ chúng.
- Final related unit/index/review/visual:52ca trong32,085s,48đạt/4skip/0lỗi; `artifacts/T-015/verification/final-targeted.log`. Bốn skip thuộc các ca provider cần môi trường riêng, không coi là đã chạy provider thật.
- Real Gemini harness cuối adapter:1ca đạt,28logicalcalls/6,782s,768chiều; `artifacts/T-015/gemini-embedding/1798451226087002100-summary.json`. Có metadata version2/input8192; không key/rawtext/vector trong report. Đây là fake corpus/SQLite/memory store/API reviewer simulation, không là enterprise quality benchmark. Ba ca cuối chạy mock, không phát sinh thêm egress.
- `python -m app.evaluation.run`:exit0; exact-source-set lexical/dense/hybrid0,9 vàgraph1,0, negative abstention1,0 ở cả4mode. Ca graph cần nhiều nguồn vẫn không đủ ở ba mode thường; baseline cũ, không sửa để làm đẹp số. Local `artifacts/T-015/verification/evaluation.json`.
- Ruff/Black trên file thay đổi đạt; export canonical/chunk/Documents OpenAPI và scripts.check_repo đạt. API1 vẫn15paths. Plan check18task hợp lệ, plan next gợi ý T-013 upstream vẫn mở. Framework check ngoài sandbox đạt20skill hash; không phải test ứng dụng.
- CI PostgreSQL bổ sung6ca TokenIndex với restricted API/worker role trên documents_test; mock REST nên không gửi dữ liệu ra ngoài CI. Fault injection trigger riêngSQLite được full suiteSQLite kiểm.

Tự review diff/security đã xét egress/secret/host cố định/no redirects, approval/policy/lease trước inference/activation, scoped cache/model mismatch, fresh ACL sau query, stale citation và giữ active cũ. Metadata version pin là phiên bản provider công bố, không chứng minh trọng số dịch vụ bất biến. Constructor/injected infrastructure là công tắc trusted dev; không có global `.env` rollout. Reindex không nhận URL/model tùy ý từ client. Không giữ transaction mở trong inference. Sanitized errors không xuất khóa hoặc nguồn; report/raw logs giữ local.

Chưa bật production, chưa dataset/ngưỡng Q-032/T-018, independent reviewer hoặc migration thật. Unknown/unlabeled FAQ/legal dùng structure/heading đã có hoặc recursive fallback; không claim classifier/semantic model mới. Những phần stage retry/cancel/quota theo page/region T-016, retention T-017, corpus/model-quality T-018 và upstream T-014 vẫn mở. Không đánh dấu hoàn tất Master từ task này.

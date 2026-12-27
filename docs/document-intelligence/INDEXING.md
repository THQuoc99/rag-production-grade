# Indexing, activation và state machine

## Mã hiện có

jobs+doc_versions cùng transaction sau quarantine là dispatch bền vững, SQL queue có lease/retry và fencing. Một job revision hiện có state queued/running/ready/failed/superseded, operation index/purge. Lỗi định dạng không retry, lỗi tạm tối đa3attempts. Xóa chặn ngay, purge nguồn/cache/canonical/file riêng. Vị trí/chunks/cache/bản ready commit nguyên tử, bản cũ còn hiệu lực vẫn dùng trong lúc bản mới lỗi.

PostgreSQL pgvector và terms trong cùng DB, không thêm Qdrant hoặc Elasticsearch trùng. Chưa có sparseBM25/sparsevectorindex, lexical terms baseline không được gọi BM25. Version lịch [from,to) tách publications theo revision/site, no-public-fallback, citation kiểm quyền lại.

## State machine đích

```mermaid
stateDiagram-v2
 [*] --> Queued
 Queued --> Extracting
 Extracting --> QualityChecking
 QualityChecking --> WaitingForReview
 QualityChecking --> Approved: policy cho phép auto
 WaitingForReview --> Approved: reviewer + revision match
 WaitingForReview --> Rejected
 Approved --> Indexing
 Indexing --> Ready: atomic activation
 Indexing --> Failed
 Extracting --> Failed
 Queued --> Cancelled
 Ready --> Suspended
 Suspended --> WaitingForReview: content revision mới
 Ready --> Deleted
```

Đây là state machine DI theo Master23, các state Review/Cancelled/Suspended chưa được implement trong baseline. Processing/review/availability phải tách độc lập ở DI-05/07, không suy ready từ UI hoặc mapping placeholder.

## Migration/gates

Canonical T-008 snapshot cùng transaction promote native baseline, không sửa pointer active của legacy để tránh thay hành vi trước khi review contracts hoàn tất. DI approved-index sẽ dùng content-revision authoritative pointer áp dụng cả dense/sparse/source-open. Chỉ activate sau kiểm đủ count/vector/rights/revision/quality, lỗi giữ bản active hợp lệ và dọn staging theo retention.

Không coi đã hoàn tất partial retry, checkpoints/page task, cancel/resume, quota/backpressure. Các ca crash, duplicate delivery, lost lease hiện có là cơ sở cần mở rộng. Xem plan.

# Rà soát nội dung và chỉ mục được duyệt

Áp dụng Documents2.0 cho tenant đã được owner chuyển sang review. API1.0 giữ nguyên. Không gian và quyền tài liệu thuộc Quản trị IT doanh nghiệp; không thêm mục này vào Quản trị vận hành.

## Vào màn hình

Đăng nhập Quản trị IT → Tài liệu → chọn tài liệu → Phiên bản → **Rà soát nội dung**. Tiến trình ở trạng thái **Chờ rà soát** cũng có liên kết mở màn hình. Đường dẫn /it/review/{document_id}/{file_version}.

Ba vùng: nguồn/bản máy, hiệu chỉnh, cảnh báo/phê duyệt. TXT/MD đọc byte gốc theo encoding và hiện dòng của khối đang chọn, HTML được hiển thị như chữ. PDF/DOCX hiện tải bản gốc để đối chiếu; viewer trực quan/region overlay còn thuộc T-012/T-013, chưa được chứng minh trong checkpoint này. Bản máy nằm trong mục mở rộng và không bị ghi đè.

Lưu tạo content revision mới; không tăng file version. Có thể bỏ khối không liên quan, khôi phục rõ ràng hoặc đổi thứ tự đọc. Bỏ khối vẫn giữ correction; reset mới bỏ correction. Không cho bỏ toàn bộ nội dung hoặc vượt tổng giới hạn ký tự của reader. Cảnh báo phải được đối chiếu với bản gốc và có lý do; lỗi ERROR/CRITICAL không thể bị tick bỏ. Duyệt yêu cầu xác nhận riêng. Public publication vẫn là thao tác riêng, chỉ pin đúng bản đã duyệt đang active.

## Contract

Base /v1/documents/{doc}/versions/{rev}:

| Method / path | Kết quả |
|---|---|
| GET /review?cursor=0&limit=10 | Content revision, policy token/layers, issues, block order/page, indexing/review/availability axes |
| PATCH /review | expected_revision, changes, optional order, reason → correction mới/OCC |
| POST /review/resolve | expected_revision, issue_ids, reason → đối chiếu có audit |
| POST /review/approve | expected_revision, policy_token, confirmed:true, reason → immutable approval + durable event |
| POST /review/reject | expected_revision, reason; bản đang được duyệt bị từ chối sẽ suspend tài liệu |
| POST /review/suspend | expected_revision, reason, suspended:boolean → chặn/cho phép toàn tài liệu |
| POST /review/retry | expected_revision, reason → retry index failed/cancelled, cần approval/policy còn hợp lệ |
| GET /review/history | Cursor/limit, audit actor/reason/contentrevision/time |

Mọi correction/resolve/approve/reject/suspend/retry yêu cầu Idempotency-Key và CSRF. Replay vẫn kiểm quyền hiện tại, cùng key khác nội dung trả409. OCC/policy cũ trả409. Không nhận client supplied source refs, qualityscore, resolvedstatus hoặc approver. Request review có giới hạn7MiB; search và request nhỏ vẫn4096byte. Mỗi khối/tổng ký tự và danh sách có bound riêng.

GET/PUT /v1/review-policies/{scope}/{scope_id}. Cấp organization/workspace/type cần quyền IT quản trị truy cập; KB/document cần manage đúng phạm vi. Workspace hiện là default, không tạo vai trò mới. PUT dùng expected_version/mode/mandatory/reason, ghi history append-only. Scope thấp không hạ mandatory scope cao. Thay policy làm approval/pointer/token cũ không còn dùng cho retrieval/citation cho tới khi được duyệt lại. Chưa có evidence quality đầy đủ thì mode automatic vẫn yêu cầu người đối chiếu, không tạo điểm tự tin giả.

## Lưu và xử lý

review_revisions giữ delta/source fingerprint/order/resolutions; machine canonical/source_units giữ nguyên. Approval khóa content revision + payload hash + policy token. SQL review_events có lease/retry/fence, extraction nhả lease khi chờ người. Approved source/chunk có contentrevision/modelprofile riêng và FK tới approval. Active pointer chuyển atomically sau khi đủ vectors/count/nguồn và lease còn hợp lệ. Failure giữ pointer cũ, retry không parse lại tệp gốc. Worker không được INSERT human approval.

Các phiên bản/màn hình listing/jobs lấy ba trạng thái riêng; có thể đang sửa hoặc index lỗi mà bản cũ vẫn sẵn sàng. Suspend/delete/currentpolicy được kiểm khi search/citation. Public revision sửa xong cần xuất bản lại, token trích dẫn cũ không đọc nội dung mới.

## Migration và rollback

Owner chỉ chạy ở môi trường được phép, đã backup và kiểm inventory:

```powershell
$env:DOCUMENTS_DATABASE = "<DSN Documents staging đã kiểm>"
.\.venv\Scripts\python.exe -m app.db.review --tenant "<tenant staging>"
```

Đây là hướng dẫn, không phải lệnh đã chạy trên DB thật. Migration cộng15bảng và cột review_suspended, không rebuild PK/CHECK cũ, không tự approve/backfill legacy. Tenant chưa enroll giữ luồng cũ trong chuyển đổi; tenant đã enroll không có API tắt gate. Phiên bản legacy chưa có review state sẽ bị ẩn khỏi retrieval strict; cần inventory/backfill có review trước rollout thật T-017.

Rollback chỉ tới build hiểu review schema: dừng phát việc, backup SQL/S3, giữ approval/audit/source/index pointer. Không DROP bảng, bỏ enrollment hoặc dùng worker cũ đọc queue đang chờ review. Không tự dùng legacy unapproved index để “khôi phục” kết quả tìm kiếm. Chưa rehearsal rollback dữ liệu thật; vẫn là gate T-017/T-018.

## Bằng chứng và giới hạn

[Verification T-011](../artifacts/T-011/api.documents.review/verification.md), tests.integration.test_review, scripts.check_review (PostgreSQL/HTTPS/MinIO), scripts.check_review_ui và browser helper (Edge hiện có, không cài test toolchain). Bằng chứng UI dùng fixture giả/SQLite/memory store; PG/S3 là lượt riêng. Không suy ra OCR/VLM accuracy, tải doanh nghiệp, screen reader/axe hoặc production readiness. Chưa rollout tenant thật hoặc có review độc lập.

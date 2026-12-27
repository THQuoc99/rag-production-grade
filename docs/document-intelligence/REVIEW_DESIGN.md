# T-011 · Thiết kế triển khai review và active index

Đây là thiết kế đã triển khai và kiểm ở checkpoint T-011 cho tenant staging đã enroll. Xem [API/rollout](../review-api.md) và [bằng chứng](../../artifacts/T-011/api.documents.review/verification.md). Những phần autoapproval theo accuracy, visualviewer, toàn bộ orchestration/production vẫn ở T-012–T-018, không suy từ thiết kế là đã đạt. Giữ API1/năm vai trò, SQLqueue/ObjectStore/Next hiện có.

## Bất biến và khóa dữ liệu

- File version khác content revision. Khóa nội dung là tenant/KB/document/fileversion/contentrevision. Approval tham chiếu đúng contentrevision, machinefingerprint và policyversion.
- Machinecanonical/source_units cũ bất biến. Correction, approved content, audit/history và approval là lớp riêng; không UPDATE machine text khi người dùng sửa.
- Chunks được index từ approved content, citation vừa chỉ original source refs vừa nêu approved content revision. Không giả source text đã sửa là extraction máy hoặc quote byte gốc.
- Active pointer có cùng fileversion/contentrevision/modelprofile cho dense/sparse; không activate nếu suspended/deleted/policy stale/approval stale hoặc còn blocking issues.
- Edit sau approval tạo contentrevision mới. Old approved có thể vẫn active khi draft mới pending; suspend chặn ngay cả citation đã phát.

## Schema cộng thêm trong cùng DB

Dự kiến review_revisions, review_heads, review_approvals, review_audit, review_policies và review_tasks/outbox. Chỉ tạo bảng thực sự dùng trong implementation, không dựng trước entity rỗng.

Index staging/approvedsources cần keys có contentrevision. PK legacy doc_chunks/source_units chỉ có fileversion, nên không rebuild chúng hoặc ghi đè source cũ để né khóa. Thêm tập index/source versioned với active pointer và adapter dùng lại scoring/authorization/embedding cache; đây là migration cùng DB, không thêm database hoặc search service mới. Public citation token mới phải tham chiếu đúng chunkset mới, không ép FK cũ trỏ sang source khác.

Owner migration thử/cộng thêm, không backfill tự phê duyệt. Bật strict review trên tenant thử rõ ràng. Tenant legacy chưa chuyển giữ đường hiện tại trong migration; rollout DI production chỉ khi strict gates đã bật và kiểm. Tenant enable không phải cờ user có thể tắt để bypass mandatory. Trước chuyển dữ liệu thật cần inventory/backfill/review/rollback và quyền riêng, chưa làm trong task.

PostgreSQL: IT API có RLS đúngtenant/KB, worker không có quyền INSERT approval người dùng. Revisions/approvals/audit append-only, active index phải FK/check approval hợp lệ. Unauthorized/crossTenant/stale/deliveredtwice không có side effect.

## SQL workflow và giao dịch

Extraction giữ original và machine snapshot trước review, chưa embedding/index. Workflow giữ3statusaxes của Master23, không nới CHECK legacy bằng rebuildSQLite. Queue payload/job display phải lấy workflow state thật. Worker claim không lấy việc đang chờ human; release lease và không giữ model khi chờ.

Save dùng expected_content_revision/OCC, nội dung sửa được validate và audit trong một transaction. Không cho client gửi PASS/qualityscore/resolvedstate tùy ý. Revalidation dùng server quality và source evidence; human resolve/markirrelevant cần reason/audit. Approve chỉ khi allblockingresolved/sourcevalid/revisionmatch/policymatch. Cùng transaction tạo immutableapproval và durableindexevent. Event claim/retry/activation fenced và idempotent, không parse lại original chỉ vì correction.

Index failure giữ oldactive; staging có thể retry theo retention. Deletion/supersede/cancel/suspend được kiểm trong cùng transaction activation, không để job cũ phục sinh dữ liệu. Query/citation recheck currentpermissions/pointer/suspend, không dựa index ACL snapshot.

## Policy và autoapproval

Hierarchy theo Master16; map vào tenant/defaultworkspace/KB hiện có, không thêm role hoặc dịch vụ workspace mới. Workspace mặc định cần được mô tả trong API/config khi persistence thực hiện. Category/sampling cần business policy/benchmark, không suy legal/finance từ tên file.

Default smart_review. Chưa có evidence/hiệu chuẩn thì needs_review, không tạo sốconfidence giả. Có thể bổ sung deterministic original-text comparison cho TXT/MD và các evidence khác đã đo; chỉ khi server chứng minh các phép kiểm đạt và policy cho phép mới autoapprove. VLM self confidence không đủ. Policy cấp dưới không hạ mandatory của ancestor; đổi policy invalidates hoặc bắt revalidate trước approval/index.

## API/UI và nghiệm thu

Tái dùng path/version/session/CSRF/error convention; thêm review GET/issues/history, save correction, resolve/reject/approve/suspend và policy theo quyền IT. Idempotency và OCC cho thao tác ghi. Publication cho khách vẫn độc lập.

UI3vùng: outline/issues, original viewer, contenteditor/quality/actions. Hiển thị machine/corrected/approved khác nhau, state serverthật; không tạo nút retry OCR/VLM khi chưa có engine. Native/plaintext viewer trước, các viewer PDF/image đầy đủ nối T-013. Browser4width/keyboard/loading/error/permission và ảnh trước/sau phải có.

Test trước code: upload→waitingreview/no retrieval, machineimmutable, save2reviewer409, oldapprovalstale409, allblocking/missing source cấmapprove, mandatoryancestor khôngbypass, approve→durableevent→workerindex→search/cite, crash/re-delivery/revoke/suspend/delete race, oldactivekeepsnewfailed, crossTenant/API1 và PostgreSQL restricted roles. Không gọi đây là hoàn tất cho đến khi gate và UI có code thật cùng bằng chứng.

# T-011 · Review workflow checkpoint · 25/12/2026

Kết quả kỹ thuật cho tenant thử đã enroll: extraction giữ machine/original, chờ review trước embedding; correction/approval/audit riêng; chỉ mục và retrieval/citation dùng approved content revision. **Q-024 toàn bộ Master vẫn active**, chưa production-ready hoặc nghiệm thu độc lập.

## Thay đổi

- Migration cộng15bảng review và cột review_suspended trong Documents DB hiện có. Không rebuild legacy PK/CHECK, không tự backfill/approve dữ liệu cũ; owner enable tenant rõ ràng. API1 không đổi schema.
- Immutable machine và delta revisions; save/OCC/reset/order/markirrelevant/resolve/approve/reject/suspend/resume/retry/history, CSRF/RBAC/idempotency, policy hierarchy/token/history. Lỗi nguồn không được human-dismiss. Tổng ký tự dùng cùng MAX_TEXT của reader.
- Durable approval event có lease/heartbeat/fence; không giữ worker lúc đợi người, không parse lại original khi sửa. Atomic active pointer sau validation; index lỗi giữ bản cũ; retry có audit. Bản sửa đã bỏ khỏi phục vụ vẫn giữ text cho đến explicit reset.
- Search/citation nội bộ dùng active approved set + current policy/permission/suspend. Public publication pin đúng contentrevision/token, sửa xong cần xuất bản lại, token cũ không tự chuyển sang nội dung mới.
- Listing/version/jobs phản ánh processing/review/availability riêng. Bộ lọc trạng thái review quét theo cursor có giới hạn, không báo ready chỉ vì đã có object_key.
- Next UI cùng design system/năm vai trò: IT → Tài liệu → Phiên bản → Rà soát nội dung. Nguồn TXT/MD theo dòng, chỉnh sửa, cảnh báo/phê duyệt, policy tài liệu, audit history và retry. Quyền IT không chuyển sang Quản trị vận hành.

## Lệnh và kết quả thực

| Kiểm | Kết quả / artifact |
|---|---|
| python -m unittest discover -s tests -v | 121ca,120pass/1skip thiếu DSN API1,53.412s; full-suite.log |
| scripts.check_review | HTTPS verified CA + PostgreSQL/MinIO thực, documents_api/documents_worker restricted;15ca HTTP/worker PostgreSQL pass và4nhóm check; postgres-check.json/postgres-tests.log/postgres.log |
| scripts.check_review_ui | Production build live; Edge thật: sửa → đối chiếu đủ2cảnh báo → approve → worker → activecontent3, history, keyboard Tab, không uncaught runtimeexception; browser-check.json/ui-run.log/web-build.log |
| Responsive browser | 320/768/1024/1440 không horizontal overflow; review-*.png; đã mở và xem ảnh1440 |
| TypeScript | tsc --noEmit đạt sau các thay đổi cuối (filter/serialization/format) |
| Node tests | 9/9 testweb có sẵn đạt; cảnh báo Experimental Transform Types/MODULE_TYPELESS có sẵn |
| API1 compatibility | create_app().openapi() bằng docs/openapi.json,15paths; openapi-api1.json. main/bootstrap/requirements/package-lock không đổi theo SHA baseline |
| Static/repo | ruff --select F đạt, black đã format file thay đổi, scripts.check_repo đạt54lessons/links/auth/API; vibe check20skillhash/khung và plan check18task đạt |
| Baseline eval | python -m app.evaluation.run exit0,10câu/4mode; không gọi configured provider. Không phải OCR/VLM hoặc benchmark doanh nghiệp |

15ca review gồm waiting/noembedding, correctedapprovedsearch/machineimmutable, explicitreview/OCC, idempotency/quyền/tenant, missing source, mandatory inheritance, policy invalidate/citation, suspend/resume, publicationpinning, listing/filter/preview, requestlimit, failurekeepsold/retry, stalelease, delete/purge và irrelevant/reset.

UIbrowser dùng SQLite/memory ObjectStore giả; PG/S3 kiểm ở lượt riêng. Browser core pass trước bổ sung filteroption/serialization giữ correction; sau đó TypeScript và backend/PG kiểm tương ứng, không tuyên bố screenshot là kiểm mọi nhánh UI. Chưa NVDA/axe/full keyboard flow/real file corpus.

## Đỏ, lỗi phát hiện và sửa

Đầu triển khai job cũ ready và tạo vector trước review; test waiting và event-resume ban đầu đỏ. Sau tách capture/event/index gate cùng ca xanh. PostgreSQL phát hiện JOIN USING có tên cột nhập nhằng mà SQLite cho phép; chuyển explicit aliases và kiểm lại thật. Fixture native ban đầu dùng owner làm worker bị rolecheck chặn; sửa fixture dùng restricted worker, không nới quyền để xanh. Một lượt PG test đếm toàn DB thay vì tenant; sửa query test đúng isolation.

Browser fixture ban đầu chỉ tick1/2cảnh báo nên approve bị khóa đúng; sửa test chọn đủ cảnh báo, không bỏ gate ứng dụng. Venv thiếu websocket nhưng Python hệ thống đã có1.9.0: tách browser subprocess chạy Python hiện có, không cài dependency. Các lỗi thử đã được sửa và có lượt exit0 cuối. Không suy PowerShell NativeCommandError từ Docker stderr là lỗi test; artifact dùng subprocess returncode thật.

## Tự code/security review và giới hạn

Tự rà soát, chưa người review độc lập/CI từ xa. SQL values parameterized; dynamic table names chỉ allow-list; không nhận client quality/source/actor, không dùng raw HTML. Worker không được INSERT humanapproval trong schema; API app chỉ quản lý đúng tenant/KB. Activation recheck nguồn/policy/deleted/suspend/lease và full count; job waiting không reclaim vòng lặp. Delete purge content, audit giữ theo policy cần chốt retention ở T-017.

Chỉ tenant staging đã enable mới đi strict path. Tenant legacy giữ đường cũ trong chuyển đổi; không công bố toàn hệ thống production đã chặn unapproved. Rollout inventory/backfill/rollback/sandbox/AV/load/retention và review độc lập ở T-017/T-018. Không migrate dữ liệu thật, không commit/push/deploy/shutdown. Harness dừng server/container thử, giữ các volume S3 giả; không xóa dữ liệu ngoài phạm vi.

Auto mode chưa tự duyệt khi các phép kiểm accuracy chưa có bằng chứng; mọi tài liệu kiểm ở đây cần human review. Chưa OCR/VLM/layout/token-aware chunking mới; vẫn FeatureHash/legacy splitter cho approved set, sẽ thay theo T-013–T-016. PDF/DOCX viewer trực quan/overlay còn T-012/T-013; hiện tải original, không giả viewer hoặc bbox.

Q-026 chỉ là đề xuất runtime được khóa tại ADR-008; pip dry-run và static wheel/model packaging inspection không cài/import engine. Chưa benchmark OCR thật. API1 riêng và các quyết định cũ giữ nguyên.

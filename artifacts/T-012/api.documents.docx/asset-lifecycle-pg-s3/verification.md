# T-012 · Lifecycle original/derived assets · 26/12/2026

## Kết quả hiện hành

Full suite sau lần sửa cuối: **198 test, 197 đạt/1 skip**, 70.902 giây, Python exit 0; [full-suite-asset-lifecycle-20261226.log](../full-suite-asset-lifecycle-20261226.log). Skip cần disposable Documents PostgreSQL DSNs. Lượt này có sửa worker nên đã chạy lại toàn bộ, không dùng baseline 192 test để thay bằng chứng mới.

`python -m scripts.check_docx_pg` bằng `.venv\Scripts\python.exe`, `TEST_OPENSSL=D:\APP\GIT\Git\usr\bin\openssl.exe` và image env pin Q-028 đạt **13 nhóm kiểm**, gồm 3 nhóm nền, 9 nhóm HTTPS/DOCX/DOC/assets và một nhóm **29 test hồi quy PostgreSQL, 0 skip** (88.631 giây). [postgres-check.json](postgres-check.json), [postgres-tests.log](postgres-tests.log), [log runner](../pg-s3-asset-lifecycle-run.log). Không cộng số nhóm với số test thành tổng test.

## Lỗi, sửa và contract

- `_purge` cũ duyệt mọi version nhưng lấy derived assets theo revision của job; metadata SQL bị cascade xóa trong khi derived object của revision cũ còn trên storage. Worker nay lấy mọi asset theo tenant/KB/document, kiểm profile toàn manifest trước side effects, rồi xóa objects và cuối cùng xóa SQL dưới fence.
- Nếu storage lỗi sau một phần đã xóa, SQL manifest còn nguyên để retry. Mọi request xóa đều có renew trước đó; test mất lease ngay trong callback quarantine tái hiện việc original vẫn bị xóa, đã thêm renew riêng cho original.
- Sweeper nhận `.doc` trong mẫu key nội bộ đã có, vẫn giữ grace period 24 giờ, namespace/pattern, referenced/live/fresh/unrelated keys. Public DOC upload không được bật.

[asset-lifecycle-red.log](../asset-lifecycle-red.log) ghi 4 ca RED trước sửa; [asset-lifecycle-green.log](../asset-lifecycle-green.log) là lượt targeted 20 ca sau sửa ban đầu. [asset-lease-loss-red.log](../asset-lease-loss-red.log) / [asset-lease-loss-green.log](../asset-lease-loss-green.log) giữ ca mất lease giữa hai lần xóa. Full suite và 29 test PG sau cùng chứa cả 6 contract lifecycle: hai revision, storage retry/new worker instance, stale owner, lease mất giữa requests, profile mismatch trước xóa và sweep giữ live/fresh/unrelated.

Các contract nhanh dùng parser stub trên DOCX giả để kiểm storage/queue. Ca trực tiếp dùng converter pin thật sinh DOC giả và staging nội bộ cô lập, qua HTTPS→restricted PG worker→S3, không thay bằng stub.

## Ca trực tiếp trên PostgreSQL/S3

[https-assets.json](https-assets.json) ghi request path/status và phạm vi kiểm, không ghi cookie/CSRF/credential:

1. Hai revision DOC thật từ fixture converter có 2 original + 2 derived objects, nguồn/hash đúng. Revision cũ đã approved/indexed, revision mới đang review.
2. DELETE tạo tombstone: original/derived của cả hai revision và citation cũ trả 404 ngay, nội dung không còn trong search trước physical purge.
3. Tiêm `ProviderError` ở lần xóa thứ hai sau một lần xóa S3 thật thành công. S3 còn 3/4 objects, job queued, SQL còn 2 version + 2 asset manifest. Worker instance mới retry idempotently, xóa hết 4 objects và SQL liên quan; DOCX khác vẫn tải đúng byte.
4. Sweep xóa orphan DOC cũ có key generated trong originals/quarantine, giữ key ngoài mẫu và tài liệu khác. Các ca MinIO recreate, permission/unsigned denied của lượt trước được chạy lại.

Failure là provider exception được tiêm ở boundary, không phải chứng minh server crash/OOM/mất điện. Fresh worker instance không được gọi là process restart. Renewal trước request không hủy được request storage đang bay; immutable generated keys và tombstone vẫn là bất biến. T-017 còn executor boundary, crash/backup/restore/secure erase/retention đầy đủ.

## Review và môi trường

Tự code/security review: toàn manifest có scope, profile validation trước delete, từng lease boundary, retry giữ SQL, cascade cuối cùng, generated-key/grace protection và API tombstone. Không có reviewer độc lập. Không migration, dependency, skill, image pin, reader profile hoặc API schema thay đổi. API1 vẫn 15 paths; public DOC vẫn 415. [SHA nguồn hiện hành](source-current.json) chỉ là checkpoint, không phải Git diff.

Project cuối `txt-79c05c059a35` và lượt đầu `txt-e6468cb66884` đã được harness dọn container/network, giữ test volume. Docker daemon tiếp tục chạy, hai container Exited có từ trước không bị chạm. Lượt đầu 28 PG test giữ ở [postgres-check-initial.json](postgres-check-initial.json) / [postgres-tests-initial.log](postgres-tests-initial.log), trước lần sửa fence giữa quarantine/original; không dùng làm kết quả cuối. Chỉ synthetic data, không production hoặc tài liệu thật. T-012/Master vẫn PARTIAL; Q-026/Q-027 còn mở.

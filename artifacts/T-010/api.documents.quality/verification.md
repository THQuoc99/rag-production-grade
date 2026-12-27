# T-010 · Quality reports và review policy rules

25/12/2026 · Q-024 · api.documents.quality. Đây là checkpoint của mục tiêu **toàn bộ Master**, không phải đã hoàn tất xử lý tài liệu hoặc production-ready. Q-025 đã chốt xử lý tại máy hiện tại, không AI ngoài. T-011 còn phải enforce approval/index gate và UI review.

## Kết quả

GET /v1/documents/{doc}/versions/{rev}/quality-report?cursor=0&limit=50 đọc canonical/source_units thật, cùng quyền IT/tenant/KB. Contract Pydantic, phân trang tối đa100issue/lượt, cursor30000. Snapshot identity/SHA được kiểm; mismatch503 không lộ source. Missing source critical, nguồn/NFC/LF/Unicode/duplicate/number/table/visual/atomic-block có evidence và action. Không sửa source/machine/index khi GET.

Issue có version/contentfingerprint/block/source/id ổn định, severity/evidence/action/retry/resolution. Source consistency không được suy thành original coverage/accuracy. Các phép kiểm chưa có dữ liệu đối chứng được ghi unverified_checks, không có score hoặc autoapproval giả.

Policy resolver organization→workspace→KB→type→document: mandatory từ mọi cấp không bị override. Automatic cũng không bỏ qua unverified hoặc blocking issue. Đây là quyết định rules, **chưa ghi approval record và chưa gate retrieval**; phần đó là T-011. Các policy chưa có persistence/UI ở T-010.

## Bằng chứng

- Ca HTTP trước triển khai: upload/worker thành công, GET quality-report trả404 Not Found thay vì200. Sau triển khai cùng ca đạt.
- Ca contract trước guard: PASS với unverified_checks/unresolved warning không bị từ chối (test đỏ ValidationError not raised). Đã thêm validator, cùng ca xanh.
- python -m unittest tests.unit.test_quality tests.integration.test_quality -v: **9/9đạt**. Có243tổ hợp modes ở5scope và overrideboolean mandatory; Unicode/numeric/duplicate/source, snapshot immutability, SHA mismatch, reader403/crossTenant404/revoke403/unknownquery422/pagination.
- python -m unittest discover -s tests -v: **106ca105đạt1skip** trong43.601s, skip PostgreSQL DSN API1 đã có. [Log](full-suite.log).
- TEST_OPENSSL=executable đã có, python -m scripts.check_quality: **HTTPS thật đạt**, upload→worker→quality→original bytes/hash, IT200/reader403/anonymous401. [Request/response đã che credential](https-smoke.json). SQLite/temp và memory ObjectStore, không gọi đó là PG/S3 hoặc model thật.
- PostgreSQL/MinIO restricted roles: python -m scripts.check_quality_pg exit0, **16/16nhóm**. [Completion artifact](postgres-check.json), [log](postgres.log). Quality của cả4format kiểm source/revision/no fake score; reader403/crossTenant404. Bao gồm regression originals/reuse/publication/revoke/MinIOrecreate. Containers/server/cert thử đã dọn; test volume giữ theo harness.
- Black line105/RuffF cho file thay đổi đạt; không sửa format toàn repo. Không đổi dependency, model, skill-lock hoặc web lock.
- Khung và plan kiểm riêng, không thay kiểm ứng dụng. vibe verify chưa nối lệnh (giới hạn có sẵn), không tự bỏ gate.
- Chưa chạy UI cho T-010 vì chưa thay UI; UI review thuộc T-011. Không có benchmark OCR/production/independent review.

## Tự review code/security

Đã đọc toàn bộ quality.py/document_quality.py/route/wiring/tests và nơi gọi. Router dùng original() để kiểm currentIT/tenant/KB trước SQL; sourcequery luôn đủ4scope; GET không transactionghi. Loader chặn canonicalinvalid/identity/SHA mismatch; payload không trảobject_key, error không trảprivate text. Source refs từ immutablecanonical, không tạo bbox. Không có network/model/URL fetch/lograwcontent. Policy mandatory/failed/unmeasured không autoapprove, PASS không hợp lệ bịschema chặn.

API1/worker/parser/index không thay. Canonical/source_units khôngghi lại. Không thêm DB/service/queue hoặc quyền role mới; queries dùng quyền SELECT đã có. No destructive migration, commit, push, merge, deploy hoặc shutdown.

Đây là tác giả **tự rà**, chưa review độc lập/người review sâu. Gate nghiệm thu đầy đủ ở T-018, không tự ký thay người dùng. Source-before.json của goal giữ108hash, so thay đổi đúng phạm vi. Artifact này cùng task/backlog/status phải giữ rõ ranh giới giữa chất lượng đã đo và những phép kiểm còn thiếu.

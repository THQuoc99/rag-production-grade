# T-012 · Converter DOC local · Q-028 · 25/12/2026

**PARTIAL.** Người dùng đã duyệt tải/build đúng nhóm và triển khai/kiểm **dữ liệu giả trong sandbox**. Chưa được phép xử lý tài liệu thật hoặc production. T-012 và toàn Master vẫn chưa hoàn tất; OCR/công thức Q-026/Q-027 còn chờ.

## Đã thực hiện và bằng chứng

- `python -m scripts.research_doc_converter`: đọc registry, mô phỏng APT thật từ empty dpkg status với HTTPS/GPG bật.201binary/138source,147894972byte deb. Public CA bundle certifi hiện có mount read-only giải quyết lỗi TLS của image nghiên cứu, không tắt xác minh. Không cài candidate trong bước nghiên cứu.
- `python -m scripts.research_doc_packages` và `scripts.research_doc_notices`:138source notice/tracker records,0fetcherror sau fallback4copyright từ archive đúng size/SHA; không execute/install archive trong nghiên cứu. Distro có249dòng trên35source chưa clear callpath; đây không phải249lỗ hổng chắc chắn áp dụng. [ADR-011](../../../docs/decisions/ADR-011-doc-converter.md).
- `python -m scripts.build_doc_converter`: sau Q-028 đã tải và kiểm **201/201archive size/SHA**, build RUN không mạng từ base digest cố định. Lock thật [packages.lock.json](../../../tools/doc_converter/packages.lock.json), SHA2568e6a62c8e080f9121d274824193a7ba1cfe4b48d990560b11cccd966d4434cd4. `../doc-converter-build/download-verified.json`, `build.log`, `installed-packages.json`, `build-result.json` ghi kết quả. Image có232package kể cả base; cả201version được duyệt khớp thực tế. Review tracker ban đầu chỉ group138source, chưa full image/base clearance.
- Image dùng kiểm cuối: `sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b`. Bridge được COPY vào image, kiểm bằng entrypoint thực, không inject mã ứng dụng/host mount để giả chứng minh image. Buildresult pin Dockerfile/bridge/lock hash, tag chỉ giúp nhận diện; harness chạy imageID.
- Harness converter đạt 4 ca trực tiếp cộng parser child của ứng dụng: tạo DOC Word97 giả, chuyển DOC→DOCX, từ chối input không phải OLE và OLE hỏng. Parser trả 3 source, original_format=doc và provenance converted; derived_content_base64 được giải mã và size/SHA kiểm (5.401 byte, derived_content_verified=true). Xem check.json và lượt 26/12.
- Docker inspect kiểm networknone/read-only/nonroot65532/capdropALL/no-new-privileges/CPU1/memory512MiB/pids64/no hostbind/no ports; bridge kiểm UID65532/NoNewPrivs1/CapEff0 từ kernel thật. tmpfs112MiB/work+16MiB/tmp, không swap thêm. Container thử được rm sau kiểm; image/cache141MiB giữ lại để tái lập, không xóa volume/dữ liệu khác.

Lượt đo 26/12: DOC 10.240 byte → DOCX 5.401 byte; converter 1,871 giây, host 3,094 giây gồm Docker start/inspect, cgroup peak 95.866.880 byte (~91,4 MiB). Parser child tổng 3,063 giây. Một fixture/mẫu, không phải benchmark corpus hoặc SLO. Không chạy OCR/VLM/GPU.

## Lỗi thật phát hiện và kiểm hồi quy

DOCX do LibreOffice xuất không cần numbering part nếu không có list. Reader gọi property `numbering_part` của python-docx, property thử tạo phần thiếu và phát NotImplementedError, bị bọc invalid_docx. Đã lưu `numbering-red.log`, thêm unit tái hiện trước sửa; reader nay chỉ đọc relationship sẵn có, không tạo part.21unit DOCX đạt trong `numbering-green.log`. Không đổi output của tài liệu trước đây đã xử lý thành công; tài liệu thiếu part trước đây bị từ chối và chưa có snapshot/cache, nên giữ readerprofilev3, không ghi lại lịch sử.

- Full suite bằng .venv: 169 test, 168 đạt, 1 bỏ qua vì chưa cấu hình API1 PostgreSQL DSN; 64.271 giây. Bằng chứng: full-suite.log. Ba test mới dùng subprocess con, không Docker: echo, cap output và timeout/reap.
- scripts.check_docx_pg đạt ở checkpoint trước runner hardening; 19 nhóm regression PostgreSQL/HTTPS/S3 gồm permission, original/recreate, approved activation/search và anonymous SQL RLS. Ca này dùng parser mock, không thay integration test converter engine mới chỉ chạy trên SQLite/in-memory. Bằng chứng: ../api.documents.docx/postgres-check.json và ../api.documents.docx/postgres-tests.log; JSON 18 nhóm ở thư mục converter là lượt cũ.
- OpenAPI API1 giữ docs/openapi.json với 15 path; route tải original cũ còn nguyên và Documents thêm route tải asset được canonical khai báo. Ruff/Black đã được kiểm ở các file chạm trước đó; lượt này chỉ sửa tài liệu.

Build đầu có lỗi cú pháp Dockerfile và APT local archive khi dùng --no-download; đã sửa, giữ build-initial-syntax.log/build-local-archive-initial.log trong build folder. Build cuối giữ `--network none`; local file acquisition được cho phép, không mở tải mạng trong RUN hoặc nới pin nhóm.

## Kiểm tra repo và khung sau thay đổi

- Full suite .venv: 169/168/1 bỏ qua. scripts.check_repo đạt 54 lessons/local links, 15 API paths và authentication checks sau cập nhật tài liệu.
- tools/vibe.py check đạt kiểm bộ khung, 20/20 skill; intake/status vẫn ghi Q-026/Q-027 đang mở. Đây không phải kiểm ứng dụng.
- tools/plan.py check xác nhận 18 task hợp lệ về cấu trúc; next chọn T-012 đang làm. Check cấu trúc không xác nhận quyền/AC/bằng chứng.
- `docker ps -a` lọc `doc-convert-`/`doc-synthetic-` không còn container thử sót. Git không tồn tại ở project root; không có diff/status Git để báo.

## Checkpoint 26/12/2026

Mới nhất: [macro-policy](macro-policy/verification.md) có native Basic auto-trigger positive control qua ma trận 4 ca, loader thật NEVER không chạy; scope không phải DOC/VBA. Sửa `_inspect` kiểm CPU/tmpfs và mounts sau 15 subcase RED; 12 unit converter GREEN, parser child/entrypoint thật và linked regression đạt. App verifier đã đổi ở lượt này; image/bridge/dependency không đổi. Full backend 201 test, 200 pass/1 skip PostgreSQL DSN, 99.615s, Python exit 0; full-suite.log trong thư mục mới. Nhận xét “macro auto-trigger chưa chứng minh”/“chỉ harness” của checkpoint cũ bên dưới nay chỉ đúng với lượt cũ.

Checkpoint file-local trước: [policy/verification.md](policy/verification.md) kiểm DOC INCLUDETEXT với local canary và positive control update thật; loader NO_UPDATE giữ cached result, parser child/entrypoint pin trong sandbox mới giữ text/hash/cảnh báo. 9/9 unit converter đạt; chỉ thêm harness/docs, app/image không đổi, không chạy lại full/PG. Native Basic auto-trigger probe chưa đủ bằng chứng, DOC/VBA/HTTP/DDE/image còn mở. Các dòng “external link chưa kiểm” phía dưới là scope lịch sử trước ca file-local này.

Lifecycle mới nhất: [asset-lifecycle-pg-s3](../api.documents.docx/asset-lifecycle-pg-s3/verification.md) sửa và kiểm purge nhiều revision, partial storage delete/retry, lease giữa requests và orphan DOC. Full suite 198/197/1; 13 nhóm thực và 29 PG test/0 skip. Không đổi engine/image/schema hoặc mở public DOC; nhận xét “chưa purge/recovery” ở các lượt dưới chỉ là lịch sử trước ca provider-failure hiện hành, không phải crash/daemon recovery đầy đủ.

Mới hơn: [reader-v6-pg-s3](../api.documents.docx/reader-v6-pg-s3/verification.md) đã chạy converter thật qua restricted PostgreSQL worker và S3, HTTPS asset route, explicit review→approved search/citation, MinIO recreate và denied download. 6 ca mới + 23 test hồi quy PG (0 skip), 10 nhóm kiểm. DOC vẫn chỉ internal fixture và public upload 415. Các giới hạn SQLite/store-mock ở checkpoint bên dưới là lịch sử, không phải trạng thái mới nhất.

Sau checkpoint converter bên dưới, reader DOCX được nâng lên v6/OMML v2 để sửa phantom visibility và section inheritance/settings. Suite hiện hành toàn repo có 192 test, 191 đạt/1 skip PostgreSQL DSN trong 67.570 giây; gồm converter worker/password/timeout. Xem [bằng chứng native hiện hành](../api.documents.docx/verification.md) và [log cuối](../api.documents.docx/full-suite-sections-20261226.log). Các số 181 dưới đây là lượt lịch sử trước phantom; image/package pin không đổi.

Full suite hiện hành dùng .venv\Scripts\python.exe -m unittest discover -s tests -v: 181 test, 180 đạt, 1 bỏ qua API1 PostgreSQL DSN chưa cấu hình, 83.916 giây; log [full-suite-final-20261226.log](full-suite-final-20261226.log). Lượt ghi qua Tee-Object trước đó trả wrapper exit 1 dù unittest kết thúc `OK`; chạy lại với stdout/stderr chuyển thẳng vào file giữ Python exit 0 và cùng kết quả. Trước đó chạy scripts.check_doc_converter để tạo synthetic-original.doc; PowerShell đặt RAG_DOC_CONVERTER_IMAGE=sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b để bật test engine thật, rồi xóa biến khỏi shell sau lượt kiểm. Converter harness 4 case cơ bản + parser child + password fixture đạt; integration test qua worker/review capture. Timeout ép 0,75 giây trả converter_timeout; password DOC giả 9.216 byte trả converter_failed; cả hai integration test dùng `docker ps -a` xác nhận đúng tên container đã biến mất. Converter/review targeted 12/12. Ruff và Black đạt trên các file Python liên quan.

Hồi quy gồm parser-parent cleanup khi mất lease và bounded converter stdout: đọc theo luồng, cap 9 MiB trước khi giữ RAM, kill/reap khi vượt cap hoặc quá 32 giây, đóng stdin/stdout. Ba test subprocess con xác nhận roundtrip, overflow và timeout; không cần Docker. Đây mới là hardening bên trong runner, không giải quyết quyền Docker daemon.

## Còn phải hoàn thiện

Canonical original/derived, lưu byte/metadata, asset route có phân quyền, review capture/purge đã có; thêm synthetic real-engine test qua worker/review. API .doc vẫn từ chối; test tạo fixture qua DOCX upload giả rồi thay quarantined bytes trong SQLite fixture để chỉ exercise nhánh nội bộ, không mô phỏng public DOC upload. Timeout/cancel container khác, daemon failure/recovery, formula/layout fidelity rộng, visual, macro/external-link fixtures và real corpus còn mở.

UNO đã cấu hình NEVER_EXECUTE/NO_UPDATE/abort interaction; password protection có fixture synthetic từ engine, macro/external link và resource exhaustion/daemon failure recovery vẫn chưa kiểm đầy đủ. Runner gọi Docker CLI; chỉ lệnh harness và integration test synthetic được gọi opt-in với image env pin. Docker daemon là trust boundary mạnh theo Docker Engine security; không cấp daemon control cho web API và chưa bật DOC trong API. Cần executor boundary T-017, SBOM đủ 232 package/callpath patches và independent review/dataset/ngưỡng T-018 trước dữ liệu thật/production. Không commit/push/deploy/migrate dữ liệu thật/shutdown; không dùng Office XSL đang chờ Q-027.

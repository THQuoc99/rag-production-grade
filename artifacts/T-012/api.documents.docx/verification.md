# T-012 · Native DOCX đang triển khai · 25/12/2026

## Mới nhất · Purge/recovery nhiều revision

[Lifecycle hiện hành](asset-lifecycle-pg-s3/verification.md): đã sửa purge bỏ sót derived revision cũ, fence giữa quarantine/original và orphan DOC cleanup. Full suite sau sửa worker: **198 test, 197 đạt/1 skip**, 70.902 giây; PG/S3 riêng **13 nhóm, 29 PG test/0 skip**. Hai revision DOC qua engine thật/HTTPS/PG/S3, lỗi sau partial delete giữ manifest, worker instance mới retry xóa đủ 4 objects, tài liệu khác còn nguyên. Ca nhanh dùng parser stub được phân biệt với engine thật. Các checkpoint 192/23 test bên dưới là lịch sử.

## Mới nhất · Reader v6 trên HTTPS/PostgreSQL/S3

[Kiểm toàn stack](reader-v6-pg-s3/verification.md) đã đạt: 6 ca mới DOCX/DOC/asset qua HTTPS thật, role PostgreSQL hạn chế và S3 thật; 23 test hồi quy PostgreSQL, 0 skip; 10 nhóm kiểm tổng cộng. Converter sinh DOC giả, giữ original/derived hash/source riêng, chỉ index sau review, MinIO recreate giữ byte và quyền tải được kiểm. Lượt này không sửa app hoặc chạy lại full suite 192 test. Word rendering/broad corpus/OCR vẫn còn thiếu. Các mục dưới đây giữ scope bằng chứng tại thời điểm checkpoint.

## Hiện hành · 26/12/2026 · reader v6 và section header/footer

Reader v6 kế thừa đúng role/variant khi section thiếu reference, giữ origin và cờ enabled_by_settings; definition rỗng tường minh chặn kế thừa. First/even part bị tắt ở mọi section không phát text phục vụ. Cờ cấu hình không chứng minh part đã hiển thị trên trang thật. Không tạo settings part còn thiếu; duplicate/invalid section/reference/boolean bị từ chối. Giới hạn 3.000 section/reference mỗi part, 50.000 lượt reference khi dựng locator. Snapshot cũ đọc được qua optional fields, không backfill. [Quyết định và nguồn chuẩn](../../../docs/decisions/ADR-010-native-structure.md).

[sections-red.log](sections-red.log) xác nhận thiếu inherited section và text của variant bị tắt vẫn được trích trước sửa. [sections-green.log](sections-green.log): **46 test targeted đạt**, gồm 7 unit mới và luồng HTTP canonical/review/approve/search/citation với DOCX nhiều section. Hai assertion đầu lượt chưa xanh do test bỏ optional null của JSON HTTP; sửa kỳ vọng theo serializer hiện có, không đổi API serialization. Original giữ nguyên byte, citation giữ section refs kế thừa.

`.venv\Scripts\python.exe -m scripts.check_docx_sections` đạt; [sections-http.json](sections-http.json) ghi 10 request/response giả qua httpx ASGI, SQLite cô lập, store in-memory; không ghi cookie/login headers. Đây không chứng minh TCP/TLS, PostgreSQL/S3 hoặc Word rendering.

Full suite cuối: **192 test, 191 đạt/1 skip**, **67.570 giây**, Python exit 0; [full-suite-sections-20261226.log](full-suite-sections-20261226.log). Skip cần disposable PostgreSQL DSNs. Lượt này đặt đúng image pin Q-028 nên có converter worker/password/timeout giả. Ruff/Black đạt 10 file Python chạm trong lượt; exporter cập nhật canonical JSON Schema, check_repo đối chiếu runtime và giữ API1 15 paths. [SHA hiện hành](source-current-sections.json) không phải Git diff hoặc baseline.

Tự code/security review đã đọc loader/relationship, section resolver, source budget, optional schema, reader/cache version, diagnostics, HTTP/citation và harness. Chưa có review độc lập; T-012/Master vẫn PARTIAL vì ảnh/OCR, broad fidelity, executor T-017, macro/external-link/recovery edges và corpus. Q-026/Q-027 còn mở; không đổi dependency/skill/lockfile hoặc dữ liệu thật. Các checkpoint bên dưới là lịch sử.

## Hiện hành · 26/12/2026 · reader v5 và visibility của phantom

Ca RED chứng minh `m:show="0"` vẫn đưa `phantom(999HiddenValue)` vào nguồn máy; [phantom-red.log](phantom-red.log). Bộ chiếu mới phát đúng nội dung hiển thị, bỏ text phantom bị ẩn; công thức hoàn toàn ẩn không tạo block/provenance. Ca biên Word run nằm trong math phát hiện walker ngoài đọc lại text ẩn, đã sửa subtree ownership. Không bỏ giới hạn với nhánh ẩn: toàn cây kiểm 10.000 node/64 depth, output kiểm 64 KiB khi emit; boolean không hợp lệ từ chối. Duyệt theo iterator, không tạo danh sách mọi sibling chỉ để đi sâu.

Reader `documents-docx-structure-v5/docx1.2.0`, projection `omml-linear-v2`; canonical vẫn nhận profile v1 để đọc snapshot cũ, không reparse/backfill. 38 test targeted GREEN: unit DOCX/canonical và HTTP canonical/review/index/search/citation; nguồn chỉ còn `Invoice 125+48`, không có marker ẩn, original tải đúng byte. [phantom-green.log](phantom-green.log).

Full suite cuối: **185 test, 184 đạt, 1 bỏ qua**, 85.611 giây, Python exit 0; [full-suite-phantom-20261226.log](full-suite-phantom-20261226.log). Skip cần disposable PostgreSQL test DSNs. Đặt image env đúng pin Q-028 nên suite có chạy DOC converter/password/timeout bằng dữ liệu giả; PostgreSQL/S3 nhánh mới chưa chạy. Ruff/Black đạt 10 file Python; export Documents tạo lại cả OpenAPI và canonical JSON Schema. check_repo bổ sung đối chiếu schema với runtime, vẫn kiểm API1 15 paths.

Tự code/security review: phạm vi math visibility, walker, canonical enum, reader/cache version, test boundaries và exporter/checker; không thay dependency/skill/lockfile, quyền, dữ liệu thật hoặc production. T-012/Master còn PARTIAL vì ảnh/OCR, broad layout/fidelity, executor boundary, corpus và review độc lập. [ADR-010 và nguồn chuẩn](../../../docs/decisions/ADR-010-native-structure.md). Các checkpoint bên dưới là lịch sử.

## Checkpoint 26/12/2026 · OMML coverage và hồi quy

Đã bổ sung m:sPre với sub/sup prefix và kiểm subHide/supHide cho n-ary operator. Fixtures cover căn bậc n, function, limit, underbar, accent, equation array; xác nhận bound bị ẩn không lộ nội dung, output cap 64 KiB, depth cap và node cap được chặn. Reader v4 thêm section_refs cho header/footer; unit và HTTP canonical integration xác nhận section/variant default và first. Nested table red test chứng minh hyperlink/formula của child rò lên row cha; sau sửa metadata chỉ lấy paragraph trực tiếp. Field instruction ẩn không tạo formula provenance. Full suite sau converter-worker integration bằng .venv\Scripts\python.exe -m unittest discover -s tests -v: 179 test, 178 đạt, 1 bỏ qua API1 PostgreSQL DSN trống, 68.646 giây; log [full-suite-worker-20261226.log](../api.documents.doc-converter/full-suite-worker-20261226.log). Converter/review targeted 11/11; Ruff/Black đạt 5 file liên quan.

Lệnh Python hệ thống thiếu mdit_py_plugins; .venv đã được dùng, không cài gói. Docker Desktop đã được khởi động theo Q-028 và harness actual chạy lại đạt. Full suite gồm DOC giả qua worker/review capture, API .doc 415, canonical original/derived asset/hash và review gate; đây vẫn là SQLite + in-memory storage cho test worker. PostgreSQL/S3 19 nhóm là bằng chứng lượt parser-mock trước runner hardening. T-012 PARTIAL; không hàm ý production.

**PARTIAL, task chưa hoàn tất và goal toàn Master vẫn active.** Q-024 cho phép viết code; Q-025 local đã chốt; Q-026 OCR còn chờ, không cài dependency/model mới.
## Tiếp nối 25/12 · OMML và kiểm toàn repo
Common OMML được chiếu tuyến tính, không tính biểu thức: fraction, superscript/subscript, radical/function/nary, delimiter, matrix và wrappers; source locator giữ element path + profile. Fixtures đã kiểm fraction/superscript, nary, delimiter, matrix và fail-closed cấu trúc lạ; integration upload DOCX → worker → canonical xác nhận block_type=math/source path. Không coi đây là render Word hay coverage mọi công thức.
Full suite sau tiếp nối đạt 169 test (168 pass, 1 skip do API1 PostgreSQL DSN chưa cấu hình), 64.271 giây. PostgreSQL/HTTPS/S3 harness 19 nhóm là lượt kiểm review trước converter runner hardening; công thức mới chưa chạy trên PostgreSQL/S3. Xem full-suite.log và PostgreSQL evidence ở ../api.documents.docx/postgres-check.json.

Đã triển khai: DOCX readerprofile documents-docx-structure-v3/docx1.2.0 (trước checkpoint fidelity là v2), preflight ZIP/XML và guard nội dung; body/header/footer theo part/elementpath/role; inherited heading/list với direct-depth priority; explicit tableheader, merged grid origin/spans và nestedtables; footnote/endnote với noteID/anchor; metadata coreproperties, title/caption style/sections/pagebreak markers và hyperlink label/target (không fetch). Canonical thêm optional typed metadata/source details, defaultNone/exclude_none giữ serialized snapshot cũ. UI/public source labels phân biệt header/footer/notes, không bịa page number.

Originalbytes/metadatafilename không thay, không tự reparse/backfill snapshot cũ. Readerprofile mới tách cache/embedding cũ. Fixture basic table nay có w:tblHeader để nói rõ ý nghĩa; không suy hàng1 luôn là header. Negative merged-reject cũ được thay bằng bảo toàn giá trị/origin theo yêu cầu mới; guard activecontent/unsafeXML/bombs vẫn giữ.

## Cập nhật field/TXT/context

Field projection đã có cho simple/complex/nested/crossparagraph, chỉ cache hiển thị và metadata/hash instruction, không thực thi. Intermediate operand không vào RAG; active fields bị chặn, missingcache/unbalanced/unknown có mã rõ; quality warning cần đối chiếu. TXT-v3 thêm sentence/list/heading và physical-LF offsets; spans trên block được recompute khi human sửa text, có WARNING khi infer marker. SDT wrapper row/cell/p giữ text; emptyrow không thành fact; continuation giữ origin và original_text; explicit false/off/0 của header không làm mất datarow. Heading đổi/bỏ cập nhật child context/citation đúng, không lẫn peer trùng tên.

Checkpoint trước fidelity:143suite142pass1skip,62.898s;21unit mới + richHTTP đạt. PostgreSQL/HTTPS/MinIO harness khi đó đạt16case review (có richDOCX/cache/context case). Rich fixture dùng memory ObjectStore với PostgreSQL; S3 thật là basic HTTPS flow riêng, không coi là mọi DOCX case đã chạy S3. Chưa browser lại cho metadata mới. Timing TXT1Mcodepoints/10ksentences0.4201s là một lượt annotation trực tiếp có concurrenttestservices, không đo OCR/model/production latency. Artifacts fields-red.log, controls-red.log, txt-red.log, context-red.log và txt-native-timing.json.

Q-027/ADR-009 mới chờ dùng Office XSL local, staticinspect chưa execute/copy; Q-026 vẫn pending. Chưa công thức/image/DOCconverter, chưa complete T-012/globalMaster.

## Fidelity · lượt tiếp sau

`fidelity-red.log` ghi5test trước sửa:9assertion thất bại và1error `field_cache_missing`, đúng nguyên nhân thiếu các text-leaf và guard. Sau sửa, `fidelity-green.log` có20unit DOCX và2HTTP mới đạt. Không dùng lỗi field/status do fixture đoán sai làm bằng chứng lỗi ứng dụng; đã đối chiếu `error_info`, `review_not_ready`409 và chính sách quarantine hiện có.

Giữ mã có noBreakHyphen/softHyphen, field instruction/cache dùng cùng tập ký tự. Chặn rõ tracked moves/property revisions, compatibility AlternateContent và font symbols chưa thể diễn giải đúng. Positive HTTP kiểm originalbyte→review→approve→index→search; negative HTTP kiểm failed/error_info, không file/review content hoặc search hit. Đây là ASGI/worker thật với bộ lưu giả; không phải benchmark OCR hay chứng nhận render Word.

Fullsuite lượt đầu chỉ còn1assertion cũ trỏ profilev2 (`full-suite-profile-assertion.log`); cập nhật expectation có chủ đích sangv3 rồi chạy lại: **150test,149pass,1skip API1PGDSN,63.189s**, `full-suite.log`. Ba manifest có baseline từ T-011 (`requirements.txt`, `skill-lock.json`, `web/package-lock.json`) giữ nguyên SHA, xem `protected-manifests.json`; không khẳng định đã có baseline cho mọi manifest. Schema API1 vẫn bằng docs/openapi.json15paths. RuffF/Black/check_repo/plan/vibe đều đạt; không sửa UI nên không chạy lại browser.

Tự code/security review giới hạn các module DOCX mới, field projection, diagnostics, readerprofile và callsites; guard áp dụng cả body/header/footer/notes trước trích. Chưa independent review, chưa hỗ trợ giải quyết revision/compatibility/glyph; chỉ fail-closed. Tệp bị parser từ chối hiện bị discard khỏi quarantine và file route404; chỉ ca hợp lệ được capture mới chứng minh original nguyên byte. Retention/malware/reprocess/quota còn T-016/T-017.

PostgreSQL lượt cuối `scripts.check_docx_pg` exit0: **18reviewcase** qua HTTP/worker restricted roles, thêm hai case fidelity;4nhóm harness đạt gồm HTTPS/realS3 basic, restricted approval/activation/search, anonymous RLS và toàn review regression. `postgres-check.json`, `postgres-tests.log`, `postgres.log` là bản hiện hành. Hai case mới dùng ObjectStore giả với PostgreSQL; không coi toàn18case đều dùng S3 thực. Container/network thử đã dừng/xóa bởi harness, volume dữ liệu giả giữ lại.

## Bằng chứng lịch sử trước các cập nhật trên

- red.log: hai ca trước implementation tái hiện merged unsupported_table và mất header/footer.
- initial-targeted.log:43ca ban đầu, một thất bại đếm header như datarow; đã sửa reader không phát header thành hàng dữ liệu riêng khi có datarows, metadata vẫn giữ header_rows. Cùng roundtrip4formats chạy lại đạt.
- full-suite.log:127ca,126pass/1skip API1DSN,55.469s, trước sửa nhỏ direct-depth-over-style.
- native-targeted.log: sau sửa prioritylist,6unit rich DOCX +1HTTP workflow đạt (7ca). Unit bao gồm horizontal/vertical/nested/notes/header/footer/list/meta/section/caption/pagebreak/hyperlink, không outbound URL. HTTP richfile qua upload/worker/canonical/original/download/review/approve/index/search/citation giữ source role/part và không page giả.
- tsc --noEmit đạt sau thay source-label type; ruffF đạt và black format. scripts.check_repo54lessons/local links/APIauth và plan18task đạt.
- API1 create_app().openapi() so docs/openapi.json vẫn bằng nhau15paths sau thay đổi.
- source-before.json/source-changes.json ghi hash; không có Git nên không có Git diff/untracked. Không chạm khóa dependency/skill hoặc dữ liệu thật.

## Phần còn thiếu cần làm tiếp

- Formulas/OMML, revision/textbox policy và metadata đối chiếu/giới hạn/coverage edgecases.
- Embedded images/chart/diagram và caption relationships phải nối T-013/T-014; hiện guard fail-closed, không bỏ ảnh rồi ready.
- Tablecell-level note/list/hyperlink/multisection links, unusual namespaces/containers và Unicode/large/malformed corpus cần thêm ca.
- DOC sandbox converter/local resource/no-network/macro/profile/temp; giữ original + convertedDOCX SHA/warnings, chưa có binary được duyệt.
- Native TXT sentence/heading/list đã có bằng quy tắc nhẹ; benchmark ngôn ngữ/largecorpus/ambiguous markers và downstream tokenchunk còn T-015/T-018.
- Browser cho source metadata mới và broader realfile corpus; PG16case/S3basic hiện tại đã có, source viewer DOCX/PDF và rollout/rollback thật chưa kiểm. Artifact T-011 chứng minh gate cũ, không được dùng để giả chứng minh nhánh DOCX mới.
- Không đóng T-012 chỉ từ7ca hoặc127suite. Chưa review độc lập/CI, không benchmark model, không production-ready.

Bước nhỏ nhất tiếp: hoàn thiện formula/field/sourcecoverage DOCX và thẩm định converter; giữ Q-026 pending cho cài OCR, không hỏi lại hướng local/quyền code.

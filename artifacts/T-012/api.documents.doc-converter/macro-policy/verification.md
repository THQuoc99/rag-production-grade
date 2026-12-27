# T-012 · Shared loader macro policy và sandbox verifier · 26/12/2026

**T-012/Master vẫn PARTIAL.** Đây là native Basic loader test trong ODT và sửa verifier sandbox; không phải kiểm VBA trong DOC, không mở ODT/DOC public hoặc xử lý tài liệu thật. Image/bridge/package/lockfile giữ nguyên theo Q-028.

## Macro: đối chứng có tác dụng

Fixture tự sinh chứa Basic library/module và OnLoad event. Macro chỉ tạo marker có nội dung cố định trong `/work` tmpfs. Bốn tổ hợp được kiểm bằng assertion, không gọi macro trực tiếp:

| Hidden | Chính sách | OnLoad chạy | AllowMacroExecution |
|---|---|---|---|
| true | NEVER_EXECUTE, gọi `bridge.Session.load` thật | Không | false |
| true | ALWAYS_EXECUTE_NO_WARN, đối chứng | Không | true |
| false | NEVER_EXECUTE, đối chứng | Không | false |
| false | ALWAYS_EXECUTE_NO_WARN, đối chứng | Có, marker khớp | true |

Trong image hiện tại, giữ Hidden=true khiến OnLoad không kích hoạt ngay cả khi macro được phép; đó là nguyên nhân positive control cũ không đạt. Tổ hợp Hidden=false/ALWAYS tạo được marker, còn cùng Hidden=false/NEVER không chạy. Không thay loader app thành Hidden=false: đây chỉ là đối chứng trong soffice headless ở sandbox. Positive control chờ tối đa 2 giây; các ca âm quan sát 250 ms và kiểm tới khi đóng document, không là chứng minh hành vi ở mọi engine/version.

Library và event giữ nguyên sau reload, args đúng mode/read-only/NO_UPDATE. Không dùng manual invocation làm bằng chứng auto-trigger. [check.json](check.json), [macro.log](macro.log), [fixture](../../../../tools/doc_converter/macro_fixture.py), [host harness](../../../../scripts/check_doc_converter_macros.py). [MacroExecMode](https://api.libreoffice.org/docs/idl/ref/namespacecom_1_1sun_1_1star_1_1document_1_1MacroExecMode.html), [document events](https://help.libreoffice.org/latest/en-US/text/sbasic/shared/01040000.html). Upstream Writer QA macro tests được đọc để đối chiếu cách gọi, không tải/chạy fixture binary bên ngoài; chỉ dùng macro do repo tự sinh.

## Verifier: RED trước sửa, GREEN sau sửa

Runner vốn yêu cầu CPU 1, hai tmpfs có noexec/nosuid/size/UID và không mount host. `_inspect` trước đây chỉ đối chiếu một phần: bỏ CPU/tmpfs, `HostConfig.Mounts`, `VolumesFrom` và mount đã hiện thực ở top-level. Đây là khoảng thiếu trong xác minh, không có bằng chứng lệnh runner bình thường đã tạo container sai giới hạn.

- Lấy inspect của container thật có cấu hình an toàn, lọc bỏ ID/path nội bộ không cần thiết thành [sandbox-before.json](sandbox-before.json) và fixture unit trong tests. Không tạo container thiếu giới hạn hoặc có host mount.
- [sandbox-red.log](sandbox-red.log): 3 test chạy, positive baseline đạt; **15 subcase âm thất bại đúng `Problem not raised`** cho CPU không giới hạn/sai/thiếu, tmpfs mất noexec/nosuid/size hoặc thiếu config, mount specs/inherited/realized/metadata thiếu.
- Sửa `app/ingest/doc_converter.py`: dùng cùng map tmpfs cho command/verifier; kiểm CPU/tmpfs, từ chối explicit/inherited mounts, mount thực phải là tmpfs tại hai vị trí cho phép; thiếu/malformed mount list bị từ chối. Giữ image pin/entrypoint/user/network/memory/lease/output checks hiện có.
- [sandbox-green.log](sandbox-green.log): **12/12 unit converter đạt**, 0 skip. [linked-regression.log](linked-regression.log): parser child/entrypoint thật qua verifier mới vẫn giữ cached linked content, byte/hash/provenance và cảnh báo. [Policy hiện hành](../policy/check.json). Không đổi reader/cache/conversion profile vì output và cấu hình chạy chuẩn giữ nguyên.

## Kiểm hồi quy và giới hạn

Lệnh dùng `.venv\Scripts\python.exe`: `-m scripts.check_doc_converter_macros`, `-m scripts.check_doc_converter_policy`, `-m unittest tests.unit.test_doc_converter -v` đều exit 0 sau sửa. Full backend với image pin trong env của child đạt **201 test, 200 pass/1 skip PostgreSQL DSN**, unittest 99.615 giây, Python exit 0; host tổng 102.922 giây. [full-suite-result.json](full-suite-result.json), [full-suite.log](full-suite.log). Suite gồm converter thật qua worker/review và timeout/password cleanup; không bỏ qua các ca Docker bằng cách thiếu env. Ruff/Black và check_repo/khung/kế hoạch ghi ở checks.log sau đồng bộ tài liệu.

PostgreSQL/S3 29 test/0 skip và 13 nhóm ở [lifecycle checkpoint](../../api.documents.docx/asset-lifecycle-pg-s3/verification.md) không chạy lại: lượt này không sửa DB/storage/worker. Full suite có converter thật qua worker/review bằng SQLite/in-memory store, không thay scope đó thành PostgreSQL mới.

P9 tái dùng bridge/image/stdlib/UNO và helper sandbox đã kiểm; helper fixture dùng chung chỉ được gọi bởi scripts với path cố định, không nhận code hay tùy chọn Docker từ API/tài liệu. Không thêm dependency/skill/lockfile hoặc cần vòng cài P17 mới. Mã lạ không được thực thi. Không có Git tại project root; source-current.json ghi fingerprint/delta có phạm vi, không tự tạo Git diff.

Tự code/security review: kiểm các đường trả `converter_sandbox_unverified`, cleanup finally, entrypoint phân biệt test/app, CPU/tmpfs bounds và các kiểu mount; kiểm image/bridge không đổi. `_inspect` là hậu kiểm trước khi nhận output, không ngăn một container sai cấu hình đã chạy; template đúng và OS/daemon enforcement vẫn bắt buộc. Chưa review độc lập hoặc chứng nhận production. Vẫn thiếu DOC/VBA thật có auto-trigger positive control, DDE/HTTP/image links, visual/fidelity rộng và executor/daemon boundary T-017. Q-026/Q-027 chưa được dùng. Không commit/push/migrate/deploy/shutdown.

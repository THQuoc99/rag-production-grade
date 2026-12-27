# T-012 · DOC linked content · 26/12/2026

Checkpoint sau tại [macro-policy](../macro-policy/verification.md) đã giải thích auto-trigger cũ và kiểm native Basic matrix, bổ sung verifier CPU/tmpfs/mounts trong app. Shared fixture runner của harness này được tách để dùng chung; linked parser regression đã chạy lại sau sửa verifier. Các nhận xét “macro chưa có positive control”, “chỉ harness/docs” và 9 unit ở dưới mô tả lượt file-local trước; DOC/VBA vẫn chưa kiểm.

**PASS trong phạm vi liên kết file local của DOC giả; T-012 và Master vẫn PARTIAL.** Không dùng tài liệu thật, không thêm dependency/model, không build lại image. Q-026/Q-027 còn mở. API công khai vẫn từ chối DOC.

## Kỳ vọng và quan sát

DOC Word97 9.216 byte chứa field INCLUDETEXT có cached result `CACHED_125_SYNTHETIC`, trỏ tới `file:///work/canary.txt`. Sau khi lưu DOC, harness đổi canary thành `UPDATED_999_SYNTHETIC`.

- Trong cùng sandbox có canary tồn tại, `bridge.Session.load` giữ cached result, không đưa nội dung mới vào DOCX. Đường dẫn file còn nguyên sau import DOC.
- Đối chứng `updateLinks()` đọc được nội dung mới. Đối chứng rebind cùng FileLink cũng đọc được nội dung mới. Vì vậy fixture có liên kết hoạt động, không chỉ chứa text tĩnh.
- Parser child thật dùng converter/entrypoint đã pin trong container mới, không có canary: trả DOCX với nguồn chỉ chứa cached result, provenance converted, source/output SHA và size khớp. Giữ cảnh báo `conversion_requires_source_comparison`.
- LibreOffice xuất nội dung linked section thành text tĩnh trong DOCX này. Không suy từ DOCX tĩnh rằng original không có link, hoặc thông tin cached đang mới. Bản gốc và review comparison vẫn cần thiết; chưa có cảnh báo riêng từng link.
- Inspect sandbox sinh/đối chứng xác nhận image ID, network none, no binds/ports, read-only root, UID 65532, CapDrop ALL/no-new-privileges, CPU 1, RAM/swap 512 MiB, pids 64 và tmpfs 112+16 MiB noexec/nosuid. Kernel guards khớp. Container của harness được dọn; parser dùng cleanup hiện có.

Image giữ nguyên `sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b`. Sinh và đối chứng dùng entrypoint Python tin cậy với mã fixture qua stdin, **không phải entrypoint production**. Ca parser child sau đó đi qua entrypoint thật, `_inspect` không bị nới.

## Lệnh và bằng chứng

- `.venv\Scripts\python.exe -m scripts.check_doc_converter_policy`: exit 0, [run.log](run.log), [check.json](check.json), [application-parse.json](application-parse.json). Host runner và [fixture](../../../../tools/doc_converter/policy_fixture.py) kiểm bằng assertion; không tính số assertion là số test ứng dụng.
- `.venv\Scripts\python.exe -m unittest tests.unit.test_doc_converter -v`: 9/9 đạt, 0 skip, exit 0, [unit.log](unit.log). Đây là hồi quy unit converter, không phải benchmark DOC/VBA.
- Ruff F và Black kiểm hai file Python mới. Kiểm tài liệu/khung/kế hoạch ghi trong `checks.log` sau cập nhật.
- [source-current.json](source-current.json) ghi SHA checkpoint và đối chiếu 5 nguồn lifecycle trước. Không có Git tại project root, không có Git diff/untracked baseline. Full suite 198/197/1 và PG 29/0 skip ở [checkpoint trước](../../api.documents.docx/asset-lifecycle-pg-s3/verification.md); lượt này chỉ thêm harness/docs nên không chạy lại hai suite đó.

P9 tái dùng image/bridge/runner/parser hiện có. Sinh linked TextSection thông thường rồi export DOC đã bỏ link, không là fixture hợp lệ. Harness nay sửa duy nhất instruction và field type của hyperlink do chính nó vừa sinh, giữ nguyên độ dài/CP/stream layout. Helper chỉ nhận CFB v3 nhỏ có bounds/chain checks và field table đúng mẫu, chạy trong container; ứng dụng không import helper và không dùng nó trên upload. [MS-CFB header](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-cfb/05060311-bfce-4b12-874d-71fd4ce63aea), [MS-DOC Fld](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-doc/badcfbd2-94f3-4192-9288-096892cefb00), [Plcfld](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-doc/751b09bb-72f0-45ef-8e87-666dea68219f), [TextSection](https://api.libreoffice.org/docs/idl/ref/servicecom_1_1sun_1_1star_1_1text_1_1TextSection.html).

## Thử nghiệm chưa được tính đạt

[Macro experiment](macro-experiment.json) và nguồn probe lưu riêng: native Basic trong ODT có library/event sau reload, gọi trực tiếp tạo được marker giả trong `/work`; đối chứng tự chạy OnLoad không kích hoạt. **Không đủ chứng minh macro suppression**, càng không chứng minh DOC/VBA. Không đưa probe này vào harness đạt cuối hoặc công bố ODT là format hỗ trợ. Lượt sửa OLE fixture qua UNO trước đó bị timeout và container được dọn; thay bằng sửa bytes có giới hạn. `probe.log` là lỗi probe trước, không phải kết quả cuối.

## Giới hạn và review

Chưa kiểm HTTP/worker/review riêng với linked fixture, HTTP/DDE/ảnh linked, VBA thật, malformed field corpus, network syscall tracing, Word rendering hoặc production. Không dùng no-network để suy loader không từng thử kết nối; ca local có positive control chỉ chứng minh nội dung file này không được cập nhật lúc load. T-017 executor/daemon boundary và security/license clearance còn mở.

Tự code/security review phạm vi hai harness: lệnh/image/path cố định, không nhận tùy chọn từ tài liệu, input/stdout/time/resource có giới hạn, cleanup trong finally; helper không đi vào app. Chưa có reviewer độc lập. Không sửa logic app, bridge/image/lockfile/skill, không chạy migration hoặc deploy.

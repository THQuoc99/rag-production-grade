# T-012 · Ảnh nhúng DOCX và ảnh từ DOC dẫn xuất

26/12/2026 · chỉ synthetic/dev theo Q-024/Q-026/Q-028. Không Git tại project root; fingerprint có phạm vi, không phải Git diff hoặc baseline toàn repo. Đây là tự code/security review, chưa review độc lập/CI/production.

## Kết quả quan sát được

- DOCX inline image qua API→worker→bounded child OCR thật→canonical/quality→mandatory review→approval→index→search/citation. Native trước/ảnh/native sau giữ thứ tự segment XML, source không bịa page Word. Native DOCX không ảnh giữ payload/reader v6, mặc định vẫn từ chối drawing; nhánh ảnh cần dev worker và source viewer cần dev factory.
- Source `docx_image_region` giữ asset gốc hoặc derived DOCX, part/element path/rId/image SHA, frame/EXIF, crop/flip/rotation/profile và polygon thật. Không phát ZIP path từ client, không giải nén ảnh ra host hoặc tạo bản sao object storage.
- Ảnh trong table/cell/header kế thừa/footnote giữ context, section refs và note ID. First-page header tắt không phát text/ảnh. Nguồn là frame của ảnh bên trong package, không khẳng định đó là trang hay ảnh chụp Word.
- Crop loại bỏ chữ HIDDEN SECRET-999 khỏi canonical/review/index/citation trên fixture thực; góc45 có actual OCR polygons và INV-125. Góc vuông dùng transpose, góc khác raster-v2 bicubic/white canvas; expansion budget trước rotate allocation. Crop âm padding trắng có crop box signed; TIFF giữ frame nguồn riêng. Profile raster-v1 vẫn đọc/preview và giữ kiểu int, không đổi0 thành0.0 khi roundtrip.
- Original DOCX bytes/hash giữ nguyên. DOC giả có ảnh được tạo trong converter sandbox pin thật, đi qua DOC→derived DOCX→OCR→review/approved search, picture preview đọc đúng derived asset; manifest SHA bị sửa trả503. Public DOC upload tiếp tục415.
- Preview kiểm manager/tenant/KB, source identity/version SHA, original/declared derived bytes/hash, transform metadata và quyền lại sau render; cross-tenant/reader/revoke-during-render bị từ chối. Frame sai/ngoài giới hạn bị chặn, response private/no-store và một giá trị nosniff; có file audit.
- Tag không đúng cha/con, external image, hiệu ứng/fill không hỗ trợ và giới hạn pixel/shape bị từ chối trước decoder/model thích hợp. Link quanh ảnh giữ URL như dữ liệu, không truy cập. Không dùng script từ model card hoặc thêm thư viện/model mới.

## Kiểm chứng

| Lệnh hoặc lớp | Kết quả và artifact |
|---|---|
| Ca đỏ trên API/worker trước code | red.log: canonical404, job unsupported_docx_content, đúng khoảng trống tính năng |
| `python -m scripts.make_doc_picture_fixture` | pinned no-network/read-only/nonroot/resource-limited fixture runner; synthetic-picture.doc, doc-fixture.json và generated-picture-fixture.py; không rebuild image |
| `python -m scripts.check_docx_images` với image pin | **16/16,0skip,52.588s** sau chỉnh warning cuối: 5integration+11unit; green.log/result.json và năm JSON evidence cùng thư mục. Lượt trước44.852s giữ riêng green-before-warning-cleanup.log. OCR/converter thật, ASGI/temporary SQLite/in-memory store |
| `TEST_OPENSSL=... RAG_TEST_REVIEW_DOCX=1 python -m scripts.check_image_ui` | ui-v2/browser-check.json **8nhóm đạt**; source image/polygon, keyboard zoom/Tab, correction→resolve→approval→index/history, actual UI upload qua proxy;4width320/768/1024/1440 không tràn. Build/type check đạt, screenshot đã xem. Trước chỉnh header duplicate, phần header được kiểm lại HTTP ở harness sau sửa |
| Full checkpoint đầu | full-suite.log:234test233pass/1skip DSN,224.218s; trước hoàn thiện raster-v2 và header dedup, không gọi là full cuối |
| Full raster-v2 | full-suite-v2.log: **239test,238pass/1skip PostgreSQL DSN,230.147s,exit0**. full-suite-v2-source.json khóa mã lúc chạy; sau đó chỉ thay truth-test Element thành kiểm iterator rõ ràng trong2module, đã kiểm lại bằng harness16/16 cuối. Không gọi đây là full mới sau2dòng sửa ấy |
| Ruff/Black/TypeScript/schema/khung/kế hoạch | checks.log ghi lượt cuối; schema/OpenAPI sinh từ runtime và check_repo kiểm15API1paths |

## Lỗi thật đã gỡ

Converter xuất `a:noFill` và srcRect(-3,-21,-3,-21) trên DOC giả; parser ban đầu chỉ chấp nhận crop không âm nên không dùng được ảnh từ converter. Đã đọc converted-drawing.xml, hỗ trợ noFill đúng vị trí và negative padding có bounds; không bỏ thuộc tính để ép xanh. Raster-v2 thêm góc bất kỳ với preallocation bounds, v1 giữ tương thích.

Header HTTP initial integration có `x-content-type-options: nosniff, nosniff` vì route thêm lại header của middleware. headers-red.log giữ ca sai. Đã bỏ bản thêm ở cả hai route preview ảnh/PDF/DOCX, giữ middleware làm chủ; không nới assertion hoặc đổi API1 middleware. Harness cuối đòi đúng một nosniff và đạt. Đây là kiểm HTTP, không suy từ source code có chữ nosniff.

Metadata-only contract hyperlink-contract.json kiểm ảnh là nhãn duy nhất trong hyperlink vẫn giữ target/flag external ở locator; callback không chạy OCR nên không dùng artifact này làm proof inference. Phép kiểm đã lộ lxml FutureWarning do truth-test Element; đổi sang kiểm iterator tường minh ở reader/observer, rồi chạy lại16ca end-to-end/unit. Không đổi model hoặc số liệu OCR vì warning.

## Giới hạn và phần chưa hoàn tất

Nhóm model Q-026 vẫn thiếu nhiều chữ Việt trong output alphabet; giữ Q-030/ADR-013 là quyết định mới, không tải/chạy weights mới. Q-029 VLM cũng chưa duyệt. OCR score không là accuracy, mandatory review vẫn giữ. Không coi16test hoặc8nhómUI là nghiệm thu toàn T-012/T-013/Master.

Chưa có hỗ trợ trọn vẹn VML/SmartArt/shape effect/nonrect masks, layout/reconstruction nhiều cột/crosspage hoặc Word pixel fidelity; trường hợp chưa xác minh phải fail/needs-review, không silent drop. Preview là normalized embedded image sau transform, không là page renderer Word. Header/footer flags không chứng minh page cụ thể. Corpus doanh nghiệp/holdout/ngưỡng, OS egress isolation, executor/AV/production hardening và independent review còn ở T-014/T-017/T-018.

Không thêm migration/dependency/skill/lockfile; chưa chạy lại PostgreSQL/S3 cho nhánh ảnh package. PG/S3 checkpoint cũ giữ riêng, không gọi là proof mới. Không migrate dữ liệu thật/commit/push/merge/deploy/shutdown. Goal toàn Master vẫn active.

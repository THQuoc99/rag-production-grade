# T-008 · Canonical + UI thật · 25/12/2026

Checkpoint theo Master41, Phase0 và task độc lập đầu tiên Phase1. Tự kiểm, chờ người dùng nghiệm thu. Toàn bộ chương trình Document Intelligence vẫn còn phase2–6, chưa production-ready.

## Lệnh và kết quả thực tế

| Lệnh hoặc luồng | Kết quả |
|---|---|
| .venv/Scripts/python -B -X utf8 -m unittest discover -s tests -v | 88ca,87pass,1skipDSN PostgreSQL cũ,89.509giây tại lần chốt. [Log](unittest.log) |
| python -m scripts.check_documents trên Docker riêng | 10 nhóm đạt sau lần sửa cuối RLS, bốn canonical/sources/originals, raw snapshot RLS denied cho read-only, crossTenant/revoke, PDFpublicpage, cache97, MinIOrecreate/hash và unsigned403. [Kết quả](check-documents.json) |
| Harness bật DOCUMENTS_UI_CHECK=1 + Edge CDP + Next production3108 | 10 nhóm bao gồm browser live PDF/DOCX upload/job/canonical/original. [Lượt UI](check-documents-ui.json) |
| TypeScript tsc --noEmit | Đạt |
| node --experimental-transform-types --test tests/*.test.mjs | 7/7 đạt, có cảnh báo experimental/module type của Node24, không cài loader mới |
| npm.cmd run build với live env và sau đó default env | Đạt10/10 trang, default build cuối phục hồi demo, không còn trỏ vào API thử đã dừng |
| black --line-length105 trên Python tác động | Đạt |
| ruff check --select F trên module/test/script tác động | Đạt |
| python -m app.evaluation.run | Đã chạy baseline fixture10câu, không model/CER/OCRproduction. [Dữ liệu thật](baseline-eval.json) |
| scripts.check_repo | Đạt54lessons,local links,15paths và security của API1 |

## Browser thật

IT đăng nhập qua Next proxy, cookie CSRF và CA riêng, không tắt TLS verification. Upload PDF2trang, đợi worker SQL thực, xem report2source/2chunk/2vector mới/0reuse, mở canonical trang1/trang2 và download qua proxy so SHA256 byte gốc. Upload DOCX thật qua cùng UI, đọc heading/paragraph và bảng hàng2/3 đúng MX17/MX71/header/đơn vị. Kiểm desktop1440x1000 và mobile390x844 không tràn ngang. Trang canonical ghi chưa có approval nội dung độc lập, không giả review thành công hoặc ETA.

[Upload PDF](ui-live-upload-pdf.png), [job thật](ui-live-job-report.png), [canonical desktop](ui-live-canonical-docx-desktop.png), [mobile](ui-live-canonical-mobile.png). Ảnh chỉ có dữ liệu giả, không credential.

## Review và ca lỗi

- Pydantic snapshot sai schema trước sửa làm exception chứa input. Ca đỏ thật test_invalid_snapshot_returns_safe_error, sau sửa trả503canonical_integrity_failed không rawtext, hide_input_in_errors và worker invalid-source fail422không retry vô nghĩa.
- RLS canonical được siết tới can_manage theo KB ngoài route check, chạy PostgreSQL restricted role xác nhận read-only SELECTcount0. Worker không có UPDATE snapshot.
- Unit kiểm duplicate block/order/asset sai, source page giả, table/line refs, Unicode/whitespace/provenance. Integration migrate formats→canonical hai lần, revision cũ404không backfill, bản cũ file nguyên, paginated snapshots4format, revoke/crossTenant/unauth403/404/401 và purgecascade.
- Giữ contract API1 qua suite và scripts.check_repo, không đổi deps/skill-lock.
- Không có Git repository nên không có commit/diff/untracked. Snapshot hash trước T-008 và đối chiếu nguồn hiện tại, danh sách thay đổi riêng đi kèm.

## Lỗi môi trường và giới hạn

Next15.5.31 dev trong máy này sinh SyntaxError ở CSS HMR module app/layout.js, trang dừng ở kiểm tra phiên. Đã kiểm bằng production build thành công, không sửa hoặc nâng dependency ngoài phạm vi. Dev issue chưa xử lý dứt điểm, dùng build/start cho luồng kiểm đã nêu. Node test cần flag transform-types; npm test chưa có script.

MinIO Community chỉ thử cô lập Q-007, không production. DB/API/cert/credential thử và container được dọn, giữ volume dữ liệu giả theo harness. Chưa model/OCR/VLM/DOC/image/MD AST/encoding mở rộng, quality/human correction/approval, tokenizer thật, antivirus/OS sandbox, quota/multiple upload/cancel/partial retry/monitoring production, benchmark dữ liệu doanh nghiệp hoặc deploy. Xem plan Master. Không claim pipeline mới approved-index hoặc production-ready.

## Bàn giao

T-006/T-007 chưa tự nghiệm thu. T-008 checkpoint chờ duyệt, không commit/push/merge/deploy. Người dùng đã yêu cầu shutdown sau khi lưu báo cáo, trạng thái phát lệnh ghi riêng trong shutdown-request.json. Không ép đóng ứng dụng chưa lưu.

## Đối chiếu cuối

Master copy khớp SHA256 C464CE206246F0C833BD7AE63BC7E60812438F5145C0004A8AB81F447D74EDC9. Có đúng12context Markdown và schemaJSON sinh từ model. source-changes.json xác nhận13sourcefile thay đổi sau baseline T-007, các module API1, package/skill lock kiểm được giữ nguyên. Bản build cuối NEXT_PUBLIC_DOCUMENTS_MODE=demo, không còn API thử trong cấu hình đang dùng.

Khung check/intake/status/skills audit đạt, plan check8task hợp lệ, next không có ứng viên do tất cảtask hiện tại đã hoàn tất hoặc chờ duyệt. vibe.py verify trả1 vì chưa nối lệnh ứng dụng, không sửa gate để báo xanh; đã chạy unittest/eval/check_repo/build/browser trực tiếp. Một lần plan check bắt dependency cell có chú thích thay vì ID, đã sửa đúng T-003/T-004 và ghi Q-020 vào căn cứ. Đây là lỗi tài liệu đã xử lý.


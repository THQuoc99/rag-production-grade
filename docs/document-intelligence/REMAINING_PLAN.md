# Phần còn lại của Master · Q-024

**T-013 hybrid-v9 · 27/12/2026:** near-white PDF text layer có raster trắng được fallback, reader v9; targeted17/17, backend không converter305/299pass/6skip, 6 SHA khớp. [Evidence](../../artifacts/T-013/pdf-near-white/verification.md). Full converter Docker Q-028, corpus/ngưỡng và production vẫn nằm trong kế hoạch, chưa đóng task.

**T-012 checkpoint 27/12/2026:** Guard `w:webHidden` mơ hồ theo display mode trước canonical, reader v9/pictures v5; targeted55/55, backend không converter303/297pass/6skip, 6 SHA khớp. [Evidence](../../artifacts/T-012/docx-web-hidden/verification.md). Tiếp tục Word fidelity, converter Docker, corpus và production; chưa đóng T-012.

**T-012 checkpoint 27/12/2026:** DOCX hidden `w:vanish` trực tiếp/style đang dùng bị chặn trước canonical, native v8/pictures v4; targeted54/54, backend không converter302/296pass/6skip và 6 SHA khớp. [Evidence](../../artifacts/T-012/docx-hidden-text/verification.md). Tiếp tục contentPart/Word fidelity, converter Docker, corpus và production như kế hoạch; chưa đóng task.

**T-013 hybrid-v8 27/12/2026:** kiểm PDF glyph tràn mép dù origin trong trang; bounded PDFium audit và reader v8 có targeted38/38 actual OCR/ASGI, backend không converter299/293đạt/6skip với fingerprint khớp, [evidence](../../artifacts/T-013/pdf-edge/verification.md). Full Docker/corpus/ngưỡng/production vẫn thuộc kế hoạch, không đóng T-013 hay Master.

**T-012 27/12/2026:** guard DOCX mới từ chối `w:contentPart` chưa hỗ trợ trước canonical, reader native v7/pictures v3; unit49/49, ASGI+fidelity8/8, backend không converter297/291đạt/6skip và SHA khớp, [evidence](../../artifacts/T-012/docx-content-part/verification.md). Đây là chặn mất nguồn, không thay việc triển khai/kiểm contentPart, converter Docker, corpus và production trong kế hoạch.

**Checkpoint mới 27/12/2026:** T-013 hybrid-v7 sửa tin nhầm chữ dưới PDF clipping path `W`/`W*`. Targeted36/36 gồm OCR thật/ASGI, backend không converter296/290đạt/6skip với fingerprint khớp, [evidence](../../artifacts/T-013/pdf-crop/verification.md). Full converter Docker v7, corpus/threshold và production còn thiếu; giữ T-013 Đang làm, T-014 phụ thuộc và T-018 acceptance mở. Dòng v6 dưới đây là lịch sử.

**Hiện hành 27/12/2026:** kế hoạch T-010–T-018 vẫn áp dụng. T-013 hybrid-v6 CropBox/MediaBox, lazy OCR trang trắng và chữ trùng tọa độ đạt actual OCR/ASGI33/33, backend không converter290/284đạt/6skip; full Q-028 converter chờ tài nguyên. Hybrid-v5 trước full278/277pass/1skip PG DSN. Corpus/edge/redaction/production còn thiếu. Q-029/Q-030 đã CHỐT; T-014 đúng3artifact local/probe nhưng inference chưa có output. [Status](../status.md).

## Checkpoint Q-030 · 26/12/2026

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.

Các checkpoint bên dưới giữ lịch sử tại thời điểm ghi; trạng thái hiện tại theo mục này.

Ngày25/12/2026 người dùng giao: “oke triển khai các hướng xử lí tài liệu còn lại giống như mô tả của Master Spec cho tôi. Lên kế hoạch và triển khai hoàn chỉnh”. Đây là quyền lập kế hoạch **và viết code**, thay điểm dừng chỉ đề xuất sau T-009. Không coi đây là nghiệm thu production, quyền deploy, sửa dữ liệu thật, gọi AI ngoài hoặc cài bất kỳ model/package chưa thẩm định.

Mục tiêu vẫn là toàn bộ yêu cầu bắt buộc của MASTER_SPEC.md, không thu nhỏ thành thêm đuôi tệp, adapter giả hoặc pass suite cũ. T-009/Q-023 giữ nguyên. Các checkpoint là tiến độ, không là hoàn thành mục tiêu. Chỉ đánh dấu xong khi có đủ bằng chứng mục36/37 và audit từng yêu cầu.

## Kế hoạch thực hiện

| Task | Kết quả độc lập | Master/phase | Phụ thuộc | Ưu tiên/rủi ro | Kiểm nghiệm thu |
|---|---|---|---|---|---|
| T-010 | Báo cáo chất lượng từ canonical thật và quyết định review không bịa điểm số | 13/15/16/25/33, Phase2–3 nền | T-009 | P0/Cao | Rule có evidence/block/source và boundary rõ; không báo coverage/numeric correctness khi chưa có nguồn đối chứng; API IT/tenant/CSRF, Unicode/large/corrupt fixtures |
| T-011 | Workflow review trước active index, immutable correction/approval/history, policy hierarchy và UI review | 5/16/20/22–28/33, Phase3 | T-010 | P0/Cao | Save/OCC/revalidate/approve/reject/suspend; no unapproved retrieval/citation; old active giữ khi revision mới pending; durable resume không giữ worker; browser3vùng; PostgreSQL RLS |
| T-012 | DOC sandbox conversion và DOCX structural hoàn chỉnh | 4/6/7/9/13/14/29 | T-010; Q-028 cho phép converter đã pin chỉ dữ liệu giả; ảnh cần T-013; executor privilege cần T-017 | P1/Cao | Giữ original/derived/hash/warnings; sandbox/timeout/resource/temp; upload→worker→review/index source assets; paragraph/table/list/merged/header/footer/note; common OMML projection có source, unsupported fail-closed; image qua T-013; không page giả |
| T-013 | Image service và PDF page/region routing + OCR có nguồn thật | 4/6/8/12–15/33 | T-010, Q-025 và deps/model đã duyệt | P0/Cao | PNG/JPEG/TIFFmultipage/WEBP; bombs/EXIF/corrupt/limits; native không OCR dư; scanned/mixed đúngvùng; OCR Vietnamese/English; bbox chỉ engine cung cấp; no external URLs |
| T-014 | Layout/VLM có cấu trúc, reconstruction, chất lượng và targeted fallback | 8/9/12–16/21/33 | T-011/T-013, runtime nội bộ/model/giấy phép/benchmark | P1/Cao | Charts/diagrams/formulas/visualrelationships; facts khác interpretation; boundedretry perregion, no invented numbers; crosspage/order/caption/table có evidence; DOCX/PDFembedded images dùng chung |
| T-015 | Token-aware approved canonical chunking, parent context và staged active index | 17–21/28/33 | T-011 và approved canonical contract hiện hành, model/tokenizer Q-038 | P0/Cao | Budget gồm context/specialtokens; tables/code/formula khôngtruncate; child/parent/source refs; reuse đúngscope/model; dense/sparse cùng active pointer; rollbackfailed/revoke ngay. P25/Q-038 cho triển khai độc lập, không đóng các extractor/visual upstream còn mở. |
| T-016 | Durable stages/checkpoints/cancel/resume/partial retry, quotas/multi upload và UI tiến trình | 6/21–27/30/33 | T-011–T-015 | P0/Cao | Crash/duplicate/OOM/expiredlease/cancel/delete/concurrentreview; page/blockretry chỉ invalidateddependencies; quotas/backpressure/GPUbounds; nofakeETA; reconnect và bulk actions đúng quyền |
| T-017 | Production hardening, cấu hình thật, monitoring, migration/backup/rollback/runbooks | 2/26/29–32/35–37 | T-012–T-016 | P0/Cao | OS sandbox/AV/TLS/at-rest encryption/retention/secrets/IAM; metricsbounded/no rawlogs; real recovery/load/security tests; không bật config không có implementation |
| T-018 | Benchmark extraction/review/retrieval/system và audit nghiệm thu cuối | 33/34/36/37 | T-017, dataset ẩn danh/ngưỡng/hạ tầng/reviewer | P0/Cao | Variants1–6 cùng dataset/hardware; CER/WER/numeric/table/order/source, reviewerror, Recall/MRR/nDCG/citation, p50/95/99/VRAM/cost/recovery; đủ28deliverables; no placeholder productionpaths |

P25 ngày 27/12/2026 · Q-033 bổ sung thao tác shutdown máy **sau** khi T-018 và toàn Master hoàn tất, kiểm đủ bằng chứng. Không đổi task ID, phụ thuộc, SPEC sản phẩm hoặc rút ngắn nghiệm thu. Q-031 RAM local còn MỞ cho benchmark VLM và Q-032 corpus/ground truth còn MỞ cho T-018; giữ phần phụ thuộc ở trạng thái chưa đạt. Phương án tắt ở checkpoint sớm sẽ cắt việc kiểm tiếp nên không áp dụng.

T-010 triển khai ngay bằng Pydantic/SQL/API hiện có, không cần dependency mới. T-011 có thể tiếp tục độc lập với model; các phần model và converter chỉ bắt đầu khi thực sự đủ quyền/môi trường. Mỗi task có phiếu riêng, giữ ID nếu chia checklist. Không tạo agent con theo AGENTS.

## Quyết định và giới hạn thực

- T-012 macro/verifier mới: [native Basic matrix](../../artifacts/T-012/api.documents.doc-converter/macro-policy/verification.md) có auto positive control khi không ẩn/ALWAYS, NEVER không chạy ở cả hai chế độ. Loader pin thật được kiểm, chưa là DOC/VBA. Verifier app bổ sung CPU/tmpfs và explicit/inherited/realized mounts, RED 15 subcase → 12 unit GREEN; parser thật vẫn đạt. Giữ image/bridge/profile/deps/skill/lockfile. Không suy các flag hoặc test matrix giải quyết daemon boundary, production DOC vẫn chưa mở; full backend 201 test, 200 pass/1 skip PostgreSQL DSN, 99.615s, Python exit 0; PG/S3 trước không chạy lại.
- T-012 linked DOC mới: [file-local positive control](../../artifacts/T-012/api.documents.doc-converter/policy/verification.md) chứng minh NO_UPDATE giữ cached result khi canary tồn tại và cập nhật chủ động đọc nội dung mới; parser child/entrypoint thật qua sandbox mới đạt. 9 unit converter đạt. Chỉ thêm harness/docs, không đổi app/image/bridge/lockfile/skill, giữ checkpoint full/PG trước. Chưa đủ chứng minh mọi external link; HTTP/DDE/image và DOC/VBA vẫn mở, native Basic auto-trigger probe không được tính đạt. Public DOC vẫn 415.
- Q-024 chốt phạm vi toàn bộ Master còn thiếu và quyền lập kế hoạch/triển khai từng phần, không hỏi lại quyền viết code.
- Q-025 đã chốt chạy trên máy hiện tại sau khi người dùng dọn tài nguyên. Đo lại: RAMtrống~0.50GiB, VRAMtrống3977MiB, Dtrống58.6GiB. Dùng native-first/region-first/lazyload/cache/concurrency có giới hạn; không tự fallback AI ngoài.
- Q-028 đã chốt build LibreOffice/UNO pin và kiểm DOC giả trong sandbox. Ngày 26/12, converter thật chạy qua parser child → worker → review capture; kiểm API upload .doc vẫn 415, original/derived bytes/hash/source asset, review needs_review và no active chunks. Timeout app trả converter_timeout; password DOC giả trả converter_failed; hai test xác nhận container đã bị dọn. Harness 4 ca cơ bản + parser child + password; full suite 198 (197 pass/1 skip). Reader DOCX v6/OMML v2 có bounded projection, giữ visibility phantom và header/footer inheritance/settings; canonical đọc v1 cũ và export schema khớp runtime. Luồng mới HTTPS/PG/S3 thật đạt 13 nhóm, gồm 9 ca trực tiếp và 29 test PG/0 skip; purge mọi revision, lease trước từng delete, partial-delete retry và DOC orphan cleanup đã kiểm; original/derived bytes giữ qua MinIO recreate, unauthorized/unsigned download bị từ chối. Vẫn thiếu embedded image T-013, broad formula/render coverage, converter macro/external-link fixtures và recovery edges khác, T-017 executor boundary, production DOC upload và real corpus.
- Chưa có soffice/tesseract/ollama trên PATH hoặc model local. Dataset doanh nghiệp/ngưỡng chất lượng/hạ tầng production chưa có, không tự tạo kết quả benchmark.
- P17 giữ20skill, dùng backend/DB/RAG/write-tests/verify/security và frontend-ui-engineering đã cài. Không cần cài skill chỉ để lập báo cáo. Từng thay stack/runtime phải kiểm lại P15/P17 và xin đúng nhóm nếu chưa có quyền cụ thể.
- P9 vòng candidate runtime: LibreOffice Headless cho DOC; Pillow cho decoding; PDFium qua pypdfium2 cho rendering để tránh mặc định thư viện strong copyleft; PaddleOCR-VL cho OCR; Qwen-VL cho ảnh có nghĩa. Đây là ứng viên, chưa là dependency được cài.
- Model tự báo confidence không là bằng chứng đúng. Khi thiếu OCR/visual groundtruth hoặc hiệu chuẩn, báo chưa kiểm/needs_review, không autoapprove bằng điểm giả.
- Giữ API1/DB riêng, năm vai trò, design system, SQLqueue/ObjectStore và hash/idempotency hiện có. Schema chỉ cộng thêm, rollout staging qua owner migration, không rebuild DB để nới CHECK.
- Approval phải gắn content revision và policy version; publication cho khách khác approval extraction. Không tắt gates để giữ test cũ xanh.
- Phân phối/triển khai cần quyết định license/runtime/ngưỡng và kiểm độc lập; user chưa yêu cầu deploy.

## Truy vết và điểm dừng

[Execution frontier hiện hành](EXECUTION_FRONTIER.md) xác định T-013/Q-026 là bước chính tiếp theo để thực hiện phần format/OCR còn thiếu, không tiếp tục vô hạn bằng native regression. DOC/VBA source-import và worker/review/approved retrieval nay đã có bằng chứng riêng; các ghi chú còn thiếu canary ở checkpoint trước là lịch sử. Chưa đóng T-012 hoặc thu nhỏ Master; thêm hardening/corpus native không thay OCR/visual/token/index/orchestration/production acceptance.

[REQUIREMENTS](REQUIREMENTS.md) là ma trận phần còn thiếu; spec-audit.json trong artifacts/document-intelligence/20261225 chứa trích mục/bullet theo dòng để audit, không phải verifier tự chứng nhận. Cập nhật từng mục bằng bằng chứng hiện tại. Chỉ mục tiêu đầy đủ mới được đánh dấu complete; chưa đạt thì giữ active qua các lượt.

Cấu hình runtime có thể khảo sát và khóa dependency bằng metadata/license/release chính thức. Không thay preferred candidates thành dependency bắt buộc. Các bước optional của Phase6 chỉ bật khi có nhu cầu và benchmark; ghi điều kiện, không tạo stub được công bố là hỗ trợ.
**Thay đổi 28/12/2026:** Theo yêu cầu người dùng, không hỗ trợ nhập `.doc` cũ hoặc chuyển đổi sang DOCX. T-012 tiếp tục cho DOCX; T-013 tiếp tục ảnh/PDF/OCR, không còn phụ thuộc hồi quy LibreOffice. Các yêu cầu DOC/converter trước đây là lịch sử; giữ nguyên ID và phụ thuộc không liên quan. Kiểm thử cần xác nhận `.doc` bị từ chối kèm hướng dẫn lưu `.docx` và DOCX hợp lệ vẫn được tiếp nhận.
# Checkpoint T-014 · 28/12/2026

Người dùng duyệt thử chart Gemini và một luồng ảnh→VLM→review, chưa chuyển T-015. Đã có lát cắt PNG/JPEG một frame opt-in được kiểm bằng Gemini thật/UI thật trên hạ tầng tạm. Checkpoint độc lập đã triển khai; toàn T-014 Bị chặn do T-013 chưa hoàn tất, còn VLM vùng PDF/DOCX, local worker, durable retry/corpus và nghiệm thu; giữ phụ thuộc khác và ID. [Bằng chứng](T-014-image-review.md). Những checkpoint “chưa VLM thật” bên trên là lịch sử.

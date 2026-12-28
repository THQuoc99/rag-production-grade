# Progress · Document Intelligence

**T-015/Q-038 · 28/12:** Implemented approved token-counted chunks, strict schema, parent/source context, scoped embedding cache and validated atomic dense/sparse activation. Real Gemini fake corpus trial28calls/6,782s passed; legacy embedding unchanged. Local backend364tests/358pass/6skip before final three cases; final related52tests/48pass/4skip. Reindex/retry, stale citation and query permission recheck verified. [Audit](T-015-verification.md). Await independent review/CI; no real-data rollout or Master acceptance. Upstream T-014 and downstream T-016–018 remain open.

**T-013 hybrid-v9 · 27/12/2026:** Near-white text layer Gray/RGB/CMYK no longer trusted when rendered pixels are white in synthetic fixtures; fallback OCR, positive gray native and blank no-model controls. Targeted17/17 with real OCR/ASGI, backend no converter305/299pass/6skip, 6 SHA match. [Evidence](../../artifacts/T-013/pdf-near-white/verification.md). T-013/Master PARTIAL.

**T-012 webHidden · 27/12/2026:** Đã chặn nguồn DOCX mơ hồ giữa web/paginated view, giữ style không dùng, reader v9/pictures v5; targeted55/55, backend không converter303/297pass/6skip và 6 SHA khớp. [Bằng chứng](../../artifacts/T-012/docx-web-hidden/verification.md). T-012/Master vẫn PARTIAL.

**T-012 hidden text · 27/12/2026:** DOCX `w:vanish` trong run/style đang dùng không còn đi vào nguồn; job API lỗi trước file/review/index. Style ẩn không dùng không gây false reject. Native v8/pictures v4; targeted54/54, backend không converter302/296pass/6skip, 6 SHA khớp. [Bằng chứng](../../artifacts/T-012/docx-hidden-text/verification.md). T-012/Master còn PARTIAL.

**T-013 hybrid-v8 · 27/12/2026:** sửa tin nhầm toàn bộ chữ PDF khi origin còn trong trang nhưng glyph tràn mép; audit PDFium bounded trên mọi trang chữ ở OCR opt-in, reader v8. Targeted **38/38** có OCR thật/ASGI, backend không converter **299/293đạt/6skip** với 10 fingerprint khớp; [evidence](../../artifacts/T-013/pdf-edge/verification.md). Full Docker/corpus/production chưa đạt. V7 bên dưới là lịch sử, T-013/Master còn mở.

**T-012 checkpoint 27/12/2026:** DOCX có `w:contentPart` bị bỏ qua âm thầm khi còn paragraph khác; nay guard fail-closed trước canonical và reader native/picture tăng version. Unit DOCX49/49, targeted ASGI+fidelity8/8, backend không converter297/291đạt/6skip với 5 SHA khớp; [evidence](../../artifacts/T-012/docx-content-part/verification.md). Không hỗ trợ contentPart, không đổi snapshot cũ hoặc mở DOC production. T-012/Master còn mở.

**Checkpoint mới 27/12/2026 · T-013 hybrid-v7:** sửa trường hợp clipping path che chữ nhưng pypdf vẫn trích: `W`/`W*`, Form kế thừa và `q`/`Q` được audit để hybrid fallback OCR. RED→GREEN targeted **36/36** gồm OCR thật/ASGI, backend không converter **296/290đạt/6skip**, fingerprint 10 file khớp, Ruff/Black đạt. [Evidence](../../artifacts/T-013/pdf-crop/verification.md). Full Docker converter v7, corpus và production chưa kiểm; API 1.0 native còn giới hạn. Dòng v6 kế tiếp là lịch sử, T-013/Master chưa hoàn thành.

**Hiện tại · 27/12/2026**: T-013 hybrid-v6 CropBox/MediaBox, parser disagreement, lazy OCR trang trắng và chữ trùng tọa độ có RED→GREEN; actual OCR/ASGI33/33, backend không converter290/284đạt/6skip; full v6 Q-028 còn chờ RAM khi Docker chạy. [V6 partial](../../artifacts/T-013/pdf-crop/verification.md). Hybrid-v5 trước kiểm image/stroke overlap có targeted22/22 và full278/277đạt/1skip PostgreSQL DSN,238.25s,exit0 với Q-028 pin,11file source khớp. [V5 full](../../artifacts/T-013/pdf-geometry/verification.md). Q-029 đã duyệt đúng3artifact ADR-012, CLI b13718 probe đạt; benchmark harness sửa lỗi đọc log cũ/ghi đè admission và false pass khi số đúng nhưng title/unit/uncertainty sai (3/3 synthetic GREEN sau RED), lượt thật vẫn dừng trước inference do RAM trống <1GiB. VLM chưa có output; OCR chart giả thiếu nhãn C, không đủ grounding. [VLM evidence](../../artifacts/T-014/local-runtime/verification.md). Không package/skill mới, không production. Các checkpoint bên dưới là lịch sử.

**Full unsigned16:** **262/261đạt/1skip PostgreSQL DSN,196.609s,exit0**, snapshot13file khớp; targeted31/31,0skip. [Verification](../../artifacts/T-013/uint16-images/verification.md), [audit đường găng](../../artifacts/T-013/uint16-images/frontier-audit.md). T-013/Master chưa xong; Q-030/Q-029 vẫn MỞ ngoài quyền Q-026.

**T-013 unsigned16:** PNG/TIFF grayscale16 (byte order/WhiteIsZero/EXIF/nhiều frame) và PNG16 nhúng DOCX đã qua actual OCR→review/index/citation; typed normalization, original/preview kiểm thật. **31/31,0skip,11.261s**; [verification](../../artifacts/T-013/uint16-images/verification.md). Q-030/Q-029 vẫn chưa duyệt; không đóng T-013 hoặc Master từ checkpoint.

**Full hybrid-v3:** **252test/251đạt/1skip PostgreSQL DSN,440.409s,exit0**; snapshot9file khớp. Targeted21/21,0skip; API/source/approval regression có, không browser/PG-S3 mới. [Bằng chứng](../../artifacts/T-013/pdf-layer-quality/verification.md). T-013/Master chưa hoàn tất.

**T-013 hybrid-v3:** alpha0/white/optional-OFF đã có RED→GREEN và bốn API workflow kiểm actual pixels/canonical/review/index/citation; **21/21,0skip,125.834s**. Pure native, nền trắng rồi restore và state không dùng vẫn giữ native. [Verification](../../artifacts/T-013/pdf-layer-quality/verification.md). Q-030/Q-029 chưa duyệt; T-013/Master còn mở. Các checkpoint v2 dưới đây là lịch sử.

**Checkpoint cuối:** full242/241đạt/1skip PostgreSQL DSN,367.746s,exit0 sau cả ảnh DOC/DOCX và hybrid-v2; snapshot mã khớp sau chạy. [Bằng chứng](../../artifacts/T-013/pdf-layer-trust/verification.md). Không CI/production hoặc đóng toàn Master.

**T-013 hybrid-v2:** ca đỏ chữ ẩn mode3/7 đã sửa ở dev, gồm nested Form; cả trang dùng rendered OCR thay vì giữ/mask native đáng ngờ. API→review→index→citation và actual white pixels được kiểm: **11/11,0skip,67.905s**. [Bằng chứng](../../artifacts/T-013/pdf-layer-trust/verification.md). Default native không đổi; transparency/occlusion/duplicate/OCG còn thiếu. T-013 còn mở, Q-030/Q-029 chưa duyệt.

**T-012 ảnh nhúng mới:** picture-v2/ocr-v2 dev giữ part/element/rId/imageSHA và original/derived asset; crop/flip/góc45/negative padding/TIFF frame, native segment order và table/header/note context đã kiểm. DOC giả qua converter pin thật tới preview derived, tamper manifest/revoke-during-render bị chặn. Full raster-v2 **239/238/1,230.147s**, targeted cuối16/16,52.588s sau2dòng dọn warning; UI Edge8nhóm và4width. Không package/model/skill/migration mới. [Verification](../../artifacts/T-012/docx-pictures/verification.md). T-012/T-013 còn mở vì alphabet/corpus/visual/executor; Q-029/Q-030 chưa được chốt. Không diễn giải header/ảnh normalized thành Word page fidelity.

**Hiện tại26/12:** ảnh/PDF hybrid có pipeline thật ở dev opt-in và viewer/upload trên Edge; [verification](../../artifacts/T-013/image-workflow/verification.md). Full219/218/1,163.438s; thêm4/4 schema/sweeper sau full, harness5/5 không skip; Edge ảnh và PDF8nhóm mỗi loại. Default vẫn native-only. Model Latin thiếu ệ/ồ/ề/ế/ọ trong alphabet thực; Việt mẫu sai5/37, không thể sửa bằng tăng độ phân giải. T-013 chưa đóng: Q-030/ADR-013 đề xuất model/dict Việt7.70MiB, chưa tải/chạy weights. Q-029/ADR-012 là VLM khác cho T-014, chưa tải/chạy. Không thêm dependency/skill/migration/lockfile, PG/S3 không chạy lại. Các dòng “chưa canonical/upload/UI” dưới đây là checkpoint lịch sử.

T-013 mới: [bounded decoder/private child](../../artifacts/T-013/decoder-child/verification.md) có code và OCR thật,7decoder+1model integrity tests, targeted20/20; full210/209/1,97.212s. Chưa canonical image/upload/review/UI/PDF routing; không mở public image capabilities. Không thêm deps/migration/skill, không tuyên bố giải quyết tiếng Việt/OS isolation.

Q-026 đã duyệt và runtime T-013 đã cài đúng19wheel/3model/hash. [Evidence](../../artifacts/T-013/runtime/verification.md): CPU smoke có lỗi tiếng Việt nên chưa nghiệm thu; full202/201/1 đạt sau cài,112.028s. Không thêm skill, không production, Q-027 còn mở. Các ghi chú pending Q-026 bên dưới là lịch sử.

DOC/VBA workflow mới: [2 integration/0 skip](../../artifacts/T-012/api.documents.doc-converter/vba-policy/verification.md) kiểm parser/converter thật, worker, original/derived/hash, review trước index, approval/resume và reader search/citation. ASGI/SQLite/in-memory store; không phải lượt PostgreSQL/S3 mới. Test/harness/docs đổi, app/image/bridge giữ nguyên; full201/200/1 và PG29/0 trước không chạy lại. T-012/goal vẫn partial, OCR Q-026 còn chờ. Các ghi chú chưa workflow riêng với canary bên dưới nay là lịch sử.

DOC/VBA mới: [3 automatic controls](../../artifacts/T-012/api.documents.doc-converter/vba-policy/verification.md) đạt cho LibreOffice source-import từ fixture có source/license/hash được review. Đây là DOC, bổ sung scope sau native Basic ODT; không là Microsoft Word/p-code equivalence hoặc mọi macro. Chỉ harness/fixture/docs đổi, full201/200/1 trước giữ nguyên. Tiếp parser/worker/review bằng chính canary mới; Q-026/Q-027 vẫn mở.

Mới nhất: [macro/sandbox verifier](../../artifacts/T-012/api.documents.doc-converter/macro-policy/verification.md) có 4 ca native Basic ẩn/hiện × NEVER/ALWAYS; auto positive control không ẩn/ALWAYS hoạt động, loader thật ẩn/NEVER không chạy. Chưa là DOC/VBA. Đã sửa verifier app để kiểm CPU/tmpfs và explicit/inherited/realized mounts; RED 15 subcase → GREEN 12 unit converter; parser child thật/linked regression đạt. Image/bridge/dependency/skill/lockfile không đổi; full backend mới 201 test, 200 pass/1 skip PostgreSQL DSN, 99.615s, Python exit 0. Các mô tả macro NOT_VERIFIED và “chỉ harness/docs” bên dưới là checkpoint trước, không phải kết quả mới của native Basic matrix. T-012/Master vẫn PARTIAL, public DOC 415; daemon/executor boundary T-017 chưa giải quyết.

Checkpoint file-local trước 26/12: [DOC linked-policy](../../artifacts/T-012/api.documents.doc-converter/policy/verification.md) đạt NO_UPDATE với local INCLUDETEXT còn sống, positive control update đọc được canary mới; parser child/entrypoint thật giữ cached result và hash/cảnh báo so nguồn. 9/9 unit converter đạt; chỉ thêm harness/docs, app/image/bridge/lockfile/skill không đổi nên không chạy lại full/PG. Macro auto-trigger probe chưa có đối chứng hoạt động, không được tính đạt; DOC/VBA và link HTTP/DDE/image vẫn chưa kiểm. Các mô tả “external-link fixtures còn thiếu” bên dưới nay có bằng chứng hẹp cho file local, không là toàn bộ linked content. T-012/Master tiếp tục PARTIAL, Q-026/Q-027 còn chờ.

Q-028 đã duyệt và triển khai converter LibreOffice/UNO 26.8.3.1 trong Docker theo ADR-011: base digest pin, 201 archive SHA/version khớp. Image ID sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b; chỉ synthetic sandbox. Distro tracker còn 249 row/35 source chưa clear callpath/security/legal, nên không dùng dữ liệu thật/production. Ngày 26/12, actual converter → parser child → worker → review capture đạt bằng DOC giả; API vẫn từ chối DOC. Q-026/Q-027 pending; Q-025 local đã chốt.

Checkpoint T-012: DOCX reader v6/OMML v2 giữ section inheritance/settings, visibility phantom và hyphen/field-cache, section/variant refs; nested table annotations đúng row và hidden field formula không có visible provenance. Tracked revisions/AlternateContent/font symbols fail-closed. Common OMML projection có source path/caps; fraction, scripts, nary, delimiter, matrix, radical, functions, limits, accents/bars, equation array và unknown fail-closed fixtures đạt. Converter thật qua parser/worker/review synthetic test đạt, kiểm original/derived assets và no active chunks; timeout app trả converter_timeout, password DOC giả trả converter_failed, hai ca đều dọn container; public DOC upload còn 415. Full suite 198 test (197 pass, 1 skip) 70.902s sau sửa purge nhiều revision, lease trước từng delete và sweep DOC; canonical JSON Schema export/runtime khớp, Ruff/Black đạt. HTTPS/PG/S3 hiện hành đạt 13 nhóm: 9 ca trực tiếp, 3 ca nền và 29 test PG/0 skip trong một nhóm hồi quy; provider failure/retry giữ manifest và purge 2 revision/4 objects đạt; MinIO recreate/denied downloads đạt. T-012/Master PARTIAL: image T-013, broad OMML/render fidelity, DOC executor T-017, macro/external-link fixtures, corpus và independent review còn mở.

25/12/2026 · Q-024 giao toàn bộ phần còn lại Master, Q-025 chốt chạy local tối ưu. T-010 quality/rules và T-011 review/index gate hoàn tất kỹ thuật; T-012 đang làm DOCX/native. Tổng thể **PARTIAL/goal active**, chưa production-ready. [Kế hoạch đầy đủ](REMAINING_PLAN.md), [truy vết](REQUIREMENTS.md).

## T-012 đang làm · DOCX native

Field cache đã có projection riêng, không lộ operand ẩn hoặc thực thi instruction; DDE và external fields bị chặn. TXT-v3 có câu/list/heading và LF/Unicode offsets, annotations trên block được recompute khi sửa text. SDT row/cell/paragraph giữ text, emptyrow không thành fact và continuation giữ origin. [ADR-010](../decisions/ADR-010-native-structure.md).

Đã thay reader DOCX mới có version riêng, tái dùng python-docx/ZIP/XML hiện có. Header/footer có role/part/elementpath; style/list level/section/pagebreak và metadata từ core thật; hyperlinks chỉ lấy label/target như dữ liệu, không tải URL. Merged grid origin/span và nestedtables giữ text không nhân đôi origin; footnote/endnote giữID và liên kết anchor. Canonical thêm metadata tùy chọn, None bị loại khi serialize hash để giữ snapshot cũ. Original/ID phiên cũ không bị ghi lại.

RED trước sửa: merged bị unsupported_table, header/footer không xuất; red.log. GREEN6ca DOCX mới, HTTP rich DOCX → original/canonical → review/approve → search/citation đúng role và không page giả. Full regression127ca126pass1skip trước sửa nhỏ độ sâu list; sau sửa direct-list-over-style,6unit+1HTTP targeted đạt. [Bằng chứng partial](../../artifacts/T-012/api.documents.docx/verification.md). PG/S3/restricted16case đã đạt lại ở bản hiện tại; full143ca142pass1skip. 21unit mới gồm field/cache/context/TXT và DOCX structure; chưa browser cho nhánh mới. Heading đổi/bỏ cập nhật childcontext/citation theo ID và ranh giới, không lẫn peer trùng tên. không dùng artifact T-011 để giả chứng minh nhánh mới.

**T-012 chưa hoàn tất**: original/derived contract, ObjectStore bytes/metadata, canonical asset refs, authorized route, review capture/purge và synthetic converter-through-worker đã có bằng chứng. Public DOC upload bị từ chối chủ ý. Còn embedded images cần T-013, DOC executor boundary T-017, formula/layout edge fidelity, recovery and real corpus.

## Checkpoint T-011 · 25/12/2026

Stricttenant review hoạt động trên stack hiện có: immutable machine/correction/approval/audit; hierarchy/policy token, OCC/idempotency; durable resume/index retry/fence; approved active retrieval/citation và public pin; UI IT ba vùng, nguồn TXT/MD theo dòng, history/policy. Xem [hợp đồng và migration/rollback](../review-api.md).

Bằng chứng:121suite120pass1skip API1DSN;15review cases PostgreSQL restricted + HTTPS/MinIO; Edge core5nhóm/4width;9web,tsc/build và API1 schema15paths khớp. Tự code/securityreview, chưa reviewer độc lập. [Verification](../../artifacts/T-011/api.documents.review/verification.md) ghi giới hạn viewer/autoapproval/legacyrollout và lỗi harness đã sửa. Không suy các phần OCR/VLM/token/production còn thiếu là xong.

Q-027/ADR-009: đã static-inspect resource Office XSL có sẵn và khóa SHA; chưa được chạy. Native TXT timing một lượt1Mcodepoints/10kspans~0.4201s, chỉ là annotation trong môi trường có test services, không phải OCR/VLM/SLO. Cả Q-026/Q-027 chờ quyết định; không hỏi lại Q-025 local.

Q-026/ADR-008:19wheel OCR candidate SHA khớp (~114MiB compressed), registry3model đã pin; pip dry-run và staticinspect chưa cài/chạy inference. Advisory Pillow ImageMath có điều kiện, không chạy PoC, cần người xác nhận nhóm có mitigation. Native DOCX T-012 không bị chặn. Vấn đề DB/browser/Windows harness ghi VB-006 trong Starter note..md, chưa nâng cấp Starter.

## PHASE / TASK / STATUS

PHASE: 2–3 nền · quality/review trước mở rộng OCR/VLM.  
TASK: T-010/T-011 hoàn tất kỹ thuật, T-012 đang làm; T-009 đã nghiệm thu Q-023. Q-026 chờ cài nhóm OCR đã khóa, chỉ chặn phần phụ thuộc.  
STATUS: PARTIAL toàn chương trình Q-024. T-011 đã enforce approved gate/correction/UI cho tenant thử được enroll; chưa DOC/OCR/VLM/tokenchunking hoặc benchmark sản phẩm, chưa chuyển dữ liệu thật.

## IMPLEMENTED · lịch sử checkpoint T-008

- Audit repository, source/quyền, dependency/licensing, RAM/GPU/disk và gap, phân loại KEEP/REUSE/REFACTOR/ADD, kế hoạch migration/rollback, benchmark protocol.
- Copy Master gốc và12tài liệu context bắt buộc, tái dùng tài liệu upload/API và ADR thay vì sao chép hướng dẫn.
- Registry đúng4reader đã có. Pydantic canonical schema1.0 giữ Unicode, thứ tự/ID/heading/provenance, source refs đúng format. Không bịa bbox/approval.
- Owner migration cộng thêm canonical_documents, snapshot machine bất biến theo revision, RLS IT-only can_manage, không backfill/reparse cũ, purgecascade.
- GET capabilities có phiên và canonical có quyền/pagination/safe503. UI upload dùng khả năng server, preview từng khối/nguồn, jobs hiển thị count thực, bản gốc đúng MIME/hash.
- Giữ API1, queue/lease/ObjectStore/DB/design system hiện có, không thêm dependency/model/skill/service hoặc lockfile.

## CHANGED FILES · lịch sử T-008

app/ingest/canonical.py, document_processors.py; app/db/canonical.py; pipeline/reader/dballow-list/router Documents. UI CanonicalExtracted, DocumentAction, jobs, api error và State retry button. Unit/integration canonical, harness check_documents, OpenAPI Documents/JSONschema, featuremap và docs. [Bằng chứng](../../artifacts/T-008/api.documents.canonical/verification.md), hash source-changes.json.

## TEST RESULTS · lịch sử T-008

- Full backend88ca,87pass/1skipDSN cũ. DockerPG/S3 riêng10nhóm đạt sau sửa RLS cuối.
- TypeScript,7ca web, live/default production build10/10 đạt. Browser live PDF/DOCX upload/job/canonical/original SHA, desktop/mobile đạt.
- ruffF/black và scripts.check_repo đạt, API1 schema giữ15paths.
- Baseline eval10câu đã chạy, artifact lưu thật, không suy accuracy OCR/semantic enterprise.
- T-007 baseline82ca/9nhóm vẫn truy vết riêng, không làm lại toàn bộ.

## ARCHITECTURE DECISIONS · lịch sử T-008

ADR-004/005, schema và registry nội bộ dựa Pydantic có sẵn, original khác machine canonical, approval mới thuộc DI-05. Không cài engine/model candidate chỉ từ bảng công nghệ. Kiểm19/19skills/P17 và routehigh, không đổi lockfile. Code/security review là tự rà, chưa reviewer độc lập.

## KNOWN ISSUES / BLOCKERS

- Dev Next15.5.31 CSSHMRbundleSyntaxError trên máy này chưa sửa, production build/start thực đã kiểm. Không nâng package ngoài quyền.
- GPU4GiB, hệ điều hành~6.29GBRAM/free~0.8GB và ổD~9.12GB tại audit. Chưa model/converter/OCR/VLM, không có dataset doanh nghiệp/ngưỡng; AST và encoding T-009 đã có kết quả riêng bên dưới.
- OCR/VLM/DOC/ảnh, automated quality/review/correction/approval, tokenizer/tokenbudget thực, cancel/resume/partial retry/quota/multiple upload, OSsandbox/AV/encryption/retention/monitoring/load/recovery và pilot còn theo plan.
- Không deploy/migrate DB thật, không gửi dữ liệu ra externalAI, không commit/push/merge. Chưa chứng nhận production-ready.

## NEXT TASK

T-009 đã được người dùng nghiệm thu theo Q-023. Bước đề xuất tiếp là lập kế hoạch DOC converter cho phần còn lại của DI-02, chốt version/license/sandbox trước khi triển khai. Chưa có task mới hoặc quyền cài converter/triển khai DI-03; giữ ID và bằng chứng, không hỏi lại Q-021/Q-022/Q-023.

## Bàn giao và shutdown · lịch sử checkpoint Q-020/T-008

Môi trường UI/DB/container/cert/credential thử đã kết thúc; volume fake data giữ theo harness. Default web build phục hồi không trỏ API thử. Báo cáo và mã đã lưu. Người dùng Q-020 yêu cầu shutdown sau checkpoint; kết quả lệnh sẽ ghi tại artifacts/T-008/api.documents.canonical/shutdown-request.json, không dùng /f.

Kiểm cuối khung check/intake/status/skills audit đạt, plan check8task và next không có ứng viên khi task Chờ duyệt. vibe verify vẫn exit1 do chưa cấu hình, kiểm ứng dụng trực tiếp đã chạy. Master copySHA khớp,12context/link mới hợp lệ,13sourcefile khác baseline và API1/package/skill-lock giữ nguyên theo hash. Không còn test web listener/container/cert-credential sau cleanup.

## Tiếp tục ngày25/12/2026 · Chuẩn bị DI-02

User yêu cầu tiếp tục project sau khi ghi sổ nâng cấp. So với source-changes.json T-008,13sourcefile không đổi; vẫn không có Git. Các kết quả88ca/10nhóm/UI là bằng chứng checkpoint trước, chưa chạy lại hoặc gọi chúng là kết quả của T-009.

P15 đã đọc đủ ba ứng viên GitHub và file allow-list, không còn chỉ xem tên/trang repo; review/inspect tại artifacts/skill-review/20261225. Đề xuất chọn một skillUI, giữ19skill tới khi Q-021 được chốt. Không thể dùng audit19/19 để kết luận phù hợp task.

T-009 là bản nháp Markdown AST/TXT encodings theo ADR-006, chờ Q-022 cho ba góiPython và bước triển khai. DOC converter, OCR/VLM vẫn chưa có runtime/phê duyệt. Chưa sửa sourceứngdụng/requirements/lockfile hoặc cài thứ gì. VB-002 ghi thiếu script/companion ngoài allow-list nguồn skill; chưa sửa CLI/Starter.

NEXT: chốt Q-021/Q-022 rồi P23 phần đã duyệt; giữ trạng thái nghiệm thu task cũ theo quyết định thật. Không shutdown lại theo quyền của checkpoint cũ.

## Q-021/Q-022 đã duyệt · T-009 đang làm

Đã cài đúng frontend-ui-engineering, hash20/20; ba góiPython4.4.0/0.8.0/0.1.2 cài no-deps sau dry-run chỉ có ba gói, pipcheckđạt. T-008 được duyệt checkpoint kỹ thuật, T-009 Đanglàm. Không hỏi lại Q-021/Q-022.

Đã có ca đỏHTTP415UTF16 rồi xanh qua worker/canonical/original. CaMDđỏunsupported_table rồi xanh với ASTgiữ frontmatter/list/table escapedpipe/quote/code/footnote/math và referencekhông đượcAST render; source offsets và raw bytes đã kiểm. Đang mở rộng biên/migration/idempotency và UI. Chưa gọi đây là kết quả fullsuite/PG/UI của T-009.

## Checkpoint T-009 · hiện tại sau P24

Q-021/Q-022 đã chốt, skill UI cài đúng commit và20/20hash; ba gói parser đúng phiên bản, pipcheck/license đạt. Markdown AST/TXT UTF8/UTF16LEBE/1258, NFC/LF, metadata migration cộng thêm, UTF8 idempotency, source offsets/original, reader/cache v2 và UI encoding/canonical hoàn tất triển khai. [Bằng chứng](../../artifacts/T-009/api.documents.native-text/verification.md), [review](../../artifacts/T-009/api.documents.native-text/review.md), [hợp đồng](../native-text.md).

Fullsuite96ca95pass1skipDSN API1, lượt cuối19/19 liên quan gồm ca Unicode separator mới/search/citation/revoke UTF16; node9/9, TypeScript và live/demo build10/10 đạt. Docker PG/MinIO12nhóm và browser8nhóm/4width/keyboard/AXnames/escapedHTML đạt. Snapshot cũ không backfill, original bytes giữ nguyên. API1 không sửa. Canonical1.0 có enum/field mới, code cũ strict không bảo đảm đọc được; rollback giữ reader mới.

Task/backlog/status T-009 Hoàn tất theo Q-023, người dùng ngày25/12/2026 xác nhận “oke tôi duyệt.” sau khi được làm rõ các định dạng đã/chưa hỗ trợ. Không mở phase kế từ quyết định nghiệm thu này. Review độc lập/CVE/NVDA/axe/benchmark doanh nghiệp chưa thực hiện. vibe verify vẫn exit1 vì chưa nối lệnh, kiểm trực tiếp đã đạt; không thay gate. Không commit/push/merge/deploy, migrate dữ liệu thật, cài dependency/skill khác hoặc shutdown lại.

Lượt PG foreground bị mất session nên đã chạy lại có artifact hoàn tất. Các dịch vụ/container/listener thử đã dừng, test volumes giữ nguyên. Hai container cũ đã dọn bằng tên tường minh; profile Edge tạm chưa xóa vì kiểm duyệt tự động chặn lệnh dọn thư mục. Default .next demo phục hồi; không còn API thử để đăng nhập live. Vấn đề helper và resume/cleanup ghi VB-003/VB-004 ở Starter-v1.6/note..md; không sửa bộ công cụ Starter.

## Checkpoint Q-024 · T-010 / Quality · hiện hành

Mục tiêu mới giữ toàn bộ Master, không thu nhỏ về fileformats. [Remaining plan](REMAINING_PLAN.md) phân T-010–018 và REQUIREMENTS theo41mục/28deliverables; inventory1132statement gồm cả ví dụ/candidate còn phải phân loại ở T-018, không phải1132yêu cầu đã pass. Source-before108hash ở artifacts/document-intelligence/20261225. NoGit như trước.

T-010 triển khai actual quality report từ immutablecanonical/source_units, kiểm scope/SHA/Unicode/NFC/LF/duplicate/numeric/table/visual/atomic; evidence/unverified rõ, nofakescore. Policy mandatory5scope không bị cấp dưới override, automatic không bỏ unverified/blocking. GET /quality-report kiểmIT/tenant/KB và query/pagination; khôngghi original/snapshot/index.

Bằng chứng: REDHTTP404 trước endpoint, xanh cùng ca; guard PASS/unverified có đỏ/xanh. 9/9test mới (243policy combinations), full106ca105pass1skipDSN API1, HTTPSactual IT200/reader403/anonymous401, PG/S3restricted16nhóm và original8hash/recreate/revoke/reuse/publiccitation. [Verification](../../artifacts/T-010/api.documents.quality/verification.md). Tự code/securityreview, chưareview độc lập; no newdep/model/skill/schema/canonicalwrite. Containers/server/tempcred dọn, fakevolumesgiữ.

Q-025 user đã dọn disk và chốt chạy máy hiện tại. Đo lạiD58.6GiBfree, RAMWindows5.86GiB/trống0.50GiB, VRAM4GiB/trống3977MiBdriver546.30. Native-first/regionfirst/cache/lazyload/bounded concurrency bắt buộc khi chọnruntime. [Runtime research](RUNTIME_RESEARCH.md): chưa cài, Pillowcandidate có advisorynarrowImageMath cần xử lý; không dùng auditlisttrống làm CVEassurance.

NEXT: P23 tiếp T-012: hoàn thiện formula/caption, source coverage và conversion edge fixtures; sau đó làm executor boundary T-017 trước khi bật DOC qua API/worker. Q-026 OCR/Q-027 Office XSL vẫn chờ quyết định. Không dùng dữ liệu thật, deploy, migration thật hay shutdown.

## Q-028 · T-012 converter đã build, phần ứng dụng còn mở

Người dùng duyệt đúng nhóm LibreOffice/UNO pin theo ADR-011, chỉ triển khai và kiểm bằng dữ liệu giả trong sandbox. `scripts.build_doc_converter` tải/kiểm 201 archive, build từ base digest cố định với RUN không mạng và xác minh version trong image. Final image: `sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b`; package lock SHA-256 `8e6a62c8e080f9121d274824193a7ba1cfe4b48d990560b11cccd966d4434cd4`.

`& '.venv\Scripts\python.exe' -m scripts.check_doc_converter`: 4 case converter trực tiếp đạt, parser-child smoke DOC giả đạt và xác minh derived bytes/hash. DOC10240 byte sang DOCX5400 byte; converter1.441s, host2.407s; cgroup peak86118400 byte (~82.1MiB); parser2.921s. Một mẫu, không phải SLO/benchmark. Docker inspect network none, rootfs read-only, uid65532, cap-dropALL, no-new-privileges, 1CPU,512MiB,64PID,tmpfs, không host bind/port; kernel guards đạt. `check.json` ghi lượt hiện hành.

Parser child giữ derived DOCX bytes và provenance; pipeline tách hash gốc/DOCX, lưu document_assets, source endpoint trả asset ID và file route kiểm quyền/checksum. SQLite worker/review/purge tests dùng parser mock; thêm một integration test chạy converter engine thật với DOC giả qua worker/review capture, xác minh original/derived/hash và no active chunks. PostgreSQL+MinIO derived-asset test vẫn dùng parser mock. API không nhận .doc; Q-026/Q-027 pending, T-012 active.







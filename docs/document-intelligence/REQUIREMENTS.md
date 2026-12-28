# Truy vết Master Spec · Q-024

**PDF mục 08/33 · checkpoint 27/12/2026:** hybrid-v9 đưa near-white text có raster trắng sang fallback, giữ gray nhìn thấy native; targeted17/17 và backend không converter305/299pass/6skip. [Evidence](../../artifacts/T-013/pdf-near-white/verification.md). Không suy ngưỡng corpus, mọi màu/visibility hoặc production đã đạt.

**Mục 09/13/14 · checkpoint 27/12/2026:** `w:webHidden` bật trong DOCX bị chặn vì web/paginated view cho nguồn khác nhau, reader native v9/pictures v5; targeted55/55 và backend không converter303/297pass/6skip. [Evidence](../../artifacts/T-012/docx-web-hidden/verification.md). Word render/corpus/production vẫn PARTIAL.

**Mục 09/13/14 · checkpoint 27/12/2026:** DOCX `w:vanish` trực tiếp/style đang dùng fail-closed trước canonical, native v8/pictures v4; 54 targeted và 302 backend không converter (6 skip) đạt. [Evidence](../../artifacts/T-012/docx-hidden-text/verification.md). Word layout, corpus và production vẫn PARTIAL; các hàng v6/v7 bên dưới là checkpoint cũ.

**T-013 source fidelity 27/12/2026:** hybrid-v8 chặn chữ PDF tràn mép dù origin bên trong; targeted38/38 có OCR thật và ASGI review/citation, [evidence](../../artifacts/T-013/pdf-edge/verification.md). Mục08/13/14/33 vẫn PARTIAL: bounds không chứng minh mọi hiển thị/redaction, full provider/corpus/ngưỡng/production còn thiếu; default API 1.0 native vẫn có giới hạn.

**T-012 source fidelity 27/12/2026:** `w:contentPart` DOCX chưa hỗ trợ nay bị từ chối rõ trước canonical, thay vì bị bỏ qua; reader native v7/pictures v3 tách identity. Unit49/49, ASGI+fidelity8/8; [evidence](../../artifacts/T-012/docx-content-part/verification.md). Mục09/13/14 vẫn PARTIAL: chưa trích được embedded content, snapshot cũ chưa reprocess, DOC/Word/corpus/production còn thiếu.

**Đối chiếu mới 27/12/2026:** T-013 hybrid-v7 đã xử lý chữ PDF bị clipping path `W`/`W*` che trong chế độ OCR opt-in (targeted36/36 gồm OCR thật và ASGI review/index/citation), [evidence](../../artifacts/T-013/pdf-crop/verification.md). Điều này chưa chứng minh full converter v7, mọi loại clipping/transparency hay ngưỡng corpus; default API 1.0 native còn rủi ro chữ bị clip. Giữ các mục PDF/source fidelity/acceptance là PARTIAL và giữ tiêu chí thay thế API 1.0. Mốc v6 bên dưới là lịch sử.

**Hiện hành 27/12/2026:** T-013 hybrid-v6 CropBox/MediaBox, lazy OCR trang trắng và chữ trùng tọa độ đạt actual OCR/ASGI33/33, backend không converter290/284đạt/6skip; full v6 Q-028 chờ tài nguyên. Hybrid-v5 trước full278/277pass/1skip PG DSN. Corpus/edge/redaction/production còn thiếu. T-014 runtime Q-029 đã pin/probe nhưng chưa có output inference do Job/RAM floor. Q-029/Q-030 đã CHỐT. Các dòng checkpoint cũ “chưa duyệt” bên dưới là lịch sử. [Status](../status.md).

## Checkpoint Q-030 · 26/12/2026

Q-030 đã được duyệt riêng và triển khai đúng2file ADR-013 cho dữ liệu giả/dev. Hash/byte, static ONNX và CTC928 lớp/926token+blank+space đã kiểm; không deduplicate dictionary. Profile `vi` opt-in đi qua bounded child cho ảnh/PDF/DOCX; reader có hậu tố `-vi1`, provenance gồm recognizer/dictionary và detector/classifier thực. Default Latin/native/API1 giữ nguyên, mandatory review trước index. Benchmark16ảnh ghép cặp: Việt Latin50/300 lỗi, VI1/300; English/số/mã0 lỗi trong mẫu. Không thay cho corpus/ngưỡng/T-018 hoặc production. [Bằng chứng](../../artifacts/T-013/vietnamese-runtime/verification.md). Q-029 vẫn chưa duyệt.

Các checkpoint bên dưới giữ lịch sử tại thời điểm ghi; trạng thái hiện tại theo mục này.

Đích là toàn bộ [Master](MASTER_SPEC.md), không chỉ các phần đã có test. [Kế hoạch](REMAINING_PLAN.md) và task T-010–T-018 giữ nguyên phạm vi. Bản trích1132dòng tại artifacts/document-intelligence/20261225/spec-audit.json chỉ là inventory gồm cả ví dụ/candidate, **chưa phân loại/kiểm chứng toàn bộ**, không phải1132 yêu cầu đã hoàn thành. T-018 phải phân loại từng dòng bắt buộc/điều kiện/ví dụ và gắn bằng chứng trước khi đóng goal.

Trạng thái PARTIAL nghĩa là có phần đã kiểm, không phải đạt toàn mục. Các bằng chứng trước T-010 giữ ở artifact T-007/008/009 và featuremap; chưa dùng chúng để suy OCR/review/production.

| Master | Điều cần chứng minh, gồm toàn bộ bullet trong mục gốc | Hiện tại | Task/evidence còn cần |
|---|---|---|---|
| 01 | End-to-end enterprise/Vietnamese+English/reliability/traceability/review/UX/resources | PARTIAL native | T-010–018, acceptance36 |
| 02 | Audit before code, preservation, reuse, license/security/hardware, no destructive rollout/externalAI | PARTIAL audit có; runtime mới pending | Q-024/025, P15/P17, ADR007 và T-017/018 |
| 03 | 12contextdocuments và persistent progress/versioned evidence | Có tài liệu, nội dung nhiều phần còn đích | Update theo từng task, không coi tồn tại file là hoàn thành |
| 04 | PDF/DOCX/DOC/MD/TXT/PNG/JPEG/TIFF/WEBP chung canonical, extensibilityHTML/PPTX/XLSX/CSV | PARTIAL: native mặc định; dev opt-in ảnh/multiframe TIFF/PDF hybrid qua canonical/review/citation/UI đã kiểm; OCR Việt Q-030 có profile và benchmark giả, DOC public vẫn tắt | T-012–014/017; corpus/ngưỡng Việt thực và production chưa đạt |
| 05 | Quarantine→extract→quality→review→approved→chunk→staging→activate→RAG | PARTIAL: strict tenant đã có native→humanreview→approvedindex | T-010/011/015/016 |
| 06 | Quotas/multi/size/dup/hash/quarantine/security/malware/bombs/timeout/sandbox/durable202 | Có basicnative/quarantine/SQLreceipt | T-012/013/016/017, identity/malware/resource tests |
| 07 | Processor interface tách normalization/quality/review/index, không ghi active trực tiếp | Registrynative và approvedgate strict tenant có | T-011–015 |
| 08 | PDF page/region source+complexity, reliable-nativefirst/layout/OCR/VLM/adaptivecache/resources | PARTIAL dev: native thông thường không OCR; scanned/mixed, rotation/Unicode lỗi/source transform/viewer có kiểm. Hybrid-v6 thêm late paint overlap, CropBox/MediaBox, parser disagreement và duplicate cùng tọa độ; trang render trắng không khởi tạo model. Actual OCR/ASGI33/33, backend không converter290/284đạt/6skip. Guard chỉ dev; default native chưa redaction clearance | T-013 corpus/near-duplicate/custom glyph/color-space/graphics variants; T-014 layout/VLM; T-016 cache/checkpoint/admission; Q-028 full còn chờ RAM |
| 09 | DOCX complete orderedstructure/images/notes/mergedcells/etc; sandboxDOC→DOCX/original+derived | PARTIAL: native v6/OMML v2, notes/grid/inherited headers/visibility và converter/lifecycle checkpoints giữ nguyên. Ảnh nhúng raster-v2 dev từ original/derived DOCX có crop/flip/rotation/TIFF, source polygon/hash, review→approval→search/citation và viewer reauth. Harness16/16; UI8nhóm. Xem artifacts/T-012/docx-pictures/verification.md. Chưa đủ broad OMML/Word layout/SmartArt/VML/effects, broad macro/external-link corpus, tiếng Việt, executor/public DOC gate | T-012/013/014/017 |
| 10 | MD AST/allnamedconstructs/localassets/HTMLsanitization/lines/noarbitrarycut | T-009 AST/escapedtext/source kiểm | T-013/015/011 viewers/localassets/longstructure hoàn thiện |
| 11 | TXT encoding/NFC/LF/paragraph/sentence/basicheading/list/lines/offset/noOCR | T-009 encoding/source và T-012 native sentence/heading/list/physicalLF/codepoint đã kiểm bằng fixture | T-015 chunking; corpus/ngưỡng thực T-018 |
| 12 | Shared image for allorigins/classification/routing/OCR/VLM/schema/facts/grounding/retrieval | PARTIAL: bounded image/PDF/DOCX-picture OCR source/review/viewer có. Unsigned16 grayscale PNG/TIFF qua decoder chung, normalization profile/byte order/WhiteIsZero/frame/EXIF và citation; OCR Việt Q-030 đã có profile/benchmark giả | Classification/visual facts/VLM/reconstruction T-014; corpus Việt thực T-013/018; không mọi multichannel/HDR/custom range hoặc production |
| 13 | Unifiedcanonical allblock/sourceassets/pagebbox/dim/elementIDs/language/metadata/provenance | PARTIAL: native1.0 + DOCX part/role/grid/note/meta và optional picture/source-region/provenance contract có runtime/schema tests; picture raster-v1 int/hash compatibility được giữ | Chưa bao phủ mọi visual block/reconstruction; T-011/012/013/014 migration/version/source-contract tests |
| 14 | Readingorder/heading/crosspage/table/caption/note/Unicode/dedup không mất nội dung | Heading/nativesource cơ bản | T-012/014; ambiguity đưa review, không tự sửa số/liên kết |
| 15 | Evidence-based quality allsignals/issues/severity/decisions/retrybudget/nofakescore | T-010 report/rules đã kiểm; accuracy unverified | T-010/013/014/016/018; unverified phải hiện rõ |
| 16 | 3reviewmodes/hierarchy/granularity/6layers/OCC/corrections/audit/blocking/suspend/durableresume/sampling | T-011 stricttenant gate/OCC/audit/hierarchy đã kiểm; sampling/autoaccuracy chưa | T-010 resolver, T-011fullworkflow; ngưỡng/sampling thực T-018 |
| 17 | Approved-only adaptive/token/parent/table/visual/semanticchunk/context/specialtokens | T-015 dev: Gemini countTokens/usage thật, structural/table/code/formula/reference/parent/context; recursive fallback cho nguồn thiếu structure | [Audit T-015](T-015-verification.md); visual upstream và corpus/semantic strategy benchmark T-014/018 còn mở |
| 18 | Chunkidentity/version/type/parent/tokens/contenthash/source/quality+validation | Strict ApprovedChunk + chunk.schema.json, deterministic IDs/hash/spans/source/parent; authority SQL approval/tenant | T-015 dev kiểm được; corpus và review độc lập T-018 |
| 19 | Existingembedding/profile/batch/backpressure/cache/retry/model/dim isolation | Legacy384 giữ nguyên; Gemini768 riêng, token batches/call budget/lease/retry/cache theo scope+model+config+input | T-015 fake trial; quota/rate scheduling lớn T-016, quality/load T-018 |
| 20 | Dense+sparse staging/validation/sameactivepointer/failurekeepsold/retry/retention | T-015 payload/source/vector validation trước một SQL head, corrupt-stage rollback, old active/reindex/retry/stale citation có test | PG/CI và review ghi trong audit; retention/cleanup T-017 |
| 21 | Incremental dependencygraph/pages/regions/neighbors/crosspage/model/profile invalidation | T-015 approved correction không parse/OCR lại, dependent enriched input cache miss, config profile rebuild; không reuse stale vector | Durable page/region partial stages và upstream artifacts T-014/016 còn mở |
| 22 | Durable jobs/priorities/tenancy/resources/leases/heartbeats/deadletter/checkpoint/cancel/resume/OOM/reviewwait | ExistingSQLleases/retry cơ bản | T-011/016/017, noGPUwait/noexternalfallback |
| 23 | 3independentstatusaxes, transitions/draftvsactive/suspend/cancel/delete/invalidation | T-011 processing/review/availability+suspend có; stages toànpipeline chưa | T-011/016 APIs+DB guards+race tests |
| 24 | Real units/currentstage/pages/OCR/regions/chunks/timing/reconnect/SSEorpoll | Real jobcounts cơ bản | T-013/014/016; no fake progress/ETA |
| 25 | Alllistedread/write/retry/reprocess/cancel/page/block/approve/suspend/rechunk/reindex capabilities+RBAC/OCC/idempotency/rate/OpenAPI | Nativeupload/list/version/preview/source/file/delete/search hiện có | T-010–017 endpointmapping, allnegativecases |
| 26 | Alllogicalentities original/derived/blocks/tables/reviews/index/attempts/audit and backup/retention/recovery | Schema native/S3 cơ bản | T-011–017 additive migrations/staging/rollback, no table perentity bydefault |
| 27 | Uploadmulti/dragdrop/progress/limits/policy/cancel, listfilters/bulk, alldetailtabs,3panelreview/viewers/actions/chunks/history/states | T-011 IT review3vùng/nativeinline đã kiểm; visualviewer/bulk chưa | T-011–016; screenshot/browserdesktopmobile/keyboard/error/permission evidence |
| 28 | Approvedactive-onlyretrieval/authrecheck/suspend/obsolete/noinjection/groundedcitations/allformatrefs/optionalVLM | T-015 query đúng model, ACL recheck sau external call, parent quote khớp citation; T-014 ảnh dev đã qua review | T-013/014 all-format upstream và T-016/018 còn mở; không rollout dữ liệu thật |
| 29 | Authentication/RBAC/tenant/docpermissions/TLS/atrest/IAM/audit/secrets/sandbox/retention/securedelete/noexternalAI | Existingauth+IT/tenant/CSRF/privateS3 cơ bản | T-011–017 and independent security review |
| 30 | Existingmonitoring/alllistedmetrics/timings/cost/GPU/correlation/nohighcardinality/norawcontent | Query/job basiccounts | T-016/017/018 realcounters, no inventedmetrics |
| 31 | Verify candidates/version/license/security/compatibility/benchmark/serving; notmandatoryalllibs | Native deps20skill verified | P9/P15/P17 perT-012–015; no blanket installs |
| 32 | Central config implementedcapabilities/defaultsmart/nativefirst/adaptive/bounded/security | No fakeoptions added | T-011–017 configschemas/startupvalidation; exampleYAML not implementation |
| 33 | Allunit/integration/security scenarios and corpus types | Native regression+synthetic fixtures | T-010–018 tests; device/OOM/crash/actualmodels can't prove bymocks alone |
| 34 | Extraction/review/retrieval/systemmetrics, variants1–6, same dataset/hardware, thresholdapproval | API1 fixture10questions only | T-018 (baseline artifacts noOCRclaim) |
| 35 | Phases0–5 gated, Phase6 conditional, no incomplete productionusers | Nativepart completed | T-010–018 remaining; Q025 localruntime chốt, engine benchmark pending |
| 36 | Every production acceptance bullet, no placeholders, realinfrastructure/dataset | NOT ACHIEVED | T-018 audit; never infer completion from green unit tests |
| 37 | 28deliverablesbelow | PARTIAL | All tasks, checked again atT-018 |
| 38 | Reuse/context/resources/no repeatedfullscan/fullsuite onlycheckpoint/noqualitycut | Quy trình áp dụng | Per-task progress/evidence and notes for failures |
| 39 | Exacttaskprotocol/report/stoponmajorblocker/nohiddenfailures | Quy trình áp dụng | Task reports + PROGRESS; selfsreview != independent |
| 40 | Allengineeringinvariants maintained | PARTIAL until gates | Every task security/traceability/noinvention/noexternalAI |
| 41 | Existingrepo/realcode/tests/stablecheckpoint/persistcontext/notallphasesinonerun | T-008/009done, Q024 extends implementation | Keep goal active across checkpoints until full completionaudit |

## 28 deliverables mục37

| # | Artifact | Nơi và điều kiện xác minh |
|---|---|---|
| 1 | Existing Architecture Analysis | ARCHITECTURE.md audit, cập nhật deltas sau T-009 |
| 2 | Gap Analysis | Matrix này và spec-audit từng dòng, không mặc địnhdone |
| 3 | Target Architecture | ARCHITECTURE.md + ADR, code tương ứng phải tồn tại |
| 4 | End-to-end Workflow Diagram | ARCHITECTURE.md/REMAINING_PLAN, kiểm code không chỉ diagram |
| 5 | PDF Decision Tree | PDF_PROCESSING.md + T-013/014 code/tests |
| 6 | Image Workflow | IMAGE_PROCESSING.md + T-013/014 |
| 7 | Human Review Workflow | HUMAN_REVIEW.md + T-011 |
| 8 | Document State Machine | T-011/016 states+DB/APItransitiontests |
| 9 | Backend Module Architecture | ARCHITECTURE.md + actual modules |
| 10 | Database Schema | Additive migrations + PG/SQLite verification, no destructive rebuild |
| 11 | API Contracts | API_CONTRACTS.md + OpenAPI + HTTPnegative/positive |
| 12 | Canonical Schema | canonical.schema.json versioned + same runtime validation |
| 13 | Chunk Schema | CHUNKING.md + T-015 strictschema/token/source tests |
| 14 | Processing Configuration | T-013–017 centralizedsupportedsettings |
| 15 | Review Policy Configuration | T-010/011 hierarchy/mandatory/invalidation tests |
| 16 | Implemented Source Code | Actual integrations, no unimplemented prod paths |
| 17 | Updated Frontend UI | T-011–016 + browser/keyboard/responsive evidence |
| 18 | Database Migrations | T-011–017 old/new/idempotent/rollbackstaging |
| 19 | Unit Tests | Per-task targeted + contract/properties |
| 20 | Integration Tests | HTTP/SQL/S3/worker/model/UI, fullcriticalroutes |
| 21 | Security Tests | CrossTenant/revoke/stalepermission/maliciousfiles/approval/delete/injection |
| 22 | Benchmark Report | BENCHMARK.md + T-018 actual measured data/holdout/thresholds |
| 23 | Monitoring Configuration | T-017 actualinstrumentation/boundedlabels/redaction |
| 24 | Deployment Documentation | T-017 runbooks, user separatelyauthorizesdeployment |
| 25 | Rollback Strategy | ADR and T-017 actualrehearsal, keeporiginal/oldactive |
| 26 | Known Limitations | PROGRESS.md + remainingitems, nohideunsupportedfeatures |
| 27 | Remaining Risks | Per-task review/independent/hardware/dataset/license evidence |
| 28 | Architecture Decision Records | ExistingADR001–007, add only concrete durable decisions |

## Không thay thế bằng bằng chứng yếu

Adapter không có runtime thật chưa chứng minh OCR/VLM. Unit fixtures không chứng minh accuracy doanh nghiệp. Số test chỉ có ý nghĩa khi đúng scope. “Files exist”, inventory, hashes và green framework checks không thay backend/worker/browser/security/recovery. Cần bằng chứng cho từng rule/gate/format/deliverable mới được đóng mục tiêu Q-024.

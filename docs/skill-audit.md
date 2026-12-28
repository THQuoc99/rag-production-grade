# Nhật ký lựa chọn và kiểm tra skill

**Kiểm cuối T-015:** Đã chạy ngoài sandbox để đọc đúng ACL: `tools/vibe.py check` đạt, 20 skill khóa kiểm đúng nội dung/hash. Không thêm dependency, skill hoặc thay lockfile. Lỗi đọc skill-lock trong sandbox bên dưới là lịch sử môi trường, không phải skill đã bị xóa.

**P9/P17 · T-015/Q-038 · 28/12:** Áp dụng prior-art-research/implement-feature/write-tests/verify-app/repo-conventions/security-review cục bộ. Khảo sát Docling/Chonkie/HF tokenizers và Gemini REST chính thức; chọn tái dùng httpx/Pydantic + custom adapter canonical approved, không cài dependency/skill/lockfile. Gemini Embedding API là runtime dịch vụ mới đã được người dùng duyệt chỉ fake trial, giữ model cũ. Thẩm định/đánh đổi tại [ADR-015](decisions/ADR-015-approved-token-index.md). Skill route thường bị Permission denied skill-lock.json; không suy audit đạt từ lỗi đó. Chưa có người review độc lập.

**T-014 ảnh→VLM→review · 28/12:** Tái dùng implement-feature/write-tests/verify-app/security-review, OCR parser child, Gemini adapter và review/index hiện hành. Không thay stack, dependency, skill hay lockfile. Thay đổi canonical là cộng thêm provenance; không migration DB. Đã tự rà soát quyền tenant/review/lease/nguồn và thêm guard review bị tắt giữa inference, giữ input khi provider lỗi. [Bằng chứng](document-intelligence/T-014-image-review.md). Chưa review độc lập; hạn chế skill-lock permission ghi trước đó vẫn chưa được coi audit đạt.

**P17 · 28/12/2026 · T-014/Q-036:** Thêm backend dịch vụ Gemini REST bên cạnh local; tái dùng httpx/Pydantic đã có, không cài SDK, skill, dependency hoặc đổi lockfile. Dùng prior-art-research, implement-feature, write-tests, verify-app và security-review cục bộ. Đã đối chiếu REST/schema chính thức, ghi lựa chọn/giới hạn tại [hồ sơ thử Gemini](document-intelligence/gemini-vision-trial.md). Kiểm tự động `vibe.py check` đang bị Permission denied khi đọc skill-lock.json; không coi đây là audit skill đạt và không sửa quyền ngoài phạm vi.

**Trạng thái khởi điểm** · Mẫu 1.6.0 có 15 skill lõi. Sáu gói cục bộ và tám lựa chọn GitHub chưa cài. Chưa có phê duyệt, kết quả IDE hay số đo A/B của dự án. Dùng [quy trình cài](../playbook/skill-installation.md) và [hướng dẫn chọn](../playbook/skill-routing.md).

**Lịch sử ngày 24/12/2026** · 19 skill trong repo gồm 15 lõi và 4 gói ngoại tuyến đã cài theo [Q-004](questions.md). Hai gói React/Next.js và Redis cùng các nguồn GitHub chưa cài. Mỗi gói bổ sung chỉ chứa hướng dẫn Markdown, không cấp quyền chạy lệnh hoặc truy cập dữ liệu.

## Đề xuất và quyết định

Thêm một dòng cho mỗi skill. Tham chiếu [câu trả lời](questions.md) thật. Dùng trạng thái đề xuất, chờ, duyệt, từ chối, đã cài, bỏ qua, lỗi hoặc đã gỡ. Không lưu token và thông tin riêng tư trong log.

| Ngày và ID         | Task, stack, nhu cầu                                    | Skill, nguồn, bản/commit                                                                               | Giấy phép, file, rủi ro                                                 | Đề xuất và đánh đổi                                     | Quyết định, người duyệt, Q-ID                             |
| -------------------- | -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- | --------------------------------------------------------------- | --------------------------------------------------------------- |
| 24/12/2026 · SA-001 | FastAPI, PostgreSQL/pgvector, RAG theo SPEC 2.0          | 15 core · Vibecoding 1.6.0                                                                              | `SKILL.md`, lock khớp; chưa kiểm IDE                                  | Giữ; đủ cho tiếp nhận và review                           | Không cần duyệt thêm                                        |
| 24/12/2026 · SA-002 | Task API/DB/RAG sau Q-001                                | `fastapi-development`, `postgresql-design`, `rag-engineering` · gói cục bộ 1.4.0               | Giấy phép project; mỗi gói một `SKILL.md`; cần review trước cài | Có thể bổ sung theo task, nhưng bộ lõi vẫn dùng được | Chỉ đề xuất. Giữ 15 skill lõi trong lần tiếp nhận này |
| 24/12/2026 · SA-003 | Kiểm hợp đồng HTTP và OpenAPI                       | [fastapi-development](../.agents/skills/fastapi-development/SKILL.md) · templates/skill-packs.json 1.4.0 | project · SKILL.md · đã rà nội dung                                  | Bổ sung kiểm API cho T-002                                    | Đã cài theo Q-004                                            |
| 24/12/2026 · SA-003 | Rà phân quyền, giao dịch và migration trên DB thử | [postgresql-design](../.agents/skills/postgresql-design/SKILL.md) · templates/skill-packs.json 1.4.0     | project · SKILL.md · đã rà nội dung                                  | Bổ sung kiểm DB cho T-002                                     | Đã cài theo Q-004                                            |
| 24/12/2026 · SA-003 | Rà truy xuất, trích dẫn và quyền đọc             | [rag-engineering](../.agents/skills/rag-engineering/SKILL.md) · templates/skill-packs.json 1.4.0         | project · SKILL.md · đã rà nội dung                                  | Chọn cho công việc retrieval                                 | Đã cài theo Q-004                                            |
| 24/12/2026 · SA-003 | Rà image, Compose và volume                            | [docker-development](../.agents/skills/docker-development/SKILL.md) · templates/skill-packs.json 1.4.0   | project · SKILL.md · đã rà nội dung                                  | Chọn khi thay đổi đóng gói                                | Đã cài theo Q-004                                            |

## Kết quả thực thi

| ID     | Lệnh, mã nhóm, đường dẫn                                                                              | Lockfile và audit                              | IDE, ca dùng và ca loại                                                    | Eval và chủ sở hữu   | Kết quả, lỗi, hoàn tác                              |
| ------ | ------------------------------------------------------------------------------------------------------------ | ----------------------------------------------- | ----------------------------------------------------------------------------- | ------------------------ | -------------------------------------------------------- |
| SA-001 | `skills list`, `skills audit`, route API và security                                                    | 15/15 khớp; không phát hiện thừa/sai hash  | IDE và hiệu quả A/B chưa đo                                              | Chưa gán               | Đạt kiểm toàn vẹn, không chứng minh chất lượng |
| SA-002 | `skills plan`, `skills inspect ... --show`                                                               | 3 gói cục bộ khớp hash registry             | Chưa cài, chưa thử IDE                                                    | Chưa gán               | Giữ nguyên bộ lõi; nguồn GitHub chưa kiểm         |
| SA-003 | `skills inspect --show` và `skills install` cho 4 tên trên · b7f838c8efa25319ca26 · .agents/skills/ | `skills audit` khớp 19/19, tham chiếu Q-004 | Đọc được cả 4 tệp. Đã thử chọn bằng CLI. Chưa kiểm IDE tự nạp | UNMEASURED · chưa gán | Đã cài cục bộ, không thay 15 skill lõi            |

### Kiểm cách chọn theo P16

Các lệnh dưới đây chạy sau `python -B tools/vibe.py skills`. Chỉ kiểm danh sách hướng dẫn được chọn, chưa thực thi task hoặc đo hiệu quả A/B.

| Lệnh                                                                              | Kết quả với 4 gói vừa cài                                  |
| ---------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| `route feature --text "T-002 FastAPI PostgreSQL tenant KB site ACL" --risk high` | Chọn FastAPI và PostgreSQL, kèm security-review của bộ lõi |
| `route ai --text "RAG retrieval"`                                                | Chọn RAG                                                        |
| `route setup --text "Docker Compose"`                                            | Chọn Docker                                                     |
| `route docs --text "FastAPI PostgreSQL Docker RAG"`                              | Không chọn gói chuyên môn nào cho công việc tài liệu   |

Đối chiếu [registry](../skill-registry.yaml), [lockfile](../skill-lock.json) và file thật trước và sau lần cài, đổi nhánh hoặc nâng cấp. Ghi riêng kết quả kiểm toàn vẹn, khả năng IDE nạp đúng skill và hiệu quả [A/B](../evals/README.md). Nếu chưa đo, ghi “chưa đo”. Quyết định tái sử dụng mã ứng dụng theo P9 lưu trong [ADR](decisions/README.md) hoặc PR tương ứng.

## 24/12/2026 · M4 và Q-013

- P17 kiểm kê và kiểm toàn vẹn 19/19. P16 định tuyến feature cho T-006 và kiểm thêm mức cao với quyền người dùng. Bộ lõi hỗ trợ triển khai, kiểm thử, xác minh và rà bảo mật. Chưa khóa skill riêng cho Next.js. IDE và hiệu quả A/B chưa đo.
- Đề xuất P15 cho lần sau là `react-nextjs` 1.4.0 trong `templates/skill-packs.json` theo giấy phép dự án. Nguồn cục bộ giảm phụ thuộc bên ngoài. Để rà thiết kế và tiếp cận, có [frontend-ui-engineering và accessibility-engineering](https://github.com/addyosmani/agent-skills) theo MIT, registry ghim `57d90c8b288b6d87787e6451f24af6e095ef4488`. Hai bộ có phần checklist trùng, cần tải và kiểm hash trước khi dùng. [Web Design Guidelines của Vercel](https://github.com/vercel-labs/agent-skills) là lựa chọn tham khảo, chưa ghim ở đây.
- Chỉ khảo sát. Cài sẽ ghi vào repo và thay khóa skill, nguồn ngoài cần quyền tải. Chưa cài, chưa cấp quyền chạy mã ngoài hoặc đổi lockfile. Giữ bộ hiện có tránh thay quy trình giữa T-006.

## 25/12/2026 · T-007/T-008

P17 giữ19/19 hash skill. P16 route feature high cho FastAPI/PostgreSQL/canonical/UI chọn bộ đang có, đã đọc repo-conventions/prior-art/implement-feature/write-tests/verify-app/code-review/security-review và gói FastAPI/PG. Không cài skill UI hoặc dependency mới, không thay lockfile. P9 pypdf/python-docx/Pydantic giữ phiên bản cài đặt, giấy phép theo metadata và nguồn chính thức. Hiệu quả A/B và IDE chưa đo. T-008 theo Q-020/Master41, phase model cần quyết định riêng.

## SA-004 · 25/12/2026 · Tiếp DI-02, P15 làm rõ nguồn

Đã chạy list/plan/route high/audit (19/19) và inspect --show cho frontend-ui-engineering, accessibility-engineering, tdd. Đọc cả SKILL và các file tham chiếu/license có trong allow-list ở đúng commit; hash khớp. [Review chi tiết](../artifacts/skill-review/20261225/review.md), bản đọc đầy đủ inspect.txt cùng thư mục.

Đề xuất cài duy nhất frontend-ui-engineering @57d90c8b288b6d87787e6451f24af6e095ef4488, MIT,3file. Inspect đúng tập có mã b84b05a346483f2bac48, chưa cài, chờ Q-021. Giữ skill backend/write-tests/verify-app hiện có. TDD chưa chọn vì trùng và cần xử lý test-seams/codebase-design companion; accessibility chưa chọn vì script/agent ngoài gói và toolchain chưa kiểm.

Đây là bước đã đọc và kiểm nguồn, chưa phải kiểm IDE/hiệu quả A/B hoặc “đủ production”. Không đổi lockfile, không thực thi lệnh mẫu npx. Ghi vấn đề allow-list/reference vào VB-002 ở sổ nâng cấp ngoài repository, tại `D:\cun\Starter-v1.6\note..md` trên máy làm việc. Sổ này không nằm trong bản clone của CI; đây là tham chiếu vị trí local, không phải liên kết tài liệu được phân phối cùng repo.

## SA-005 · 25/12/2026 · Q-021 đã duyệt và cài

Đã cài frontend-ui-engineering đúng commit57d90c8b288b6d87787e6451f24af6e095ef4488/ba file MIT, inspect đúng tập b84b05a346483f2bac48, refQ-021. Audit20/20 khớp, routefeatureNext.js chọn skillUI, routebackend/securityreview không chọn UI. Đã mở SKILL và checklist từ vị trí cài; đang áp dụng T-009. Chưa kiểm IDE tự động nạp, screenreader/axe hoặc hiệu quả A/B; không coi việc cài là chứng nhận WCAG/production. Không cài accessibility/TDD, không thực thi npx/script hoặc thêm toolchain theo ví dụ.

SA-005 đã áp dụng thực tế frontend-ui-engineering trong T-009: tách TextFileInput, dùng form/select/dialog hiện có, capability/loading/error/keyboard/escaped content. Browser8nhóm đạt, 4width320/768/1024/1440 không tràn ngang, native select có tên trong AX tree. Chưa đo IDE tự nạp, A/B, NVDA/axe; không suy WCAG đầy đủ. Audit20/20 và route thường/nhạy cảm đã kiểm, không cài thêm skill.

## SA-006 · Q-024 phần còn lại Master

P17 trước đổi runtime DOC: thẩm định LibreOffice/UNO Linux tách Windows app theo ADR-011/Q-028. Research dùng20skill hiện có, không cài skill; base/app/runtime/lockfile chưa đổi. Scripts chỉ đọc registry/APT metadata và notices từ archive, không install/execute candidate. Q-028 chờ nhóm pin cụ thể và chỉ dữ liệu giả; distribution/security clearance còn mở, không ghi candidate là runtime đã cài.

T-012 native dùng stack có sẵn, không cài/đổi lockfile. P17 runtime inventory bổ sung tài nguyên Office XSL hiện có: static hash/template/extension inspect, chưa chạy và chờ Q-027/ADR-009 vì phụ thuộc tùy chọn có ràng buộc giấy phép/portability. Không biến quyền Q-025 local thành quyền dùng mọi runtime.

Lượt fidelity áp dụng thêm docker-development đã có để khảo sát converter; đọc guest RAM bằng container image đã có, không kéo/build/cài image mới. Chưa kích hoạt LibreOffice/UNO. Parser v3 chỉ tái dùng python-docx/lxml/Python, không đổi stack/skill/lockfile; audit20/20 vẫn khớp. Các manifest có baseline giữ SHA ở protected-manifests.json của T-012, không xem đây là full dependency/CVE audit.

T-011 đã áp dụng skillUI/backend/tests/verify/security hiện có, audit20/20; không cài skill hoặc runtime dependency mới. Thiếu browser transport ở venv được giải quyết bằng Python hệ thống đã có websocket, không thêm toolchain. P9/P17 nhóm runtime mới ở ADR-008/Q-026: đã dry-run/static hash/license/advisory, chưa cài/activate; đây là đề xuất cần xác nhận cụ thể theo AGENTS, không hỏi lại Q-025.

P17 audit20/20, routefeaturehigh FastAPI/PG/canonical/review chọn prior-art/repo/backend/PG/RAG/implement/write-tests/verify/code/security. Đã đọc các skill hiện có; T-010 tái dùng Pydantic/SQL/HTTP không cần cài mới. Frontend-ui-engineering sẽ dùng cho T-011 UI. P9 runtime được ghi riêng RUNTIME_RESEARCH.md theo Q-025local, không cài Pillow/PDFium/model khi chưa thẩm định/duyệt nhóm cụ thể. Không dùng audit hash để tuyên bố quality/IDE/production.

### P17 update · Q-028 converter image

Q-028 đã cho phép nhóm LibreOffice/UNO 26.8.3.1 trong image Docker local, chỉ dữ liệu giả/sandbox. Lock ở tools/doc_converter/packages.lock.json, không sửa requirements Python, lock ứng dụng hoặc 20 skill. Build xác minh 201/201 archive size/SHA và version; image có 232 package kể cả base. Harness kiểm network none/read-only/nonroot/cap-drop/no-new-privileges/resource limits; lượt cuối còn giải mã và so byte/hash DOCX dẫn xuất, tạo password DOC giả và xác nhận fail-closed/container cleanup. Distro tracker 249 row/35 source chưa clear callpath nên chưa có security/legal clearance; macro/external-link fixtures và production chưa chạy. P17 không chứng nhận an toàn production và cần rà lại khi đổi lock/runtime.






### P17 · Q-026 OCR runtime đã duyệt

Người dùng duyệt đúng19wheel/3model theo ADR-008, chỉ dev/benchmark cô lập. skills list/audit20/20; route feature high dùng prior-art/repo/FastAPI/implement/tests/verify/code/security, bổ sung rag-engineering và performance-review đã có. Không cần cài skill mới, skill-lock không đổi; IDE chưa thử lại. Đã khóa extras/ocr.lock, khai báo optional OCR extra, pip dry-run đúng nhóm/hash; cài .venv với require-hashes/no-deps và kiểm19version+3model SHA. pip check đạt. CPU smoke chạy nhưng Việt có lỗi dấu/mất chữ, không coi accuracy đạt; chưa mở capabilities/production. Xem ../artifacts/T-013/runtime/verification.md.

### P17 · T-013 end-to-end và đề xuất runtime tiếp theo

Đã route feature FastAPI/Next/OCR/PDF, đọc implement-feature/write-tests/verify-app/security-review/frontend-ui-engineering và reuse nguồn đã duyệt. Audit20/20 khớp, không cài skill. Thay đổi cấu hình build Next cpus1 và detector max/1600 không thêm dependency hoặc lockfile; schema/OpenAPI xuất từ model runtime. Q-026 đúng19wheel/3model giữ nguyên. Lượt kiểm alphabet phát hiện Latin thiếu nhiều chữ Việt: Q-030/ADR-013 đề xuất2file model/dict, chưa tải/chạy weights; dictionary text chỉ đọc thẩm định. Q-029/ADR-012 đề xuất3artifact VLM, chưa tải/chạy/cài. Cả hai là quyết định mới, không suy quyền từ Q-026, không tự thay provider. Full219/218/1 và harness5/5 là chức năng dev, không phải accuracy/security clearance. Bằng chứng artifacts/T-013/image-workflow và review metadata T-013/recognizer-review, T-014/runtime-review.

### P17 · T-012 ảnh nhúng DOC/DOCX

Áp dụng repo-conventions/implement-feature/write-tests/verify-app/code-review/security-review/frontend-ui-engineering đã đọc. Tái sử dụng đúng Q-026 engine/3model và Q-028 converter; không thêm dependency/model/skill/lockfile hoặc đổi stack. Picture raster-v2 và optional canonical schema có version/tests, v1 vẫn đọc được. Q-030/Q-029 chưa duyệt. Bằng chứng artifacts/T-012/docx-pictures; audit20/20, không suy production clearance từ hash.

### P17 · T-013 PDF visibility correction

Route feature và áp dụng các skill trên, tái dùng bounded inspector/Q-026; không đổi stack/dependency/model/skill/lockfile/schema. Version hybrid-v2 cho semantics mới. Q-030/Q-029 chưa duyệt; không tải nhóm mới. Bằng chứng artifacts/T-013/pdf-layer-trust.

### P17 · T-013 hybrid-v3

Áp dụng lại repo-conventions/implement-feature/write-tests/verify-app/code-review/security-review và prior-art đã có. Bổ sung helper audit trong bounded parser, profile hybrid-v3; tái sử dụng đúng pypdf/PDFium và Q-026 OCR, không thêm dependency/model/skill/lockfile hoặc đổi stack/schema. P9 không cần vòng engine mới vì không thay renderer/tokenizer/provider. Q-030/Q-029 vẫn chưa duyệt; không cài từ goal continuation. Bằng chứng artifacts/T-013/pdf-layer-quality và audit20skill cuối ở checks.log. Chưa chứng minh production từ unit hoặc hash.

### P17 · T-013 unsigned16

Giữ đúng19wheel/3model Q-026, không thêm dependency/skill/lockfile/stack. Tái sử dụng decoder hiện có và scalar NumPy uint32; không ImageMath mode I hoặc loader URL. Compatibility entry chỉ với Pillow13.0.0/table match trong child, RLock/restore và unit failure controls; không sửa package cài hoặc fallback provider. Source normalization optional+typed, runtime schema/OpenAPI sinh lại, TS thêm nullable type; không SQL migration/API1 change. Route implement/tests/verify/repo/security/code và prior-art đã có; audit20skill cuối ở checks.log. Bằng chứng artifacts/T-013/uint16-images. Q-030/Q-029 chưa duyệt; hỗ trợ16bit không chữa alphabet Việt hoặc cấp quyền production.

### P17 · Q-030 đã duyệt riêng

Người dùng “Chỉ duyệt Q-030”; đã tải/kiểm đúng2file ADR-013, không thêm wheel/skill/lockfile. Audit20/20, route thường UI và nhạy cảm OCR chọn đúng nhóm; IDE/chất lượng skill chưa đo lại. Áp dụng performance-review/implement/tests/verify/code/security/repo/prior-art đã có. P9 tái dùng RapidOCR3.10.1/ORT1.32.0, explicit rec_keys_path và lazy-init trước inference; không chạy code upstream hoặc thêm ONNX package. Static inspector dùng protobuf đã duyệt, không thay full ONNX checker. Profile vi có CTC/order/hash guard và dictionary hash trong provenance; benchmark16ảnh ghép cặp,8test tập trung đạt. Q-029 chưa duyệt, không dùng quyền Q-030 để tải VLM. Giấy phép/advisory/security production chưa clear. Bằng chứng artifacts/T-013/vietnamese-runtime.

### P17 · hybrid-v4 không đổi runtime

T-013 tiếp Q-024/Q-026/Q-030, giữ19wheel,3model gốc+2file Việt, không thêm dependency/model/skill/lockfile/schema. Audit20/20 khớp. Áp dụng systematic-debugging/write-tests/verify-app/code-review/security-review và skill routing có sẵn. P9 dùng ContentStream inspector/PDFium/OCR đã duyệt, đọc registry pypdf6.21.4 và upstream/Adobe painting model; không chọn replacement hoặc chép code bên ngoài. Shared chronology không reset q/Q, hybrid-v4 versioned; RED11subcase→targeted30/30 actual dev OCR/review/citation. Default native chưa guard được ghi explicit. Q-029 vẫn đang chờ, không cài VLM/IDE/skill khác.

### P17 · Q-029 local VLM runtime · 27/12/2026

Q-029 đã duyệt đúng3artifact ADR-012 cho dev/benchmark, không thêm Python wheel/skill/lockfile. CLI/runtime tách trong tools/vlm-q029; bản pin và hash ở artifact T-014. Đã chạy `skills list`, `skills audit` (20/20 khớp), route feature medium cho PDF và route review high cho VLM; nhóm có sẵn gồm prior-art/repo/implement/write-tests/verify/code/security. Không phát hiện skill sai hash hoặc trùng mới. Chưa đo IDE, hiệu quả A/B hoặc chất lượng skill; không đề xuất cài thêm chỉ để chạy model. Runtime probe exit0, synthetic inference chưa đạt do memory/admission, không phải production/security clearance. Q-027 Office XSLT vẫn mở và độc lập.

### P17 · T-013 hybrid-v5 tái dùng PDFium

Không đổi stack, dependency, model, skill hoặc lockfile: dùng pypdfium2 5.16.0 đã pin trong OCR extra Q-026, API object order/bounds và bounded parser child. P9 đối chiếu runtime đã cài với tài liệu PDFium về `get_objects`/`get_bounds`; không cài thư viện geometry khác. Route feature medium và review high đã chạy, audit20/20 khớp. RED image/stroke→targeted22/22 actual OCR/API và full278/277pass/1skip PG DSN với Q-028 pin; self review, không tuyên bố redaction/production. [Evidence](../artifacts/T-013/pdf-geometry/verification.md).

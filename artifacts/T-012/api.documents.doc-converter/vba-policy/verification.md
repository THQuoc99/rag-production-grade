# T-012 · DOC/VBA source-import policy · 26/12/2026

Workflow mới: `.venv\Scripts\python.exe -m scripts.check_doc_vba_workflow` đạt **2/2 test, 0 skip**, gồm canary này và hồi quy DOC synthetic trước. [workflow-result.json](workflow-result.json), [workflow.log](workflow.log), [request/response evidence](workflow.json). Test tái dùng cùng helper kiểm original/derived/review thay vì nhân đôi staging logic. Parser child/converter pin thật → worker → canonical/source asset/review needs_review; original byte giữ nguyên, derived SHA khớp và không có VBA project; chưa approve không có chunks/hits. Resolve/approve rồi worker resume, reader search/citation đúng text, không có source macro/canary marker trong canonical. Public DOC upload vẫn 415; fixture chỉ thay quarantine trong DB thử cô lập. Transport ASGI, SQLite và in-memory ObjectStore; không gọi đây là HTTPS/PostgreSQL/S3 mới. Chỉ đổi test/harness/docs, không đổi app/bridge/image/dependency nên giữ full201/200/1 và PG29/0 checkpoint trước, không chạy lại. Nhận xét chưa chạy workflow ở phần giới hạn bên dưới nay là lịch sử trước hai ca này.

**PASS for this reviewed DOC/VBA canary on the pinned LibreOffice image. Master/T-012 remain PARTIAL.** No app/image/bridge/dependency/skill/lockfile changes; public DOC remains disabled, no real documents or production.

P9 compared LibreOffice QA form-field macros with Apache POI SimpleMacro.doc, whose VBA source is published alongside the document. Chose the latter at immutable commit d3668ff1208993a6d56305b6a089b415532372f5. [Provenance](third-party/provenance.json), [LICENSE](third-party/LICENSE), [NOTICE](third-party/NOTICE), [modification notice](MODIFICATIONS.md). This is fixture reuse, not installation of POI/JVM. [Upstream source](https://github.com/apache/poi/blob/d3668ff1208993a6d56305b6a089b415532372f5/test-data/document/SimpleMacro.vba).

Static review used existing UNO OLE storage reader without calling the Word document loader. A bounded fixture-only MS-OVBA decompressor identified both source modules; Module1 matches the published test macro, ThisDocument contains attributes without procedures. Encrypted DOC flag is absent. No project password/security fields were decoded or bypassed. [Source review](source-review.json), [MS-OVBA format](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-ovba/4742b896-b32b-4eb0-8372-fbf01e3c65fd). This analysis code is not an application parser.

Generator reused the bounded CFB mapping already in the repository to change only the reviewed Module1 source and its stream size, retaining original file length and source offset. Writing through OLE UNO replaceByName hung at replacement; the deadline and cleanup stopped it. The byte-edit path succeeded without extending the deadline or changing sandbox controls. [Generation](canary-generation.json), [modified fixture](synthetic-autoopen.doc).

## Actual automatic execution controls

| Hidden | Macro mode | AutoOpen marker | AllowMacroExecution |
|---|---|---|---|
| true, actual bridge.Session.load | NEVER_EXECUTE | absent | false |
| false, trusted control | NEVER_EXECUTE | absent | false |
| false, trusted control | ALWAYS_EXECUTE_NO_WARN | VBA_RAN | true |

[Observation and assertions](observation.json) now record PASS_DOC_VBA_SOURCE_IMPORT_ONLY. All three reloads expose exactly Project.Module1/ThisDocument; imported Module1 contains the canary AutoOpen and no upstream TestMacro. No direct macro invocation is used. Runtime is headless; hidden=false is confined to the positive test control, not app code. The test entrypoint is trusted Python stdin; image/OS guards are verified by the shared harness, and actual bridge.Session.load is used for the first case.

Commands use `.venv\Scripts\python.exe`: `-m scripts.research_doc_vba_fixture`, `-m scripts.check_doc_vba`, `-m scripts.check_doc_vba_policy`. Results and final checks are recorded in checks.log. Ruff/Black check four new Python files. Full backend 201/200/1 and PostgreSQL 29/0 skip remain the [previous checkpoint](../macro-policy/verification.md); no app change justified rerunning those suites.

Limits: original compiled cache is retained, so no claim of Microsoft Word/p-code equivalence or all VBA payloads. This confirms the target LibreOffice source-import path and automatic execution policy for this canary, not every macro/event/provider. Application parser/worker/review was not rerun with this particular fixture. DDE/HTTP/linked images, visual fidelity, executor/daemon boundary, production security clearance and real corpus remain open; Q-026/Q-027 still pending. Self code/security review only, no independent reviewer. No Git repository at project root; fingerprints are scoped checkpoint evidence, not a Git diff.

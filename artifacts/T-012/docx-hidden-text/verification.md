# T-012 · DOCX hidden text checkpoint (27/12/2026)

Microsoft Open XML describes `w:vanish` as hidden text; it can be set on a run or inherited through styles. Source: https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.vanish?view=openxml-3.0.1

Before the change, synthetic DOCX with visible text plus a hidden canary entered native extraction without a `Problem` for both direct and inherited style cases. See `red.log`. An initial blanket style guard then rejected a document containing only an *unused* hidden style; `unused-style-red.log` records that false positive. The final guard checks direct content, defaults, referenced styles and their `basedOn`/`link` ancestry. It rejects enabled `w:vanish` before canonical extraction. Explicit false values and unused hidden styles remain readable.

Native reader identity advanced to `documents-docx-structure-v8`; picture reader advanced to `documents-docx-pictures-v4/ocr-v2`. Previously approved snapshots do not change automatically. They require deliberate reprocessing and review if affected.

- Targeted DOCX and ASGI review/search: 54/54 passed. Hidden content produces `unsupported_docx_hidden_text` and no file/review/index exposure.
- Global Black `--check` and Ruff `check`: six touched Python files passed. The `.venv` does not contain these developer tools; no package was installed.
- Backend without converter: `20261227T070448Z/tests.log`, 302 tests, 296 passed, 6 skipped, exit 0. The six scoped source SHA-256 values in `before.json` and `after.json` match; `result.json` records the command and scope. Synthetic SQLite/in-memory store only.

This proves bounded fail-closed behavior for the tested `w:vanish` cases, not complete Word display fidelity, every OOXML visibility feature, historical snapshot remediation, converter/Docker integration or production readiness. T-012 and Master remain open.

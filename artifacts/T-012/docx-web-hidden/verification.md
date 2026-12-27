# T-012 · DOCX web view visibility checkpoint (27/12/2026)

[Microsoft Open XML documentation](https://learn.microsoft.com/en-us/dotnet/api/documentformat.openxml.wordprocessing.webhidden?view=openxml-3.0.1) says `w:webHidden` hides run text in web page view and should not affect normal paginated view. This application has no declared DOCX display mode that resolves that difference. The native extractor previously emitted the text as an ordinary source.

`red.log` records two failing subcases: direct `w:webHidden` and a referenced character style containing it. The final guard rejects enabled `w:webHidden` in content, defaults, referenced styles and their `basedOn`/`link` ancestry before canonical extraction. An unused web-hidden style remains readable. This is a conservative ambiguity policy, not a statement that the text is hidden in paginated Word view.

Reader identities advanced to `documents-docx-structure-v9` and `documents-docx-pictures-v5/ocr-v2`; approved historical snapshots are not changed. Reprocessing and review require a separate deliberate policy.

- Targeted DOCX and ASGI review/search: 55/55 passed, including failed job with no file, review or indexed search hit.
- Global Black `--check` and Ruff `check`: five touched Python files passed; no dependency installed.
- Backend without converter: `20261227T071222Z/tests.log`, 303 tests, 297 passed, 6 skipped, exit 0. The six scoped source SHA-256 values in `before.json` and `after.json` match; `result.json` records the command and synthetic SQLite/in-memory scope.

No Docker converter, real corpus, Word rendering comparison, independent review or production acceptance was proven here. T-012 and Master remain open.

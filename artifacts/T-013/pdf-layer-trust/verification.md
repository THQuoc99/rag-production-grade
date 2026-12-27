# T-013 · Invisible PDF text layer (development hybrid)

26/12/2026. Synthetic only; existing Q-026 models and installed pypdf/PDFium. No dependency, model, skill, lockfile or schema change. This is self code/security review, not independent review or production acceptance. No Git at project root; hashes are scoped evidence, not a repository baseline.

## Defect and correction

`red.log`: one regression with two failing subcases, text rendering modes3 and7. Actual pypdf extraction returned HIDDEN-CANARY-999 and the previous hybrid reader retained it. Actual local OCR still read the visible invoice. Matching two text extractors did not prove the native text was visible.

The existing bounded content inspector now optionally audits Tr operators recursively through painted Form XObjects. Any nondefault text rendering mode conservatively makes the entire page untrusted; invalid rendering-mode operands are rejected. Native sources, headings and table inference from that page are excluded. The bounded child OCRs the rendered page without masking the untrusted native layer. All prior budgets remain. The hybrid profile is documents-pdf-hybrid-v2; ordinary pure-native PDF still returns the original native reader and does not create an OCR engine. This audit is explicitly enabled by the development hybrid path; the default native reader is preserved.

P9 reuse: extend the existing inspector and approved pypdf/PDFium/RapidOCR adapter. No new library, copied external implementation or alternate OCR provider is required; registry/GitHub candidate selection is not applicable to this local correction. P17: installed stack/model/skill locks unchanged.

## Verification scope

`python -m scripts.check_pdf_visibility` runs PDF/source-contract unit tests plus actual API→worker→bounded OCR child→canonical→review→approval→index→search/citation on temporary SQLite and in-memory storage. Unit fixtures include modes3/7, a painted nested Form and an invisible-only page. The workflow checks actual rendered white pixels at the canary position, preserved original bytes, mandatory review, and no canary in canonical/review/search/citation. Evidence: green.log, result.json, workflow.json. Measured result: **11/11 tests,0skip,67.905s**, exit0; green.log/result.json/workflow.json. Full regression is recorded separately in full-suite.log at its exact source snapshot full-source.json.

API1 local evaluation (`python -m app.evaluation.run`, without --configured) exited0; api1-evaluation.json retains four retrieval-mode reports using local hash embeddings/extract generator and temporary DB. It is an API1 fixture check, not OCR or enterprise accuracy acceptance.

Existing source permissions, byte identity and review rules are reused. No authentication or deployment configuration changed. New tests do not use a fake inference result.

## Limits

This is not complete PDF visibility analysis. Default native parsing is unchanged. Nondefault modes that legitimately stroke or clip visible text also conservatively fall back to OCR in development. White-on-white text, transparency/ExtGState, occlusion, optional-content groups, duplicate layers, arbitrary misleading Unicode mappings and complex reading order remain unproven. OCR may err; mandatory review remains. Q-030 recognizer and Q-029 VLM are still unapproved; no new weights downloaded or executed. T-013 and the overall Master remain open.

## Final checkpoint

Full `python -m unittest discover -s tests -v` with the approved pinned converter enabled: **242 tests,241pass/1skip PostgreSQL DSN,0fail/0error,367.746s,exit0**. full-suite.log/full-result.json; all seven files in full-source.json match final source, no post-run application changes. Final lint/format/check_repo/vibe/skills/plan evidence is in checks.log. The first docs check found a source-current.json link before that file had been written; subsequent checks after snapshot creation pass, and the failed attempt is retained. This was an evidence-ordering issue, not an application failure.

Combined current evidence: DOC/DOCX pictures targeted16/16 and Edge8groups at T-012/docx-pictures; PDF visibility targeted11/11; full242/241/1 after both changes. No new PostgreSQL/S3 validation for these branches; no CI, independent review or production approval. No own doc-convert container remained in the final read-only Docker listing.

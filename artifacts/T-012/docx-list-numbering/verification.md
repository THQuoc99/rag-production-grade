# T-012 · DOCX list numbering (`w:lvlOverride` & `w:numStyleLink`) (28/12/2026)

`Reader.numbering_info` in `app/ingest/docx_structure.py` previously read `<w:lvl>` only directly from `<w:abstractNum>`, ignoring `<w:lvlOverride>/<w:lvl>` on `<w:num>` and `<w:numStyleLink>` on `<w:abstractNum>`.

- **RED:** Three new synthetic unit tests in `tests/unit/test_docx_structure.py` failed as expected (`w:lvlOverride` returned the base `abstractNum` format/pattern, `w:numStyleLink` omitted `format`/`pattern`, and a `w:numStyleLink` cycle did not fail closed).
- **Implementation:** Added `_numbering_style_num_id` and `_numbering_level_definition` in `app/ingest/docx_structure.py` to apply `<w:lvlOverride>/<w:lvl>` precedence (falling back to `abstractNum` when only `w:startOverride` is present), resolve `<w:numStyleLink>` through `styles.xml` `pPr/numPr/numId`, and fail closed (`invalid_docx_numbering`, HTTP 422) on cycles or depth >= 16.
- **Cache identity & API 1.0:** Advanced reader identities to `documents-docx-structure-v10/docx1.2.0` and `documents-docx-pictures-v7/ocr-v2`. Canonical schema and API 1.0 contracts are unchanged; historical snapshots are not modified.
- **Verification (synthetic fixtures, no images/OCR/DOC converter):**
  - Targeted DOCX suite (`test_docx_structure.py`, `test_docx_fidelity.py`, `test_docx_fields.py`, `test_docx_sections.py`): 52/52 passed.
  - Integration review workflow (`tests/integration/test_review.py`): 24 ran, 20 passed, 4 skipped (converter/PostgreSQL not configured).
  - Unit suite (`unittest discover -s tests/unit`): 176 ran, 162 passed, 14 skipped.
  - `python -m scripts.check_repo`: passed (54 lessons, local links, 15 API paths, auth, canonical JSON Schema).

No DOC converter, OCR/T-013, real corpus, Word rendering comparison, independent review, or production acceptance was proven here. `docs/status.md` and `docs/backlog.md` were intentionally left untouched to avoid conflicts during parallel integration; T-012 remains open.

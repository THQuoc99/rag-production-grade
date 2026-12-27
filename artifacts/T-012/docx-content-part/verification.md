# T-012 · DOCX contentPart source fidelity · 27/12/2026

## Failure and correction

`red.log` records a synthetic DOCX with an ordinary paragraph plus a
`w:contentPart` relationship element. The native reader returned the paragraph
and silently omitted the unsupported embedded content. The single RED test
failed because no `Problem` was raised; the paragraph-only control remains
readable.

`docx_guards.check` now rejects `w:contentPart` with
`unsupported_docx_content` before any canonical source is produced. The
native DOCX reader identity moved from structure-v6 to structure-v7 and the
picture branch from pictures-v2 to pictures-v3 so a new read cannot reuse the
old trust semantics. No Office relationship or external target is opened.
Existing snapshots are not rewritten; affected previously approved documents
would need an explicit reprocessing policy and review before replacement.

## Verification scope

- Unit DOCX structure/sections/images/fidelity: 49/49 after the guard change.
- Targeted ASGI rejection and rich DOCX positive path plus unit fidelity:
  8/8; failed upload exposes no file, review or search hit for the canary.
- Ruff and Black on five touched Python files: passed.
- Backend regression without pinned DOC converter:
  `20261227T064630Z/tests.log` records **297 tests, 291 passed, 6 skipped**
  for the declared PostgreSQL DSN and Q-028 converter, zero failures/errors,
  Python exit 0. `result.json` and before/after SHA-256 manifests confirm
  five touched Python files stayed unchanged throughout the run. This run
  does not exercise the Docker converter or a real PostgreSQL/S3 deployment.

This is a source-fidelity guard, not DOC/DOCX production acceptance. It does
not establish support for embedded content parts, broad Word layout, real
corpus thresholds, converter sandbox with Docker, or independent review.

# T-013 · Hybrid-v5 late image/stroke overlap

Scope: approved Q-024/Q-026/Q-030 development PDF hybrid, synthetic inputs only.
No new dependency, model, skill, lockfile, API schema or migration. Default native
reader and API 1.0 contract remain unchanged.

## Failure and correction

`geometry-red.log` shows two failing subcases before the change: a white raster
covering text and a thick later stroke still left that text trusted as native.
The earlier blanket fallback on any later image/stroke was reverted because it
failed four mixed-PDF controls. The new path uses the installed PDFium 5.16.0
page object order and bounds for late image/stroke candidates; only an overlap
with prior text makes the page use rendered OCR. Parser disagreement, invalid
bounds or the 10,000-object/5,000-text/200,000-comparison limits fall back
conservatively. Filled paths still use the v4 chronology guard.

## Verification in progress

`python -m scripts.check_pdf_geometry`: 22 tests, zero failures/errors/skips,
63.641s, scoped source unchanged at that checkpoint (before the later
comparison-count ceiling). Direct image/stroke overlap, separated
paint and paint before text are distinguished. A nested raster cover follows
actual bounded OCR through ASGI, mandatory review, approved index/search and
citation; the hidden canary never appears and preview top pixels are white.

The first full run had 278 tests, 0 failures/errors but 6 skips because the
pinned Q-028 Docker converter environment variable was not set; its artifacts
are preserved as `no-converter-*`. The final `python -m
scripts.check_pdf_geometry_full` used exact local Q-028 image ID
`sha256:307cfc4deaf158b711d0f1a70a8baafcc6e0f84c78b37484b4f8e3516097cc4b`:
**278 tests, 277 passed, 1 skipped** for disposable PostgreSQL DSNs, zero
failures/errors, 238.25s, exit 0. All 11 scoped code/test/harness hashes
matched before and after. `full-result.json`, `full.log` and the preserved
no-converter report distinguish both runs. This latest full run includes the
comparison ceiling; no application source changed afterwards.

Scoped Ruff/Black, pip check, check_repo, vibe check/intake/status, skill audit
and plan check/next are recorded separately; they are framework/dependency
checks, not substitutes for application behavior or enterprise acceptance.

## Limits

This is a conservative audit signal, not a general visibility or redaction
proof. AABB overlap may trigger extra OCR for rotated, clipped or transparent
objects; exotic page content and PDFium/pypdf disagreement can still require
review. No independent reviewer, fresh browser/PG-S3/CI, enterprise corpus or
production clearance. Default native still extracts covered text and must not
be used as a privacy guard. T-013 remains open.

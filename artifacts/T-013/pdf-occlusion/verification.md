# T-013 · Late filled-paint occlusion · hybrid-v4

Scope: synthetic local development; Q-024/Q-026/Q-030 remain the authorizations.
No additional package/model/skill, lockfile, API request schema or SQL migration.
Q-029 was approved separately after this PDF change; see T-014 evidence for its
runtime. No VLM inference is part of this PDF verification.

## Actual failure and correction

`red.log`: three tests, eleven failing subcases, no import errors or skips.
An ordinary visible canary is drawn first, then covered by an opaque white
rectangle. pypdf still extracts it and the old hybrid reader retained it as a
native source, both directly and inside a painted Form. This is a visible-source
fidelity bug, rather than OCR making up the canary.

The existing bounded inspector now shares page paint chronology between Forms
and callers. q/Q restores graphics state but does not erase previous marks.
Filled paths or shading after a text-show operator mark `paint_after_text`.
The hybrid reader then discards all native sources from that page and OCRs its
rendered pixels without masking the covered glyphs. No overlap geometry is
inferred. Filled backgrounds before text preserve native extraction in controls.
Reader identity changes to `documents-pdf-hybrid-v4`, or `-vi1` for the existing
explicit Vietnamese profile. Existing canonical readers remain readable.

## Verification

`python -m scripts.check_pdf_occlusion`: **30/30 passed**, zero skips, 74.422s;
all nine named source fingerprints match. `targeted-result.json` and `green.log`.
This includes actual approved Latin and Vietnamese OCR in the bounded child,
native positive controls, direct/nested Forms and a covered-only page rejected
with `ocr_no_text`.

`workflow.json`: actual ASGI/temporary SQLite/in-memory store upload → real VI OCR
→ canonical → mandatory review → approval → index/search/citation. Canary absent
throughout. Preview's top crop is actually all white; original bytes/hash remain
unchanged. Pending document cannot be found. Engine boxes, rather than guessed
coordinates, remain the source locations.

`full-result.json`: **274 tests, 273 passed, 1 skipped** (disposable PostgreSQL
DSNs unavailable), 310.656s, Python exit 0. The 21 scoped source fingerprints
matched after the run. `checks.json`: scoped Ruff/Black, pip check, check_repo,
vibe check/intake/status, skills audit and plan check/next all exited 0. These
are application and framework checks respectively; they do not cover an
independent reviewer, fresh PostgreSQL/S3 or browser execution.

## P9 decision and sources

Reuse the installed pypdf ContentStream inspector, PDFium renderer and approved
OCR adapters. An extractor's agreement is not a visibility proof. The registry
and upstream documentation were checked; no replacement library was selected,
downloaded or installed. This change does not implement a second renderer.

The PDF painting model permits later marks to obscure earlier ones.
[Adobe PDF reference, imaging model](https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/pdfreference1.3.pdf#page=25).
pypdf documents the distinction between extracted text and image/text layers;
it does not correct OCR layer errors by rendering them.
[pypdf upstream extraction guide](https://github.com/py-pdf/pypdf/blob/main/docs/user/extract-text.md),
[installed-version registry](https://pypi.org/project/pypdf/6.21.4/).
The actual pinned installation and synthetic render/source tests provide the
compatibility evidence; current upstream docs are not treated as an API pin.

## Limits and handoff

This is a conservative development fallback. A filled shape after text can force
extra OCR even when it does not overlap the text. Stroke-only overlays, later
images, all clipping/annotation/color-space/custom-glyph cases and complex reading
order remain unproven. Page/pixel/memory/CPU/wall limits are unchanged. No claim
of a general occlusion detector, redaction processor or production clearance.

Follow-up RED evidence `later-paint-red.log` demonstrates that a later opaque
image or thick stroke still leaves native text trusted. A blanket fallback on
every later image/stroke was tried locally, then reverted: it broke four existing
mixed-PDF cases, including native text with a separate illustration. The scoped
application and test files match the full-regression snapshot again. The next
fix needs bounded overlap/geometry evidence and a mixed-document positive
control; the RED log is a gap record, not a passing test.

**Default native mode is unchanged and can still extract the covered canary**;
`native-default-limit.json` records that limit. This fix must not be advertised
as privacy/redaction protection for the default reader. Production hardening and
real corpus/holdout thresholds remain with T-017/T-018; T-013 remains open.

Self code/security review only; no independent reviewer or fresh browser/PG-S3/CI
proof. No real data, commit/push/deploy or unrelated service changes. Repository
root has no Git; named snapshots are not a complete working-tree diff.

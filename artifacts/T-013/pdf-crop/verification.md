# T-013 · PDF hybrid checkpoints · partial verification

## Current checkpoint · hybrid-v7 clipping paths · 27/12/2026

A real PDF content stream using `W` hid text from the PDFium raster while
pypdf still extracted `VISIBLE 777.`. The failing run is retained in
`clipping-red.log`. The hybrid reader now treats text shown under an active
`W` or `W*` clipping path as untrusted, including inherited clipping in Form
XObjects; `q`/`Q` restore is covered. It uses rendered OCR for that page.
The reader identity is now `documents-pdf-hybrid-v7` so old cached results
cannot silently represent these semantics.

`clipping-green.log` records the original **19/19** unit and ASGI checks,
with no skips. The all-white raster returns `ocr_no_text` before model load;
the ASGI job fails before canonical, review or index/search exposure. Four
additional no-model hybrid routing controls passed. `clipping-scope.json`
records SHA-256 for the six Python files at that checkpoint.

The next checkpoint added a real rendered invoice below clipped canary text.
The same PDF passes through the bounded OCR child, ASGI upload, mandatory
review, approval, search and citation; the canary remains absent and original
bytes stay intact. `targeted-20261227T063643350061Z/result.json` records
**36/36**, no skips, source unchanged, including this actual OCR path and the
blank negative control. An earlier invocation of the harness as a script
(`targeted-20261227T063637065925Z`) failed six imports because `tests` was
not on `sys.path`; the correct invocation is `python -m scripts.check_pdf_crop`.
This was a harness invocation error, not an application failure. Ruff and
Black passed on the three newly touched test/harness files.

`backend-no-converter-20261227T063755594405Z/result.json` is the current
post-test-change backend regression: **296 tests, 290 passed, 6 skipped** for
the declared PostgreSQL DSNs or pinned DOC converter, zero failures/errors,
exit 0, and its ten source fingerprints stayed unchanged. The earlier
`backend-no-converter-20261227T063216264930Z` run passed 289/295 before the
new positive case and is historical. Neither run includes the Docker DOC
converter; do not use either as full provider acceptance.

The full backend suite with the pinned Docker converter, enterprise corpus
and production acceptance remain pending. Default API 1.0 native extraction
is unchanged and may still extract clipped text; replacement criteria remain
open.

## Previous checkpoint · hybrid-v6

Scope: synthetic local PDF hybrid under Q-024/Q-026/Q-030. No new package,
model, skill, lockfile, API schema or migration; default native/API 1.0 is
unchanged. This checkpoint is **not accepted yet**.

## Observed failure and change

`red.log` retains the failing CropBox case: pypdf extracted
`HIDDEN-CANARY-999` while PDFium rendered a 612×700 all-white page. A second
MediaBox+CropBox case also failed before the correction (command observation,
no raw RED log retained). The app used to trust both as native sources.

Hybrid-v6 only invokes the installed PDFium visible-page audit on OCR-enabled
pages whose CropBox differs from MediaBox or whose pypdf text origin is outside
the visible box. If any PDFium text object lies partly outside the visible page
bounds, the page discards native sources and must use rendered OCR. Unknown
bounds/parser disagreement also falls back. A cropped page with all text inside
still keeps native. The PDFium scan is bounded to 10,000 objects/5,000 text
objects and runs inside the existing parser child. Reader identity is versioned
as `documents-pdf-hybrid-v6` (and existing Vietnamese suffix).

## Verification so far

- PDFium render on both hidden CropBox and MediaBox fixtures returned all-white
  pixels, while pypdf extracted the canary before the change.
- Targeted `tests.unit.test_pdf_text_trust` passed 12/12 after the first crop
  change; `tests.unit.test_pdf_ocr.NativeRouting` passed 1/1. Later focused
  MediaBox and geometry-disagreement tests each passed. The retained
  `targeted-result.json` is the earlier 13-case snapshot; it predates the
  final test/docstring edit and must not be treated as a latest-source hash.
- On the current source, the complete lightweight PDF trust and native routing
  selection passed 15/15 with no skip. A new RED case showed that pypdf's
  outside-page text origin could be trusted if the PDFium audit disagreed;
  it failed by retaining the canary. Hybrid-v6 now falls back with
  `crop_geometry_disagreement`, and the same case passed. The RED was observed
  in command output but no raw log was retained. Added three actual-model cases:
  cropped-only CropBox/MediaBox returns `ocr_no_text`, cropped image retains
  only rendered text, and the ASGI review/index/citation flow excludes the
  canary. `scripts/check_pdf_crop.py` writes each
  targeted/full run into a unique timestamped artifact directory so retries
  cannot replace prior RED or regression evidence.
- An earlier [unit run](unit-20261226T183959886141Z/result.json) recorded
  15/15 pass, zero skips, exit 0, and matching before/after SHA256 for the
  10 scoped source/test/harness files at that point. This fingerprints the
  earlier v6 unit checkpoint, not OCR, full regression, or the entire repository. The unit
  asserts the API 1.0 native path still extracts the cropped canary, making
  its unresolved visibility limitation explicit.
- [Targeted OCR/ASGI](targeted-20261227T045707053554Z/result.json) passed
  28/28, zero skips, 99.094s, exit 0 and 10 matching scoped SHA256 files.
  The crop-only page returned `ocr_no_text`; the cropped image routed through
  actual bounded OCR; the API review→approval→index→search/citation flow
  excluded `HIDDEN-CANARY-999` and preserved the original bytes. This used
  synthetic inputs, temporary SQLite and an in-memory object store.
- [Backend without converter](backend-no-converter-20261227T050127201222Z/result.json)
  ran 285 tests in 359.531s: 279 pass, 6 skips, no failure/error, exit 0,
  10 scoped source hashes unchanged. The six skips were the disposable
  PostgreSQL DSN case and the pinned Docker DOC converter cases. This is a
  broad regression for v6, not the full Q-028 converter run.
- A later RED test showed that a cropped page whose rendered pixels were all
  white still initialized the OCR model before returning `ocr_no_text`.
  The reader now initializes OCR lazily after the first nonblank rendered
  frame; a blank untrusted page returns the same error before model load,
  while the visible-image positive control still uses real OCR. Focused
  RED was observed in command output without a retained raw log.
- Latest [targeted run](targeted-20261227T051302257931Z/result.json): 29/29,
  zero skips, 68.313s, exit 0, 10 scoped source hashes unchanged. Latest
  [backend without converter](backend-no-converter-20261227T051417851155Z/result.json):
  286 tests, 280 pass, 6 declared skips, zero failure/error, 277.078s,
  exit 0, 10 scoped source hashes unchanged. A separate current-state
  fingerprint check after documentation updates matched those same 10 files.
  These two runs cover the
  lazy-model change; the 28/285 counts above are historical checkpoints.
- A synthetic PDF painted `VISIBLE 777.` twice at exactly the same position.
  Before correction, pypdf yielded `VISIBLE 777.VISIBLE 777.` as trusted native
  text (RED command observation, raw log not retained). The OCR-enabled reader
  now flags identical text/size/position fragments and uses the rendered page;
  text repeated at another position stays native. The position collection is
  capped at 5,001 fragments; exceeding 5,000 makes the page untrusted rather
  than retaining unbounded positions. This only detects matching pypdf
  fragments at near-identical coordinates; it is not general duplicate or
  visibility proof. API 1.0 native behavior remains unchanged.
- Current [targeted run](targeted-20261227T053415925873Z/result.json) passed
  33/33, zero skip, 108.984s, including actual OCR and API review→approved
  search/citation with one copy of the painted text. Current
  [backend without converter](backend-no-converter-20261227T053613440900Z/result.json)
  ran 290 tests in 345.078s: 284 pass, 6 declared skips, no failure/error,
  exit 0 and 10 matching scoped source hashes. The 29/286 counts above are
  historical checkpoints before duplicate detection and the fragment cap.
- Exact Q-028 Docker image digest was rechecked on the local engine. Docker
  Desktop consumed most free RAM, so it was stopped without running the full
  suite. No fresh PostgreSQL/S3, browser or independent review yet.
- After the latest test/harness edits, Ruff/Black passed on the 7 scoped
  app/test files and the new harness. `scripts.check_repo`, `tools/plan.py
  check`, and `tools/vibe.py check` passed. The last command checks the
  Vibecoding skeleton; it does not verify the application. The adjacent
  `tests.unit.test_document_reader` suite passed 9/9, including PDF table and
  parser isolation cases.

## Remaining gate

Actual OCR and ASGI have now passed. With Docker Desktop started, free physical
RAM fell from about 600 MiB to 62 MiB before any converter test; after stopping
it, RAM recovered to about 524 MiB. Full regression with the exact Q-028 image
therefore remains unverified on current resources. T-013 also needs PDF
corpus/edge/threshold review; the default native reader still lacks redaction
protection. Do not infer production clearance from synthetic tests.

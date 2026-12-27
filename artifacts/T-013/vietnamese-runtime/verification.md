# Q-030 · Vietnamese recognizer development checkpoint

User approved **only Q-030**. Exactly the two ADR-013 artifacts were installed;
their byte lengths and SHA256 match `installed.json`. The 19 Q-026 wheels and
three original models remain the runtime baseline. No Q-029 artifact was fetched.

## Verified behavior

- `python -m scripts.inspect_vi_ocr_models`: embedded tensors, standard operator
  domains, no local functions/training; float input N/3/48/W, output N/T/928.
  Selective protobuf inspection is not a full ONNX checker or security clearance.
- Dictionary: 926 byte-lines, 64 duplicate entries retained in original order;
  CTC is blank + exact original tokens + space. Runtime validates the actual ORT
  session, CPU provider, shape, metadata and decoder order before OCR.
- `python -m scripts.benchmark_vi_ocr`: paired 16 synthetic images, two locally
  installed fonts at 32px, same detector/classifier/preprocessing, one warmup per
  child. Vietnamese: Latin 50/300 edits, VI 1/300. English, digits/money/date and
  identifiers: zero edits in this small diagnostic for both recognizers.
  One VI punctuation error remains: period rendered as comma in Times New Roman.
- `python -m scripts.check_vi_ocr`: 8/8 tests, no skips, source fingerprint matched.
  Real PNG/PDF/DOCX bounded child → canonical → mandatory review → approval →
  index/search/citation. Pending documents absent from search; cross-tenant
  canonical denied. Exact recognizer/dictionary hashes preserved in OCR blocks.

See `paired-benchmark.json`, `api-workflow.json`, `targeted-result.json` and logs.
Full discovery via `unittest.defaultTestLoader.discover("tests")`, verbosity2:
**269 tests, 268 passed, 1 skipped** (disposable PostgreSQL DSNs unavailable),
319.672s; Python and observed shell exit **0**. All 14 named source fingerprints
match before/after; no application change after this run. See `full-result.json`,
`full.log` and `full-source.json`. First run had the same passing count but shell
exit1 from PowerShell handling diagnostic stderr; `first-full*` files retain that
result. The final run captures stderr inside Python and propagates LASTEXITCODE.

Scoped Ruff/Black, pip check, scripts.check_repo, vibe check/intake/status,
20/20 locked skills and plan check/next pass. Whole-tree Ruff found119 errors;
Black would reformat95 other files. These out-of-scope files were preserved;
`checks.log` retains failures, `checks-final.log` records the final scoped checks.
API1 evaluation also completed using temporary SQLite/hash embeddings/extractive
answers, ten questions in each of four retrieval modes, no external provider:
`api1-evaluation.json`. This is a fixture diagnostic, not enterprise acceptance.
`runtime-inventory.json` verifies all19 exact package versions and3old+2new file
hashes. `source-current.json` compares the previous named baseline, including eight
unchanged protected dependency/model files.

## Explicit development configuration

Construct an isolated worker using `TxtWorker(db, store, ocr_development=True,
ocr_profile="vi")`, with the already required tenant review policy enabled.
API upload capability remains the existing explicit development injection.
`ocr_profile` is a trusted worker/parser argument, never an upload field, query,
request header or environment-based model path. Production worker CLI stays on
the original defaults. No existing documents are reprocessed automatically.

For an isolated synthetic parser check use `parse_isolated("fixture.png", raw,
ocr_profile="vi")`; PDF additionally uses `pdf_ocr=True`, DOCX `docx_ocr=True`.
New OCR reader profiles have suffix `-vi1`; native-only PDF/DOCX keeps its reader
and does not initialize OCR. Original Latin/default/API 1.0 behavior is preserved.
CTC output and dictionary are pinned together; changing one requires a new review.

## Limits

Development/synthetic only. These 16 images are neither holdout nor enterprise
acceptance, and one timing pass does not establish p95/p99 or throughput. Windows
Job limit is 1GiB committed memory/30 CPU seconds/40 wall seconds per child; peak
Job committed bytes are not RSS. Python socket/downloader blocks are not OS egress
isolation. No new browser, PostgreSQL/S3 or independent reviewer proof this turn.
Community license/training provenance and existing dependency advisory clearance
remain unresolved for production. T-013 remains open for broader routing/corpus;
T-014 VLM still requires Q-029. No commit/push/deploy or real-data processing.

Repository root is not Git (`git status --short` exits128). Source fingerprints
cover named files only and must not be reported as a full Git diff.

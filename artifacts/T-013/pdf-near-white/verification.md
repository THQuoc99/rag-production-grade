# T-013 · Near-white PDF text layer checkpoint (27/12/2026)

Three synthetic PDF content streams used `0.999 g`, `0.999 0.999 0.999 rg` and `0.001 0.001 0.001 0.001 k`. PDFium 5.16.0 rendered each page pure white at scale 1, while pypdf extracted `VISIBLE 777.` and the hybrid-v8 reader marked it native reliable. `unit-red.log` records three failing subcases against actual rendered pixels.

Hybrid-v9 treats near-white DeviceGray/DeviceRGB/DeviceCMYK text as an untrusted layer and routes that page to the rendered view. The threshold is a conservative development heuristic around 8-bit white output, not a general visibility or redaction proof. A visible gray `0.9 g` positive control stays native. A pure-white render returns `ocr_no_text` before OCR model initialization; a page with a separate visible image uses the real approved OCR child and passes review→approved search/citation without the hidden canary. Default native/API 1.0 remains unchanged pending a replacement gate.

- Targeted unit plus ASGI: `targeted-green.log`, 17/17 passed, including actual OCR and no-model blank control.
- Global Black `--check` and Ruff `check`: six touched Python files passed; no dependency, model, skill or lockfile changed.
- Backend without converter: `20261227T071934Z/tests.log`, 305 tests, 299 passed, 6 skipped, exit 0. Six scoped source SHA-256 values in `before.json` and `after.json` match; `result.json` records the synthetic SQLite/in-memory scope.

This does not certify other PDF color spaces, all occlusion/clipping, real enterprise OCR quality, the Q-028 Docker converter, corpus or production. T-013 and Master remain open.

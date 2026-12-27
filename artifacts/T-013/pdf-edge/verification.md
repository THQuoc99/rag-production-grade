# T-013 · Hybrid-v8 visible page edge · 27/12/2026

`red.log` records a genuine synthetic PDF stream whose text origin is inside
the 612-point page but whose glyph bounds extend beyond the right edge. pypdf
returned the full `VISIBLE 777.`; PDFium's bounded object audit reported
outside-page text, yet hybrid-v7 kept the whole string as a native source.

Hybrid-v8 invokes the existing PDFium bounds audit for every OCR-enabled page
with otherwise trusted text. A bounds overrun or unknown geometry makes the
page use rendered OCR. The pure native/API 1.0 path is unchanged; the reader
identity changed to `documents-pdf-hybrid-v8` to separate cache semantics.
The existing object/page and parser-child limits still apply. This audit is
conservative: it can trigger extra OCR, and a passing bounds check is not a
general proof of visibility or redaction safety.

`targeted-20261227T065345518995Z/result.json` in the sibling `pdf-crop`
folder records **38/38**, zero skip and matching source fingerprints. It
includes the RED unit turned GREEN, an ASGI synthetic PDF with partial edge
glyphs and a visible invoice image, actual bounded OCR, mandatory review,
approved search/citation and original-byte preservation. The full canary
never appears in canonical/review/search/citation. A 100-page synthetic
read-only probe in `perf-100pages.txt` measured 0.049 s native and 0.297 s
hybrid on this machine; it is not a production or complex-document benchmark.

`../pdf-crop/backend-no-converter-20261227T065513515299Z/result.json` records
the post-change backend regression: **299 tests, 293 passed, 6 skipped** for
the declared PostgreSQL DSN or pinned DOC converter, zero failures/errors,
Python exit 0, and ten source fingerprints unchanged during the run. This
does not exercise the Docker converter. Enterprise corpus, broad PDF layouts,
independent review and production acceptance remain open.

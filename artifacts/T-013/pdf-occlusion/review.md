# Self code/security review · hybrid-v4

Author review, not independent approval. Read the two changed application files,
the content inspector/callers, fixtures, new controls and evidence harness.

The paint marker is per page and shared by reference across recursive Form
inspection; color and graphics stacks remain separate. Restoring q/Q cannot make
an already painted glyph trusted again. Existing operator/depth/stack budgets
remain enforced. The marker only supplies a reason to prefer render; it does not
assert an actual intersection or silently drop individual glyphs.

Inspection happens before native source/table/heading inference. An untrusted
page contributes no native sources; OCR receives rendered pixels without masking
the hidden canary. Routing exposes risk labels, not the excluded native string.
Actual source polygons and Vietnamese model/dictionary provenance are unchanged.
The v4 reader isolates the changed semantics from old cache identities.

The original failing cases use real PDF content and actual OCR, not a mocked
extractor or import failure. Controls retain native text for backgrounds painted
before text. API evidence also checks review gating, immutable original content,
rendered white pixels and downstream retrieval/citation. Optional Q-030 tests
check the model/dictionary presence before running; no auto-download fallback.

No blocking finding for this narrowly approved development change. A material
existing limitation remains: default native mode is outside this guard and still
extracts covered text. T-017 production/privacy hardening must address it before
claiming redaction safety. General image/stroke overlays and reliable geometry
are not solved; conservative page OCR may add cost or fail an existing budget.
No production/corpus acceptance is inferred from synthetic tests.

# Self review · Q-030

This is the author's code/security review, not independent approval. Scope is the
14 named Python files in `targeted-result.json` and their existing callers.
No router, public request schema, SQL migration, dependency/skill lock or UI code
was changed. Review follows implement-feature, write-tests, verify-app,
performance-review, code-review, security-review and repo-conventions.

The approved local artifact hashes bind the recognizer and dictionary together.
Actual ORT input/output/provider/metadata and exact decoder order are checked;
same-size reordered class tables, wrong output dimensions and unexpected metadata
fail the unit controls. All 64 duplicate entries are retained. Runtime missing or
modified artifacts fail without choosing another model/dictionary URL. Parent
passes a validated finite profile name as its own CLI argument, not an upload
field or arbitrary filesystem path. Context resets even after parser failures.

The worker requires explicit development mode for `vi`. No production CLI switch
was enabled, no data was reprocessed. Image and hybrid PDF/DOCX readers have new
profile identities; native-only files preserve their old reader and avoid OCR.
OCR provenance includes four actual hashes: detector, classifier, recognizer and
dictionary. Existing mandatory-review policy and tenant guards still apply.
Actual ASGI/SQLite/in-memory tests exercise all three formats before and after
approval, not just parser return values. Source preview code was not changed.

No blocking finding for the approved synthetic development scope was found.
Residual limits remain: selective static inspection is not a full ONNX checker;
Python network blocks and Windows Job limits do not provide OS egress isolation;
community model/training licenses and dependency advisories are not production
clearance; 16 synthetic images do not establish enterprise accuracy or SLOs.
One punctuation error remains. No claim of universal layouts/bit depths or VLM.

Whole-tree lint additionally found 119 Ruff errors and 95 files Black would
reformat, outside the changed Python files; these were not rewritten. Scoped
Ruff/Black pass. An initially introduced Markdown heading hid the SPEC metadata
from the Starter's heading-sensitive parser; the checkpoint label was corrected,
then check/intake/status passed. Original and corrected command logs are retained.
The relevant lessons were appended under existing VB-013/VB-020 in the authorized
Starter note file; no skill or Starter CLI was upgraded.

Repository is not Git. `source-current.json` compares only files in the prior
named snapshot; eight protected dependency/model files retain their hashes. It
does not prove an entire working tree diff or independent review.

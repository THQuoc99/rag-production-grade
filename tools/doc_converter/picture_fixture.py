"""Trusted synthetic DOC generator. Harness prepends an original DOCX as base64.

Run only through the pinned no-network/read-only fake-data fixture runner.
No user uploads, host mounts, URLs or macros are accepted by this helper.
"""

import base64
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, "/opt/doc-converter")
from bridge import Session

raw = base64.b64decode(globals()["SOURCE_DOCX_BASE64"], validate=True)
assert raw.startswith(b"PK\x03\x04") and len(raw) <= 6 * 1024**2
source = Path("/work/picture.docx")
destination = Path("/work/picture.doc")
source.write_bytes(raw)
with Session() as office:
    document = office.load(source.as_uri(), FilterName="Office Open XML Text")
    try:
        document.storeToURL(
            destination.as_uri(),
            office.properties(FilterName="MS Word 97", Overwrite=False),
        )
    finally:
        document.close(True)
converted = destination.read_bytes()
assert (
    converted.startswith(bytes.fromhex("d0cf11e0a1b11ae1"))
    and len(converted) <= 6 * 1024**2
)
print(
    json.dumps(
        {
            "original_docx_sha256": hashlib.sha256(raw).hexdigest(),
            "output_sha256": hashlib.sha256(converted).hexdigest(),
            "output_base64": base64.b64encode(converted).decode("ascii"),
            "output_bytes": len(converted),
        }
    )
)

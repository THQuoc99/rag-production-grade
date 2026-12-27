"""Generate one original Word97 picture fixture in Q-028's pinned synthetic sandbox."""

import base64
import json
from pathlib import Path

from scripts.check_doc_converter import content
from scripts.check_doc_converter_policy import run_fixture
from tests.document_fixtures import picture_docx


def main():
    output = Path("artifacts/T-012/docx-pictures")
    output.mkdir(parents=True, exist_ok=True)
    original = picture_docx(
        Path("artifacts/T-013/runtime/synthetic-ocr.png").read_bytes()
    )
    script = (
        'SOURCE_DOCX_BASE64 = "'
        + base64.b64encode(original).decode("ascii")
        + '"\n'
        + Path("tools/doc_converter/picture_fixture.py").read_text(encoding="utf-8")
    )
    path = output / "generated-picture-fixture.py"
    path.write_text(script, encoding="utf-8")
    payload, _ = run_fixture(path)
    raw = content(payload)
    (output / "synthetic-picture.doc").write_bytes(raw)
    record = {key: value for key, value in payload.items() if key != "output_base64"}
    record.update(
        synthetic_only=True, pinned_fixture_runner=True, public_doc_upload=False
    )
    (output / "doc-fixture.json").write_text(
        json.dumps(record, indent=2), encoding="utf-8"
    )
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()

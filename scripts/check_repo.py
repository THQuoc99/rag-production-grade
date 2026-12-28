"""Run from repository root. Prevent drift between code, API and the handbook map."""

import json
import re
from pathlib import Path

from app.core.config import Settings
from app.ingest.canonical import CanonicalDocument
from app.ingest.chunk_contract import ApprovedChunk
from app.main import create_app


def main():
    docs = Path("docs")
    mapping = (docs / "MAP_54.md").read_text(encoding="utf-8")
    numbers = re.findall(r"^\| (\d\d) \|", mapping, flags=re.MULTILINE)
    assert numbers == [f"{i:02}" for i in range(1, 55)], "Missing or duplicate lesson"
    for page in (Path("README.md"), *docs.glob("*.md")):
        for label, url in re.findall(
            r"\[([^\]]*)\]\(([^)]+)\)", page.read_text(encoding="utf-8")
        ):
            if not url.startswith(("#", "https://", "http://")):
                assert (page.parent / url).is_file(), (page, url)
                if re.fullmatch(r"[A-Za-z0-9_.-]+\.log", label):
                    assert Path(url).name == label, (
                        page,
                        "Log label does not match target",
                        label,
                        url,
                    )
    schema = json.loads((docs / "openapi.json").read_text(encoding="utf-8"))
    assert schema == create_app(Settings(docs=True)).openapi(), "Regenerate OpenAPI"
    canonical = json.loads(
        (docs / "document-intelligence/canonical.schema.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        canonical == CanonicalDocument.model_json_schema()
    ), "Run python -m scripts.export_documents_openapi"
    chunk = json.loads(
        (docs / "document-intelligence/chunk.schema.json").read_text(encoding="utf-8")
    )
    assert (
        chunk == ApprovedChunk.model_json_schema()
    ), "Regenerate approved chunk schema"
    for path, methods in schema["paths"].items():
        if path.startswith("/v1/"):
            for method in methods.values():
                assert method.get("security"), f"Missing authorization for {path}"
    print(
        f"54 lessons, local links, {len(schema['paths'])} API paths, authentication and canonical JSON Schema checked"
    )


if __name__ == "__main__":
    main()

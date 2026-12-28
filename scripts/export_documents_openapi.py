"""Export the Documents contract using a disposable SQLite database and a mock store."""

import json
import tempfile
from pathlib import Path
from unittest.mock import Mock

from app.db.document_formats import migrate
from app.db.knowledge import database
from app.ingest.canonical import CanonicalDocument
from app.ingest.chunk_contract import ApprovedChunk
from app.ingest.objects import ObjectStore
from app.knowledge import create_app


def main():
    with tempfile.TemporaryDirectory() as directory:
        db = database("sqlite:///" + str(Path(directory) / "contract.db"))
        migrate(db)
        contract = create_app(db, store=Mock(spec=ObjectStore)).openapi()
        Path("docs/openapi-documents.json").write_text(
            json.dumps(contract, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        Path("docs/document-intelligence/canonical.schema.json").write_text(
            json.dumps(
                CanonicalDocument.model_json_schema(), ensure_ascii=False, indent=2
            )
            + "\n",
            encoding="utf-8",
        )
    Path("docs/document-intelligence/chunk.schema.json").write_text(
        json.dumps(ApprovedChunk.model_json_schema(), ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    print(
        "Documents OpenAPI and canonical JSON Schema exported without reading application data"
    )


if __name__ == "__main__":
    main()

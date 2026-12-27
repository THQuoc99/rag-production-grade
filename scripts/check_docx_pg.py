"""Current review/DOCX workflow on isolated PostgreSQL/HTTPS/S3, with T-012 evidence paths."""

import os
from functools import partial

from app.ingest.doc_converter import APPROVED_IMAGE_ID
from scripts import check_review, check_txt
from scripts.check_docx_assets import OUTPUT, exercise


def main():
    if os.environ.get("RAG_DOC_CONVERTER_IMAGE") != APPROVED_IMAGE_ID:
        raise SystemExit(
            "Set RAG_DOC_CONVERTER_IMAGE to the exact Q-028 image ID for synthetic-only checks"
        )
    check_txt.exercise = partial(
        check_review.exercise,
        output=OUTPUT,
        extra_checks=exercise,
    )
    check_txt.main()


if __name__ == "__main__":
    main()

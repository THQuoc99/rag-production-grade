"""Reuse the isolated Documents HTTPS/PostgreSQL/S3 harness for the quality endpoint."""

from functools import partial
from pathlib import Path
from scripts import check_documents, check_txt


def main():
    check_txt.exercise = partial(
        check_documents.exercise,
        verify_quality=True,
        output_path=Path("artifacts/T-010/api.documents.quality/postgres-check.json"),
    )
    check_txt.main()


if __name__ == "__main__":
    main()

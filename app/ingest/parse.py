from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from app.core.errors import Problem

MAX_FILE = 6 * 1024 * 1024


def parse_file(name: str, blob: bytes) -> list[str]:
    if not blob or len(blob) > MAX_FILE:
        raise Problem(413, "file_size")
    suffix = Path(name).suffix.lower()
    try:
        if suffix in (".txt", ".md"):
            return [blob.decode("utf-8-sig")]
        if suffix == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(BytesIO(blob))
            if reader.is_encrypted:
                raise Problem(422, "encrypted_pdf")
            if len(reader.pages) > 300:
                raise Problem(413, "page_limit")
            pages = []
            size = 0
            for page in reader.pages:
                text = page.extract_text() or ""
                size += len(text)
                if size > 1_000_000:
                    raise Problem(413, "document_limit")
                pages.append(text)
            return pages
        if suffix == ".docx":
            from docx import Document
            from docx.table import Table
            with ZipFile(BytesIO(blob)) as z:
                if len(z.infolist()) > 1000 or sum(f.file_size for f in z.infolist()) > 32 * 1024**2:
                    raise Problem(413, "docx_expansion_limit")
            doc = Document(BytesIO(blob))
            lines = []
            for block in doc.iter_inner_content():
                if isinstance(block, Table):
                    lines.extend(" | ".join(cell.text for cell in row.cells) for row in block.rows)
                else:
                    lines.append(block.text)
            return ["\n".join(lines)]
    except Problem:
        raise
    except Exception as err:
        raise Problem(422, "invalid_file") from err
    raise Problem(415, "unsupported_file")

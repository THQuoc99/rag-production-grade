"""Registry for implemented native processors. No speculative OCR or conversion stubs."""

import platform
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass
from importlib.metadata import version

from app.core.errors import Problem
from app.ingest import document_formats as formats
from app.ingest.markdown_reader import markdown_sources
from app.ingest.text_decoding import decode_text
from app.ingest.txt_structure import read as txt_sources


@dataclass(frozen=True)
class NativeProcessor:
    extension: str
    engine: str
    distribution: str | None
    read: Callable

    def inspect(self, filename, raw, encoding="auto"):
        if formats.envelope(filename, raw, encoding=encoding) != self.extension:
            raise Problem(415, "processor_format_mismatch")

    def extract(self, raw, encoding="auto"):
        decoded = (
            decode_text(raw, encoding, markdown=self.extension == "md")
            if self.extension in {"txt", "md"}
            else None
        )
        extracted = self.read(decoded.text if decoded else raw)
        sources = (
            extracted.sources
            if isinstance(extracted, formats.NativeExtraction)
            else extracted
        )
        metadata = (
            extracted.metadata
            if isinstance(extracted, formats.NativeExtraction)
            else None
        )
        reader = (
            (
                "documents-text-v3/nfc-lf-u"
                + unicodedata.unidata_version
                + "/"
                + decoded.encoding
            )
            if decoded and self.extension == "txt"
            else formats.READER_VERSION
        )
        if self.extension == "docx":
            reader = "documents-docx-structure-v10/docx" + version("python-docx")
        if decoded and self.extension == "md":
            reader = (
                "documents-md-v2/md"
                + version("markdown-it-py")
                + "/plugins"
                + version("mdit-py-plugins")
                + "/u"
                + unicodedata.unidata_version
            )
        if len(sources) > 3000:
            raise Problem(422, "invalid_chunk_count")
        if not sources or not any(source.text.strip() for source in sources):
            raise Problem(422, "empty_document")
        if sum(len(source.text) for source in sources) > formats.MAX_TEXT:
            raise Problem(413, "too_many_characters")
        return {
            "reader": reader,
            "text_encoding": decoded.encoding if decoded else None,
            "metadata": metadata,
            "format": self.extension,
            "provenance": {
                "method": "native",
                "engine": self.engine,
                "engine_version": (
                    version(self.distribution)
                    if self.distribution
                    else platform.python_version()
                ),
                "reader_version": reader,
            },
            "sources": [
                {
                    key: value
                    for key, value in asdict(source).items()
                    if value is not None
                }
                for source in sources
            ],
        }


PROCESSORS = (
    NativeProcessor("txt", "python-codecs", None, txt_sources),
    NativeProcessor(
        "md",
        "markdown-it-py",
        "markdown-it-py",
        markdown_sources,
    ),
    NativeProcessor("pdf", "pypdf", "pypdf", formats._pdf_sources),
    NativeProcessor("docx", "python-docx", "python-docx", formats._docx_sources),
)


def processor(filename):
    ext = formats.extension(filename)
    return next(item for item in PROCESSORS if item.extension == ext)


def extract(filename, raw, encoding="auto"):
    selected = processor(filename)
    selected.inspect(filename, raw, encoding)
    return selected.extract(raw, encoding)


def capabilities(canonical, native_text=False):
    return {
        "formats": [
            {"extension": item.extension, "mime_type": formats.MIMES[item.extension]}
            for item in PROCESSORS
        ],
        "max_file_bytes": formats.MAX_BYTES,
        "max_request_bytes": 7 * 1024**2,
        "max_pdf_pages": 300,
        "max_extracted_characters": formats.MAX_TEXT,
        "max_chunks": 3000,
        "canonical_schema": "1.0" if canonical else None,
        "text_encodings": (
            ["auto", "utf-8", "utf-16le", "utf-16be", "windows-1258"]
            if native_text
            else ["utf-8"]
        ),
    }

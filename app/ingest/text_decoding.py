"""Deterministic decoding for native documents; never guesses or replaces invalid bytes."""

from dataclasses import dataclass
import unicodedata
from typing import Literal

from app.core.errors import Problem
from app.ingest.objects import MAX_BYTES

MAX_TEXT = 1_000_000
TextEncoding = Literal["auto", "utf-8", "utf-16le", "utf-16be", "windows-1258"]
TEXT_ENCODINGS = ("auto", "utf-8", "utf-16le", "utf-16be", "windows-1258")
CODECS = {"utf-8": "utf-8", "utf-16le": "utf-16-le", "utf-16be": "utf-16-be", "windows-1258": "cp1258"}


@dataclass(frozen=True)
class DecodedText:
    text: str
    encoding: str


def decode_text(raw: bytes, requested: str = "auto", *, markdown=False) -> DecodedText:
    if requested not in TEXT_ENCODINGS:
        raise Problem(422, "unsupported_text_encoding")
    if not raw:
        raise Problem(422, "empty_file")
    if len(raw) > MAX_BYTES:
        raise Problem(413, "file_too_large")
    if raw.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        raise Problem(415, "unsupported_text_encoding")
    detected = None
    skip = 0
    for bom, name in [(b"\xef\xbb\xbf", "utf-8"), (b"\xff\xfe", "utf-16le"), (b"\xfe\xff", "utf-16be")]:
        if raw.startswith(bom):
            detected = name
            skip = len(bom)
            break
    if detected and requested not in ("auto", detected):
        raise Problem(415, "encoding_bom_mismatch")
    encoding = detected or ("utf-8" if requested == "auto" else requested)
    if markdown and encoding != "utf-8":
        raise Problem(415, "markdown_requires_utf8")
    if raw.startswith((b"%PDF-", b"PK\x03\x04", b"MZ")):
        raise Problem(415, "invalid_text")
    try:
        text = raw[skip:].decode(CODECS[encoding], errors="strict")
    except UnicodeDecodeError:
        raise Problem(415, "invalid_utf8" if encoding == "utf-8" else "invalid_text_encoding") from None
    if (
        any(ord(char) < 32 and char not in "\r\n\t" or 127 <= ord(char) <= 159 for char in text)
        or "\ufffd" in text
    ):
        raise Problem(
            415, "ambiguous_text_encoding" if requested == "auto" and "\0" in text else "invalid_text"
        )
    if len(text) > MAX_TEXT:
        raise Problem(413, "too_many_characters")
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    if len(text) > MAX_TEXT:
        raise Problem(413, "too_many_characters")
    if not text.strip():
        raise Problem(422, "empty_file")
    return DecodedText(text, encoding)

"""Synthetic OCR through the existing bounded offline parser child; private only."""

import json
from pathlib import Path
import time

from app.ingest.parser_process import parse_isolated
from app.core.errors import Problem


def main():
    root = Path("artifacts/T-013/decoder-child")
    root.mkdir(parents=True, exist_ok=True)
    raw = Path("artifacts/T-013/runtime/synthetic-ocr.png").read_bytes()
    started = time.monotonic()
    result = parse_isolated("synthetic.png", raw, timeout=40)
    assert result["format"] == "image" and result["provenance"]["method"] == "ocr"
    text = " ".join(s["text"] for s in result["sources"])
    assert "INV-125" in text and "48" in text
    for source in result["sources"]:
        assert source["locator"]["coordinate_space"] == "exif_oriented_pixels"
        assert len(source["locator"]["polygon"]) == 4
    try:
        parse_isolated("broken.png", b"not an image", timeout=10)
    except Problem as error:
        assert error.code == "invalid_image"
    else:
        raise AssertionError("corrupt image accepted")
    (root / "extraction.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "sources": len(result["sources"]),
                "bounded_parser": True,
                "public_image_upload_enabled": False,
            }
        )
    )


if __name__ == "__main__":
    main()

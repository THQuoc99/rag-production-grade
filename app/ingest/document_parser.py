"""Dedicated parser child. stdin is a bounded uploaded file, stdout is canonical JSON."""

import base64
import json
import socket
import sys
from pathlib import Path


def parse(
    filename,
    raw,
    encoding="auto",
    *,
    pdf_ocr=False,
    docx_ocr=False,
    ocr_profile="latin",
):
    from app.ingest.ocr_profile import selected

    with selected(ocr_profile):
        return _parse(filename, raw, encoding, pdf_ocr=pdf_ocr, docx_ocr=docx_ocr)


def _parse(filename, raw, encoding="auto", *, pdf_ocr=False, docx_ocr=False):
    from app.ingest.document_formats import extract

    if Path(filename).suffix.lower() == ".docx" and docx_ocr:
        if encoding != "auto":
            from app.core.errors import Problem

            raise Problem(422, "encoding_not_applicable")
        from app.ingest.docx_images import extract as picture_extract

        return picture_extract(raw)

    if Path(filename).suffix.lower() == ".pdf" and pdf_ocr:
        if encoding != "auto":
            from app.core.errors import Problem

            raise Problem(422, "encoding_not_applicable")
        from app.ingest.pdf_ocr import extract as pdf_extract

        return pdf_extract(raw)

    if Path(filename).suffix.lower() in {
        ".png",
        ".jpg",
        ".jpeg",
        ".tif",
        ".tiff",
        ".webp",
    }:
        if encoding != "auto":
            from app.core.errors import Problem

            raise Problem(422, "encoding_not_applicable")
        from app.ingest.image_ocr import extract as image_extract

        return image_extract(raw)

    if Path(filename).suffix.lower() != ".doc":
        return extract(filename, raw, encoding)

    from app.ingest.doc_converter import convert

    converted = convert(raw)
    if docx_ocr:
        from app.ingest.docx_images import extract as picture_extract

        parsed = picture_extract(converted["content"])
    else:
        parsed = extract("converted.docx", converted["content"])
    parsed["provenance"] = {
        "method": "converted",
        "engine": converted["engine"],
        "engine_version": converted["engine_version"],
        "reader_version": parsed["reader"],
    }
    parsed["original_format"] = "doc"
    parsed["conversion"] = {
        key: converted[key]
        for key in (
            "profile",
            "source_sha256",
            "output_sha256",
            "output_bytes",
            "elapsed_seconds",
            "warnings",
        )
    }
    parsed["derived_content_base64"] = base64.b64encode(converted["content"]).decode(
        "ascii"
    )
    return parsed


def main():
    try:
        if sys.platform != "win32":
            import resource

            resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
            resource.setrlimit(resource.RLIMIT_CPU, (30, 30))

        def offline(*args, **kwargs):
            raise RuntimeError("network_disabled")

        class OfflineSocket(socket.socket):
            connect = offline
            connect_ex = offline

        socket.socket = OfflineSocket
        socket.create_connection = offline
        from app.core.errors import Problem
        from app.ingest.document_formats import MAX_BYTES

        raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        try:
            mode = sys.argv[3] if len(sys.argv) > 3 else ""
            if mode == "image-visual":
                from app.ingest.image_vision import prepare
                from app.ingest.ocr_profile import selected

                with selected(sys.argv[4] if len(sys.argv) > 4 else "latin"):
                    result = {"ok": prepare(raw)}
            elif mode == "pdf-ocr-inspect":
                from app.ingest.ocr_profile import selected
                from app.ingest.pdf_ocr import inspect_candidates

                with selected(sys.argv[4] if len(sys.argv) > 4 else "latin"):
                    result = {"ok": inspect_candidates(raw)}
            elif mode.startswith("pdf-ocr-pages:"):
                from app.ingest.ocr_profile import selected
                from app.ingest.pdf_ocr import extract as pdf_extract

                pages = [
                    int(part)
                    for part in mode.split(":", 1)[1].split(",")
                    if part.strip()
                ]
                with selected(sys.argv[4] if len(sys.argv) > 4 else "latin"):
                    result = {"ok": pdf_extract(raw, page_numbers=pages)}
            elif mode.startswith("docx-picture:"):
                from app.ingest.docx_images import preview

                locator = json.loads(
                    base64.urlsafe_b64decode(mode.removeprefix("docx-picture:"))
                )
                result = {"ok": preview(raw, locator)}
            elif mode.startswith("pdf-page:"):
                from app.ingest.pdf_ocr import preview

                result = {"ok": preview(raw, int(mode.split(":")[1]))}
            elif mode and mode not in {"pdf-ocr", "docx-ocr"}:
                from app.ingest.image_decode import preview

                result = {"ok": preview(raw, int(sys.argv[3]))}
            else:
                result = {
                    "ok": parse(
                        sys.argv[1],
                        raw,
                        sys.argv[2] if len(sys.argv) > 2 else "auto",
                        pdf_ocr=mode == "pdf-ocr",
                        docx_ocr=mode == "docx-ocr",
                        ocr_profile=sys.argv[4] if len(sys.argv) > 4 else "latin",
                    )
                }
        except Problem as error:
            result = {"error": error.code, "status": error.status}
        payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
        if len(payload) > 24 * 1024**2:
            payload = b'{"error":"parser_output_limit","status":413}'
        sys.stdout.buffer.write(payload)
    except Exception:  # noqa: BLE001 - parser errors leave only a generic response
        sys.stdout.buffer.write(b'{"error":"parser_failed","status":422}')


if __name__ == "__main__":
    main()

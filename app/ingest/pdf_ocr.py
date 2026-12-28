"""Development PDF hybrid reader. Invoke only in the bounded parser child.

Native text is retained; reliable native text rectangles are masked before OCR.
The render coordinate system and PDFium transform are recorded, never inferred
from font sizes. Complex layout reconstruction belongs to the visual task.
"""

import math
from contextlib import closing
from dataclasses import asdict
from importlib.metadata import version

from app.core.errors import Problem
from app.ingest.document_formats import _pdf_sources
from app.ingest.ocr_profile import reader_profile

READER = "documents-pdf-hybrid-v10"
MAX_OCR_PAGES = 8
MAX_RENDER_PIXELS = 12_000_000


def preview(raw, number):
    import base64
    from io import BytesIO

    import pypdfium2 as pdfium

    inspection = []
    _pdf_sources(raw, allow_ocr=True, inspection=inspection)
    if not 1 <= number <= len(inspection):
        raise Problem(404, "pdf_page_not_found")
    with closing(pdfium.PdfDocument(raw)) as document, closing(
        document[number - 1]
    ) as page, closing(
        render(page)
    ) as bitmap, bitmap.to_pil() as image, BytesIO() as output:
        image.save(output, format="PNG")
        content = output.getvalue()
        if len(content) > 6 * 1024**2:
            raise Problem(413, "pdf_preview_limit")
        return {
            "content_base64": base64.b64encode(content).decode("ascii"),
            "width": image.width,
            "height": image.height,
        }


def render(page):
    if version("pypdfium2") != "5.16.0":
        raise Problem(503, "pdf_render_runtime_mismatch")
    width, height = page.get_size()
    if not all(math.isfinite(n) and 0 < n <= 16000 for n in (width, height)):
        raise Problem(413, "pdf_render_bounds")
    scale = min(2.0, 1600 / max(width, height))
    if scale < 0.25:
        raise Problem(413, "pdf_render_resolution")
    return page.render(
        scale=scale, rev_byteorder=False, fill_color=(255, 255, 255, 255)
    )


def inspect_candidates(raw):
    """Inspect a PDF and return native sources plus 1-indexed pages needing OCR."""
    inspection = []
    native = _pdf_sources(raw, allow_ocr=True, inspection=inspection)
    candidates = [
        p["page"]
        for p in inspection
        if not p["native_reliable"]
        or p["images"]
        or (p["painted"] and not p["native_text"].strip())
    ]
    reader = reader_profile(READER)
    provenance = {
        "method": "native",
        "engine": "pypdf",
        "engine_version": version("pypdf"),
        "reader_version": reader,
    }
    if not candidates:
        from app.ingest.document_formats import extract as native_extract

        return {
            "needs_ocr": False,
            "native_result": native_extract("native.pdf", raw),
            "candidate_pages": [],
        }
    return {
        "needs_ocr": True,
        "reader": reader,
        "format": "pdf",
        "provenance": provenance,
        "native_sources": [asdict(s) | {"provenance": provenance} for s in native],
        "candidate_pages": candidates,
    }


def merge_ocr_batches(inspected, batch_results):
    """Merge native sources and bounded page-batch OCR results in deterministic page order."""
    if not inspected.get("needs_ocr"):
        return inspected["native_result"]
    sources = list(inspected["native_sources"])
    routes = []
    pending_visual = []
    seen_pages = set()
    for batch in batch_results:
        for source in batch.get("sources", []):
            sources.append(source)
        for route in batch.get("routing", []):
            page = route.get("page")
            if page not in seen_pages:
                seen_pages.add(page)
                routes.append(route)
        for pv in batch.get("pending_visual", []):
            pending_visual.append(pv)
    routes.sort(key=lambda r: r.get("page", 0))
    pending_visual.sort(key=lambda p: p.get("page", 0))
    sources.sort(
        key=lambda s: (s["locator"]["page"], s["locator"]["kind"] == "pdf_region")
    )
    if (
        not sources
        or len(sources) > 3000
        or sum(len(s["text"]) for s in sources) > 1_000_000
    ):
        raise Problem(413, "pdf_ocr_output_limit")
    return {
        "reader": inspected["reader"],
        "format": "pdf",
        "provenance": inspected["provenance"],
        "sources": sources,
        "routing": routes,
        **({"pending_visual": pending_visual} if pending_visual else {}),
    }


def extract(raw, page_numbers=None):
    inspection = []
    native = _pdf_sources(raw, allow_ocr=True, inspection=inspection)
    candidates = [
        p
        for p in inspection
        if not p["native_reliable"]
        or p["images"]
        or (p["painted"] and not p["native_text"].strip())
    ]
    if not candidates:
        # Keep the original reader profile and avoid importing/loading any model.
        from app.ingest.document_formats import extract as native_extract

        return native_extract("native.pdf", raw)
    if page_numbers is not None:
        wanted = set(page_numbers)
        if not wanted or len(wanted) > MAX_OCR_PAGES:
            raise Problem(413, "pdf_ocr_page_limit")
        candidates = [p for p in candidates if p["page"] in wanted]
        if not candidates:
            return {"sources": [], "routing": [], "pending_visual": []}
    elif len(candidates) > MAX_OCR_PAGES:
        raise Problem(413, "pdf_ocr_page_limit")
    if version("pypdfium2") != "5.16.0":
        raise Problem(503, "pdf_render_runtime_mismatch")
    import numpy as np
    import pypdfium2 as pdfium

    from app.ingest.image_ocr import create_engine, extract_frames

    reader = reader_profile(READER)
    provenance = {
        "method": "native",
        "engine": "pypdf",
        "engine_version": version("pypdf"),
        "reader_version": reader,
    }
    sources = (
        []
        if page_numbers is not None
        else [asdict(s) | {"provenance": provenance} for s in native]
    )
    routes = []
    pending_visual = []
    total_pixels = 0
    engine = None
    with closing(pdfium.PdfDocument(raw)) as document:
        for info in candidates:
            number = info["page"]
            with closing(document[number - 1]) as page, closing(render(page)) as bitmap:
                pixels = bitmap.to_numpy()
                height, width = pixels.shape[:2]
                total_pixels += height * width
                if total_pixels > MAX_RENDER_PIXELS:
                    raise Problem(413, "pdf_render_pixel_limit")
                # PDFium normally renders BGR; strip optional alpha, copy before close.
                pixels = np.ascontiguousarray(pixels[:, :, :3]).copy()
                transform = bitmap.get_posconv(page)
                masked = []
                if info["native_reliable"] and info["native_text"].strip():
                    with closing(page.get_textpage()) as textpage:
                        normalize = lambda s: "".join(s.split())
                        if normalize(textpage.get_text_bounded()) != normalize(
                            info["native_text"]
                        ):
                            raise Problem(422, f"pdf_text_layer_mismatch:page={number}")
                        count = textpage.count_rects()
                        if not 0 < count <= 3000:
                            raise Problem(
                                422, f"pdf_native_bounds_unavailable:page={number}"
                            )
                        for index in range(count):
                            left, bottom, right, top = textpage.get_rect(index)
                            corners = [
                                transform.to_bitmap(x, y)
                                for x, y in (
                                    (left, bottom),
                                    (right, bottom),
                                    (right, top),
                                    (left, top),
                                )
                            ]
                            x0 = max(0, min(x for x, y in corners) - 2)
                            y0 = max(0, min(y for x, y in corners) - 2)
                            x1 = min(width, max(x for x, y in corners) + 3)
                            y1 = min(height, max(y for x, y in corners) + 3)
                            if not x0 < x1 or not y0 < y1:
                                raise Problem(
                                    422, f"pdf_native_bounds_unavailable:page={number}"
                                )
                            pixels[y0:y1, x0:x1] = 255
                            masked.append((x0, y0, x1, y1))
                if not np.any(pixels != 255):
                    if not info["native_reliable"] or not info["native_text"].strip():
                        raise Problem(422, "ocr_no_text")
                    routes.append(
                        {
                            "page": number,
                            "route": "native+image-no-text",
                            "masked_regions": len(masked),
                        }
                    )
                    continue
                frame = {
                    "pixels": pixels,
                    "frame": 1,
                    "width": width,
                    "height": height,
                    "original_orientation": 1,
                    "coordinate_space": "exif_oriented_pixels",
                    "alpha_background": "white",
                }
                try:
                    if engine is None:
                        engine = create_engine()
                    ocr = extract_frames([frame], engine=engine)
                except Problem as error:
                    if (
                        error.code != "ocr_no_text"
                        or not info["native_reliable"]
                        or not info["native_text"].strip()
                    ):
                        raise
                    pending_visual.append({"page": number, "state": "waiting_for_vlm",
                                           "reason": "text_unreadable"})
                    routes.append(
                        {
                            "page": number,
                            "route": "native+image-no-text",
                            "masked_regions": len(masked),
                        }
                    )
                    continue
                for source in ocr["sources"]:
                    locator = source["locator"]
                    locator.pop("frame")
                    locator.pop("original_orientation")
                    locator["kind"] = "pdf_region"
                    locator["coordinate_space"] = "pdf_render_pixels"
                    locator["page"] = number
                    # Affine bitmap->PDF mapping explicitly handles rotation and CropBox.
                    locator["pdf_transform"] = [
                        list(transform.to_page(x, y))
                        for x, y in ((0, 0), (width, 0), (0, height))
                    ]
                    source["source_id"] = f"page-{number}-" + source["source_id"]
                    source["provenance"] = dict(
                        ocr["provenance"], reader_version=reader
                    )
                    sources.append(source)
                routes.append(
                    {
                        "page": number,
                        "route": "native+ocr" if masked else "ocr",
                        "masked_regions": len(masked),
                        "text_layer_fallback": not info["native_reliable"],
                        "text_layer_risks": info["text_layer_risks"],
                    }
                )
    if page_numbers is not None:
        return {
            "sources": sources,
            "routing": routes,
            **({"pending_visual": pending_visual} if pending_visual else {}),
        }
    sources.sort(
        key=lambda s: (s["locator"]["page"], s["locator"]["kind"] == "pdf_region")
    )
    if (
        not sources
        or len(sources) > 3000
        or sum(len(s["text"]) for s in sources) > 1_000_000
    ):
        raise Problem(413, "pdf_ocr_output_limit")
    return {
        "reader": reader,
        "format": "pdf",
        "provenance": provenance,
        "sources": sources,
        "routing": routes,
        **({"pending_visual": pending_visual} if pending_visual else {}),
    }

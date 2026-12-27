"""Bounded development PDF image routing, invoked in the parser sandbox only.

Returns source-bound observations for the visual worker. It does not publish,
index, infer completion, or extract raw hidden PDF image streams.
"""
import hashlib
import math
from contextlib import closing

from app.core.errors import Problem
from app.ingest.pdf_ocr import MAX_OCR_PAGES, MAX_RENDER_PIXELS, render
from app.ingest.visual_routing import route_image


def inspect_regions(raw, engine):
    import numpy as np
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfraw

    if not raw or len(raw) > 6 * 1024**2:
        raise Problem(413, "pdf_visual_input_limit")
    digest = hashlib.sha256(raw).hexdigest()
    regions = []
    rendered_pages = 0
    total_pixels = 0
    with closing(pdfium.PdfDocument(raw)) as document:
        if len(document) > 300:
            raise Problem(413, "pdf_visual_page_limit")
        for index in range(len(document)):
            with closing(document[index]) as page:
                # Rotated/cropped page transforms need the established PDF worker;
                # never silently route a crop whose coordinate system is uncertain.
                if (page.get_rotation() or tuple(page.get_cropbox()) != tuple(page.get_mediabox())
                        or tuple(page.get_mediabox())[:2] != (0, 0)):
                    raise Problem(422, "pdf_visual_transform_unverified")
                width, height = page.get_size()
                boxes = []
                for number, obj in enumerate(page.get_objects(max_depth=16)):
                    if number >= 10000:
                        raise Problem(413, "pdf_visual_object_limit")
                    if obj.type != pdfraw.FPDF_PAGEOBJ_IMAGE:
                        continue
                    x0, y0, x1, y1 = obj.get_bounds()
                    if not all(math.isfinite(v) for v in (x0, y0, x1, y1)):
                        raise Problem(422, "pdf_visual_bounds_invalid")
                    box = (max(0, x0), max(0, height-y1), min(width, x1), min(height, height-y0))
                    if box[0] < box[2] and box[1] < box[3]:
                        boxes.append(box)
                    if len(boxes) > 128:
                        raise Problem(413, "pdf_visual_region_limit")
                if not boxes:
                    continue
                rendered_pages += 1
                if rendered_pages > MAX_OCR_PAGES:
                    raise Problem(413, "pdf_ocr_page_limit")
                with closing(render(page)) as bitmap:
                    image = bitmap.to_pil().convert("RGB")
                try:
                    total_pixels += image.width * image.height
                    if total_pixels > MAX_RENDER_PIXELS:
                        raise Problem(413, "pdf_render_pixel_limit")
                    for number, box in enumerate(boxes, 1):
                        rect = (math.floor(box[0]*image.width/width), math.floor(box[1]*image.height/height),
                                math.ceil(box[2]*image.width/width), math.ceil(box[3]*image.height/height))
                        with image.crop(rect) as crop:
                            routed = route_image(engine, np.array(crop))
                        regions.append({"source_sha256": digest, "page": index+1,
                                        "region_id": f"page-{index+1}-image-{number}",
                                        "bbox_top_left_points": list(box),
                                        "state": routed.state, "reason": routed.reason,
                                        "texts": list(routed.ocr.txts) if routed.ocr is not None else []})
                finally:
                    image.close()
    return regions

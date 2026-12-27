"""Bounded PDFium object and visible-page audit for PDF text layers.

This is a conservative page fallback signal, not a visibility or redaction proof.
Only use inside the already resource-bounded parser child.
"""

import math


def _rectangle(box):
    if (
        len(box) != 4
        or not all(math.isfinite(float(value)) for value in box)
        or box[0] >= box[2]
        or box[1] >= box[3]
    ):
        raise ValueError("unusable PDF object bounds")
    return box


def _bounds(obj):
    return _rectangle(obj.get_bounds())


def _intersects(left, right):
    return (
        left[0] < right[2]
        and right[0] < left[2]
        and left[1] < right[3]
        and right[1] < left[3]
    )


def text_outside_crop(raw, page_number):
    """Return True if PDFium sees text clipped by the visible page box.

    None means PDFium could not provide enough evidence to trust pypdf's text.
    """
    import pypdfium2 as pdfium
    from pypdfium2 import raw as pdfium_raw

    try:
        with pdfium.PdfDocument(raw) as document:
            page = document[page_number - 1]
            try:
                visible = _rectangle(page.get_bbox())
                seen_text = 0
                for index, obj in enumerate(page.get_objects(max_depth=16)):
                    if index >= 10_000:
                        return None
                    if obj.type != pdfium_raw.FPDF_PAGEOBJ_TEXT:
                        continue
                    seen_text += 1
                    if seen_text > 5_000:
                        return None
                    bounds = _bounds(obj)
                    if (
                        bounds[0] < visible[0]
                        or bounds[1] < visible[1]
                        or bounds[2] > visible[2]
                        or bounds[3] > visible[3]
                    ):
                        return True
                return False if seen_text else None
            finally:
                page.close()
    except Exception:  # noqa: BLE001
        return None


def late_overlap(raw, page_number, candidates):
    """Return True for overlap, False for separation, None for uncertainty."""
    import pypdfium2 as pdfium
    from pypdfium2 import raw as pdfium_raw

    expected_counts = {
        pdfium_raw.FPDF_PAGEOBJ_IMAGE: candidates["image"],
        pdfium_raw.FPDF_PAGEOBJ_PATH: candidates["stroke"],
    }
    target_types = {key for key, count in expected_counts.items() if count}
    if not target_types:
        return False
    try:
        with pdfium.PdfDocument(raw) as document:
            page = document[page_number - 1]
            try:
                text_boxes = []
                seen_text = False
                seen_late = {key: 0 for key in target_types}
                comparisons = 0
                for index, obj in enumerate(page.get_objects(max_depth=16)):
                    if index >= 10_000:
                        return None
                    if obj.type == pdfium_raw.FPDF_PAGEOBJ_TEXT:
                        seen_text = True
                        if len(text_boxes) >= 5_000:
                            return None
                        text_boxes.append(_bounds(obj))
                    elif obj.type in target_types and text_boxes:
                        seen_late[obj.type] += 1
                        paint = _bounds(obj)
                        comparisons += len(text_boxes)
                        if comparisons > 200_000:
                            return None
                        if any(_intersects(text, paint) for text in text_boxes):
                            return True
                # pypdf saw text but PDFium did not: separation is not proven.
                if not seen_text or any(
                    seen_late[key] < expected_counts[key] for key in target_types
                ):
                    return None
                return False
            finally:
                page.close()
    except Exception:  # noqa: BLE001
        # A second parser disagreement must never make native text trusted.
        return None

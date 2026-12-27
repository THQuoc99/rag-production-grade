"""Private development routing. Caller supplies a bounded image and pinned engine."""
from dataclasses import dataclass
from typing import Any

from app.core.errors import Problem


@dataclass
class VisualRoute:
    state: str
    ocr: Any = None
    reason: str | None = None


def route_image(engine, pixels):
    """Reuse one detection pass; never claim VLM processing has completed.

    This adapter uses the pinned RapidOCR 3.10.1 internal pipeline so that
    preprocessing and output coordinate transforms match its full OCR call.
    Source identity, tenant authorization and durable VLM scheduling belong
    to the caller; this function neither publishes nor indexes content.
    """
    from importlib.metadata import version

    from rapidocr.main import RapidOCRError

    if version("rapidocr") != "3.10.1":
        raise Problem(503, "ocr_runtime_mismatch")
    original = engine.load_img(pixels)
    prepared, transforms = engine.preprocess_img(original)
    try:
        crops, detection = engine.detect_and_crop(prepared, transforms)
    except RapidOCRError as exc:
        if str(exc) != "The text detection result is empty":
            raise
        return VisualRoute("waiting_for_vlm", reason="no_text_detected")
    classified, classification = engine.cls_and_rotate(crops)
    recognition = engine.recognize_txt(classified)
    output = engine.build_final_output(
        original, detection, classification, recognition, crops, transforms
    )
    if not output.txts:
        return VisualRoute("waiting_for_vlm", reason="text_unreadable")
    return VisualRoute("ocr_ready", ocr=output)

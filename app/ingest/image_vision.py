"""Explicit image visual trial. Decode/OCR belongs in the offline parser child."""

import base64
import hashlib
from io import BytesIO

from app.core.errors import Problem

READER = "documents-image-visual-v1"


def prepare(raw):
    from PIL import Image

    from app.ingest.image_decode import MAX_BYTES, decode
    from app.ingest.image_ocr import extract_frames

    if not raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        raise Problem(415, "visual_image_format")
    frames = decode(raw)
    if len(frames) != 1:
        raise Problem(422, "visual_single_frame_required")
    frame = frames[0]
    try:
        parsed = extract_frames(frames)
    except Problem as error:
        if error.code != "ocr_no_text":
            raise
        parsed = {"format": "image", "sources": []}
    with Image.fromarray(frame["pixels"][:, :, ::-1]) as image:
        output = BytesIO()
        image.save(output, format="PNG")
    png = output.getvalue()
    if len(png) > MAX_BYTES:
        raise Problem(413, "visual_image_size")
    location = {k: v for k, v in frame.items() if k != "pixels"}
    location.update(
        kind="image_region",
        polygon=[
            [0, 0],
            [frame["width"], 0],
            [frame["width"], frame["height"]],
            [0, frame["height"]],
        ],
    )
    old = parsed.get("provenance")
    if old:
        for source in parsed["sources"]:
            source["provenance"] = dict(
                source.get("provenance", old), reader_version=READER
            )
    parsed.update(
        reader=READER,
        visual_image={
            "content_base64": base64.b64encode(png).decode("ascii"),
            "sha256": hashlib.sha256(png).hexdigest(),
            "location": location,
        },
    )
    return parsed


def describe(parsed, provider):
    """Called by explicitly enabled worker, after tenant/review and lease checks."""
    data = parsed.pop("visual_image")
    png = base64.b64decode(data["content_base64"], validate=True)
    if hashlib.sha256(png).hexdigest() != data["sha256"]:
        raise Problem(422, "visual_image_integrity")
    draft = provider.describe(png, "image/png", allow_external=True)
    if (
        draft.image_sha256 != data["sha256"]
        or draft.verified
        or draft.review_status != "needs_review"
    ):
        raise Problem(422, "visual_draft_integrity")
    provenance = {
        "method": "vlm",
        "engine": draft.provider,
        "engine_version": draft.model or "unspecified",
        "reader_version": READER,
        "visual": {
            "provider": draft.provider,
            "model": draft.model or "unspecified",
            "image_sha256": data["sha256"],
            "uncertainties": draft.result.uncertainties,
        },
    }
    parsed["provenance"] = provenance
    parsed["sources"].append(
        {
            "source_id": "frame-1-visual",
            "kind": "image",
            "text": draft.result.description
            + "".join("\n• " + item for item in draft.result.observations),
            "path": [],
            "locator": data["location"],
            "provenance": provenance,
        }
    )
    return parsed

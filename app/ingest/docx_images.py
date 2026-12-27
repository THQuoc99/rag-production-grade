"""Development embedded-picture OCR. All decode/inference/preview runs in the parser child."""

import base64
import hashlib
import json
import math
from dataclasses import dataclass
from io import BytesIO
from pathlib import PurePosixPath

from app.core.errors import Problem
from app.ingest.canonical import PictureReference, SourceLocation
from app.ingest.document_formats import IMAGE_MIMES, Source, envelope
from app.ingest.docx_package import R, W, load, target

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
READER = "documents-docx-pictures-v7/ocr-v2"
MAX_PICTURES = 8
MAX_FRAMES = 8
MAX_TOTAL_PIXELS = 12_000_000

ALLOWED = {
    W + "drawing",
    *[
        WP + name
        for name in (
            "inline",
            "anchor",
            "extent",
            "effectExtent",
            "docPr",
            "cNvGraphicFramePr",
            "simplePos",
            "positionH",
            "positionV",
            "posOffset",
            "align",
            "wrapNone",
            "wrapSquare",
            "wrapTight",
            "wrapThrough",
            "wrapTopAndBottom",
            "wrapPolygon",
            "start",
            "lineTo",
        )
    ],
    *[
        A + name
        for name in (
            "graphicFrameLocks",
            "picLocks",
            "graphic",
            "graphicData",
            "blip",
            "srcRect",
            "stretch",
            "fillRect",
            "xfrm",
            "off",
            "ext",
            "prstGeom",
            "avLst",
            "noFill",
        )
    ],
    *[
        PIC + name
        for name in ("pic", "nvPicPr", "cNvPr", "cNvPicPr", "blipFill", "spPr")
    ],
}


def flag(value):
    if value in {None, "false", "0", "off"}:
        return False
    if value in {"true", "1", "on"}:
        return True
    raise Problem(422, "invalid_docx_picture")


def resolve(drawing, part):
    if drawing.tag != W + "drawing" or any(
        node.tag not in ALLOWED for node in drawing.iter()
    ):
        raise Problem(422, "unsupported_docx_drawing")
    containers = [
        child for child in drawing if child.tag in {WP + "inline", WP + "anchor"}
    ]
    data = list(drawing.iter(A + "graphicData"))
    pictures = list(drawing.iter(PIC + "pic"))
    blips = list(drawing.iter(A + "blip"))
    if (
        len(containers) != 1
        or len(data) != 1
        or len(pictures) != 1
        or len(blips) != 1
        or data[0].get("uri") != PIC[1:-1]
    ):
        raise Problem(422, "unsupported_docx_drawing")
    if (
        len(drawing) != 1
        or containers[0].find(A + "graphic/" + A + "graphicData") is not data[0]
        or len(data[0]) != 1
        or data[0].find(PIC + "pic") is not pictures[0]
        or pictures[0].find(PIC + "blipFill/" + A + "blip") is not blips[0]
        or len(pictures[0].findall(PIC + "spPr")) != 1
        or len(pictures[0].findall(PIC + "blipFill/" + A + "stretch/" + A + "fillRect"))
        != 1
    ):
        raise Problem(422, "unsupported_docx_drawing")
    if pictures[0].find(PIC + "spPr").get("bwMode") not in {None, "auto"}:
        raise Problem(422, "unsupported_docx_picture_effect")
    blip = blips[0]
    if blip.get(R + "link") or not blip.get(R + "embed"):
        raise Problem(422, "external_docx_image")
    image = target(part, blip.get(R + "embed"), "image")
    image_part = str(image.partname).lstrip("/")
    extension = PurePosixPath(image_part).suffix.lstrip(".").lower()
    if (
        not image_part.startswith("word/media/")
        or extension not in IMAGE_MIMES
        or image.content_type != IMAGE_MIMES[extension]
    ):
        raise Problem(415, "unsupported_docx_image_format")
    envelope("embedded." + extension, image.blob, image.content_type, allow_images=True)
    for element in drawing.iter(A + "prstGeom"):
        if element.get("prst") != "rect":
            raise Problem(422, "unsupported_docx_picture_effect")
    for element in drawing.iter(A + "noFill"):
        if element.getparent().tag != PIC + "spPr" or len(element) or element.attrib:
            raise Problem(422, "unsupported_docx_picture_effect")
    for element in (*drawing.iter(WP + "effectExtent"), *drawing.iter(A + "fillRect")):
        if any(int(value) != 0 for value in element.attrib.values()):
            raise Problem(422, "unsupported_docx_picture_effect")
    extents = list(containers[0].findall(WP + "extent"))
    if len(extents) != 1 or any(
        not 0 < int(extents[0].get(key, "0")) <= 2**31 - 1 for key in ("cx", "cy")
    ):
        raise Problem(422, "invalid_docx_picture")
    transforms = pictures[0].findall(PIC + "spPr/" + A + "xfrm")
    if len(transforms) > 1:
        raise Problem(422, "invalid_docx_picture")
    transform = transforms[0] if transforms else None
    rotation = int(transform.get("rot", "0")) if transform is not None else 0
    angle = (rotation % (360 * 60000)) / 60000
    angle = int(angle) if angle.is_integer() else angle
    crops = pictures[0].findall(PIC + "blipFill/" + A + "srcRect")
    if len(crops) > 1:
        raise Problem(422, "invalid_docx_picture")
    crop = [int(crops[0].get(key, "0")) if crops else 0 for key in ("l", "t", "r", "b")]
    if (
        any(not -100000 <= value < 100000 for value in crop)
        or crop[0] + crop[2] >= 100000
        or crop[1] + crop[3] >= 100000
    ):
        raise Problem(422, "invalid_docx_picture_crop")
    hidden = any(
        flag(node.get("hidden"))
        for node in (*drawing.iter(WP + "docPr"), *drawing.iter(PIC + "cNvPr"))
    )
    return (
        image.blob,
        {
            "image_part": image_part,
            "relationship_id": blip.get(R + "embed"),
            "image_sha256": hashlib.sha256(image.blob).hexdigest(),
            "rotation_degrees": angle,
            "flip_horizontal": (
                flag(transform.get("flipH")) if transform is not None else False
            ),
            "flip_vertical": (
                flag(transform.get("flipV")) if transform is not None else False
            ),
            "layout": containers[0].tag.removeprefix(WP),
        },
        crop,
        hidden,
    )


def prepare(drawing, part, *, profile="docx-picture-raster-v2"):
    import numpy as np
    from PIL import Image

    from app.ingest.image_decode import decode

    raw, metadata, crop, hidden = resolve(drawing, part)
    if hidden:
        return []
    result = []
    for frame in decode(raw):
        width, height = frame["width"], frame["height"]
        box = [
            round(width * crop[0] / 100000),
            round(height * crop[1] / 100000),
            round(width * (100000 - crop[2]) / 100000),
            round(height * (100000 - crop[3]) / 100000),
        ]
        picture = PictureReference(
            profile=profile,
            source_width=width,
            source_height=height,
            crop_box=box,
            **metadata,
        )
        with Image.fromarray(frame["pixels"][:, :, ::-1]) as source:
            if box[0] < 0 or box[1] < 0 or box[2] > width or box[3] > height:
                image = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), "white")
                image.paste(source, (-box[0], -box[1]))
            else:
                image = source.crop(box)
        try:
            operations = []
            if picture.flip_horizontal:
                operations.append(Image.Transpose.FLIP_LEFT_RIGHT)
            if picture.flip_vertical:
                operations.append(Image.Transpose.FLIP_TOP_BOTTOM)
            if picture.rotation_degrees and picture.rotation_degrees % 90 == 0:
                operations.append(
                    {
                        90: Image.Transpose.ROTATE_270,
                        180: Image.Transpose.ROTATE_180,
                        270: Image.Transpose.ROTATE_90,
                    }[picture.rotation_degrees]
                )
            for operation in operations:
                transformed = image.transpose(operation)
                image.close()
                image = transformed
            if picture.rotation_degrees % 90:
                radians = math.radians(picture.rotation_degrees)
                bounded_width = (
                    math.ceil(
                        abs(image.width * math.cos(radians))
                        + abs(image.height * math.sin(radians))
                    )
                    + 2
                )
                bounded_height = (
                    math.ceil(
                        abs(image.width * math.sin(radians))
                        + abs(image.height * math.cos(radians))
                    )
                    + 2
                )
                if (
                    max(bounded_width, bounded_height) > 16000
                    or bounded_width * bounded_height > 8_000_000
                ):
                    raise Problem(413, "docx_picture_pixel_limit")
                transformed = image.rotate(
                    -picture.rotation_degrees,
                    resample=Image.Resampling.BICUBIC,
                    expand=True,
                    fillcolor="white",
                )
                image.close()
                image = transformed
            pixels = np.asarray(image, dtype=np.uint8)[:, :, ::-1].copy()
            result.append(
                dict(
                    frame,
                    pixels=pixels,
                    width=image.width,
                    height=image.height,
                    coordinate_space="docx_picture_pixels",
                    picture=picture.model_dump(),
                )
            )
        finally:
            image.close()
    return result


@dataclass
class OCRSource(Source):
    provenance: dict | None = None
    engine_score: float | None = None


class Pictures:
    def __init__(self):
        self.present = False
        self.count = 0
        self.frames = 0
        self.pixels = 0
        self.engine = None
        self.cache = {}

    def observe(self, root):
        self.present = self.present or next(root.iter(W + "drawing"), None) is not None

    def __call__(self, drawing, part, location, path):
        from app.ingest.image_ocr import create_engine, extract_frames
        from app.ingest.ocr_profile import reader_profile

        self.count += 1
        if self.count > MAX_PICTURES:
            raise Problem(413, "docx_picture_limit")
        frames = prepare(drawing, part)
        self.frames += len(frames)
        self.pixels += sum(
            max(
                frame["picture"]["source_width"] * frame["picture"]["source_height"],
                frame["width"] * frame["height"],
            )
            for frame in frames
        )
        if self.frames > MAX_FRAMES or self.pixels > MAX_TOTAL_PIXELS:
            raise Problem(413, "docx_picture_pixel_limit")
        result = []
        for frame in frames:
            cache_key = json.dumps(
                [frame["picture"], frame["frame"], frame.get("pixel_normalization")],
                sort_keys=True,
            )
            if cache_key not in self.cache:
                if self.engine is None:
                    self.engine = create_engine()
                # The OCR helper owns validation, scores and actual detector polygons.
                self.cache[cache_key] = extract_frames([frame], engine=self.engine)
            parsed = self.cache[cache_key]
            for index, source in enumerate(parsed["sources"], 1):
                locator = dict(location, **source["locator"])
                locator.update(
                    kind="docx_image_region",
                    coordinate_space="docx_picture_pixels",
                    picture=frame["picture"],
                )
                result.append(
                    OCRSource(
                        f"picture_{self.count}_frame_{frame['frame']}_region_{index}",
                        source["text"],
                        locator,
                        list(path),
                        "paragraph",
                        provenance=dict(
                            parsed["provenance"], reader_version=reader_profile(READER)
                        ),
                        engine_score=source["engine_score"],
                    )
                )
        return result


def extract(raw):
    from app.ingest.document_processors import NativeProcessor
    from app.ingest.docx_structure import read
    from app.ingest.ocr_profile import reader_profile

    pictures = Pictures()
    processor = NativeProcessor(
        "docx",
        "python-docx",
        "python-docx",
        lambda content: read(content, image_handler=pictures),
    )
    parsed = processor.extract(raw)
    if pictures.present:
        parsed["reader"] = reader_profile(READER)
        parsed["provenance"]["reader_version"] = reader_profile(READER)
    return parsed


def preview(raw, locator):
    from docx.oxml import parse_xml
    from PIL import Image

    location = SourceLocation.model_validate(locator)
    if location.kind != "docx_image_region":
        raise Problem(422, "invalid_docx_picture_source")
    document = load(raw)
    part = next(
        (
            part
            for part in document.part.package.parts
            if str(part.partname).lstrip("/") == location.part
        ),
        None,
    )
    if part is None:
        raise Problem(404, "picture_source_not_found")
    root = parse_xml(part.blob)
    drawing = next(
        (
            node
            for node in root.iter(W + "drawing")
            if node.getroottree().getpath(node) == location.element_path
        ),
        None,
    )
    if drawing is None:
        raise Problem(404, "picture_source_not_found")
    frames = prepare(drawing, part, profile=location.picture.profile)
    frame = next((frame for frame in frames if frame["frame"] == location.frame), None)
    if frame is None:
        raise Problem(404, "picture_frame_not_found")
    if frame["picture"] != location.picture.model_dump() or (
        frame["width"],
        frame["height"],
    ) != (location.width, location.height):
        raise Problem(503, "picture_source_integrity_failed")
    normalization = (
        location.pixel_normalization.model_dump()
        if location.pixel_normalization is not None
        else None
    )
    if frame.get("pixel_normalization") != normalization:
        raise Problem(503, "picture_source_integrity_failed")
    with Image.fromarray(frame["pixels"][:, :, ::-1]) as image, BytesIO() as output:
        image.thumbnail((1600, 1600))
        image.save(output, format="PNG")
        data = output.getvalue()
    if len(data) > 6 * 1024**2:
        raise Problem(413, "image_preview_limit")
    return {
        "content_base64": base64.b64encode(data).decode("ascii"),
        "width": location.width,
        "height": location.height,
    }

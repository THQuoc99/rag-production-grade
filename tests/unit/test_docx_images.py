"""Synthetic package/transform/security contracts; inference is tested separately."""

import base64
import unittest
from importlib.util import find_spec
from io import BytesIO
from unittest.mock import patch

from docx import Document
from docx.oxml import OxmlElement

from app.core.errors import Problem
from app.ingest.document_parser import parse
from app.ingest.docx_images import PIC, WP, A, Pictures, R, W, prepare, preview
from app.ingest.docx_package import load
from tests.document_fixtures import picture_docx


def package(document):
    target = BytesIO()
    document.save(target)
    return target.getvalue()


@unittest.skipUnless(
    find_spec("PIL") and find_spec("numpy"), "requires approved Q-026 image extra"
)
class DocxPictures(unittest.TestCase):
    def setUp(self):
        from PIL import Image

        with Image.new("RGB", (80, 40), "white") as image, BytesIO() as target:
            for y in range(40):
                for x in range(80):
                    image.putpixel((x, y), (255, 0, 0) if x < 40 else (0, 0, 255))
            image.save(target, format="PNG")
            self.image = target.getvalue()
        self.raw = picture_docx(self.image)
        self.document = load(self.raw)
        self.drawing = next(self.document.element.iter(W + "drawing"))

    def test_uint16_preview_checks_the_normalization_profile(self):
        from tests.document_fixtures import uint16_image

        raw = picture_docx(uint16_image(self.image))
        document = load(raw)
        drawing = next(document.element.iter(W + "drawing"))
        frame = prepare(drawing, document.part)[0]
        locator = {k: v for k, v in frame.items() if k != "pixels"} | {
            "kind": "docx_image_region",
            "part": "word/document.xml",
            "element_path": drawing.getroottree().getpath(drawing),
            "polygon": [[0.0, 0.0], [80.0, 0.0], [80.0, 40.0], [0.0, 40.0]],
        }
        result = preview(raw, locator)
        self.assertTrue(
            base64.b64decode(result["content_base64"]).startswith(b"\x89PNG")
        )
        locator["pixel_normalization"] = dict(
            locator["pixel_normalization"], source_mode="I;16B"
        )
        with self.assertRaises(Problem) as error:
            preview(raw, locator)
        self.assertEqual(error.exception.code, "picture_source_integrity_failed")

    def test_native_profile_is_identical_without_pictures_and_default_rejects_them(
        self,
    ):
        document = Document()
        document.add_paragraph("Native only 125.")
        raw = package(document)
        self.assertEqual(
            parse("text.docx", raw, docx_ocr=True), parse("text.docx", raw)
        )
        with self.assertRaises(Problem) as error:
            parse("picture.docx", self.raw)
        self.assertEqual(error.exception.code, "unsupported_docx_content")

    def test_crop_flip_and_rotation_have_explicit_metadata_and_bounded_preview(self):
        crop = OxmlElement("a:srcRect")
        crop.set("l", "25000")
        self.drawing.find(".//" + PIC + "blipFill").insert(1, crop)
        transform = self.drawing.find(".//" + A + "xfrm")
        transform.set("rot", "5400000")
        transform.set("flipH", "1")
        frame = prepare(self.drawing, self.document.part)[0]
        self.assertEqual((frame["width"], frame["height"]), (40, 60))
        self.assertEqual(frame["picture"]["crop_box"], [20, 0, 80, 40])
        self.assertTrue(frame["picture"]["flip_horizontal"])
        self.assertEqual(frame["picture"]["rotation_degrees"], 90)
        self.assertEqual(
            frame["pixels"][0, 0].tolist(), [255, 0, 0]
        )  # BGR blue at the rotated top.
        self.assertEqual(
            frame["pixels"][-1, 0].tolist(), [0, 0, 255]
        )  # Red at the bottom after flip then clockwise rotation.
        raw = package(self.document)
        locator = {k: v for k, v in frame.items() if k != "pixels"} | {
            "kind": "docx_image_region",
            "part": "word/document.xml",
            "element_path": self.drawing.getroottree().getpath(self.drawing),
            "polygon": [[0.0, 0.0], [40.0, 0.0], [40.0, 60.0], [0.0, 60.0]],
        }
        result = preview(raw, locator)
        self.assertTrue(
            base64.b64decode(result["content_base64"]).startswith(b"\x89PNG")
        )
        locator["picture"] = dict(locator["picture"], image_sha256="0" * 64)
        with self.assertRaises(Problem) as error:
            preview(raw, locator)
        self.assertEqual(error.exception.code, "picture_source_integrity_failed")

    def test_external_image_is_rejected_before_decode_or_network(self):
        from docx.opc.constants import RELATIONSHIP_TYPE as RT

        blip = self.drawing.find(".//" + A + "blip")
        for mode in ("link", "external-embed"):
            with self.subTest(mode=mode):
                if mode == "link":
                    blip.set(R + "link", "https://invalid.example/not-fetched.png")
                else:
                    blip.attrib.pop(R + "link", None)
                    key = self.document.part.relate_to(
                        "https://invalid.example/not-fetched.png",
                        RT.IMAGE,
                        is_external=True,
                    )
                    blip.set(R + "embed", key)
                with patch(
                    "app.ingest.image_decode.decode",
                    side_effect=AssertionError("external image reached decoder"),
                ), self.assertRaises(Problem) as error:
                    prepare(self.drawing, self.document.part)
                self.assertIn(
                    error.exception.code,
                    {"external_docx_image", "invalid_docx_relationship"},
                )

    def test_negative_crop_uses_white_padding_with_visible_source_bounds(self):
        crop = OxmlElement("a:srcRect")
        crop.set("l", "-50000")
        self.drawing.find(".//" + PIC + "blipFill").insert(1, crop)
        no_fill = OxmlElement("a:noFill")
        self.drawing.find(".//" + PIC + "spPr").append(no_fill)
        frame = prepare(self.drawing, self.document.part)[0]
        self.assertEqual(frame["picture"]["crop_box"], [-40, 0, 80, 40])
        self.assertEqual((frame["width"], frame["height"]), (120, 40))
        self.assertEqual(frame["pixels"][0, 0].tolist(), [255, 255, 255])
        self.assertEqual(frame["pixels"][0, 40].tolist(), [0, 0, 255])

    def test_unsupported_effect_rotation_and_crop_are_not_silently_ignored(self):
        for mutation, expected in (
            ("bw-mode", "unsupported_docx_picture_effect"),
            ("crop", "invalid_docx_picture_crop"),
            ("effect", "unsupported_docx_drawing"),
        ):
            with self.subTest(mutation=mutation):
                document = load(self.raw)
                drawing = next(document.element.iter(W + "drawing"))
                if mutation == "bw-mode":
                    drawing.find(".//" + PIC + "spPr").set("bwMode", "blackWhite")
                elif mutation == "crop":
                    element = OxmlElement("a:srcRect")
                    element.set("l", "100000")
                    drawing.find(".//" + PIC + "blipFill").append(element)
                else:
                    drawing.find(".//" + A + "blip").append(
                        OxmlElement("a:alphaModFix")
                    )
                with self.assertRaises(Problem) as error:
                    prepare(drawing, document.part)
                self.assertEqual(error.exception.code, expected)

    def test_misplaced_blip_and_unspecified_fill_do_not_invent_a_visible_picture(self):
        for mutation in ("move-blip", "remove-stretch", "move-picture"):
            with self.subTest(mutation=mutation):
                document = load(self.raw)
                drawing = next(document.element.iter(W + "drawing"))
                if mutation == "move-blip":
                    drawing.find(".//" + PIC + "spPr").append(
                        drawing.find(".//" + A + "blip")
                    )
                elif mutation == "remove-stretch":
                    stretch = drawing.find(".//" + A + "stretch")
                    stretch.getparent().remove(stretch)
                else:
                    drawing.find(".//" + A + "graphic").append(
                        drawing.find(".//" + PIC + "pic")
                    )
                with patch(
                    "app.ingest.image_decode.decode",
                    side_effect=AssertionError("invalid layout decoded"),
                ), self.assertRaises(Problem) as error:
                    prepare(drawing, document.part)
                self.assertEqual(error.exception.code, "unsupported_docx_drawing")

    def test_arbitrary_rotation_has_white_canvas_and_legacy_profile_remains_readable(
        self,
    ):
        transform = self.drawing.find(".//" + A + "xfrm")
        transform.set("rot", "2700000")
        frame = prepare(self.drawing, self.document.part)[0]
        self.assertEqual(frame["picture"]["rotation_degrees"], 45)
        self.assertEqual(frame["picture"]["profile"], "docx-picture-raster-v2")
        self.assertEqual(frame["width"], frame["height"])
        self.assertGreater(frame["width"], 80)
        self.assertEqual(frame["pixels"][0, 0].tolist(), [255, 255, 255])
        middle = frame["height"] // 2
        self.assertEqual(
            frame["pixels"][middle + 10, middle + 10].tolist(), [255, 0, 0]
        )
        self.assertEqual(
            frame["pixels"][middle - 10, middle - 10].tolist(), [0, 0, 255]
        )
        transform.set("rot", "0")
        old = prepare(
            self.drawing, self.document.part, profile="docx-picture-raster-v1"
        )[0]
        locator = {key: value for key, value in old.items() if key != "pixels"} | {
            "kind": "docx_image_region",
            "part": "word/document.xml",
            "element_path": self.drawing.getroottree().getpath(self.drawing),
            "polygon": [[0.0, 0.0], [80.0, 0.0], [80.0, 40.0], [0.0, 40.0]],
        }
        result = preview(package(self.document), locator)
        self.assertEqual((result["width"], result["height"]), (80, 40))
        from app.ingest.canonical import SourceLocation

        restored = SourceLocation.model_validate(locator).model_dump(exclude_none=True)
        self.assertEqual(restored["picture"]["profile"], "docx-picture-raster-v1")
        self.assertIs(type(restored["picture"]["rotation_degrees"]), int)

    def test_rotation_expansion_budget_is_checked_before_allocating_canvas(self):
        from PIL import Image

        with Image.new("RGB", (3000, 2000), "white") as image, BytesIO() as encoded:
            image.save(encoded, format="PNG")
            document = load(picture_docx(encoded.getvalue()))
        drawing = next(document.element.iter(W + "drawing"))
        drawing.find(".//" + A + "xfrm").set("rot", "2700000")
        with patch(
            "PIL.Image.Image.rotate",
            side_effect=AssertionError("oversized canvas allocated"),
        ), self.assertRaises(Problem) as error:
            prepare(drawing, document.part)
        self.assertEqual(error.exception.code, "docx_picture_pixel_limit")

    def test_embedded_tiff_frames_have_independent_pixel_sources(self):
        from PIL import Image

        with Image.new("RGB", (30, 20), "red") as first, Image.new(
            "RGB", (30, 20), "blue"
        ) as second, BytesIO() as encoded:
            first.save(encoded, format="TIFF", save_all=True, append_images=[second])
            document = load(picture_docx(encoded.getvalue()))
        drawing = next(document.element.iter(W + "drawing"))
        frames = prepare(drawing, document.part)
        self.assertEqual([frame["frame"] for frame in frames], [1, 2])
        self.assertEqual(frames[0]["pixels"][0, 0].tolist(), [0, 0, 255])
        self.assertEqual(frames[1]["pixels"][0, 0].tolist(), [255, 0, 0])

    def test_hidden_picture_does_not_decode_or_initialize_engine(self):
        self.drawing.find(".//" + WP + "docPr").set("hidden", "1")
        with patch(
            "app.ingest.image_decode.decode",
            side_effect=AssertionError("hidden image decoded"),
        ):
            self.assertEqual(prepare(self.drawing, self.document.part), [])

    def test_aggregate_picture_budget_is_checked_before_model(self):
        with patch("app.ingest.docx_images.MAX_TOTAL_PIXELS", 1), patch(
            "app.ingest.image_ocr.create_engine",
            side_effect=AssertionError("budget bypass"),
        ), self.assertRaises(Problem) as error:
            Pictures()(self.drawing, self.document.part, {}, [])
        self.assertEqual(error.exception.code, "docx_picture_pixel_limit")

import unittest
from importlib.util import find_spec
from io import BytesIO
from unittest.mock import patch

try:
    from PIL import Image
except ImportError:
    Image = None

from app.core.errors import Problem
from app.ingest.image_decode import decode


def fixture(format="PNG", mode="RGB", size=(30, 20), **kwargs):
    image = Image.new(mode, size)
    out = BytesIO()
    image.save(out, format=format, **kwargs)
    image.close()
    return out.getvalue()


@unittest.skipIf(
    Image is None or find_spec("numpy") is None,
    "requires optional Q-026 decoder dependencies",
)
class ImageDecode(unittest.TestCase):
    def test_codec_compatibility_table_is_restored_after_success_and_failure(self):
        import numpy as np
        from PIL import TiffImagePlugin

        with (
            Image.fromarray(np.array([[0, 65535]], dtype=">u2")) as image,
            BytesIO() as output,
        ):
            image.save(output, format="TIFF", tiffinfo={262: 0})
            raw = output.getvalue()
        before = dict(TiffImagePlugin.OPEN_INFO)
        self.assertEqual(decode(raw)[0]["pixels"][0, :, 0].tolist(), [255, 0])
        self.assertEqual(TiffImagePlugin.OPEN_INFO, before)
        with self.assertRaises(Problem):
            decode(b"corrupt")
        self.assertEqual(TiffImagePlugin.OPEN_INFO, before)
        with (
            patch("PIL.__version__", "unapproved-future-version"),
            self.assertRaises(Problem),
        ):
            decode(raw)
        self.assertEqual(TiffImagePlugin.OPEN_INFO, before)

    def test_unsigned_16bit_png_tiff_preserve_high_bits_and_byte_order(self):
        import numpy as np

        for format, dtype in (("PNG", "<u2"), ("TIFF", "<u2"), ("TIFF", ">u2")):
            with self.subTest(format=format, dtype=dtype):
                pixels = np.array([[0, 257, 32768, 65535]], dtype=dtype)
                with Image.fromarray(pixels) as source, BytesIO() as output:
                    source.save(output, format=format)
                    raw = output.getvalue()
                frame = decode(raw)[0]
                self.assertEqual(frame["pixels"][0, :, 0].tolist(), [0, 1, 128, 255])
                self.assertEqual(frame["pixels"].shape, (1, 4, 3))
                self.assertEqual(str(frame["pixels"].dtype), "uint8")
                self.assertEqual(
                    frame["pixel_normalization"]["profile"], "uint16-full-range-v1"
                )

    def test_transparent_black_pixels_are_composited_on_white(self):
        frame = decode(fixture(mode="RGBA"))[0]
        self.assertEqual(frame["pixels"][0, 0].tolist(), [255, 255, 255])
        self.assertEqual(frame["alpha_background"], "white")

    def test_uint16_white_zero_and_compression_are_explicit(self):
        import numpy as np
        from PIL import TiffImagePlugin

        for compression in ("raw", "tiff_lzw", "tiff_adobe_deflate", "packbits"):
            with self.subTest(compression=compression):
                pixels = np.array([[0, 257, 32768, 65535]], dtype=">u2")
                with Image.fromarray(pixels) as image, BytesIO() as output:
                    tags = TiffImagePlugin.ImageFileDirectory_v2()
                    tags[262] = 0
                    image.save(
                        output, format="TIFF", tiffinfo=tags, compression=compression
                    )
                    raw = output.getvalue()
                frame = decode(raw)[0]
                self.assertEqual(frame["pixels"][0, :, 0].tolist(), [255, 254, 127, 0])
                self.assertEqual(
                    frame["pixel_normalization"]["photometric"], "white-is-zero"
                )

    def test_uint16_orientation_frames_and_budget_before_transform(self):
        import numpy as np

        pixels = np.array([[0, 257, 65535], [65535, 32768, 0]], dtype=np.uint16)
        for format in ("TIFF", "PNG"):
            with (
                self.subTest(format=format),
                Image.fromarray(pixels) as image,
                BytesIO() as output,
            ):
                exif = Image.Exif()
                exif[274] = 6
                image.save(output, format=format, exif=exif)
                raw = output.getvalue()
                frame = decode(raw)[0]
                self.assertEqual(frame["original_orientation"], 6)
                self.assertEqual((frame["width"], frame["height"]), (2, 3))
                self.assertEqual(
                    frame["pixels"][:, :, 0].tolist(), [[255, 0], [128, 1], [0, 255]]
                )
        with (
            patch("app.ingest.image_decode.MAX_PIXELS", 1),
            patch("PIL.ImageOps.exif_transpose") as transform,
            self.assertRaises(Problem) as error,
        ):
            decode(raw)
        self.assertEqual(error.exception.code, "image_pixel_limit")
        transform.assert_not_called()
        with (
            Image.fromarray(pixels) as first,
            Image.fromarray(pixels[:, ::-1]) as second,
            BytesIO() as output,
        ):
            first.save(output, format="TIFF", save_all=True, append_images=[second])
            frames = decode(output.getvalue())
        self.assertEqual([f["frame"] for f in frames], [1, 2])
        self.assertEqual(frames[1]["pixels"][0, :, 0].tolist(), [255, 1, 0])
        self.assertTrue(all("pixel_normalization" in f for f in frames))

    def test_uint16_custom_transfer_is_rejected_and_8bit_payload_unchanged(self):
        import numpy as np
        from PIL import TiffImagePlugin

        with (
            Image.fromarray(np.zeros((2, 3), dtype=np.uint16)) as image,
            BytesIO() as output,
        ):
            tags = TiffImagePlugin.ImageFileDirectory_v2()
            tags[280] = 0
            image.save(output, format="TIFF", tiffinfo=tags)
            raw = output.getvalue()
        with (
            patch("PIL.ImageOps.exif_transpose") as transform,
            self.assertRaises(Problem) as error,
        ):
            decode(raw)
        self.assertEqual(error.exception.code, "unsupported_image_mode")
        transform.assert_not_called()
        self.assertNotIn("pixel_normalization", decode(fixture())[0])

    def test_supported_formats_return_bgr_bytes_without_paths(self):
        for format in ("PNG", "JPEG", "TIFF", "WEBP"):
            with self.subTest(format=format):
                frames = decode(fixture(format))
                self.assertEqual(len(frames), 1)
                self.assertEqual(frames[0]["pixels"].shape, (20, 30, 3))
                self.assertEqual(str(frames[0]["pixels"].dtype), "uint8")
        with self.assertRaises(Problem) as error:
            decode("https://example.invalid/picture.png")
        self.assertEqual(error.exception.code, "image_bytes_required")

    def test_exif_rotation_has_explicit_coordinate_space(self):
        exif = Image.Exif()
        exif[274] = 6
        frame = decode(fixture("JPEG", exif=exif))[0]
        self.assertEqual((frame["width"], frame["height"]), (20, 30))
        self.assertEqual(frame["original_orientation"], 6)
        self.assertEqual(frame["coordinate_space"], "exif_oriented_pixels")

    def test_signed_integer_mode_is_rejected_before_transform(self):
        with patch("PIL.ImageOps.exif_transpose") as transform:
            with self.assertRaises(Problem) as error:
                decode(fixture("TIFF", mode="I"))
            transform.assert_not_called()
        self.assertEqual(error.exception.code, "unsupported_image_mode")

    def test_pixel_limits_before_load(self):
        with (
            patch("app.ingest.image_decode.MAX_PIXELS", 10),
            self.assertRaises(Problem) as error,
        ):
            decode(fixture())
        self.assertEqual(error.exception.code, "image_pixel_limit")

    def test_multipage_and_frame_budget(self):
        second = Image.new("RGB", (20, 10))
        raw = fixture("TIFF", save_all=True, append_images=[second])
        second.close()
        self.assertEqual([f["frame"] for f in decode(raw)], [1, 2])
        with (
            patch("app.ingest.image_decode.MAX_FRAMES", 1),
            self.assertRaises(Problem) as error,
        ):
            decode(raw)
        self.assertEqual(error.exception.code, "image_frame_limit")
        with (
            patch("app.ingest.image_decode.MAX_TOTAL_PIXELS", 650),
            self.assertRaises(Problem) as error,
        ):
            decode(raw)
        self.assertEqual(error.exception.code, "image_total_pixel_limit")

    def test_corrupt_and_disallowed_formats(self):
        for raw, code in (
            (b"corrupt", "invalid_image"),
            (fixture("BMP"), "unsupported_image_format"),
        ):
            with self.subTest(code=code), self.assertRaises(Problem) as error:
                decode(raw)
            self.assertEqual(error.exception.code, code)

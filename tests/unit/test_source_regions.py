import unittest

from pydantic import ValidationError

from app.ingest.canonical import SourceLocation


class RegionContract(unittest.TestCase):
    def test_pixel_normalization_is_typed_and_restricted_to_decoded_bitmaps(self):
        from app.ingest.canonical import PixelNormalization

        profile = {
            "profile": "uint16-full-range-v1",
            "source_mode": "I;16B",
            "photometric": "white-is-zero",
        }
        PixelNormalization.model_validate(profile)
        for change in (
            {"profile": "autocontrast"},
            {"source_mode": "I"},
            {"photometric": "guess"},
            {"range_min": 128},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                PixelNormalization.model_validate(profile | change)
        with self.assertRaises(ValidationError):
            SourceLocation(kind="page", page=1, pixel_normalization=profile)
        self.assertNotIn(
            "pixel_normalization",
            SourceLocation(kind="page", page=1).model_dump(exclude_none=True),
        )

    def test_image_polygon_and_coordinate_system_must_match(self):
        payload = {
            "kind": "image_region",
            "frame": 1,
            "width": 100,
            "height": 80,
            "original_orientation": 6,
            "coordinate_space": "exif_oriented_pixels",
            "alpha_background": "white",
            "polygon": [[0.0, 0.0], [100.0, 0.0], [100.0, 80.0], [0.0, 80.0]],
        }
        SourceLocation.model_validate(payload)
        for changes in (
            {"polygon": [[0.0, 0.0], [101.0, 0.0], [100.0, 80.0], [0.0, 80.0]]},
            {"polygon": [[float("nan"), 0.0]] * 4},
            {"coordinate_space": "pdf_render_pixels"},
            {"frame": 9},
            {"polygon": [[0.0, 0.0]] * 3},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                SourceLocation.model_validate(payload | changes)

    def test_pdf_requires_real_finite_transform_and_no_image_frame(self):
        payload = {
            "kind": "pdf_region",
            "page": 1,
            "width": 100,
            "height": 80,
            "coordinate_space": "pdf_render_pixels",
            "alpha_background": "white",
            "polygon": [[0.0, 0.0], [100.0, 0.0], [100.0, 80.0], [0.0, 80.0]],
            "pdf_transform": [[0.0, 80.0], [100.0, 80.0], [0.0, 0.0]],
        }
        SourceLocation.model_validate(payload)
        for changes in (
            {"pdf_transform": None},
            {
                "pixel_normalization": {
                    "profile": "uint16-full-range-v1",
                    "source_mode": "I;16",
                    "photometric": "black-is-zero",
                }
            },
            {"pdf_transform": [[0.0], [1.0], [2.0]]},
            {"frame": 1},
            {"pdf_transform": [[float("inf"), 0.0]] * 3},
            {"coordinate_space": "exif_oriented_pixels"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                SourceLocation.model_validate(payload | changes)

    def test_native_source_cannot_carry_fake_image_polygon(self):
        with self.assertRaises(ValidationError):
            SourceLocation.model_validate(
                {"kind": "page", "page": 1, "polygon": [[0.0, 0.0]] * 4}
            )

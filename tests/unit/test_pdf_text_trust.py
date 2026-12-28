"""Real PDF content streams for conservative trust decisions; no inference mock proof."""

import unittest
from importlib.util import find_spec
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
)

from app.core.errors import Problem
from app.ingest.document_formats import _pdf_sources
from app.ingest.document_parser import parse
from app.ingest.parser_process import parse_isolated
from tests.document_fixtures import cropped_pdf, duplicate_text_pdf, pdf


def document(
    prefix=b"", suffix=b"", state=None, form=None, indirect=False, image=False
):
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(pdf(["VISIBLE 777."]))))
    page = writer.pages[0]
    resources = page["/Resources"]
    text = page.get_contents().get_data()
    if state is not None:
        resources[NameObject("/ExtGState")] = DictionaryObject(
            {NameObject("/G0"): writer._add_object(state)}
        )
    if image:
        pixel = DecodedStreamObject()
        pixel.set_data(b"\xff")
        pixel.update(
            {
                NameObject("/Type"): NameObject("/XObject"),
                NameObject("/Subtype"): NameObject("/Image"),
                NameObject("/Width"): NumberObject(1),
                NameObject("/Height"): NumberObject(1),
                NameObject("/ColorSpace"): NameObject("/DeviceGray"),
                NameObject("/BitsPerComponent"): NumberObject(8),
            }
        )
        resources[NameObject("/XObject")] = DictionaryObject(
            {NameObject("/I0"): writer._add_object(pixel)}
        )
    if form is not None:
        obj = DecodedStreamObject()
        obj.set_data(text if form == "text" else b"1 g 0 0 20 20 re f")
        obj.update(
            {
                NameObject("/Type"): NameObject("/XObject"),
                NameObject("/Subtype"): NameObject("/Form"),
                NameObject("/BBox"): ArrayObject(
                    [NumberObject(n) for n in (0, 0, 612, 792)]
                ),
                NameObject("/Resources"): writer._add_object(
                    DictionaryObject(dict(resources))
                ),
            }
        )
        resources[NameObject("/XObject")] = DictionaryObject(
            {NameObject("/F0"): writer._add_object(obj)}
        )
        text = b"/F0 Do\n" + (b"" if form == "text" else text)
    if indirect:
        page[NameObject("/Resources")] = writer._add_object(resources)
    contents = DecodedStreamObject()
    contents.set_data(prefix + b"\n" + text + b"\n" + suffix)
    page[NameObject("/Contents")] = writer._add_object(contents)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def inspect(raw):
    pages = []
    sources = _pdf_sources(raw, allow_ocr=True, inspection=pages)
    return sources, pages[0]


@unittest.skipUnless(find_spec("pypdfium2"), "requires optional Q-026 PDFium visibility audit")
class PDFTextTrust(unittest.TestCase):
    def test_text_origin_inside_page_but_glyphs_spill_past_edge(self):
        from app.ingest.pdf_overlap import text_outside_crop

        edge = document(prefix=b"q 1 0 0 1 540 0 cm", suffix=b"Q")
        self.assertIn("VISIBLE 777.", PdfReader(BytesIO(edge)).pages[0].extract_text())
        self.assertIs(text_outside_crop(edge, 1), True)
        sources, page = inspect(edge)
        self.assertEqual(sources, [])
        self.assertIn("text_outside_crop", page["text_layer_risks"])

    def test_clipping_path_hides_text_without_contaminating_native_source(self):
        from pypdfium2 import PdfDocument

        for hidden in (
            document(prefix=b"q 0 0 1 1 re W n", suffix=b"Q"),
            document(prefix=b"q 0 0 1 1 re W* n", suffix=b"Q"),
            document(prefix=b"q 0 0 1 1 re W n", suffix=b"Q", form="text"),
        ):
            with self.subTest(form=b"/F0 Do" in hidden, digest=hidden[-24:]):
                self.assertIn(
                    "VISIBLE 777.", PdfReader(BytesIO(hidden)).pages[0].extract_text()
                )
                with PdfDocument(hidden) as document_pdf:
                    page_pdf = document_pdf[0]
                    try:
                        image = page_pdf.render(scale=1).to_pil().convert("RGB")
                        self.assertEqual(image.getextrema(), ((255, 255),) * 3)
                        image.close()
                    finally:
                        page_pdf.close()
                sources, page = inspect(hidden)
                self.assertEqual(sources, [])
                self.assertIn("clipped_text", page["text_layer_risks"])
                with (
                    patch(
                        "app.ingest.image_ocr.create_engine",
                        side_effect=AssertionError("blank clip loaded OCR"),
                    ),
                    self.assertRaises(Problem) as error,
                ):
                    parse("clipped.pdf", hidden, pdf_ocr=True)
                self.assertEqual(error.exception.code, "ocr_no_text")
                # The opt-in hybrid profile does not silently change API 1.0.
                self.assertIn(
                    "VISIBLE 777.", parse("clipped.pdf", hidden)["sources"][0]["text"]
                )

        for raw in (
            document(prefix=b"q 0 0 1 1 re W n Q"),
            document(suffix=b"q 0 0 1 1 re W n Q"),
        ):
            with self.subTest(restored=raw[:30]):
                sources, page = inspect(raw)
                self.assertEqual(len(sources), 1)
                self.assertTrue(page["native_reliable"])
        with self.assertRaises(Problem) as child_error:
            parse_isolated(
                "clipped.pdf",
                document(prefix=b"q 0 0 1 1 re W n", suffix=b"Q"),
                pdf_ocr=True,
            )
        self.assertEqual(child_error.exception.code, "ocr_no_text")

    def test_duplicate_text_at_same_position_falls_back(self):
        raw = duplicate_text_pdf("VISIBLE 777.")
        sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertIn("duplicate_text_position", page["text_layer_risks"])

        separated = document(suffix=b"BT /F1 12 Tf 50 700 Td (VISIBLE 777.) Tj ET")
        sources, page = inspect(separated)
        self.assertTrue(sources)
        self.assertNotIn("duplicate_text_position", page["text_layer_risks"])

    def test_fragment_budget_falls_back_without_retaining_unbounded_positions(self):
        commands = b"BT /F1 12 Tf 50 750 Td (X) Tj ET\n" * 5_001
        raw = document(suffix=commands)
        sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertEqual(page["text_layer_risks"], ["text_fragment_limit"])

    def test_cropped_text_is_not_a_native_source(self):
        from pypdfium2 import PdfDocument

        for rotation in (0, 90):
            hidden = cropped_pdf("HIDDEN-CANARY-999", 700)
            if rotation:
                writer = PdfWriter()
                writer.append(PdfReader(BytesIO(hidden)))
                writer.pages[0].rotate(rotation)
                output = BytesIO()
                writer.write(output)
                hidden = output.getvalue()
            with self.subTest(rotation=rotation), PdfDocument(hidden) as document_pdf:
                page_pdf = document_pdf[0]
                try:
                    image = page_pdf.render(scale=1).to_pil().convert("RGB")
                    self.assertEqual(image.getextrema(), ((255, 255),) * 3)
                    image.close()
                finally:
                    page_pdf.close()
                sources, page = inspect(hidden)
                self.assertEqual(sources, [])
                self.assertIn("text_outside_crop", page["text_layer_risks"])
                # API 1.0 keeps its native contract until a replacement gate exists.
                self.assertIn(
                    "HIDDEN-CANARY-999",
                    parse("cropped.pdf", hidden)["sources"][0]["text"],
                )

        visible = cropped_pdf("VISIBLE 777.", 780)
        sources, page = inspect(visible)
        self.assertEqual(len(sources), 1)
        self.assertTrue(page["native_reliable"])

    def test_text_outside_media_box_is_not_native(self):
        from pypdfium2 import PdfDocument

        raw = cropped_pdf("HIDDEN-CANARY-999", 700, resize_media=True)
        with PdfDocument(raw) as document_pdf:
            page_pdf = document_pdf[0]
            try:
                image = page_pdf.render(scale=1).to_pil().convert("RGB")
                self.assertEqual(image.getextrema(), ((255, 255),) * 3)
                image.close()
            finally:
                page_pdf.close()
        sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertIn("text_outside_crop", page["text_layer_risks"])

    def test_crop_geometry_disagreement_falls_back(self):
        raw = cropped_pdf("VISIBLE 777.", 780)
        with patch("app.ingest.pdf_overlap.text_outside_crop", return_value=None):
            sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertEqual(page["text_layer_risks"], ["crop_geometry_unknown"])

    def test_extractor_origin_and_renderer_disagreement_falls_back(self):
        raw = cropped_pdf("HIDDEN-CANARY-999", 700, resize_media=True)
        with patch("app.ingest.pdf_overlap.text_outside_crop", return_value=False):
            sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertEqual(page["text_layer_risks"], ["crop_geometry_disagreement"])

    def test_late_image_or_stroke_overlap_falls_back_without_penalizing_separate_paint(
        self,
    ):
        cases = (
            (document(suffix=b"q 612 0 0 92 0 700 cm /I0 Do Q", image=True), False),
            (document(suffix=b"q 100 w 0 750 m 612 750 l S Q"), False),
            (document(suffix=b"q 100 0 0 100 0 0 cm /I0 Do Q", image=True), True),
            (document(suffix=b"q 2 w 0 200 m 612 200 l S Q"), True),
            (document(prefix=b"q 612 0 0 92 0 700 cm /I0 Do Q", image=True), True),
        )
        for raw, reliable in cases:
            with self.subTest(reliable=reliable, digest=raw[-24:]):
                sources, page = inspect(raw)
                self.assertEqual(bool(sources), reliable)
                self.assertEqual(page["native_reliable"], reliable)
                if not reliable:
                    self.assertIn("late_paint_overlap", page["text_layer_risks"])

    def test_late_paint_geometry_disagreement_falls_back(self):
        raw = document(suffix=b"q 100 0 0 100 0 0 cm /I0 Do Q", image=True)
        with patch("app.ingest.pdf_overlap.late_overlap", return_value=None):
            sources, page = inspect(raw)
        self.assertEqual(sources, [])
        self.assertEqual(page["text_layer_risks"], ["late_paint_geometry_unknown"])

    def test_later_fill_cannot_make_covered_text_trusted(self):
        for operator in (b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*"):
            with self.subTest(operator=operator):
                raw = document(suffix=b"q 1 g 0 700 612 92 re " + operator + b" Q")
                sources, page = inspect(raw)
                self.assertEqual(sources, [])
                self.assertFalse(page["native_reliable"])
                self.assertIn("paint_after_text", page["text_layer_risks"])

    def test_paint_chronology_survives_form_and_graphics_restores(self):
        for raw in (
            document(form="text", suffix=b"q 1 g 0 700 612 92 re f Q"),
            document(form="background", suffix=b"q /F0 Do Q"),
        ):
            with self.subTest(form=raw[:30]):
                sources, page = inspect(raw)
                self.assertEqual(sources, [])
                self.assertIn("paint_after_text", page["text_layer_risks"])

    def test_white_background_restore_keeps_exact_native_profile(self):
        raw = document(b"q 1 g 0 0 612 792 re f Q", indirect=True)
        sources, page = inspect(raw)
        self.assertTrue(page["native_reliable"])
        self.assertEqual(page["text_layer_risks"], [])
        self.assertEqual(len(sources), 1)
        with patch(
            "app.ingest.image_ocr.create_engine",
            side_effect=AssertionError("extra OCR"),
        ):
            self.assertEqual(parse("a.pdf", raw, pdf_ocr=True), parse("a.pdf", raw))

    def test_unused_transparency_and_opaque_state_keep_native(self):
        for prefix, alpha in ((b"", 0), (b"q /G0 gs Q", 1)):
            with self.subTest(prefix=prefix, alpha=alpha):
                state = DictionaryObject({NameObject("/ca"): FloatObject(alpha)})
                sources, page = inspect(document(prefix, state=state))
                self.assertTrue(page["native_reliable"])
                self.assertEqual(len(sources), 1)

    def test_forms_inherit_fill_but_do_not_leak_fill_to_parent(self):
        sources, page = inspect(document(b"1 1 1 rg", form="text", indirect=True))
        self.assertEqual(sources, [])
        self.assertEqual(page["text_layer_risks"], ["white_text"])
        sources, page = inspect(document(form="background"))
        self.assertTrue(page["native_reliable"])
        self.assertEqual(len(sources), 1)

    def test_device_white_text_variants_are_not_native(self):
        for color in (
            b"1 g",
            b"1 1 1 rg",
            b"0 0 0 0 k",
            b"/DeviceRGB cs 1 1 1 scn",
        ):
            with self.subTest(color=color):
                sources, page = inspect(document(color))
                self.assertEqual(sources, [])
                self.assertEqual(page["text_layer_risks"], ["white_text"])

    def test_device_near_white_text_renders_blank_and_is_not_native(self):
        from pypdfium2 import PdfDocument

        for color in (
            b"0.999 g",
            b"0.999 0.999 0.999 rg",
            b"0.001 0.001 0.001 0.001 k",
        ):
            with self.subTest(color=color):
                raw = document(color)
                with PdfDocument(raw) as pdf_document:
                    page_pdf = pdf_document[0]
                    try:
                        with page_pdf.render(scale=1).to_pil().convert("RGB") as image:
                            self.assertEqual(image.getextrema(), ((255, 255),) * 3)
                    finally:
                        page_pdf.close()
                sources, page = inspect(raw)
                self.assertEqual(sources, [])
                self.assertIn("near_white_text", page["text_layer_risks"])

        sources, page = inspect(document(b"0.9 g"))
        self.assertTrue(page["native_reliable"])
        self.assertEqual(len(sources), 1)
        raw = document(b"0.999 g")
        with (
            patch(
                "app.ingest.image_ocr.create_engine",
                side_effect=AssertionError("blank near-white page loaded OCR"),
            ),
            self.assertRaises(Problem) as error,
        ):
            parse("near-white.pdf", raw, pdf_ocr=True)
        self.assertEqual(error.exception.code, "ocr_no_text")

    def test_transfer_function_and_blend_array_fall_back_without_hashing_objects(self):
        function = DictionaryObject(
            {
                NameObject("/FunctionType"): NumberObject(2),
                NameObject("/Domain"): ArrayObject([NumberObject(0), NumberObject(1)]),
                NameObject("/C0"): ArrayObject([NumberObject(0)]),
                NameObject("/C1"): ArrayObject([NumberObject(1)]),
                NameObject("/N"): NumberObject(1),
            }
        )
        for state, risk in (
            (
                DictionaryObject({NameObject("/TR2"): function}),
                "nondefault_transfer_function",
            ),
            (
                DictionaryObject(
                    {
                        NameObject("/BM"): ArrayObject(
                            [NameObject("/Normal"), NameObject("/Multiply")]
                        )
                    }
                ),
                "nondefault_blend_mode",
            ),
        ):
            with self.subTest(risk=risk):
                sources, page = inspect(document(b"/G0 gs", state=state))
                self.assertEqual(sources, [])
                self.assertEqual(page["text_layer_risks"], [risk])

    def test_invalid_graphics_and_excessive_stack_fail_before_ocr(self):
        invalid_alpha = DictionaryObject({NameObject("/ca"): NumberObject(2)})
        for raw, code in (
            (document(b"q " * 129), "pdf_graphics_stack_limit"),
            (document(b"Q"), "invalid_pdf_graphics_state"),
            (document(b"/Missing gs"), "invalid_pdf_graphics_state"),
            (document(b"/G0 gs", state=invalid_alpha), "invalid_pdf_graphics_state"),
        ):
            with self.subTest(code=code), self.assertRaises(Problem) as error:
                inspect(raw)
            self.assertEqual(error.exception.code, code)
        self.assertTrue(
            inspect(document(b"q " * 128, b"Q " * 128))[1]["native_reliable"]
        )


if __name__ == "__main__":
    unittest.main()

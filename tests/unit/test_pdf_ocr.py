import hashlib
import unittest
from importlib.util import find_spec
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from app.core.errors import Problem
from app.ingest.canonical import from_extraction
from app.ingest.document_parser import parse
from app.ingest.parser_process import parse_isolated
from tests.document_fixtures import cropped_pdf, duplicate_text_pdf, image_pdf, pdf


class NativeRouting(unittest.TestCase):
    @unittest.skipUnless(find_spec("pypdfium2"), "requires optional Q-026 PDFium visibility audit")
    def test_native_pdf_keeps_exact_reader_and_never_imports_ocr(self):
        raw = pdf(["NATIVE-777 retained text."])
        with patch(
            "app.ingest.image_ocr.create_engine",
            side_effect=AssertionError("redundant OCR"),
        ):
            self.assertEqual(
                parse("native.pdf", raw, pdf_ocr=True), parse("native.pdf", raw)
            )


@unittest.skipUnless(
    find_spec("pypdfium2") and find_spec("rapidocr") and find_spec("PIL"),
    "requires Q-026 OCR extra",
)
class HybridRouting(unittest.TestCase):
    def test_duplicate_position_uses_rendered_text_once(self):
        raw = duplicate_text_pdf("VISIBLE 777.")
        self.assertEqual(
            parse("duplicate.pdf", raw)["sources"][0]["text"],
            "VISIBLE 777.VISIBLE 777.",
        )
        result = parse_isolated("duplicate.pdf", raw, pdf_ocr=True)
        self.assertEqual(result["routing"][0]["route"], "ocr")
        self.assertIn(
            "duplicate_text_position", result["routing"][0]["text_layer_risks"]
        )
        self.assertEqual(
            [source["text"] for source in result["sources"]], ["VISIBLE 777."]
        )
        self.assertTrue(
            all(source["provenance"]["method"] == "ocr" for source in result["sources"])
        )

    def test_blank_cropped_page_does_not_initialize_ocr_model(self):
        from app.ingest.pdf_ocr import extract

        raw = cropped_pdf("HIDDEN-CANARY-999", 700)
        with patch(
            "app.ingest.image_ocr.create_engine",
            side_effect=AssertionError("blank page initialized OCR"),
        ), self.assertRaises(Problem) as error:
            extract(raw)
        self.assertEqual(error.exception.code, "ocr_no_text")

    def test_crop_only_page_is_not_indexable_as_native(self):
        from pypdf import PdfReader

        for resize_media in (False, True):
            with self.subTest(resize_media=resize_media):
                raw = cropped_pdf("HIDDEN-CANARY-999", 700, resize_media)
                self.assertIn(
                    "HIDDEN-CANARY-999", PdfReader(BytesIO(raw)).pages[0].extract_text()
                )
                with self.assertRaises(Problem) as error:
                    parse_isolated("cropped.pdf", raw, pdf_ocr=True)
                self.assertEqual(error.exception.code, "ocr_no_text")

    def test_crop_with_visible_image_uses_only_rendered_pixels(self):
        raw = cropped_pdf("HIDDEN-CANARY-999", 700, image_bytes=self.image)
        result = parse_isolated("cropped-image.pdf", raw, pdf_ocr=True)
        texts = " ".join(source["text"] for source in result["sources"])
        self.assertNotIn("HIDDEN-CANARY-999", texts)
        self.assertIn("INV-125", texts)
        self.assertIn("text_outside_crop", result["routing"][0]["text_layer_risks"])
        self.assertTrue(result["routing"][0]["text_layer_fallback"])
        self.assertTrue(
            all(source["provenance"]["method"] == "ocr" for source in result["sources"])
        )

    def test_late_raster_cover_is_absent_from_actual_ocr(self):
        from pypdf import PdfReader

        from tests.document_fixtures import invisible_text_pdf

        for nested in (False, True):
            with self.subTest(nested=nested):
                raw = invisible_text_pdf(
                    self.image, visibility="image_occlusion", nested=nested
                )
                self.assertIn(
                    "HIDDEN-CANARY-999", PdfReader(BytesIO(raw)).pages[0].extract_text()
                )
                result = parse_isolated("covered-image.pdf", raw, pdf_ocr=True)
                texts = " ".join(source["text"] for source in result["sources"])
                self.assertNotIn("HIDDEN-CANARY-999", texts)
                self.assertIn("INV-125", texts)
                self.assertIn(
                    "late_paint_overlap", result["routing"][0]["text_layer_risks"]
                )
                self.assertEqual(result["routing"][0]["masked_regions"], 0)

    def test_covered_text_is_absent_from_rendered_ocr_and_sources(self):
        from pypdf import PdfReader

        from app.ingest.ocr_profile import vi_paths
        from tests.document_fixtures import invisible_text_pdf

        try:
            vi_paths()
        except Problem:
            self.skipTest("requires approved Q-030 Vietnamese model/dictionary")

        for nested in (False, True):
            with self.subTest(nested=nested):
                raw = invisible_text_pdf(
                    self.image, visibility="occlusion", nested=nested
                )
                self.assertIn(
                    "HIDDEN-CANARY-999", PdfReader(BytesIO(raw)).pages[0].extract_text()
                )
                result = parse_isolated(
                    "covered.pdf", raw, pdf_ocr=True, ocr_profile="vi"
                )
                texts = " ".join(s["text"] for s in result["sources"])
                self.assertNotIn("HIDDEN-CANARY-999", texts)
                self.assertIn("Tài liệu doanh nghiệp", texts)
                self.assertTrue(result["routing"][0]["text_layer_fallback"])
                self.assertIn(
                    "paint_after_text", result["routing"][0]["text_layer_risks"]
                )
                self.assertEqual(result["routing"][0]["masked_regions"], 0)

    def test_covered_only_page_is_not_indexable_as_native(self):
        from tests.document_fixtures import invisible_text_pdf

        with self.assertRaises(Problem) as error:
            parse_isolated(
                "covered-only.pdf",
                invisible_text_pdf(visibility="occlusion"),
                pdf_ocr=True,
            )
        self.assertEqual(error.exception.code, "ocr_no_text")

    def setUp(self):
        from app.ingest.image_ocr import model_paths

        try:
            model_paths()
        except Problem:
            self.skipTest("requires approved local OCR models")
        fixture = Path("artifacts/T-013/runtime/synthetic-ocr.png")
        if not fixture.is_file():
            self.skipTest("requires synthetic OCR fixture")
        self.image = fixture.read_bytes()

    def test_mixed_pdf_masks_native_and_retains_real_pdf_transform(self):
        raw = image_pdf(self.image, "NATIVE-777 retained text.")
        with self.assertRaises(Problem) as error:
            parse_isolated("mixed.pdf", raw)
        self.assertIn("ocr_required", error.exception.code)
        result = parse_isolated("mixed.pdf", raw, pdf_ocr=True)
        native = [s for s in result["sources"] if s["provenance"]["method"] == "native"]
        ocr = [s for s in result["sources"] if s["provenance"]["method"] == "ocr"]
        self.assertEqual(len(native), 1)
        self.assertIn("NATIVE-777", native[0]["text"])
        self.assertNotIn("NATIVE-777", " ".join(s["text"] for s in ocr))
        self.assertIn("INV-125", " ".join(s["text"] for s in ocr))
        self.assertGreater(result["routing"][0]["masked_regions"], 0)
        canonical = from_extraction(
            result,
            {"sha256": hashlib.sha256(raw).hexdigest(), "title": "Mixed"},
            ("test", "shared", "doc_test", 1),
        )
        self.assertEqual(len(canonical.blocks), len(result["sources"]))
        loc = ocr[0]["locator"]
        self.assertEqual(loc["coordinate_space"], "pdf_render_pixels")
        self.assertEqual(loc["page"], 1)
        self.assertNotIn("frame", loc)
        preview = parse_isolated("mixed.pdf", raw, pdf_page=1)
        self.assertEqual(
            (preview["width"], preview["height"]), (loc["width"], loc["height"])
        )

    def test_rotated_scan_and_missing_page(self):
        raw = image_pdf(self.image, rotation=90)
        result = parse_isolated("scan.pdf", raw, pdf_ocr=True)
        self.assertEqual(result["routing"][0]["route"], "ocr")
        loc = result["sources"][0]["locator"]
        self.assertGreater(loc["width"], loc["height"])
        self.assertEqual(len(loc["pdf_transform"]), 3)
        with self.assertRaises(Problem) as error:
            parse_isolated("scan.pdf", raw, pdf_page=2)
        self.assertEqual(error.exception.code, "pdf_page_not_found")

    def test_invisible_text_layer_is_not_retained_or_masked(self):
        from pypdf import PdfReader

        from tests.document_fixtures import invisible_text_pdf

        for mode, nested in ((3, False), (7, False), (3, True)):
            with self.subTest(render_mode=mode, nested=nested):
                raw = invisible_text_pdf(self.image, mode=mode, nested=nested)
                self.assertIn(
                    "HIDDEN-CANARY-999",
                    PdfReader(BytesIO(raw)).pages[0].extract_text(),
                )
                result = parse_isolated("invisible.pdf", raw, pdf_ocr=True)
                text = " ".join(s["text"] for s in result["sources"])
                self.assertNotIn("HIDDEN-CANARY-999", text)
                self.assertIn("INV-125", text)
                self.assertTrue(result["routing"][0]["text_layer_fallback"])
                self.assertEqual(result["routing"][0]["masked_regions"], 0)
                self.assertEqual(
                    result["routing"][0]["text_layer_risks"],
                    ["nondefault_text_rendering"],
                )
                self.assertEqual(result["reader"], "documents-pdf-hybrid-v10")
                self.assertTrue(
                    all(s["provenance"]["method"] == "ocr" for s in result["sources"])
                )

    def test_invisible_text_without_visible_content_is_not_indexable(self):
        from tests.document_fixtures import invisible_text_pdf

        with self.assertRaises(Problem) as error:
            parse_isolated("invisible.pdf", invisible_text_pdf(), pdf_ocr=True)
        self.assertIn("ocr_no_text", error.exception.code)

    def test_transparent_white_and_disabled_optional_layers_use_visible_pixels(self):
        from pypdf import PdfReader

        from tests.document_fixtures import invisible_text_pdf

        for visibility in ("alpha", "white", "optional"):
            with self.subTest(visibility=visibility):
                raw = invisible_text_pdf(self.image, visibility=visibility, nested=True)
                self.assertIn(
                    "HIDDEN-CANARY-999", PdfReader(BytesIO(raw)).pages[0].extract_text()
                )
                result = parse_isolated("layer.pdf", raw, pdf_ocr=True)
                text = " ".join(s["text"] for s in result["sources"])
                self.assertNotIn("HIDDEN-CANARY-999", text)
                self.assertIn("INV-125", text)
                self.assertTrue(result["routing"][0]["text_layer_fallback"])
                self.assertEqual(result["routing"][0]["masked_regions"], 0)
                self.assertTrue(
                    all(s["provenance"]["method"] == "ocr" for s in result["sources"])
                )

    def test_ocr_page_budget_fails_before_engine(self):
        from pypdf import PdfReader, PdfWriter

        from app.ingest.pdf_ocr import extract

        writer = PdfWriter()
        for _ in range(9):
            writer.append(PdfReader(BytesIO(image_pdf(self.image))))
        output = BytesIO()
        writer.write(output)
        with patch(
            "app.ingest.image_ocr.create_engine",
            side_effect=AssertionError("budget was not checked"),
        ), self.assertRaises(Problem) as error:
            extract(output.getvalue())
        self.assertEqual(error.exception.code, "pdf_ocr_page_limit")
        from app.ingest.document_errors import diagnostics

        info = diagnostics(error.exception.code)
        self.assertEqual(info["code"], "pdf_ocr_page_limit")
        self.assertIn("8 trang cần OCR", info["remediation"])
        self.assertIn("giữ thứ tự trang", info["remediation"])

    def test_broken_unicode_layer_falls_back_to_rendered_source(self):
        from pypdf import PdfReader, PdfWriter
        from pypdf.generic import DecodedStreamObject, NameObject

        reader = PdfReader(BytesIO(image_pdf(self.image, "A")))
        writer = PdfWriter()
        writer.append(reader)
        cmap = DecodedStreamObject()
        cmap.set_data(
            b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def /CMapName /Broken def /CMapType 2 def 1 begincodespacerange <00> <FF> endcodespacerange 1 beginbfchar <41> <FFFD> endbfchar endcmap CMapName currentdict /CMap defineresource pop end end"
        )
        writer.pages[0]["/Resources"]["/Font"]["/F1"][NameObject("/ToUnicode")] = (
            writer._add_object(cmap)
        )
        output = BytesIO()
        writer.write(output)
        raw = output.getvalue()
        with self.assertRaises(Problem) as error:
            parse_isolated("broken.pdf", raw)
        self.assertIn("ocr_required", error.exception.code)
        self.assertEqual(
            PdfReader(BytesIO(raw)).pages[0].extract_text().strip(), "\ufffd"
        )
        result = parse_isolated("broken.pdf", raw, pdf_ocr=True)
        self.assertTrue(result["routing"][0]["text_layer_fallback"])
        self.assertTrue(
            all(s["provenance"]["method"] == "ocr" for s in result["sources"])
        )
        self.assertIn("INV-125", " ".join(s["text"] for s in result["sources"]))

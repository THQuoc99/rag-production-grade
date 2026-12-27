"""Isolated optional-test guard probe. No package uninstall or application change."""

import builtins
import importlib.util
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
original_import = builtins.__import__
original_find = importlib.util.find_spec


def guarded_import(name, *args, **kwargs):
    if name == "PIL" or name.startswith("PIL."):
        raise ImportError("Pillow intentionally absent in optional guard probe")
    return original_import(name, *args, **kwargs)


def guarded_find(name, *args, **kwargs):
    if name == "PIL" or name.startswith("PIL."):
        return None
    return original_find(name, *args, **kwargs)


builtins.__import__ = guarded_import
importlib.util.find_spec = guarded_find
suite = unittest.defaultTestLoader.loadTestsFromNames(
    [
        "tests.integration.test_image_workflow.ImageWorkflow." + name
        for name in (
            "test_uint16_png_has_normalized_sources_and_review_before_index",
            "test_uint16_tiff_big_endian_white_zero_keeps_both_frames",
            "test_invisible_pdf_text_never_enters_review_index_or_citation",
            "test_white_pdf_text_never_enters_review_index_or_citation",
        )
    ]
    + [
        "tests.integration.test_docx_images.DocxImages."
        "test_embedded_uint16_png_keeps_normalization_through_citation"
    ]
)
result = unittest.TextTestRunner(verbosity=2).run(suite)
print(json.dumps({"tests": result.testsRun, "skips": len(result.skipped),
                  "failures": len(result.failures), "errors": len(result.errors),
                  "pillow_absence_simulated": True, "inference_proof": False}))
if result.testsRun != 5 or len(result.skipped) != 5 or not result.wasSuccessful():
    raise SystemExit(1)

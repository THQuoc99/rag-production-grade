import hashlib
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from app.core.errors import Problem
from app.ingest.document_parser import parse
from app.ingest.ocr_profile import CURRENT, reader_profile, selected, vi_paths
from app.ingest.parser_process import parse_isolated
from app.ingest.txt_worker import TxtWorker
from tests.document_fixtures import pdf


class OCRProfile(unittest.TestCase):
    def test_profile_is_scoped_and_restored_after_error(self):
        self.assertEqual(CURRENT.get(), "latin")
        with self.assertRaisesRegex(RuntimeError, "fixture"), selected("vi"):
            self.assertEqual(reader_profile("reader"), "reader-vi1")
            with selected("latin"):
                self.assertEqual(reader_profile("reader"), "reader")
            self.assertEqual(CURRENT.get(), "vi")
            raise RuntimeError("fixture")
        self.assertEqual(CURRENT.get(), "latin")

    def test_unknown_profiles_fail_before_process_or_database(self):
        with patch("subprocess.Popen", side_effect=AssertionError("spawned")):
            for profile in ("../model", "", "VI", None, [], {}):
                with self.subTest(profile=profile):
                    with self.assertRaises(Problem) as error:
                        parse_isolated("image.png", b"", ocr_profile=profile)
                    self.assertEqual(error.exception.code, "invalid_ocr_profile")
        with self.assertRaises(Problem) as error:
            TxtWorker(None, None, ocr_profile="vi")
        self.assertEqual(error.exception.code, "ocr_profile_requires_development")

    @unittest.skipUnless(find_spec("pypdfium2"), "requires optional Q-026 PDFium visibility audit")
    def test_native_pdf_has_no_new_profile_or_model_load(self):
        raw = pdf(["NATIVE-777 retained text."])
        with patch(
            "app.ingest.image_ocr.create_engine", side_effect=AssertionError("OCR")
        ):
            self.assertEqual(
                parse("text.pdf", raw, pdf_ocr=True, ocr_profile="vi"),
                parse("text.pdf", raw),
            )
        self.assertEqual(CURRENT.get(), "latin")

    def test_both_vi_files_are_required_and_hash_checked(self):
        content = b"synthetic checked fixture"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            models = root / "models/ocr-vi"
            models.mkdir(parents=True)
            files = {
                name: (len(content), hashlib.sha256(content).hexdigest())
                for name in ("rec.onnx", "dict.txt")
            }
            with patch(
                "app.ingest.ocr_profile.__file__",
                str(root / "app/ingest/ocr_profile.py"),
            ), patch("app.ingest.ocr_profile.VI_FILES", files):
                with self.assertRaises(Problem) as error:
                    vi_paths()
                self.assertEqual(error.exception.code, "ocr_vi_model_unavailable")
                for name in files:
                    (models / name).write_bytes(content)
                self.assertEqual(set(vi_paths()), set(files))
                (models / "dict.txt").write_bytes(b"x" * len(content))
                with self.assertRaises(Problem) as error:
                    vi_paths()
                self.assertEqual(error.exception.code, "ocr_vi_model_mismatch")

    def test_install_manifest_matches_runtime_pins(self):
        from app.ingest.ocr_profile import VI_FILES
        from scripts.install_vi_ocr_models import APPROVED

        self.assertEqual(VI_FILES, APPROVED)

    def test_decoder_rejects_same_size_reordered_dictionary_and_wrong_graph(self):
        from app.ingest.ocr_profile import check_vi_decoder

        tokens = ["a", "b"] + ["ệ"] * 924
        node = NS(type="tensor(float)", shape=["n", 3, 48, "w"])
        output = NS(shape=["n", "t", 928])
        metadata = NS(custom_metadata_map={})
        session = NS(
            get_inputs=lambda: [node],
            get_outputs=lambda: [output],
            get_providers=lambda: ["CPUExecutionProvider"],
            get_modelmeta=lambda: metadata,
        )
        decoder = NS(character=["blank", *tokens, " "])
        recognizer = NS(session=NS(session=session), postprocess_op=decoder)
        engine = NS(_load_rec_model=lambda: recognizer)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dict.txt"
            path.write_text("\n".join(tokens) + "\n", encoding="utf-8")
            paths = {"vi_dict.txt": path}
            check_vi_decoder(engine, paths)
            for failure in ("order", "shape", "metadata"):
                with self.subTest(failure=failure):
                    decoder.character = ["blank", *tokens, " "]
                    output.shape = ["n", "t", 928]
                    metadata.custom_metadata_map = {}
                    if failure == "order":
                        decoder.character[1:3] = ["b", "a"]
                    elif failure == "shape":
                        output.shape[-1] = 927
                    else:
                        metadata.custom_metadata_map = {"character": "unexpected"}
                    with self.assertRaises(Problem) as error:
                        check_vi_decoder(engine, paths)
                    self.assertEqual(error.exception.code, "ocr_vi_decoder_mismatch")

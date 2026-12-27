"""Trusted development profile selection, scoped to one parser invocation."""

import hashlib
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from app.core.errors import Problem

CURRENT = ContextVar("ocr_profile", default="latin")
VI_FILES = {
    "ppocrv5_vi_rec.onnx": (
        8068048,
        "7b024adc9b764447ed81704bf845c84ceb493bdf69b2f0053af2d29c184b84a3",
    ),
    "vi_dict.txt": (
        2976,
        "0081e7f08724242c40ca7be750260c158c2431a120db5f7e1bdff8a5afaba76d",
    ),
}


def validate(profile):
    if profile not in ("latin", "vi"):
        raise Problem(422, "invalid_ocr_profile")


@contextmanager
def selected(profile):
    validate(profile)
    token = CURRENT.set(profile)
    try:
        yield
    finally:
        CURRENT.reset(token)


def reader_profile(reader):
    return reader + "-vi1" if CURRENT.get() == "vi" else reader


def vi_paths():
    root = Path(__file__).resolve().parents[2] / "models/ocr-vi"
    paths = {}
    for name, (size, expected) in VI_FILES.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != size:
            raise Problem(503, "ocr_vi_model_unavailable")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise Problem(503, "ocr_vi_model_mismatch")
        paths[name] = str(path)
    return paths


def check_vi_decoder(engine, paths):
    """Pinned RapidOCR 3.10.1 interface; fail before any document inference."""
    recognizer = engine._load_rec_model()
    session = recognizer.session.session
    inputs, outputs = session.get_inputs(), session.get_outputs()
    with open(paths["vi_dict.txt"], "rb") as stream:
        tokens = [v.decode("utf-8").strip("\n").strip("\r\n") for v in stream]
    if (
        len(inputs) != 1
        or inputs[0].type != "tensor(float)"
        or len(inputs[0].shape) != 4
        or inputs[0].shape[1:3] != [3, 48]
        or len(outputs) != 1
        or len(outputs[0].shape) != 3
        or outputs[0].shape[-1] != 928
        or session.get_providers() != ["CPUExecutionProvider"]
        or session.get_modelmeta().custom_metadata_map
        or len(tokens) != 926
        or recognizer.postprocess_op.character != ["blank", *tokens, " "]
    ):
        raise Problem(503, "ocr_vi_decoder_mismatch")

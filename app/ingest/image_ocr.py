"""Private Q-026 OCR processor. Run via parser_process, never in an API handler."""

import hashlib
import math
from importlib.metadata import version
from pathlib import Path

from app.core.errors import Problem
from app.ingest.image_decode import decode
from app.ingest.ocr_profile import (
    CURRENT,
    VI_FILES,
    check_vi_decoder,
    reader_profile,
    vi_paths,
)

MODELS = (
    (
        "latin_PP-OCRv5_rec_mobile",
        "b20bd37c168a570f583afbc8cd7925603890efbcdc000a59e22c269d160b5f5a",
    ),
    (
        "ch_PP-OCRv5_det_mobile",
        "4d97c44a20d30a81aad087d6a396b08f786c4635742afc391f6621f5c6ae78ae",
    ),
    (
        "ch_ppocr_mobile_v2.0_cls_mobile",
        "e47acedf663230f8863ff1ab0e64dd2d82b838fceb5957146dab185a89d6215c",
    ),
)


def model_paths():
    root = Path(__file__).resolve().parents[2] / "models/ocr"
    paths = []
    for name, expected in MODELS:
        path = root / (name + ".onnx")
        if not path.is_file() or not 0 < path.stat().st_size <= 64 * 1024**2:
            raise Problem(503, "ocr_model_unavailable")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise Problem(503, "ocr_model_mismatch")
        paths.append(str(path))
    return paths


def extract(raw):
    return extract_frames(decode(raw))


def create_engine():
    """One checked CPU engine per child, no auto-downloads or provider fallback."""
    paths = model_paths()
    if version("rapidocr") != "3.10.1" or version("onnxruntime") != "1.32.0":
        raise Problem(503, "ocr_runtime_mismatch")
    from rapidocr import RapidOCR
    from rapidocr.utils.typings import LangRec, ModelType, OCRVersion

    params = {
        "Det.model_path": paths[1],
        "Rec.model_path": paths[0],
        "Cls.model_path": paths[2],
        "Det.ocr_version": OCRVersion.PPOCRV5,
        "Rec.ocr_version": OCRVersion.PPOCRV5,
        "Det.model_type": ModelType.MOBILE,
        "Det.limit_type": "max",
        "Det.limit_side_len": 1600,
        "Rec.model_type": ModelType.MOBILE,
        "Rec.lang_type": LangRec.LATIN,
        "Rec.rec_batch_num": 1,
        "Cls.cls_batch_num": 1,
        "EngineConfig.onnxruntime.intra_op_num_threads": 2,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        "EngineConfig.onnxruntime.enable_cpu_mem_arena": False,
        "Global.max_side_len": 1600,
        "Global.log_level": "error",
    }
    checked_paths = None
    if CURRENT.get() == "vi":
        checked_paths = vi_paths()
        params["Rec.model_path"] = checked_paths["ppocrv5_vi_rec.onnx"]
        params["Rec.rec_keys_path"] = checked_paths["vi_dict.txt"]
    engine = RapidOCR(params=params)
    if checked_paths is not None:
        check_vi_decoder(engine, checked_paths)
    return engine


def extract_frames(frames, engine=None):
    """Trusted bounded decoded frames only, called inside the parser child."""
    engine = engine if engine is not None else create_engine()
    sources = []
    characters = 0
    uint16 = False
    for frame in frames:
        uint16 = uint16 or "pixel_normalization" in frame
        result = engine(frame["pixels"])
        texts = list(result.txts or [])
        if not texts:
            continue
        if (
            result.boxes is None
            or result.scores is None
            or not len(texts) == len(result.boxes) == len(result.scores)
        ):
            raise Problem(422, "ocr_invalid_output")
        for text, box, score in zip(texts, result.boxes, result.scores, strict=True):
            points = box.tolist()
            score = float(score)
            if (
                len(points) != 4
                or not math.isfinite(score)
                or not 0 <= score <= 1
                or any(
                    len(p) != 2
                    or not all(math.isfinite(float(v)) for v in p)
                    or not 0 <= p[0] <= frame["width"]
                    or not 0 <= p[1] <= frame["height"]
                    for p in points
                )
            ):
                raise Problem(422, "ocr_invalid_output")
            characters += len(text)
            if len(sources) >= 3000 or characters > 1_000_000:
                raise Problem(413, "ocr_output_limit")
            sources.append(
                {
                    "source_id": f"frame-{frame['frame']}-region-{len(sources)+1}",
                    "text": text,
                    "kind": "paragraph",
                    "path": [],
                    "locator": {k: v for k, v in frame.items() if k != "pixels"}
                    | {"kind": "image_region", "polygon": points},
                    "engine_score": score,
                }
            )
    if not sources:
        raise Problem(422, "ocr_no_text")
    reader = reader_profile(
        "documents-image-ocr-v3" if uint16 else "documents-image-ocr-v2"
    )
    hashes = dict(MODELS)
    if CURRENT.get() == "vi":
        hashes.pop(MODELS[0][0])
        hashes.update({name: entry[1] for name, entry in VI_FILES.items()})
    return {
        "reader": reader,
        "format": "image",
        "provenance": {
            "method": "ocr",
            "engine": "RapidOCR",
            "engine_version": version("rapidocr"),
            "reader_version": reader,
            "model_hashes": hashes,
        },
        "model_hashes": hashes,
        "sources": sources,
        "warnings": ["ocr_accuracy_unverified", "mandatory_review_required"],
    }

"""Q-026 synthetic CPU smoke test; no API activation or accuracy claim."""

import hashlib
import json
import socket
import time
from pathlib import Path


def main():
    root = Path("artifacts/T-013/runtime")
    manifest = json.loads(Path("models/ocr/manifest.json").read_text(encoding="utf-8"))
    paths = []
    for model in manifest["models"]:
        path = Path(model["path"]).resolve()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == model["sha256"]
        paths.append(str(path))
    attempts = []

    def offline(*args, **kwargs):
        attempts.append("blocked_connect")
        raise RuntimeError("network_disabled")

    socket.socket.connect = offline
    socket.socket.connect_ex = offline
    socket.create_connection = offline
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    from rapidocr import RapidOCR
    from rapidocr.utils.typings import OCRVersion, ModelType, LangRec

    expected = [
        "Invoice INV-125. Payment 48 hours.",
        "T\u00e0i li\u1ec7u doanh nghi\u1ec7p 125 tri\u1ec7u \u0111\u1ed3ng.",
    ]
    image = Image.new("RGB", (1150, 180), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 36)
    for i, text in enumerate(expected):
        draw.text((25, 20 + i * 70), text, font=font, fill="black")
    image.save(root / "synthetic-ocr.png")
    engine = RapidOCR(
        params={
            "Det.model_path": paths[1],
            "Rec.model_path": paths[0],
            "Cls.model_path": paths[2],
            "Det.ocr_version": OCRVersion.PPOCRV5,
            "Rec.ocr_version": OCRVersion.PPOCRV5,
            "Det.model_type": ModelType.MOBILE,
            "Rec.model_type": ModelType.MOBILE,
            "Rec.lang_type": LangRec.LATIN,
            "Rec.rec_batch_num": 1,
            "Cls.cls_batch_num": 1,
            "EngineConfig.onnxruntime.intra_op_num_threads": 2,
            "EngineConfig.onnxruntime.inter_op_num_threads": 1,
            "EngineConfig.onnxruntime.enable_cpu_mem_arena": False,
            "Global.max_side_len": 1600,
            "Global.log_level": "warning",
        }
    )
    started = time.monotonic()
    result = engine(np.asarray(image)[:, :, ::-1].copy())
    texts = list(result.txts or [])
    assert texts and not attempts
    assert "INV-125" in " ".join(texts) and "48" in " ".join(texts)
    report = {
        "expected": expected,
        "texts": texts,
        "boxes": result.boxes.tolist(),
        "scores": [float(v) for v in result.scores],
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "python_socket_connect_attempts": len(attempts),
        "os_network_isolation": False,
        "synthetic_only": True,
        "production": False,
        "device": "CPU",
        "accuracy_benchmark": False,
    }
    (root / "smoke.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()

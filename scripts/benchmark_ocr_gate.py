"""Compare OCR-all and detector-then-OCR on user-provided synthetic units."""
import argparse
import csv
import json
import time
import unicodedata
from pathlib import Path

from app.ingest.image_ocr import create_engine
from app.ingest.ocr_profile import selected
from app.ingest.visual_routing import route_image
from scripts.probe_ocr_gate_dataset import pixels


def normalize(value):
    return " ".join(unicodedata.normalize("NFC", value).split())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reuse-detection", action="store_true")
    args = parser.parse_args()
    root = args.dataset.resolve()
    with (root / "ground_truth/ocr_units.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    with selected("vi"):
        engine = create_engine()
        results = []
        for row in rows:
            image = pixels(root, row)
            if args.reuse_detection:
                start = time.perf_counter()
                route = route_image(engine, image)
                output = route.ocr
                text = " ".join(output.txts or []) if output is not None else ""
                tokens = json.loads(row["required_tokens"])
                record = {"id": row["unit_id"], "state": route.state,
                          "reason": route.reason, "tokens": len(tokens),
                          "missing": [token for token in tokens if normalize(token) not in normalize(text)],
                          "ocr_text": text, "seconds": round(time.perf_counter() - start, 3)}
                results.append(record)
                print(json.dumps({k: v for k, v in record.items() if k != "ocr_text"}), flush=True)
                continue
            start = time.perf_counter()
            detection = engine(image, use_det=True, use_cls=False, use_rec=False)
            detect_seconds = time.perf_counter() - start
            detected = detection.boxes is not None and len(detection.boxes) > 0
            start = time.perf_counter()
            result = engine(image, use_det=True, use_cls=True, use_rec=True)
            ocr_seconds = time.perf_counter() - start
            text = " ".join(result.txts or [])
            tokens = json.loads(row["required_tokens"])
            missing = [token for token in tokens if normalize(token) not in normalize(text)]
            record = {"id": row["unit_id"], "group": Path(row["file"]).parts[1],
                      "expected": int(row["has_text"]), "detected": detected,
                      "tokens": len(tokens), "missing": missing, "ocr_text": text,
                      "detect_seconds": round(detect_seconds, 3),
                      "ocr_seconds": round(ocr_seconds, 3)}
            results.append(record)
            print(json.dumps({k: v for k, v in record.items() if k != "ocr_text"}, ensure_ascii=True), flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

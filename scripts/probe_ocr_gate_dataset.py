"""Measure detector-only routing against a local labelled synthetic dataset."""
import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image

from app.ingest.image_ocr import create_engine


def pixels(root, row):
    path = (root / row["file"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Dataset path escapes dataset root")
    if not row["page"]:
        with Image.open(path) as image:
            return np.array(image.convert("RGB"))
    document = pdfium.PdfDocument(str(path))
    try:
        page = document[int(row["page"]) - 1]
        try:
            bitmap = page.render(scale=2)
            try:
                image = bitmap.to_pil().convert("RGB")
                x0, y0, x1, y1 = json.loads(row["bbox_pt"])
                return np.array(image.crop(tuple(round(v * 2) for v in (x0, y0, x1, y1))))
            finally:
                bitmap.close()
        finally:
            page.close()
    finally:
        document.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    root = args.dataset.resolve()
    with (root / "ground_truth/ocr_units.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    engine = create_engine()
    results = []
    for row in rows:
        image = pixels(root, row)
        start = time.perf_counter()
        detected = engine(image, use_det=True, use_cls=False, use_rec=False)
        elapsed = time.perf_counter() - start
        count = 0 if detected.boxes is None else len(detected.boxes)
        results.append({"id": row["unit_id"], "expected": int(row["has_text"]),
                        "predicted": int(count > 0), "boxes": count,
                        "seconds": round(elapsed, 3)})
        print(json.dumps(results[-1]), flush=True)
    counts = {name: sum(r["expected"] == expected and r["predicted"] == predicted for r in results)
              for name, expected, predicted in (("TP", 1, 1), ("TN", 0, 0), ("FP", 0, 1), ("FN", 1, 0))}
    print(json.dumps({"counts": counts, "units": len(results),
                      "detector_seconds": round(sum(r["seconds"] for r in results), 3)}), flush=True)


if __name__ == "__main__":
    main()

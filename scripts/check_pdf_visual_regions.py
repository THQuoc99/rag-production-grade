"""Read local synthetic PDFs; print aggregate region routing only."""
import argparse
import json
import time
from pathlib import Path

from app.ingest.image_ocr import create_engine
from app.ingest.ocr_profile import selected
from app.ingest.pdf_visual_regions import inspect_regions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with selected("vi"):
        engine = create_engine()
        for path in sorted(args.directory.glob("*.pdf")):
            start = time.perf_counter()
            regions = inspect_regions(path.read_bytes(), engine)
            print(json.dumps({"file": path.name, "regions": len(regions),
                              "ocr_ready": sum(r["state"] == "ocr_ready" for r in regions),
                              "waiting_for_vlm": sum(r["state"] == "waiting_for_vlm" for r in regions),
                              "seconds": round(time.perf_counter()-start, 3)}, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()

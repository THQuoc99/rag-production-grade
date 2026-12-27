"""Record the approved OCR evidence for the Q-029 synthetic chart only."""

import hashlib
import json
from pathlib import Path

from app.ingest.parser_process import parse_isolated

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "artifacts/T-014/local-runtime"


def main():
    chart = OUTPUT / "synthetic-chart.png"
    raw = chart.read_bytes()
    if not 0 < len(raw) < 2 * 1024**2:
        raise ValueError("unexpected synthetic fixture size")
    digest = hashlib.sha256(raw).hexdigest()
    benchmark = json.loads(
        (OUTPUT / "chart-benchmark.json").read_text(encoding="utf-8")
    )
    if digest != benchmark["input_sha256"]:
        raise ValueError("synthetic fixture changed after VLM attempt")
    expected = json.loads((OUTPUT / "chart-expected.json").read_text(encoding="utf-8"))
    result = parse_isolated("synthetic-chart.png", raw, ocr_profile="vi")
    sources = [
        {"text": source["text"], "locator": source["locator"]}
        for source in result["sources"]
    ]
    texts = [source["text"] for source in sources]
    report = {
        "scope": "synthetic chart OCR diagnostic only, not VLM or production acceptance",
        "input_sha256": digest,
        "reader": result["reader"],
        "model_hashes": result["model_hashes"],
        "sources": sources,
        "expected": expected,
        "numeric_text_present": {
            label: str(value) in texts for label, value in expected["bars"].items()
        },
        "bar_label_present": {label: label in texts for label in expected["bars"]},
        "title_present": expected["title"] in texts,
        "unit_present": expected["unit"] in texts,
        "grounding_complete": False,
    }
    (OUTPUT / "chart-ocr.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "numeric_text_present": report["numeric_text_present"],
                "bar_label_present": report["bar_label_present"],
                "grounding_complete": False,
            }
        )
    )


if __name__ == "__main__":
    main()

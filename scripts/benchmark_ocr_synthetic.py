"""Small declared synthetic diagnostic, never an enterprise accuracy acceptance."""

import ctypes
import json
import os
import struct
import time
import unicodedata
from ctypes import wintypes
from pathlib import Path
from unittest.mock import patch

from app.ingest.parser_process import _windows_job, parse_isolated


def distance(expected, actual):
    expected, actual = (
        unicodedata.normalize("NFC", value) for value in (expected, actual)
    )
    row = list(range(len(actual) + 1))
    for index, char in enumerate(expected, 1):
        next_row = [index]
        for offset, other in enumerate(actual, 1):
            next_row.append(
                min(
                    next_row[-1] + 1, row[offset] + 1, row[offset - 1] + (char != other)
                )
            )
        row = next_row
    return {
        "edits": row[-1],
        "characters": len(expected),
        "cer": row[-1] / len(expected),
    }


def measure(filename, raw, **kwargs):
    counters = {}

    class ObservedJob:
        def __init__(self, api):
            self.api = api

        def __getattr__(self, name):
            return getattr(self.api, name)

        def CloseHandle(self, handle):
            # Win64 JOBOBJECT_EXTENDED_LIMIT_INFORMATION: Basic(64), IO(48),
            # process/job limits(16), peak process/job committed bytes(16).
            # Query before the real job handle is released, including launcher children.
            info = ctypes.create_string_buffer(144)
            query = self.api.QueryInformationJobObject
            query.argtypes = (
                wintypes.HANDLE,
                ctypes.c_int,
                ctypes.c_void_p,
                wintypes.DWORD,
                ctypes.c_void_p,
            )
            query.restype = wintypes.BOOL
            if not query(handle, 9, info, len(info), None):
                raise ctypes.WinError(ctypes.get_last_error())
            counters["peak_process_commit_bytes"], counters["peak_job_commit_bytes"] = (
                struct.unpack_from("QQ", info.raw, 128)
            )
            return self.api.CloseHandle(handle)

    def observe(process):
        api, handle = _windows_job(process)
        return ObservedJob(api), handle

    started = time.monotonic()
    # Observe the real job; parser, model, job limits and inference are unchanged.
    with patch("app.ingest.parser_process._windows_job", side_effect=observe):
        result = parse_isolated(filename, raw, **kwargs)
    return result, {"elapsed_seconds": time.monotonic() - started, **counters}


def main():
    if os.name != "nt" or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise SystemExit("This diagnostic uses Windows process memory counters")
    root = Path("artifacts/T-013/image-workflow")
    expected = [
        "Invoice INV-125. Payment 48 hours.",
        "Tài liệu doanh nghiệp 125 triệu đồng.",
    ]
    image = Path("artifacts/T-013/runtime/synthetic-ocr.png").read_bytes()
    from tests.document_fixtures import image_pdf

    records = []
    for filename, raw, mode in (
        ("invoice.png", image, {}),
        ("mixed.pdf", image_pdf(image, "NATIVE-777 retained text."), {"pdf_ocr": True}),
    ):
        result, metrics = measure(filename, raw, **mode)
        texts = [
            source["text"]
            for source in result["sources"]
            if source.get("provenance", result["provenance"])["method"] == "ocr"
        ]
        # This fixture has exactly two lines. A split/merge is a visible diagnostic failure.
        scores = (
            [distance(want, got) for want, got in zip(expected, texts, strict=False)]
            if len(texts) == len(expected)
            else None
        )
        records.append(
            {
                "filename": filename,
                "reader": result["reader"],
                "texts": texts,
                "expected": expected,
                "per_line_cer": scores,
                **metrics,
            }
        )
    report = {
        "synthetic_only": True,
        "samples": 2,
        "acceptance": False,
        "hardware": "current local Windows CPU",
        "cold_child_per_sample": True,
        "limits": [
            "no enterprise/holdout corpus",
            "not p95/p99 or throughput",
            "Peak Windows job committed memory includes launcher and all child processes; not RSS/VRAM",
            "Python socket block is not OS network isolation",
        ],
        "records": records,
    }
    (root / "synthetic-benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()

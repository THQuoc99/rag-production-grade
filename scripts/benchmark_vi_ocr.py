"""Q-030 synthetic paired diagnostic; never production or corpus acceptance.

Keeps application readers/defaults intact. Only the child selects the approved
recognizer and exact dictionary before RapidOCR's lazy model initialization.
"""

import ctypes
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from io import BytesIO
from pathlib import Path

from scripts.benchmark_ocr_synthetic import distance
from scripts.install_vi_ocr_models import APPROVED, verified

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "artifacts/T-013/vietnamese-runtime"
TEXTS = (
    ("vi", "Tài liệu doanh nghiệp 125 triệu đồng."),
    ("vi", "Điều lệ, hệ thống, kế hoạch và quyền quản lý."),
    ("vi", "Cộng hòa xã hội chủ nghĩa Việt Nam."),
    ("en", "Invoice INV-125. Payment 48 hours."),
    ("number", "0123456789 9876543210"),
    ("number", "1.250.000 VND 26/12/2026 08:45"),
    ("identifier", "HD-2026-001 MST 0312345678 INV-125"),
    ("vi", "Số tiền: 125.000 đồng. Thuế: 10%."),
)
FONTS = ("arial.ttf", "times.ttf")


def fixture(text, font_name):
    from PIL import Image, ImageDraw, ImageFont

    font_path = Path(os.environ["WINDIR"]) / "Fonts" / font_name
    font = ImageFont.truetype(str(font_path), 32)
    bounds = font.getbbox(text)
    with Image.new("RGB", (bounds[2] - bounds[0] + 64, 96), "white") as image:
        ImageDraw.Draw(image).text((32, 20), text, font=font, fill="black")
        stream = BytesIO()
        image.save(stream, format="PNG")
    return stream.getvalue(), hashlib.sha256(font_path.read_bytes()).hexdigest()


def checked_engine(profile):
    from app.ingest.image_ocr import create_engine
    from app.ingest.ocr_profile import selected
    from scripts.inspect_vi_ocr_models import inspect

    if profile not in ("latin", "vi"):
        raise ValueError("unsupported_profile")
    evidence = {"profile": profile}
    if profile == "vi":
        root = ROOT / "models/ocr-vi"
        for name, (size, checksum) in APPROVED.items():
            verified(root / name, size, checksum)
        static = inspect((root / "ppocrv5_vi_rec.onnx").read_bytes())
        if (
            len(static["inputs"]) != 1
            or static["inputs"][0]["shape"][1:3] != [3, 48]
            or len(static["outputs"]) != 1
            or static["outputs"][0]["shape"][-1] != 928
        ):
            raise ValueError("recognizer_static_shape_mismatch")
    with selected(profile):
        engine = create_engine()
    recognizer = engine._load_rec_model()
    session = recognizer.session.session
    outputs = session.get_outputs()
    inputs = session.get_inputs()
    if session.get_providers() != ["CPUExecutionProvider"]:
        raise ValueError("unexpected_execution_provider")
    evidence.update(
        input_shape=inputs[0].shape,
        output_shape=outputs[0].shape,
        dictionary_classes=len(recognizer.postprocess_op.character),
        providers=session.get_providers(),
    )
    if profile == "vi":
        # Match the pinned SDK's byte-line semantics; preserve all duplicates.
        with (root / "vi_dict.txt").open("rb") as stream:
            tokens = [v.decode("utf-8").strip("\n").strip("\r\n") for v in stream]
        if (
            len(tokens) != 926
            or recognizer.postprocess_op.character != ["blank", *tokens, " "]
            or inputs[0].type != "tensor(float)"
            or inputs[0].shape[1:3] != [3, 48]
            or len(outputs) != 1
            or outputs[0].shape[-1] != 928
        ):
            raise ValueError("recognizer_ctc_alignment_mismatch")
        evidence["exact_ctc_order_verified"] = True
        evidence["model_hashes"] = {k: v[1] for k, v in APPROVED.items()}
    return engine, evidence


def child(profile, font):
    # Wait until parent attached the Windows resource Job before loading models.
    if sys.stdin.buffer.read(1) != b"1":
        raise ValueError("missing_resource_handshake")

    def offline(*args, **kwargs):
        raise RuntimeError("network_disabled")

    class OfflineSocket(socket.socket):
        connect = offline
        connect_ex = offline

    socket.socket = OfflineSocket
    socket.create_connection = offline
    from rapidocr.utils.download_file import DownloadFile

    DownloadFile.run = staticmethod(offline)
    from app.ingest.image_decode import decode

    started = time.monotonic()
    engine, alignment = checked_engine(profile)
    initialized = time.monotonic() - started
    warm_raw, _ = fixture("Warmup 123", font)
    engine(decode(warm_raw)[0]["pixels"])
    records = []
    for category, expected in TEXTS:
        raw, font_hash = fixture(expected, font)
        pixels = decode(raw)[0]["pixels"]
        started = time.monotonic()
        result = engine(pixels)
        elapsed = time.monotonic() - started
        texts = list(result.txts or [])
        actual = " ".join(texts)
        records.append(
            {
                "category": category,
                "expected": expected,
                "actual": actual,
                "detected_regions": len(texts),
                "elapsed_seconds": elapsed,
                "font": font,
                "font_sha256": font_hash,
                "image_sha256": hashlib.sha256(raw).hexdigest(),
                **distance(expected, actual),
            }
        )
    print(
        json.dumps(
            {"alignment": alignment, "init_seconds": initialized, "records": records},
            ensure_ascii=True,
        ),
        flush=True,
    )


def bounded(profile, font):
    from ctypes import wintypes as w

    from app.ingest.parser_process import _windows_job

    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "SYSTEMDRIVE"}
    }
    env.update(PYTHONPATH=str(ROOT), PYTHONUTF8="1", HF_HUB_OFFLINE="1")
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            [sys.executable, "-B", "-m", "scripts.benchmark_vi_ocr", profile, font],
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=errors,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        job = None
        started = time.monotonic()
        try:
            job = _windows_job(process)
            process.communicate(b"1", timeout=40)
            info = ctypes.create_string_buffer(144)
            api, handle = job
            query = api.QueryInformationJobObject
            query.argtypes = [
                w.HANDLE,
                ctypes.c_int,
                ctypes.c_void_p,
                w.DWORD,
                ctypes.c_void_p,
            ]
            query.restype = w.BOOL
            if not query(handle, 9, info, len(info), None):
                raise ctypes.WinError(ctypes.get_last_error())
            import struct

            peak_process, peak_job = struct.unpack_from("QQ", info.raw, 128)
            if process.returncode or output.tell() > 1024**2:
                errors.seek(0)
                raise RuntimeError(errors.read(8192).decode("utf-8", errors="replace"))
            output.seek(0)
            result = json.load(output)
            return result | {
                "wall_seconds": time.monotonic() - started,
                "peak_process_commit_bytes": peak_process,
                "peak_job_commit_bytes": peak_job,
            }
        finally:
            if job:
                job[0].CloseHandle(job[1])
            if process.poll() is None:
                process.kill()
            process.communicate()


def main():
    if len(sys.argv) == 3:
        child(sys.argv[1], sys.argv[2])
        return
    if os.name != "nt" or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise SystemExit("Windows x64 resource Job required")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    runs = []
    for font in FONTS:
        for profile in ("latin", "vi"):
            result = bounded(profile, font)
            runs.append(result)
            (OUTPUT / f"benchmark-{profile}-{font}.json").write_text(
                json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(
                json.dumps(
                    {
                        "profile": profile,
                        "font": font,
                        "wall_seconds": result["wall_seconds"],
                    }
                ),
                flush=True,
            )
    summary = {}
    for profile in ("latin", "vi"):
        records = [
            r
            for run in runs
            if run["alignment"]["profile"] == profile
            for r in run["records"]
        ]
        summary[profile] = {}
        for category in ("vi", "en", "number", "identifier"):
            selected = [r for r in records if r["category"] == category]
            edits = sum(r["edits"] for r in selected)
            characters = sum(r["characters"] for r in selected)
            summary[profile][category] = {
                "samples": len(selected),
                "edits": edits,
                "characters": characters,
                "cer": edits / characters,
            }
    report = {
        "approval": "Q-030 only",
        "synthetic_only": True,
        "acceptance": False,
        "application_profile_changed": False,
        "warmup_per_child": 1,
        "resource_limits": {
            "memory_bytes": 1024**3,
            "cpu_seconds": 30,
            "wall_seconds": 40,
        },
        "limits": [
            "16 synthetic images; no holdout corpus",
            "one measured pass per image/profile; not p95/p99",
            "Job committed memory is not RSS",
            "Python network block is not OS egress isolation",
        ],
        "summary": summary,
        "runs": runs,
    }
    (OUTPUT / "paired-benchmark.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()

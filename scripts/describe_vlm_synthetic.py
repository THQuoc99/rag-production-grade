"""Explicit local synthetic-image diagnostic. Never publishes or indexes output."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

from app.ingest.visual_description import DESCRIPTION_PROMPT, ImageDescription, VisualDescriptionDraft
from scripts import probe_vlm_runtime as runtime
from scripts.benchmark_vlm_synthetic import memory
from scripts.install_vlm_runtime import APPROVED, ROOT, verify


def collect_draft(report, stdout, *, source_sha256, image_sha256):
    """Only consume successful output belonging to this exact invocation."""
    if report.get("native_launcher_exit") != 0 or report.get("stop_reason") is not None:
        return None
    label = report.get("label", "")
    if not re.fullmatch(r"description-[0-9]+", label) or stdout.name != label + "-stdout.txt":
        raise ValueError("description output does not belong to current run")
    if stdout.is_symlink() or not stdout.is_file() or stdout.stat().st_size > 4*1024**2:
        raise ValueError("description output missing or outside bounds")
    result = ImageDescription.model_validate_json(stdout.read_text(encoding="utf-8"))
    return VisualDescriptionDraft(source_sha256=source_sha256, image_sha256=image_sha256, result=result)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--synthetic", required=True, action="store_true")
    parser.add_argument("--image-tokens", type=int, choices=(256, 1024), default=1024)
    parser.add_argument("--projector-cpu", action="store_true")
    args = parser.parse_args()
    if args.image.is_symlink() or not args.image.is_file() or not 0 < args.image.stat().st_size <= 6*1024**2:
        raise ValueError("bounded local synthetic image required")
    label = f"description-{time.time_ns()}"
    output = runtime.OUTPUT
    output.mkdir(parents=True, exist_ok=True)
    before = memory()
    if before["available_physical"] < 1024**3 or before["available_commit"] < 3*1024**3:
        raise SystemExit("local admission limits unmet; no model inference")
    free = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                          capture_output=True, text=True, timeout=10, check=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if int(free.stdout.strip()) < 3072:
        raise SystemExit("GPU admission limits unmet; no model inference")
    for name, (size, checksum, _) in APPROVED.items():
        verify(ROOT / "models/vlm-q029" / name, size, checksum)
    devices = (output / "devices-stdout.txt").read_text(encoding="utf-8")
    gpu = re.findall(r"^\s*(Vulkan\d+): NVIDIA .*", devices, flags=re.MULTILINE)
    if len(gpu) != 1:
        raise ValueError("unique approved NVIDIA device required")
    from app.ingest.image_decode import decode
    from PIL import Image

    raw = args.image.read_bytes()
    frames = decode(raw)
    if len(frames) != 1:
        raise ValueError("one synthetic frame required")
    image_file = output / (label + ".png")
    with Image.fromarray(frames[0]["pixels"]) as image:
        image.save(image_file, format="PNG")
    del frames
    schema = output / (label + "-schema.json")
    schema.write_text(json.dumps(ImageDescription.model_json_schema()), encoding="utf-8")
    command = ["--offline", "-m", str(ROOT / "models/vlm-q029/Qwen3VL-2B-Instruct-Q4_K_M.gguf"),
               "--mmproj", str(ROOT / "models/vlm-q029/mmproj-Qwen3VL-2B-Instruct-F16.gguf"),
               "--image", str(image_file), "-p", DESCRIPTION_PROMPT, "--json-schema-file", str(schema),
               "--device", gpu[0], "--mmproj-device", "none" if args.projector_cpu else gpu[0], "--gpu-layers", "99", "--fit", "off",
               "--ctx-size", "2048", "--threads", "2", "--threads-batch", "2", "--batch-size", "128",
               "--ubatch-size", "64", "--image-min-tokens", "64" if args.image_tokens == 256 else "1024", "--image-max-tokens", str(args.image_tokens),
               "--predict", "256", "--temp", "0", "--seed", "42", "--no-warmup", "--no-host"]
    previous = runtime.VLM_JOB_MEMORY
    try:
        runtime.VLM_JOB_MEMORY = 3*1024**3
        report = runtime.run(command, label, timeout=120)
    finally:
        runtime.VLM_JOB_MEMORY = previous
    report.update(synthetic_only=True, admission=before, acceptance=False,
                  image_tokens=args.image_tokens, projector_cpu=args.projector_cpu)
    report["draft_created"] = False
    try:
        draft = collect_draft(report, output / (label + "-stdout.txt"),
                              source_sha256=hashlib.sha256(raw).hexdigest(),
                              image_sha256=hashlib.sha256(image_file.read_bytes()).hexdigest())
        if draft is not None:
            (output / (label + "-draft.json")).write_text(draft.model_dump_json(indent=2), encoding="utf-8")
            report["draft_created"] = True
    except ValueError as error:
        report["output_error_type"] = type(error).__name__
    (output / (label + "-description-report.json")).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "command"}), flush=True)
    if not report.get("draft_created"):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

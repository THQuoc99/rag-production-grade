"""Select local or Gemini for a synthetic trial. No indexing or publication."""

import argparse
import subprocess
import sys
from pathlib import Path

from app.core.config import Settings
from app.core.errors import Problem
from app.providers.gemini_vision import GeminiVision


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--provider", choices=("local", "gemini"))
    parser.add_argument("--synthetic", action="store_true", required=True)
    parser.add_argument("--allow-external", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    backend = args.provider or settings.vlm_backend
    if backend == "local":
        raise SystemExit(
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "scripts.describe_vlm_synthetic",
                    str(args.image),
                    "--synthetic",
                ],
                check=False,
            ).returncode
        )
    if not args.allow_external:
        raise Problem(403, "external_vision_not_allowed")
    if (
        args.image.is_symlink()
        or not args.image.is_file()
        or args.image.stat().st_size > 6 * 1024**2
    ):
        raise Problem(413, "vision_image_size")
    image = args.image.read_bytes()
    mime = "image/png" if image.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg"
    draft = GeminiVision(
        settings.vlm_model, settings.gemini_api_key, keys=settings.gemini_api_keys
    ).describe(image, mime, allow_external=True)
    print(draft.model_dump_json(indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except Problem as error:
        print(error.code, file=sys.stderr)
        raise SystemExit(1) from None

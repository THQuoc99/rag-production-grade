"""Q-026: fetch exactly the three reviewed OCR model artifacts, checking bytes."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


def main():
    proposal = json.loads(
        Path(
            "artifacts/document-intelligence/20261225/ocr-model-proposal.json"
        ).read_text(encoding="utf-8")
    )
    assert len(proposal["models"]) == 3
    target = Path("models/ocr")
    target.mkdir(parents=True, exist_ok=True)
    results = []
    for model in proposal["models"]:
        name = model["name"]
        assert (
            name.replace("_", "").replace("-", "").replace(".", "").isalnum()
            and ".." not in name
        )
        assert model["url"].startswith(
            "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
        )
        path = target / (name + ".onnx")
        if path.exists():
            assert (
                hashlib.sha256(path.read_bytes()).hexdigest() == model["sha256"]
            ), "Existing model differs; preserve it and stop."
        else:
            partial = path.with_suffix(".onnx.Q026.part")
            checksum = hashlib.sha256()
            total = 0
            with urlopen(model["url"], timeout=45) as response, partial.open(
                "wb"
            ) as output:
                while chunk := response.read(1024 * 1024):
                    total += len(chunk)
                    if total > 64 * 1024**2:
                        raise ValueError("model_size_limit")
                    checksum.update(chunk)
                    output.write(chunk)
            if checksum.hexdigest() != model["sha256"]:
                raise ValueError("model_sha256_mismatch: " + name)
            partial.replace(path)
        results.append({**model, "path": path.as_posix(), "bytes": path.stat().st_size})
        print(
            json.dumps(
                {"model": name, "sha256_verified": True, "bytes": path.stat().st_size}
            ),
            flush=True,
        )
    report = {
        "approval": "Q-026 isolated development/benchmark only",
        "license": proposal["license"],
        "models": results,
        "production": False,
    }
    (target / "manifest.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    Path("artifacts/T-013/runtime/models-verified.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()

"""Static dependency/model packaging inspection only. Never installs or imports candidate wheels."""

import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path("artifacts/document-intelligence/20261225")


def fetch(url):
    if not url.startswith(("https://pypi.org/", "https://files.pythonhosted.org/")):
        raise ValueError("Unexpected registry host")
    with urlopen(url, timeout=30) as response:
        data = response.read(100 * 1024**2 + 1)
    if len(data) > 100 * 1024**2:
        raise ValueError("Wheel exceeds review limit")
    return data


def main():
    resolved = json.loads((ROOT / "ocr-resolve.json").read_text(encoding="utf-8"))["install"]
    result = []
    for item in resolved:
        info = item["metadata"]
        name = info["name"]
        version = info["version"]
        metadata = json.loads(fetch("https://pypi.org/pypi/" + name + "/" + version + "/json"))
        url = item["download_info"]["url"]
        expected = item["download_info"]["archive_info"]["hashes"]["sha256"]
        raw = fetch(url)
        assert hashlib.sha256(raw).hexdigest() == expected, name
        licenses = []
        sources = {}
        models = []
        with ZipFile(io.BytesIO(raw)) as wheel:
            for entry in wheel.infolist():
                leaf = Path(entry.filename).name.lower()
                if entry.file_size > 8 * 1024**2 and not entry.filename.endswith(".onnx"):
                    continue
                if any(
                    key in entry.filename.lower()
                    for key in ("license", "licence", "copying", "thirdparty", "notice", "copyright")
                ):
                    content = wheel.read(entry)
                    encoding = "utf-8"
                    try:
                        text = content.decode(encoding)
                    except UnicodeDecodeError:
                        encoding = "latin-1"
                        text = content.decode(encoding)
                    licenses.append(
                        {
                            "path": entry.filename,
                            "sha256": hashlib.sha256(content).hexdigest(),
                            "encoding": encoding,
                            "text": text,
                        }
                    )
                if name.lower() == "rapidocr":
                    if (
                        entry.filename.endswith((".onnx", ".yaml", ".json"))
                        and "dist-info" not in entry.filename
                    ):
                        content = wheel.read(entry)
                        models.append(
                            {
                                "path": entry.filename,
                                "bytes": len(content),
                                "sha256": hashlib.sha256(content).hexdigest(),
                            }
                        )
                    if entry.filename.endswith(".py") and any(
                        key in leaf
                        for key in ("load_image", "download", "parse_parameters", "engine", "main")
                    ):
                        sources[entry.filename] = wheel.read(entry).decode("utf-8")
                    if entry.filename.endswith(("config.yaml", "default_models.yaml")):
                        sources[entry.filename] = wheel.read(entry).decode("utf-8")
        result.append(
            {
                "name": name,
                "version": version,
                "url": url,
                "sha256": expected,
                "bytes": len(raw),
                "license_expression": metadata["info"].get("license_expression"),
                "license": metadata["info"].get("license"),
                "vulnerabilities": metadata.get("vulnerabilities", []),
                "license_files": licenses,
                "review_sources": sources,
                "model_files": models,
            }
        )
        print(
            name,
            version,
            "licenses",
            len(licenses),
            "advisories",
            len(result[-1]["vulnerabilities"]),
            flush=True,
        )
    (ROOT / "ocr-static-review.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("No candidate installed; wheel/model bytes inspected without execution")


if __name__ == "__main__":
    main()

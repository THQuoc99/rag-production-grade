"""Inventory official notices and Debian open-issue metadata; no package execution."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
import json
import re
from urllib.parse import quote

from scripts.research_doc_converter import OUTPUT, fetch


class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = None
        self.section = ""
        self.row = None
        self.cell = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self.heading = []
        elif tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.heading is not None:
            self.heading.append(data)
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == "h2" and self.heading is not None:
            self.section = "".join(self.heading).strip()
            self.heading = None
        elif tag in {"td", "th"} and self.cell is not None:
            self.row.append("".join(self.cell).strip())
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append((self.section, self.row))
            self.row = None


def inspect(item):
    source, version = item
    prefix = source[:4] if source.startswith("lib") else source[0]
    bare_version = version.split(":", 1)[-1]
    copyright_url = (
        "https://metadata.ftp-master.debian.org/changelogs/main/"
        + prefix
        + "/"
        + source
        + "/"
        + source
        + "_"
        + quote(bare_version, safe="")
        + "_copyright"
    )
    tracker_url = "https://security-tracker.debian.org/tracker/source-package/" + source
    result = {"source": source, "source_version": version}
    for name, url in (("copyright", copyright_url), ("tracker", tracker_url)):
        try:
            raw = fetch(url)
            path = OUTPUT / "doc-converter-notices" / (source + "_" + name + ".txt")
            path.write_bytes(raw)
            record = {
                "url": url,
                "path": path.as_posix(),
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }
            if name == "copyright":
                record["license_fields"] = sorted(
                    {
                        line[8:].strip().decode("utf-8")
                        for line in raw.splitlines()
                        if line.startswith(b"License:")
                    }
                )
            else:
                parser = Tables()
                parser.feed(raw.decode("utf-8"))
                header = next(
                    (row for sec, row in parser.rows if sec == "Open issues" and "trixie" in row), None
                )
                record["open_issues_table_present"] = header is not None
                issues = []
                if header:
                    column = header.index("trixie")
                    issues = [
                        {"cve": row[0], "status": row[column]}
                        for sec, row in parser.rows
                        if sec == "Open issues"
                        and len(row) > column
                        and row[0].startswith("CVE-")
                        and row[column] not in {"fixed", "not-affected"}
                    ]
                record["trixie_unresolved"] = issues
                record["scope"] = (
                    "Distribution-level open issue inventory; not candidate-version or callpath clearance"
                )
            result[name] = record
        except Exception as error:
            result[name] = {"url": url, "error": str(error)[:500]}
    return result


def main():
    packages = json.loads((OUTPUT / "doc-converter-packages.json").read_text(encoding="utf-8"))
    versions = {}
    for package in packages["packages"]:
        match = re.fullmatch(r"([a-z0-9][a-z0-9+.-]*)(?: \(([^)]+)\))?", package["Source"])
        if not match:
            raise ValueError("invalid source package name")
        source, version = match.groups()
        version = version or re.sub(r"\+b[0-9]+$", "", package["Version"])
        if source in versions and versions[source] != version:
            raise ValueError("ambiguous source version")
        versions[source] = version
    (OUTPUT / "doc-converter-notices").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(inspect, sorted(versions.items())))
    report = {
        "sources": results,
        "packages_installed": False,
        "legal_clearance": False,
        "security_clearance": False,
    }
    (OUTPUT / "doc-converter-source-review.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "sources": len(results),
                "fetch_errors": sum(
                    "error" in r[name] for r in results for name in ("copyright", "tracker")
                ),
                "flagged_sources": [
                    r["source"] for r in results if r["tracker"].get("trixie_unresolved")
                ],
            }
        )
    )


if __name__ == "__main__":
    main()

"""Observe the reviewed DOC/VBA canary using the existing pinned sandbox."""

import base64
import hashlib
import json
from pathlib import Path

from scripts.check_doc_converter_policy import run_fixture
from scripts.research_doc_vba_fixture import ROOT


def main():
    raw = (ROOT / "synthetic-autoopen.doc").read_bytes()
    generation = json.loads(
        (ROOT / "canary-generation.json").read_text(encoding="utf-8")
    )
    assert hashlib.sha256(raw).hexdigest() == generation["source_sha256"]
    template = Path("tools/doc_converter/vba_fixture.py").read_text(encoding="utf-8")
    runtime = ROOT / "vba-policy-runtime.py"
    runtime.write_text(
        template.replace("__SYNTHETIC_DOC__", base64.b64encode(raw).decode("ascii")),
        encoding="utf-8",
    )
    result, script = run_fixture(runtime)
    assert len(result["cases"]) == 3
    assert [
        (c["hidden"], c["mode"], c["auto_macro_ran"], c["allow_macro_execution"])
        for c in result["cases"]
    ] == [(True, 0, False, False), (False, 0, False, False), (False, 4, True, True)]
    for case in result["cases"]:
        assert set(case["modules"]) == {"Project.Module1", "Project.ThisDocument"}
        code = case["modules"]["Project.Module1"]
        assert (
            "Sub AutoOpen()" in code
            and "/work/m.txt" in code
            and "TestMacro" not in code
        )
    assert result["cases"][-1]["marker"] == "VBA_RAN"
    result.update(
        status="PASS_DOC_VBA_SOURCE_IMPORT_ONLY",
        source_sha256=generation["source_sha256"],
        runtime_sha256=hashlib.sha256(script).hexdigest(),
        synthetic_only=True,
    )
    (ROOT / "observation.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "status": result["status"],
                "cases": [
                    {k: v for k, v in c.items() if k != "modules"}
                    for c in result["cases"]
                ],
                "modules": [list(c["modules"]) for c in result["cases"]],
            }
        )
    )


if __name__ == "__main__":
    main()

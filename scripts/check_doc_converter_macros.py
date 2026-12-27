"""Verify shared loader Basic policy; does not claim a legacy DOC/VBA test."""

import base64
import hashlib
import json
from pathlib import Path

from app.ingest.doc_converter import APPROVED_IMAGE_ID
from scripts.check_doc_converter_policy import run_fixture

OUTPUT = Path("artifacts/T-012/api.documents.doc-converter/macro-policy")


def main():
    payload, script = run_fixture(Path("tools/doc_converter/macro_fixture.py"))
    raw = base64.b64decode(payload.pop("source_base64"), validate=True)
    assert hashlib.sha256(raw).hexdigest() == payload["source_sha256"]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "synthetic-native-macro.odt").write_bytes(raw)
    assert payload["kernel_guards"] == {
        "uid": 65532,
        "no_new_privs": 1,
        "effective_caps": 0,
    }
    cases = payload["cases"]
    assert len(cases) == 4
    expected = {
        (True, "NEVER_EXECUTE"): (False, False),
        (True, "ALWAYS_EXECUTE_NO_WARN"): (False, True),
        (False, "NEVER_EXECUTE"): (False, False),
        (False, "ALWAYS_EXECUTE_NO_WARN"): (True, True),
    }
    assert {(c["hidden"], c["macro_mode_name"]) for c in cases} == set(expected)
    for case in cases:
        assert case["library_present"]
        assert (case["auto_macro_ran"], case["allow_macro_execution"]) == expected[
            case["hidden"], case["macro_mode_name"]
        ]
        assert case["loader_arguments"]["ReadOnly"]
        assert case["loader_arguments"]["UpdateDocMode"] == 0
        assert case["loader_arguments"]["MacroExecutionMode"] == case["macro_mode"]
        if case["auto_macro_ran"]:
            assert case["marker_text"] == "SYNTHETIC_MACRO_RAN"
    assert cases[0]["loader"] == "bridge.Session.load"
    assert not payload["doc_vba_execution_tested"]
    payload.update(
        fixture_script_sha256=hashlib.sha256(script).hexdigest(),
        synthetic_only=True,
        native_basic_policy_tested=True,
        image_id=APPROVED_IMAGE_ID,
        status="PASS_NATIVE_BASIC_LOADER_ONLY",
        container_removed=True,
        transport="trusted fixture entrypoint; unchanged pinned image bridge.Session",
    )
    (OUTPUT / "check.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload))


if __name__ == "__main__":
    main()

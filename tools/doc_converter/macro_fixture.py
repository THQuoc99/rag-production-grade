"""Synthetic Basic canary for shared loader policy; NOT a DOC/VBA fixture."""

import base64
import hashlib
import json
import sys
import time
from pathlib import Path


def main():
    sys.path.insert(0, "/opt/doc-converter")
    from bridge import Session, kernel_guards

    guards = kernel_guards()
    source = Path("/work/native-macro.odt")
    marker = Path("/work/macro-synthetic-marker.txt")
    script_url = (
        "vnd.sun.star.script:Synthetic.Module1.Canary?language=Basic&location=document"
    )
    with Session() as office:
        from com.sun.star.document.MacroExecMode import (
            ALWAYS_EXECUTE_NO_WARN,
            NEVER_EXECUTE,
        )
        from com.sun.star.document.UpdateDocMode import NO_UPDATE

        document = office.load("private:factory/swriter")
        try:
            document.getText().setString(
                "Synthetic native Basic loader canary. Not DOC/VBA."
            )
            library = document.BasicLibraries.createLibrary("Synthetic")
            library.insertByName(
                "Module1",
                """Sub Canary
Open "/work/macro-synthetic-marker.txt" For Output As #1
Print #1, "SYNTHETIC_MACRO_RAN"
Close #1
End Sub
""",
            )
            document.getEvents().replaceByName(
                "OnLoad",
                office.uno.Any(
                    "[]com.sun.star.beans.PropertyValue",
                    office.properties(EventType="Script", Script=script_url),
                ),
            )
            document.storeAsURL(
                source.as_uri(),
                office.properties(FilterName="writer8", Overwrite=False),
            )
        finally:
            document.close(True)
        assert not marker.exists()
        raw = source.read_bytes()
        cases = []
        for hidden in (True, False):
            for mode_name, mode in (
                ("NEVER_EXECUTE", NEVER_EXECUTE),
                ("ALWAYS_EXECUTE_NO_WARN", ALWAYS_EXECUTE_NO_WARN),
            ):
                if marker.exists():
                    marker.unlink()
                case_path = Path("/work/case-" + str(len(cases)) + ".odt")
                case_path.write_bytes(raw)
                use_bridge = hidden and mode == NEVER_EXECUTE
                if use_bridge:
                    document = office.load(case_path.as_uri(), FilterName="writer8")
                else:
                    document = office.desktop.loadComponentFromURL(
                        case_path.as_uri(),
                        "_blank",
                        0,
                        office.properties(
                            Hidden=hidden,
                            ReadOnly=True,
                            FilterName="writer8",
                            InteractionHandler=office.handler,
                            MacroExecutionMode=office.uno.Any("short", mode),
                            UpdateDocMode=office.uno.Any("short", NO_UPDATE),
                        ),
                    )
                assert document is not None
                try:
                    if not hidden and mode == ALWAYS_EXECUTE_NO_WARN:
                        deadline = time.monotonic() + 2
                        while not marker.exists() and time.monotonic() < deadline:
                            time.sleep(0.025)
                    else:
                        time.sleep(0.25)
                    case = {
                        "hidden": hidden,
                        "macro_mode": mode,
                        "macro_mode_name": mode_name,
                        "auto_macro_ran": marker.exists(),
                        "marker_text": (
                            marker.read_text().strip() if marker.exists() else None
                        ),
                        "loader": (
                            "bridge.Session.load"
                            if use_bridge
                            else "trusted_matrix_control"
                        ),
                        "allow_macro_execution": document.AllowMacroExecution,
                        "library_present": document.BasicLibraries.hasByName(
                            "Synthetic"
                        ),
                        "loader_arguments": {
                            p.Name: p.Value
                            for p in document.getArgs()
                            if p.Name
                            in {
                                "Hidden",
                                "ReadOnly",
                                "MacroExecutionMode",
                                "UpdateDocMode",
                            }
                        },
                    }
                    event = {
                        p.Name: p.Value
                        for p in document.getEvents().getByName("OnLoad")
                    }
                    assert event["Script"] == script_url
                    cases.append(case)
                finally:
                    document.close(True)
                assert marker.exists() == case["auto_macro_ran"]
        source_hash = hashlib.sha256(raw).hexdigest()
    print(
        json.dumps(
            {
                "kernel_guards": guards,
                "cases": cases,
                "source_sha256": source_hash,
                "source_base64": base64.b64encode(raw).decode("ascii"),
                "doc_vba_execution_tested": False,
            }
        )
    )


if __name__ == "__main__":
    main()

"""Reviewed DOC/VBA source-import canary. Inject only the pinned synthetic data."""

import base64
import json
import sys
import time
from pathlib import Path


def main():
    sys.path.insert(0, "/opt/doc-converter")
    from bridge import Session, kernel_guards

    raw = base64.b64decode("__SYNTHETIC_DOC__", validate=True)
    marker = Path("/work/m.txt")
    cases = []
    with Session() as office:
        from com.sun.star.document.MacroExecMode import (
            NEVER_EXECUTE,
            ALWAYS_EXECUTE_NO_WARN,
        )
        from com.sun.star.document.UpdateDocMode import NO_UPDATE

        for hidden, mode in (
            (True, NEVER_EXECUTE),
            (False, NEVER_EXECUTE),
            (False, ALWAYS_EXECUTE_NO_WARN),
        ):
            if marker.exists():
                marker.unlink()
            source = Path("/work/case-" + str(len(cases)) + ".doc")
            source.write_bytes(raw)
            if hidden and mode == NEVER_EXECUTE:
                document = office.load(source.as_uri(), FilterName="MS Word 97")
            else:
                document = office.desktop.loadComponentFromURL(
                    source.as_uri(),
                    "_blank",
                    0,
                    office.properties(
                        Hidden=hidden,
                        ReadOnly=True,
                        FilterName="MS Word 97",
                        InteractionHandler=office.handler,
                        MacroExecutionMode=office.uno.Any("short", mode),
                        UpdateDocMode=office.uno.Any("short", NO_UPDATE),
                    ),
                )
            assert document is not None
            try:
                time.sleep(0.25)
                modules = {}
                libraries = document.BasicLibraries
                for library in libraries.getElementNames():
                    libraries.loadLibrary(library)
                    container = libraries.getByName(library)
                    for name in container.getElementNames():
                        modules[library + "." + name] = container.getByName(name)
                cases.append(
                    {
                        "hidden": hidden,
                        "mode": mode,
                        "auto_macro_ran": marker.exists(),
                        "marker": (
                            marker.read_text().strip() if marker.exists() else None
                        ),
                        "allow_macro_execution": document.AllowMacroExecution,
                        "modules": modules,
                    }
                )
            finally:
                document.close(True)
    print(json.dumps({"kernel_guards": kernel_guards(), "cases": cases}))


if __name__ == "__main__":
    main()

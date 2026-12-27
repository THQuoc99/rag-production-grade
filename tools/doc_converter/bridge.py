"""Local UNO bridge. Q-028 permits synthetic sandbox tests only; not enabled in the API."""

import base64
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from uuid import uuid4

LIMIT = 6 * 1024**2
OLE = bytes.fromhex("d0cf11e0a1b11ae1")


class Session:
    def __enter__(self):
        import uno
        import unohelper
        from com.sun.star.task import XInteractionHandler

        class Abort(unohelper.Base, XInteractionHandler):
            def handle(self, request):
                kind = uno.getTypeByName("com.sun.star.task.XInteractionAbort")
                for continuation in request.getContinuations():
                    abort = continuation.queryInterface(kind)
                    if abort is not None:
                        abort.select()
                        return
                raise RuntimeError("interaction_not_supported")

        self.uno = uno
        self.handler = Abort()
        self.desktop = None
        pipe = "doc_" + uuid4().hex
        self.process = subprocess.Popen(
            [
                "/usr/bin/soffice",
                "--headless",
                "--nologo",
                "--nodefault",
                "--norestore",
                "--nolockcheck",
                "--nofirststartwizard",
                "-env:UserInstallation=file:///work/profile",
                "--accept=pipe,name=" + pipe + ";urp;StarOffice.ComponentContext",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local
        )
        deadline = time.monotonic() + 15
        try:
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError("office_start_failed")
                try:
                    self.context = resolver.resolve(
                        "uno:pipe,name=" + pipe + ";urp;StarOffice.ComponentContext"
                    )
                    break
                except Exception:
                    time.sleep(0.1)
            else:
                raise RuntimeError("office_connect_timeout")
            self.desktop = self.context.ServiceManager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", self.context
            )
            return self
        except Exception:
            self.__exit__(None, None, None)
            raise

    def properties(self, **values):
        result = []
        for name, value in values.items():
            prop = self.uno.createUnoStruct("com.sun.star.beans.PropertyValue")
            prop.Name = name
            prop.Value = value
            result.append(prop)
        return tuple(result)

    def load(self, url, **values):
        from com.sun.star.document.MacroExecMode import NEVER_EXECUTE
        from com.sun.star.document.UpdateDocMode import NO_UPDATE

        props = self.properties(
            Hidden=True,
            ReadOnly=True,
            InteractionHandler=self.handler,
            MacroExecutionMode=self.uno.Any("short", NEVER_EXECUTE),
            UpdateDocMode=self.uno.Any("short", NO_UPDATE),
            **values,
        )
        document = self.desktop.loadComponentFromURL(url, "_blank", 0, props)
        if document is None or not document.supportsService("com.sun.star.text.TextDocument"):
            if document is not None:
                document.close(True)
            raise RuntimeError("not_word_document")
        return document

    def __exit__(self, *_):
        try:
            if self.desktop is not None:
                self.desktop.terminate()
        finally:
            if self.process.poll() is None:
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(self.process.pid, signal.SIGKILL)
                    self.process.wait(timeout=3)


def memory_peak():
    path = Path("/sys/fs/cgroup/memory.peak")
    return int(path.read_text().strip()) if path.is_file() else None


def kernel_guards():
    status = dict(
        line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line
    )
    result = {
        "uid": os.getuid(),
        "no_new_privs": int(status["NoNewPrivs"].strip()),
        "effective_caps": int(status["CapEff"].strip(), 16),
    }
    if result != {"uid": 65532, "no_new_privs": 1, "effective_caps": 0}:
        raise RuntimeError("sandbox_not_enforced")
    return result


def main():
    started = time.monotonic()
    guards = kernel_guards()
    fixture = sys.argv[1:] == ["--fixture"]
    if sys.argv[1:] and not fixture:
        raise RuntimeError("invalid_operation")
    raw = None if fixture else sys.stdin.buffer.read(LIMIT + 1)
    if not fixture and (not raw or len(raw) > LIMIT or not raw.startswith(OLE)):
        raise RuntimeError("invalid_doc_input")
    version = (
        subprocess.check_output(["/usr/bin/soffice", "--version"], timeout=5).decode("utf-8").strip()
    )
    source = Path("/work/input.doc")
    output = Path("/work/output.docx")
    with Session() as office:
        if fixture:
            document = office.load("private:factory/swriter")
            try:
                document.getText().setString(
                    "Synthetic procurement policy\nInvoice INV-125\nPayment term 48 hours. Amount 125 million VND."
                )
                table = document.createInstance("com.sun.star.text.TextTable")
                table.initialize(2, 2)
                cursor = document.getText().createTextCursor()
                cursor.gotoEnd(False)
                document.getText().insertTextContent(cursor, table, False)
                for cell, text in {
                    "A1": "Item",
                    "B1": "Amount",
                    "A2": "Synthetic item",
                    "B2": "975",
                }.items():
                    table.getCellByName(cell).setString(text)
                document.storeAsURL(
                    source.as_uri(), office.properties(FilterName="MS Word 97", Overwrite=False)
                )
            finally:
                document.close(True)
            raw = source.read_bytes()
            if len(raw) > LIMIT or not raw.startswith(OLE):
                raise RuntimeError("invalid_fixture_output")
            converted = raw
        else:
            source.write_bytes(raw)
            document = office.load(source.as_uri(), FilterName="MS Word 97")
            try:
                document.storeToURL(
                    output.as_uri(),
                    office.properties(FilterName="Office Open XML Text", Overwrite=False),
                )
            finally:
                document.close(True)
            if not output.is_file() or not 0 < output.stat().st_size <= LIMIT:
                raise RuntimeError("converted_size_limit")
            converted = output.read_bytes()
            if not converted.startswith(b"PK\x03\x04"):
                raise RuntimeError("invalid_docx_output")
    result = {
        "operation": "synthetic_fixture" if fixture else "doc_to_docx",
        "engine": version,
        "profile": "uno-word97-docx-v1",
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "output_sha256": hashlib.sha256(converted).hexdigest(),
        "output_bytes": len(converted),
        "output_base64": base64.b64encode(converted).decode("ascii"),
        "requested_macro_policy": "NEVER_EXECUTE",
        "requested_update_policy": "NO_UPDATE",
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "cgroup_peak_bytes_before_output": memory_peak(),
        "warnings": ["conversion_requires_source_comparison"],
        "kernel_guards": guards,
    }
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(json.dumps({"error": "conversion_failed"}))
        sys.exit(1)

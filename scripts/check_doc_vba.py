"""Create a reviewed, synthetic DOC/VBA canary; never install third-party code."""

import base64
import hashlib
import json
import inspect

from scripts.check_doc_converter_policy import run_fixture
from scripts.research_doc_vba_fixture import ROOT, SHA, decompress
from tools.doc_converter.policy_fixture import include_text_fixture

CANARY = (
    'Attribute VB_Name = "Module1"\r\nSub AutoOpen()\r\n'
    'Open "/work/m.txt" For Output As #1\r\n'
    'Print #1, "VBA_RAN"\r\nClose #1\r\nEnd Sub\r\n'
).encode("ascii")


def main():
    raw = (ROOT / "third-party/SimpleMacro.doc").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA
    review = json.loads((ROOT / "source-review.json").read_text(encoding="utf-8"))
    assert not review["word_loader_called"] and not review["macro_executed"]
    assert {m["stream"] for m in review["modules"]} == {
        "/Macros/VBA/Module1",
        "/Macros/VBA/ThisDocument",
    }
    module = next(m for m in review["modules"] if m["stream"].endswith("/Module1"))
    original_code = (
        (ROOT / "third-party/SimpleMacro.vba").read_text().replace("\r\n", "\n").strip()
    )
    assert original_code in module["source"].replace("\r\n", "\n")
    assert "Sub " not in next(
        m["source"] for m in review["modules"] if m["stream"].endswith("/ThisDocument")
    )
    streams = json.loads((ROOT / "ole-streams.json").read_text(encoding="utf-8"))[
        "streams"
    ]
    original = base64.b64decode(streams[module["stream"]], validate=True)
    tokens = b"".join(b"\0" + CANARY[i : i + 8] for i in range(0, len(CANARY), 8))
    compressed = b"\1" + (0xB000 | (len(tokens) - 1)).to_bytes(2, "little") + tokens
    assert decompress(compressed) == CANARY
    replacement = original[: module["source_offset"]] + compressed
    assert len(replacement) <= len(original)
    helper = inspect.getsource(include_text_fixture)
    body = helper[
        helper.index("    raw = bytearray") : helper.index(
            '    word = read("WordDocument")'
        )
    ]
    patcher = "def patch(source, replacement):\n" + body + """    old = read('Module1')
    assert len(replacement) <= len(old)
    replace('Module1', replacement.ljust(len(old), b'\\0'))
    found = 0
    for offset in range(0, len(directory), 128):
        name_size = struct.unpack_from('<H', directory, offset+64)[0]
        if directory[offset+66] == 2 and directory[offset:offset+name_size-2].decode('utf-16le') == 'Module1':
            found += 1
            for position,value in zip(directory_positions[offset+120:offset+128],struct.pack('<Q',len(replacement)),strict=True):
                raw[position] = value
    assert found == 1
    source.write_bytes(raw)
"""
    source = (
        "import base64,hashlib,json,struct,sys\nfrom pathlib import Path\n"
        + patcher
        + """
sys.path.insert(0,'/opt/doc-converter')
from bridge import kernel_guards
path=Path('/work/canary.doc')
path.write_bytes(base64.b64decode('__DOC__',validate=True))
patch(path,base64.b64decode('__MODULE__',validate=True))
raw=path.read_bytes()
print(json.dumps({'kernel_guards':kernel_guards(),'source_base64':base64.b64encode(raw).decode('ascii'),'source_sha256':hashlib.sha256(raw).hexdigest(),'word_loader_called':False,'macro_executed':False}))
"""
    )
    source = source.replace("__DOC__", base64.b64encode(raw).decode("ascii")).replace(
        "__MODULE__", base64.b64encode(replacement).decode("ascii")
    )
    runtime = ROOT / "canary-generator-runtime.py"
    runtime.write_text(source, encoding="utf-8")
    payload, script = run_fixture(runtime)
    result = base64.b64decode(payload.pop("source_base64"), validate=True)
    assert hashlib.sha256(result).hexdigest() == payload["source_sha256"]
    (ROOT / "synthetic-autoopen.doc").write_bytes(result)
    payload.update(
        upstream_sha256=SHA,
        canary_source=CANARY.decode("ascii"),
        generator_sha256=hashlib.sha256(script).hexdigest(),
        modification="Replace Module1 source with repo-owned AutoOpen canary. Original compiled cache is retained; only LibreOffice source import is intended, not Word execution.",
    )
    (ROOT / "canary-generation.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(payload))


if __name__ == "__main__":
    main()

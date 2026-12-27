"""Statically inspect one pinned test fixture, using the existing UNO OLE reader.

No Word loader, macro execution, package installation or protected-project access.
The local MS-OVBA decompressor is bounded fixture analysis, never an app reader.
"""

import base64
import hashlib
import json
from pathlib import Path

from scripts.check_doc_converter_policy import run_fixture

ROOT = Path("artifacts/T-012/api.documents.doc-converter/vba-policy")
SHA = "39e9608c711d38f298ed20a5bfae12fcdaed6f4be2be4d26db670475216ca393"


def decompress(raw):
    """MS-OVBA 2.4.1 compressed-container syntax; up to 64 KiB output."""
    if not raw or raw[0] != 1:
        raise ValueError("not_compressed_container")
    output = bytearray()
    index = 1
    while index < len(raw):
        if index + 2 > len(raw):
            raise ValueError("short_chunk_header")
        header = int.from_bytes(raw[index : index + 2], "little")
        size = (header & 0xFFF) + 3
        end = index + size
        if (header >> 12) & 7 != 3 or end > len(raw):
            raise ValueError("invalid_chunk")
        index += 2
        start = len(output)
        if not header & 0x8000:
            if size != 4098:
                raise ValueError("invalid_raw_chunk")
            output.extend(raw[index:end])
            index = end
        else:
            while index < end:
                flags = raw[index]
                index += 1
                for bit in range(8):
                    if index == end:
                        break
                    if flags & (1 << bit):
                        if index + 2 > end:
                            raise ValueError("short_copy_token")
                        token = int.from_bytes(raw[index : index + 2], "little")
                        index += 2
                        bits = max(4, (len(output) - start - 1).bit_length())
                        length = (token & (0xFFFF >> bits)) + 3
                        offset = (token >> (16 - bits)) + 1
                        if (
                            offset > len(output) - start
                            or len(output) - start + length > 4096
                        ):
                            raise ValueError("invalid_copy_token")
                        for _ in range(length):
                            output.append(output[-offset])
                    else:
                        if len(output) - start >= 4096:
                            raise ValueError("chunk_output_limit")
                        output.append(raw[index])
                        index += 1
        if len(output) > 65536:
            raise ValueError("container_output_limit")
    return bytes(output)


def main():
    raw = (ROOT / "third-party/SimpleMacro.doc").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SHA and len(raw) == 36864
    source = r"""
import base64,json,sys
from pathlib import Path
sys.path.insert(0, '/opt/doc-converter')
from bridge import Session,kernel_guards
raw=base64.b64decode('__DOC__',validate=True)
path=Path('/work/review.doc')
path.write_bytes(raw)
streams={}
with Session() as office:
    manager=office.context.ServiceManager
    files=manager.createInstanceWithContext('com.sun.star.ucb.SimpleFileAccess',office.context)
    stream=files.openFileReadWrite(path.as_uri())
    storage=manager.createInstanceWithArgumentsAndContext('com.sun.star.embed.OLESimpleStorage',(stream,False),office.context)
    def walk(node,prefix,depth=0):
        assert depth<8
        for name in node.getElementNames():
            child=node.getByName(name)
            key=prefix+'/'+name
            if hasattr(child,'getElementNames'):
                walk(child,key,depth+1)
            else:
                count,value=child.readBytes(None,65536)
                assert count<65536
                streams[key]=base64.b64encode(value.value).decode('ascii')
                child.closeInput()
    walk(storage,'')
print(json.dumps({'kernel_guards':kernel_guards(),'word_loader_called':False,'macro_executed':False,'streams':streams}))
""".replace("__DOC__", base64.b64encode(raw).decode("ascii"))
    runtime = ROOT / "ole-review-runtime.py"
    runtime.write_text(source, encoding="utf-8")
    result, script = run_fixture(runtime)
    assert not result["word_loader_called"] and not result["macro_executed"]
    (ROOT / "ole-streams.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    streams = {
        name: base64.b64decode(value, validate=True)
        for name, value in result["streams"].items()
    }
    word = streams["/WordDocument"]
    assert not int.from_bytes(word[10:12], "little") & 0x100  # not encrypted DOC
    modules = []
    for name, data in streams.items():
        if (
            "/VBA/" not in name
            or name.endswith(("/dir", "/_VBA_PROJECT"))
            or "/__SRP_" in name
        ):
            continue
        candidates = []
        for offset, value in enumerate(data):
            if value != 1:
                continue
            try:
                decoded = decompress(data[offset:])
            except ValueError:
                continue
            if decoded.startswith(b"Attribute VB_Name = "):
                candidates.append((offset, decoded.decode("cp1252")))
        assert len(candidates) == 1, (name, len(candidates))
        offset, text = candidates[0]
        modules.append(
            {
                "stream": name,
                "source_offset": offset,
                "source": text,
                "stream_bytes": len(data),
            }
        )
    assert modules
    report = {
        "fixture_sha256": SHA,
        "runtime_script_sha256": hashlib.sha256(script).hexdigest(),
        "word_loader_called": False,
        "macro_executed": False,
        "modules": modules,
        "streams": [{"name": k, "bytes": len(v)} for k, v in streams.items()],
    }
    (ROOT / "source-review.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()

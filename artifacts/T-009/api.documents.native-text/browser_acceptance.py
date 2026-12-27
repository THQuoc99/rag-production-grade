"""Synthetic UI acceptance against the live restricted-role Compose API."""
import json
from pathlib import Path
import time
from browser_driver import Browser, ARTIFACT

log = (ARTIFACT / "postgres-ui.stdout.log").read_text(encoding="utf-8")
config_path = Path(next(line.removeprefix("UI_CONFIG ") for line in log.splitlines()
                        if line.startswith("UI_CONFIG ")))
config = json.loads(config_path.read_text())
b = Browser()
results = []
def passed(name):
    results.append(name)
    print("PASS", name, flush=True)

try:
    b.width(1440)
    b.call("Network.clearBrowserCookies")
    b.call("Page.navigate", {"url": "http://127.0.0.1:3108/it"})
    b.wait('document.querySelector(\'input[name="code"]\') !== null')
    b.field("code", config["credential"])
    b.evaluate('document.querySelector("form").requestSubmit()')
    b.wait('!![...document.querySelectorAll("button")].find(e=>e.textContent.trim()==="Tải tài liệu")')
    b.wait('document.querySelectorAll("button.line").length > 0')
    passed("Live login and IT document inventory")
    b.screenshot("ui-native-before-upload.png")
    b.click("Tải tài liệu")
    b.wait('document.querySelector(\'input[type="file"]:not(:disabled)\') !== null')
    txt = ARTIFACT / "synthetic-utf16.txt"
    original = "Chính sách đổi trả.\r\nGiữ dấu tiếng Việt."
    txt.write_bytes(original.encode("utf-16"))
    b.upload(txt)
    b.wait('document.querySelector(\'select[name="text_encoding"]\') !== null')
    assert b.evaluate('document.querySelector(\'select[name="text_encoding"]\').options.length') == 5
    b.evaluate('document.querySelector(\'input[type="file"]\').focus()')
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9})
    assert b.evaluate('document.activeElement.name') == "text_encoding"
    b.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40})
    b.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "ArrowDown", "code": "ArrowDown", "windowsVirtualKeyCode": 40})
    assert b.evaluate('document.activeElement.value') == "utf-8"
    passed("Keyboard Tab reaches labeled encoding select and ArrowDown changes it")
    b.field("title", "UI UTF16 Chính sách")
    b.evaluate('document.querySelector("dialog form").requestSubmit()')
    b.wait('!!document.querySelector(\'dialog [role="alert"]\')')
    assert "BOM" in b.evaluate('document.querySelector(\'dialog [role="alert"]\').textContent')
    assert b.evaluate('!!document.querySelector("dialog[open]")')
    b.screenshot("ui-native-bom-error.png")
    passed("BOM mismatch blocks upload with actionable error and preserves form")
    b.field("text_encoding", "auto")
    responsive = []
    for width in (320, 768, 1024, 1440):
        b.width(width)
        layout = b.evaluate("""(() => {const d=document.querySelector('dialog[open]');
          const s=d.querySelector('select[name="text_encoding"]'); const r=s.getBoundingClientRect();
          return {page:document.documentElement.scrollWidth<=innerWidth,
                  dialog:d.scrollWidth<=d.clientWidth+1,select:r.left>=0&&r.right<=innerWidth,
                  label:s.labels[0].textContent.includes('Bảng mã TXT')};})()""")
        assert all(layout.values()), (width, layout)
        b.screenshot(f"ui-native-upload-{width}.png")
        responsive.append({"width": width, **layout})
    ax = b.call("Accessibility.getFullAXTree")
    names = [n.get("name",{}).get("value") for n in ax["nodes"]
             if n.get("role",{}).get("value") == "combobox"]
    assert "Bảng mã TXT" in names
    passed("320/768/1024/1440 layout, native select accessible name, no horizontal overflow")
    b.evaluate('document.querySelector("dialog form").requestSubmit()')
    b.wait('!document.querySelector("dialog[open]")')
    b.wait('document.body.innerText.includes("UI UTF16 Chính sách")')
    passed("Browser file upload accepted by live API")
    # Refresh inventory until worker has completed; preserve UI path rather than editing React state.
    deadline = time.monotonic() + 60
    while True:
        state = b.evaluate("""(async()=>{const r=await fetch('/api/documents/v1/kbs/k02/documents');
          const a=(await r.json()).items.find(d=>d.title==='UI UTF16 Chính sách');return a&&{state:a.state,id:a.document_id};})()""")
        if state and state["state"] == "ready":
            break
        assert time.monotonic() < deadline, state
        time.sleep(.5)
    document = state["id"]
    b.call("Page.reload")
    b.wait('!![...document.querySelectorAll("button")].find(e=>e.textContent.includes("UI UTF16 Chính sách"))')
    b.evaluate('''[...document.querySelectorAll("button")].find(e=>e.textContent.includes("UI UTF16 Chính sách")).click()''')
    b.wait('!![...document.querySelectorAll("button")].find(e=>e.textContent.trim()==="Xem bản gốc")')
    b.click("Xem bản gốc")
    b.wait('document.body.innerText.includes("UTF-16 LE") && document.body.innerText.includes("Giữ dấu tiếng Việt.")')
    b.screenshot("ui-native-canonical-utf16.png")
    downloaded = b.evaluate(f"""(async()=>{{const r=await fetch('/api/documents/v1/documents/{document}/versions/1/file');
      const a=new Uint8Array(await r.arrayBuffer());return {{ok:r.ok,bytes:Array.from(a),type:r.headers.get('content-type')}};}})()""")
    assert bytes(downloaded["bytes"]) == txt.read_bytes()
    assert "utf-16le" in downloaded["type"]
    passed("Worker ready, UI canonical Vietnamese/encoding, download original bytes and charset")
    b.click("Đóng")
    b.click("Tải tài liệu")
    b.wait('document.querySelector(\'input[type="file"]:not(:disabled)\') !== null')
    md = ARTIFACT / "synthetic-ast.md"
    md.write_text('---\nkind: data\n---\n# AST\n\n- Parent\n  - Child\n\n| Code | Note |\n|---|---|\n| MX17 | A \\| B |\n\n[^one]: Footnote.\n\nSee[^one].\n\n$$\nx=1\n$$\n\n<script>window.nativeTextUnsafe=1</script>\n\n![Image](https://invalid.example/not-fetched.png)\n', encoding="utf-8")
    b.upload(md)
    b.wait('!document.querySelector(\'select[name="text_encoding"]\')')
    b.field("title", "UI Markdown AST")
    b.evaluate('document.querySelector("dialog form").requestSubmit()')
    b.wait('!document.querySelector("dialog[open]")')
    deadline = time.monotonic() + 60
    while True:
        state = b.evaluate("""(async()=>{const r=await fetch('/api/documents/v1/kbs/k02/documents');
          const a=(await r.json()).items.find(d=>d.title==='UI Markdown AST');return a&&{state:a.state,id:a.document_id};})()""")
        if state and state["state"] == "ready":
            break
        assert time.monotonic() < deadline, state
        time.sleep(.5)
    b.call("Page.reload")
    b.wait('!![...document.querySelectorAll("button")].find(e=>e.textContent.includes("UI Markdown AST"))')
    b.evaluate('''[...document.querySelectorAll("button")].find(e=>e.textContent.includes("UI Markdown AST")).click()''')
    b.wait('!![...document.querySelectorAll("button")].find(e=>e.textContent.trim()==="Xem bản gốc")')
    b.click("Xem bản gốc")
    b.wait('document.body.innerText.includes("HTML dạng văn bản")')
    assert b.evaluate("window.nativeTextUnsafe") is None
    assert b.evaluate("document.querySelectorAll('dialog img').length") == 0
    assert not b.evaluate("performance.getEntriesByType('resource').some(e=>e.name.includes('invalid.example'))")
    b.screenshot("ui-native-canonical-markdown.png")
    b.width(320)
    b.screenshot("ui-native-canonical-markdown-320.png")
    assert b.evaluate('document.querySelector("dialog[open]").scrollWidth <= document.querySelector("dialog[open]").clientWidth+1')
    passed("Markdown UTF8-only UI, AST labels/raw HTML escaped, no remote image request or script execution")
    errors = [e for e in b.events if e.get("method") == "Runtime.exceptionThrown"]
    assert not errors, errors
    passed("No uncaught browser runtime exception")
    (ARTIFACT / "browser.json").write_text(json.dumps({
        "checks": results, "responsive": responsive, "browser": b.evaluate("navigator.userAgent"),
        "limitations": ["No NVDA/JAWS or axe audit", "Self-review, no independent reviewer"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    Path(config["done_file"]).touch()
finally:
    b.close()

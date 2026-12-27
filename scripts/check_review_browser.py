"""Installed-system-Python browser transport; no application imports or dependency installation."""

import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

OUT = Path("artifacts/T-011/api.documents.review")


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def browser_check(config, web_port, temp):
    helper = Path("artifacts/T-009/api.documents.native-text/browser_driver.py")
    spec = importlib.util.spec_from_file_location("review_browser", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PORT = int(port())
    module.ARTIFACT = OUT
    edge = Path(os.environ["ProgramFiles(x86)"]) / "Microsoft/Edge/Application/msedge.exe"
    process = subprocess.Popen(
        [
            str(edge),
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            "--remote-debugging-address=127.0.0.1",
            "--remote-debugging-port=" + str(module.PORT),
            "--remote-allow-origins=http://127.0.0.1:" + str(module.PORT),
            "--user-data-dir=" + str(temp / "edge"),
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    browser = None
    try:
        for _ in range(100):
            try:
                browser = module.Browser()
                break
            except Exception:
                time.sleep(0.15)
        assert browser
        base = "http://127.0.0.1:" + web_port
        browser.call("Page.navigate", {"url": base + "/it/review/" + config["doc"] + "/1"})
        browser.wait("!!document.querySelector('[name=code]')")
        browser.field("code", config["credential"])
        browser.click("Đăng nhập")
        browser.wait("document.body.innerText.includes('Nội dung hiệu chỉnh')", 60)
        checks = []
        for width in (320, 768, 1024, 1440):
            browser.width(width)
            time.sleep(0.3)
            overflow = browser.evaluate("document.documentElement.scrollWidth>innerWidth")
            assert not overflow, ("overflow", width)
            browser.screenshot("review-" + str(width) + ".png")
        checks.append("No horizontal overflow at 320/768/1024/1440; four screenshots")
        assert browser.evaluate(
            "document.querySelector('[aria-label=\"Đối chiếu bản gốc\"]').innerText.includes('48 hours')"
        )

        def field(selector, value):
            browser.evaluate(
                """(()=>{const e=document.querySelector(%s);
             Object.getOwnPropertyDescriptor(e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,'value').set.call(e,%s);
             e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));})()"""
                % (json.dumps(selector), json.dumps(value))
            )

        field("#review-text", "Enterprise corrected policy 72 hours.")
        field(
            '[aria-label="Hiệu chỉnh nội dung"] input:not([type=checkbox])', "Compared original policy"
        )
        browser.click("Lưu hiệu chỉnh")
        browser.wait("document.body.innerText.includes('Bản nội dung 2')")
        browser.wait(
            "!document.querySelector('.review-grid').getAttribute('aria-busy') || document.querySelector('.review-grid').getAttribute('aria-busy')==='false'"
        )
        assert (
            browser.evaluate("document.querySelector('#review-text').value")
            == "Enterprise corrected policy 72 hours."
        )
        count = browser.evaluate(
            """(()=>{const inputs=[...document.querySelectorAll('[aria-label="Cảnh báo và phê duyệt"] input[type=checkbox]')];
            inputs.slice(0,-1).forEach(e=>e.click());return inputs.length-1;})()"""
        )
        field('[aria-label="Cảnh báo và phê duyệt"] textarea', "Compared with the original file")
        browser.click("Ghi nhận cảnh báo đã đối chiếu (" + str(count) + ")")
        browser.wait("document.body.innerText.includes('Bản nội dung 3')")
        browser.wait(
            """document.querySelector('[aria-label="Cảnh báo và phê duyệt"]')?.innerText.includes("0 cảnh báo cần đối chiếu")"""
        )
        browser.evaluate(
            """(()=>{const inputs=document.querySelectorAll('[aria-label="Cảnh báo và phê duyệt"] input[type=checkbox]');inputs[inputs.length-1].click();})()"""
        )
        field('[aria-label="Cảnh báo và phê duyệt"] textarea', "Approved original and corrected version")
        browser.click("Duyệt nội dung và lập chỉ mục")
        browser.wait("document.body.innerText.includes('Đang phục vụ: 3')", 60)
        checks.append(
            "Real UI correction -> resolve -> explicit approval -> worker indexing -> active revision 3"
        )
        browser.click("Lịch sử rà soát", "summary")
        browser.wait("document.body.innerText.includes('Kích hoạt chỉ mục')")
        checks.append("Persisted audit history rendered")
        browser.call(
            "Input.dispatchKeyEvent",
            {"type": "keyDown", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9},
        )
        browser.call(
            "Input.dispatchKeyEvent",
            {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9},
        )
        assert browser.evaluate("document.activeElement!==document.body")
        checks.append(
            "Keyboard Tab reaches an interactive control; full screen-reader audit remains unverified"
        )
        errors = [e for e in browser.events if e.get("method") == "Runtime.exceptionThrown"]
        assert not errors, errors
        checks.append("No uncaught browser runtime exception")
        browser.screenshot("review-approved-1440.png")
        (OUT / "browser-check.json").write_text(
            json.dumps(
                {
                    "checks": checks,
                    "passed": len(checks),
                    "limits": [
                        "Synthetic SQLite + memory store; separate PG/S3 evidence",
                        "No axe or screen reader audit installed",
                        "TXT original comparison; PDF/DOCX visual viewer belongs to T-012/T-013",
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        for check in checks:
            print("PASS", check, flush=True)
    except Exception:
        if browser:
            browser.screenshot("review-failure.png")
            (OUT / "browser-failure.json").write_text(
                json.dumps(
                    browser.evaluate("""({
                text:document.querySelector('.review-workspace')?.innerText,
                controls:[...document.querySelectorAll('.review-workspace button,input[type=checkbox]')].map(e=>({
                  text:e.textContent,disabled:e.disabled,checked:e.checked}))
            })"""),
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        raise
    finally:
        if browser:
            try:
                browser.call("Browser.close")
            except Exception:
                pass
            browser.close()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(10)


if __name__ == "__main__":
    config = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    browser_check(config, sys.argv[2], Path(sys.argv[3]))

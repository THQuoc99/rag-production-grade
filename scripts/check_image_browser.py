"""Installed-system-Python browser transport; no application imports or dependency installation."""

import importlib.util
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

OUT = Path("artifacts/T-013/image-workflow")


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def browser_check(config, web_port, temp):
    global OUT
    OUT = Path(config["out"])
    helper = Path("artifacts/T-009/api.documents.native-text/browser_driver.py")
    spec = importlib.util.spec_from_file_location("review_browser", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PORT = int(port())
    module.ARTIFACT = OUT
    edge = (
        Path(os.environ["ProgramFiles(x86)"]) / "Microsoft/Edge/Application/msedge.exe"
    )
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
            except Exception:  # noqa: BLE001 - bounded retry while CDP starts
                time.sleep(0.15)
        assert browser
        base = "http://127.0.0.1:" + web_port
        browser.call(
            "Page.navigate", {"url": base + "/it/review/" + config["doc"] + "/1"}
        )
        browser.wait("!!document.querySelector('[name=code]')")
        browser.field("code", config["credential"])
        browser.click("Đăng nhập")
        browser.wait("document.body.innerText.includes('Nội dung hiệu chỉnh')", 60)
        if config.get("visual"):
            browser.wait(
                "document.body.innerText.includes('Mô tả hình do AI tạo · cần kiểm chứng')"
            )
        if config.get("pdf") or config.get("docx"):
            browser.evaluate(
                """(()=>{const e=document.querySelector('.review-workspace select');
                Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype,'value').set.call(e,e.options[1].value);
                e.dispatchEvent(new Event('change',{bubbles:true}));})()"""
            )
        browser.wait("!!document.querySelector('svg[role=img] image')", 45)
        browser.wait(
            "document.querySelector('svg[role=img] image').href.baseVal.startsWith('blob:')",
            45,
        )
        browser.wait(
            "document.querySelector('svg[role=img]').getBoundingClientRect().height>25"
        )
        checks = []
        for width in (320, 768, 1024, 1440):
            browser.width(width)
            time.sleep(0.3)
            overflow = browser.evaluate(
                "document.documentElement.scrollWidth>innerWidth"
            )
            assert not overflow, ("overflow", width)
            browser.screenshot("review-" + str(width) + ".png")
        checks.append("No horizontal overflow at 320/768/1024/1440; four screenshots")
        browser.wait("!!document.querySelector('svg[role=img] image')", 45)
        browser.wait(
            "document.querySelector('svg[role=img] image').href.baseVal.startsWith('blob:')",
            45,
        )
        assert browser.evaluate(
            "document.querySelector('svg[role=img] polygon').points.numberOfItems===4"
        )
        checks.append(
            "Authorized original image/PDF page loaded as bounded PNG with selected real OCR polygon"
        )
        zoom = "document.querySelector('[aria-label=\"Điều chỉnh ảnh nguồn\"] button:last-child')"
        browser.evaluate(zoom + ".focus()")
        assert browser.evaluate(zoom + "===document.activeElement")
        browser.call(
            "Input.dispatchKeyEvent",
            {
                "type": "keyDown",
                "key": "Enter",
                "code": "Enter",
                "windowsVirtualKeyCode": 13,
                "text": "\r",
            },
        )
        browser.call(
            "Input.dispatchKeyEvent",
            {
                "type": "keyUp",
                "key": "Enter",
                "code": "Enter",
                "windowsVirtualKeyCode": 13,
                "text": "\r",
            },
        )
        browser.wait("document.querySelector('svg[role=img]').style.width==='150%'")
        checks.append("Keyboard Enter activates zoom to 150 percent")

        def field(selector, value):
            browser.evaluate(
                """(()=>{const e=document.querySelector(SELECTOR);
             Object.getOwnPropertyDescriptor(e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype,'value').set.call(e,VALUE);
             e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));})()""".replace(
                    "SELECTOR", json.dumps(selector)
                ).replace(
                    "VALUE", json.dumps(value)
                )
            )

        corrected = (
            "Blue circle on white background."
            if config.get("visual")
            else "Enterprise corrected policy 72 hours."
        )
        field("#review-text", corrected)
        field(
            '[aria-label="Hiệu chỉnh nội dung"] input:not([type=checkbox])',
            "Compared original policy",
        )
        browser.click("Lưu hiệu chỉnh")
        browser.wait("document.body.innerText.includes('Bản nội dung 2')")
        browser.wait(
            "!document.querySelector('.review-grid').getAttribute('aria-busy') || document.querySelector('.review-grid').getAttribute('aria-busy')==='false'"
        )
        assert (
            browser.evaluate("document.querySelector('#review-text').value")
            == corrected
        )
        for _ in range(10):
            if browser.evaluate(
                "document.querySelector('[aria-label=\"C\u1ea3nh b\u00e1o v\u00e0 ph\u00ea duy\u1ec7t\"] > p')?.innerText.startsWith('0 ')"
            ):
                break
            before = browser.evaluate(
                "document.querySelector('.review-workspace')?.innerText.match(/Bản nội dung \\d+/)?.[0]"
            )
            count = browser.evaluate(
                """(()=>{const inputs=[...document.querySelectorAll('[aria-label="Cảnh báo và phê duyệt"] input[type=checkbox]')];
                inputs.slice(0,-1).forEach(e=>e.click());return inputs.length-1;})()"""
            )
            if not count:
                browser.click("Cảnh báo tiếp")
                browser.wait(
                    "document.querySelectorAll('[aria-label=\"Cảnh báo và phê duyệt\"] article input[type=checkbox]').length>0"
                )
                continue
            field(
                '[aria-label="Cảnh báo và phê duyệt"] textarea',
                "Compared with the original file",
            )
            browser.click("Ghi nhận cảnh báo đã đối chiếu (" + str(count) + ")")
            browser.wait(
                "!!document.querySelector('#review-text') && document.querySelector('.review-workspace')?.innerText.includes("
                + json.dumps("Bản nội dung " + str(int(before.split()[-1]) + 1))
                + ")"
            )
        browser.wait(
            "document.querySelector('[aria-label=\"C\u1ea3nh b\u00e1o v\u00e0 ph\u00ea duy\u1ec7t\"] > p')?.innerText.startsWith('0 ')"
        )
        browser.evaluate(
            """(()=>{const inputs=document.querySelectorAll('[aria-label="Cảnh báo và phê duyệt"] input[type=checkbox]');inputs[inputs.length-1].click();})()"""
        )
        field(
            '[aria-label="Cảnh báo và phê duyệt"] textarea',
            "Approved original and corrected version",
        )
        current = browser.evaluate(
            "document.querySelector('.review-workspace').innerText.match(/Bản nội dung (\\d+)/)[1]"
        )
        browser.click("Duyệt nội dung và lập chỉ mục")
        browser.wait(
            "document.body.innerText.includes('Đang phục vụ: ' + "
            + json.dumps(current)
            + ")",
            60,
        )
        checks.append(
            "Real UI correction -> paginated issue resolution -> explicit approval -> worker indexing"
        )
        browser.click("Lịch sử rà soát", "summary")
        browser.wait("document.body.innerText.includes('Kích hoạt chỉ mục')")
        checks.append("Persisted audit history rendered")
        browser.call(
            "Input.dispatchKeyEvent",
            {
                "type": "keyDown",
                "key": "Tab",
                "code": "Tab",
                "windowsVirtualKeyCode": 9,
            },
        )
        browser.call(
            "Input.dispatchKeyEvent",
            {"type": "keyUp", "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9},
        )
        assert browser.evaluate("document.activeElement!==document.body")
        checks.append(
            "Keyboard Tab reaches an interactive control; full screen-reader audit remains unverified"
        )
        errors = [
            e for e in browser.events if e.get("method") == "Runtime.exceptionThrown"
        ]
        assert not errors, errors
        checks.append("No uncaught browser runtime exception")
        browser.screenshot("review-approved-1440.png")
        browser.call("Page.navigate", {"url": base + "/it"})
        browser.wait(
            "!![...document.querySelectorAll('button')].find(e=>e.textContent.trim()==='Tải tài liệu')"
        )
        browser.wait("document.querySelectorAll('button.line').length>0")
        browser.click("Tải tài liệu")
        browser.wait("!!document.querySelector('input[type=file]:not(:disabled)')")
        assert browser.evaluate(
            "document.querySelector('input[type=file]').accept.includes('.png')"
        )
        browser.upload(Path(config["upload"]))
        browser.field("title", "UI OCR upload acceptance")
        browser.evaluate("document.querySelector('dialog form').requestSubmit()")
        browser.wait("!document.querySelector('dialog[open]')", 30)
        browser.wait("document.body.innerText.includes('UI OCR upload acceptance')", 30)
        browser.screenshot("ui-upload-accepted-1440.png")
        checks.append(
            "Actual browser file selection and upload accepted through capability-driven UI/proxy"
        )
        (OUT / "browser-check.json").write_text(
            json.dumps(
                {
                    "checks": checks,
                    "passed": len(checks),
                    "limits": [
                        "Synthetic SQLite + memory store; separate PG/S3 evidence",
                        "No axe or screen reader audit installed",
                        "Image/PDF source viewer; DOCX visual layout remains separate",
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
                        text:document.body.innerText,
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
            except Exception as error:  # noqa: BLE001 - browser may already be closed
                print("Browser close race:", type(error).__name__, flush=True)
            browser.close()
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(10)


if __name__ == "__main__":
    config = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    browser_check(config, sys.argv[2], Path(sys.argv[3]))

"""Local Edge CDP acceptance helper; no browser or test dependency installation."""
import base64
import json
import time
import urllib.request
from pathlib import Path
import websocket

ARTIFACT = Path(__file__).resolve().parent
PORT = 24618

class Browser:
    def __init__(self):
        pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
        page = next(p for p in pages if p["type"] == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=45,
                                              origin=f"http://127.0.0.1:{PORT}")
        self.id = 0
        self.events = []
        self.call("Runtime.enable")
        self.call("Log.enable")

    def call(self, method, params=None):
        self.id += 1
        ident = self.id
        self.ws.send(json.dumps({"id": ident, "method": method, "params": params or {}}))
        while True:
            result = json.loads(self.ws.recv())
            if result.get("id") == ident:
                if "error" in result:
                    raise RuntimeError(result["error"])
                return result.get("result", {})
            self.events.append(result)

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression,
                           "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"].get("text", "Browser expression failed"))
        return result["result"].get("value")

    def wait(self, expression, timeout=30):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.evaluate(expression):
                return
            time.sleep(.2)
        raise AssertionError("Timed out: " + expression)

    def click(self, text, selector="button"):
        return self.evaluate(f"""(() => {{const e=[...document.querySelectorAll({json.dumps(selector)})]
          .find(e => e.getClientRects().length && !e.disabled && e.textContent.trim()==={json.dumps(text)}); if(!e) throw Error("Missing control");
          e.click(); return true;}})()""")

    def field(self, name, value):
        self.evaluate(f"""(() => {{const e=document.querySelector('[name="{name}"]');
          const p=e.tagName==='SELECT'?HTMLSelectElement.prototype:HTMLInputElement.prototype;
          Object.getOwnPropertyDescriptor(p,'value').set.call(e,{json.dumps(value)});
          e.dispatchEvent(new Event('input',{{bubbles:true}}));
          e.dispatchEvent(new Event('change',{{bubbles:true}}));}})()""")

    def screenshot(self, name):
        data = self.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})["data"]
        (ARTIFACT / name).write_bytes(base64.b64decode(data))

    def upload(self, path):
        self.call("DOM.enable")
        root = self.call("DOM.getDocument")["root"]["nodeId"]
        node = self.call("DOM.querySelector", {"nodeId": root, "selector": 'input[type="file"]'})["nodeId"]
        assert node
        self.call("DOM.setFileInputFiles", {"nodeId": node, "files": [str(path.resolve())]})

    def width(self, width):
        self.call("Emulation.setDeviceMetricsOverride",
                  {"width": width, "height": 900, "deviceScaleFactor": 1, "mobile": False})

    def close(self):
        self.ws.close()

if __name__ == "__main__":
    import sys
    b = Browser()
    try:
        print(json.dumps(b.evaluate(sys.stdin.read()), ensure_ascii=True))
    finally:
        b.close()

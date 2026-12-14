"""Drive index.html in a headless Chrome that emulates a touch phone (via the DevTools protocol).

Modes:
  debugkb  - load index.html from disk with a FAKE WebSocket (nothing reaches the PC) and check
             what the soft keyboard (⌨ button) would send.
  live URL - connect to a running server at URL and perform a short, labelled demo with real
             touch events: draw a square with the cursor, then type a labelled line.
             This MOVES THE REAL CURSOR and types into the foreground window: only run it with
             the user's consent and with tests/receiver.py focused.

Chrome is started with its own temp profile and killed by its own PID at the end.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from websockets.asyncio.client import connect

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
HERE = Path(__file__).resolve().parent.parent


class CDP:
    def __init__(self, ws):
        self.ws, self.n = ws, 0

    async def call(self, method, **params):
        self.n += 1
        my = self.n
        await self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(await self.ws.recv())
            if msg.get("id") == my:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    async def js(self, expr):
        r = await self.call("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"])
        return r["result"].get("value")

    async def touch(self, kind, pts):
        await self.call("Input.dispatchTouchEvent", type=kind,
                        touchPoints=[{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)])


FAKE_WS = """(() => { window.__SENT = [];
  window.WebSocket = class { constructor(){ this.readyState = 1; this.bufferedAmount = 0;
    setTimeout(() => this.onopen && this.onopen(), 0); }
    send(d){ if (d[0] !== 'p') window.__SENT.push(d); } close(){} };
  ws = null; connect(); return true; })()"""


async def session(url, fn):
    prof = tempfile.mkdtemp(prefix="rt_chrome_")
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}",
                             f"--user-data-dir={prof}", "--no-first-run", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
                page = next(t for t in tabs if t["type"] == "page")
                break
            except Exception:
                time.sleep(0.2)
        async with connect(page["webSocketDebuggerUrl"], max_size=None) as ws:
            c = CDP(ws)
            await c.call("Emulation.setDeviceMetricsOverride", width=412, height=915,
                         deviceScaleFactor=2.6, mobile=True)
            await c.call("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
            await c.call("Page.enable")
            await c.call("Page.navigate", url=url)
            await asyncio.sleep(1.5)
            return await fn(c)
    finally:
        proc.terminate()                       # only our own Chrome, by PID
        try:
            proc.wait(5)
        except subprocess.TimeoutExpired:
            proc.kill()
        import shutil
        shutil.rmtree(prof, ignore_errors=True)   # don't leave the temp Chrome profile behind


async def debug_kb(c):
    await c.js(FAKE_WS)
    await asyncio.sleep(0.2)
    box = await c.js("(() => { const r = document.querySelector('#bKb').getBoundingClientRect();"
                     " return [r.x + r.width/2, r.y + r.height/2]; })()")
    await c.touch("touchStart", [box]); await c.touch("touchEnd", [])
    await asyncio.sleep(0.3)
    focused = await c.js("document.activeElement && document.activeElement.id")
    for ch in "Hola ñ":
        await c.call("Input.insertText", text=ch)
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)
    return {"focused_after_tap": focused, "sent": await c.js("window.__SENT"),
            "kb_value": await c.js("JSON.stringify(document.querySelector('#kb').value)")}


async def live_demo(c):
    status = await c.js("document.querySelector('#status').textContent")
    pad = await c.js("(() => { const r = document.querySelector('#pad').getBoundingClientRect();"
                     " return [r.x, r.y, r.width, r.height]; })()")
    x, y = pad[0] + pad[2] * 0.3, pad[1] + pad[3] * 0.3
    await c.touch("touchStart", [(x, y)])
    for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):         # a square, ~120 px per side
        for _ in range(30):
            x += dx * 4; y += dy * 4
            await c.touch("touchMove", [(x, y)])
            await asyncio.sleep(0.016)
        await asyncio.sleep(0.25)
    await c.touch("touchEnd", [])
    await asyncio.sleep(0.3)
    # soft keyboard: tap the ⌨ button, then type like a phone keyboard would
    kb = await c.js("(() => { const r = document.querySelector('#bKb').getBoundingClientRect();"
                    " return [r.x + r.width/2, r.y + r.height/2]; })()")
    await c.touch("touchStart", [kb]); await c.touch("touchEnd", [])
    await asyncio.sleep(0.3)
    for ch in "[Claude - prueba desde el telefono] Hola ñandú ¿qué tal?":
        await c.call("Input.insertText", text=ch)
        await asyncio.sleep(0.03)
    await asyncio.sleep(1.5)
    return {"status_before": status}


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "debugkb":
        url = (HERE / "index.html").as_uri() + "?t=test"
        print(json.dumps(asyncio.run(session(url, debug_kb)), ensure_ascii=False))
    elif len(sys.argv) == 3 and sys.argv[1] == "live":
        print(json.dumps(asyncio.run(session(sys.argv[2], live_demo)), ensure_ascii=False))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()

"""Render an HTML/SVG file to PNG with headless Chrome (DevTools protocol).

  py tools/shot.py IN.html OUT.png WIDTH HEIGHT [--scale 2] [--transparent] [--js "expr"]

Used to build the app icons and the README images. Chrome runs with a temp profile and is
killed by its own PID at the end.
"""
import argparse, asyncio, base64, json, shutil, subprocess, tempfile, time, urllib.request
from pathlib import Path
from websockets.asyncio.client import connect

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = int(__import__("os").environ.get("SHOT_PORT", "9351"))


async def call(ws, n, method, **params):
    await ws.send(json.dumps({"id": n, "method": method, "params": params}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == n:
            if "error" in m:
                raise RuntimeError(f"{method}: {m['error']}")
            return m.get("result", {})


async def shoot(jobs):
    prof = tempfile.mkdtemp(prefix="rtshot_")
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
                             "--hide-scrollbars", "--no-first-run", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                page = next(t for t in json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list")) if t["type"] == "page")
                break
            except Exception:
                time.sleep(.1)
        async with connect(page["webSocketDebuggerUrl"], max_size=2 ** 27) as ws:
            n = 1
            await call(ws, n, "Page.enable")
            for job in jobs:
                src, out, w, h, scale, transparent, js = job[:7]
                pre = job[7] if len(job) > 7 else ""
                n += 1; await call(ws, n, "Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=scale, mobile=False)
                if transparent:
                    n += 1; await call(ws, n, "Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
                sid = None
                if pre:   # runs before the page's own scripts
                    n += 1; sid = (await call(ws, n, "Page.addScriptToEvaluateOnNewDocument", source=pre))["identifier"]
                url = str(src) if str(src).startswith(("http", "file:")) else Path(src).resolve().as_uri()
                n += 1; await call(ws, n, "Page.navigate", url=url)
                await asyncio.sleep(.8)
                if js:
                    n += 1; await call(ws, n, "Runtime.evaluate", expression=js, awaitPromise=True)
                    await asyncio.sleep(.5)
                n += 1; r = await call(ws, n, "Page.captureScreenshot", format="png")
                if sid:
                    n += 1; await call(ws, n, "Page.removeScriptToEvaluateOnNewDocument", identifier=sid)
                Path(out).parent.mkdir(parents=True, exist_ok=True)
                Path(out).write_bytes(base64.b64decode(r["data"]))
                print("ok", out)
    finally:
        proc.kill(); proc.wait()
        shutil.rmtree(prof, ignore_errors=True)


def run(jobs):
    asyncio.run(shoot(jobs))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("w", type=int); ap.add_argument("h", type=int)
    ap.add_argument("--scale", type=float, default=1); ap.add_argument("--transparent", action="store_true")
    ap.add_argument("--js", default="")
    a = ap.parse_args()
    run([(a.src, a.out, a.w, a.h, a.scale, a.transparent, a.js)])

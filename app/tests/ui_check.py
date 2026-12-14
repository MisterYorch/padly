"""Headless-Chrome checks for the two pages. Nothing reaches the PC: the WebSocket is faked.

  py tests/ui_check.py shots OUTDIR   screenshots of phone + desktop states
  py tests/ui_check.py kbbug          reproduces the Android 'back closes keyboard, it reopens' flow
"""
import asyncio, base64, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cdp_phone as cp
from cdp_phone import session, FAKE_WS, HERE

async def shot(c, path):
    r = await c.call("Page.captureScreenshot", format="png")
    Path(path).write_bytes(base64.b64decode(r["data"]))

async def tap(c, sel):
    x, y = await c.js(f"(() => {{ const r = document.querySelector('{sel}').getBoundingClientRect();"
                      " return [r.x + r.width/2, r.y + r.height/2]; })()")
    await c.touch("touchStart", [(x, y)]); await c.touch("touchEnd", [])
    await asyncio.sleep(0.25)

async def set_h(c, h):
    await c.call("Emulation.setDeviceMetricsOverride", width=412, height=h, deviceScaleFactor=2.6, mobile=True)
    await asyncio.sleep(0.3)

async def phone_shots(c, out):
    await c.js(FAKE_WS); await asyncio.sleep(0.3)
    await c.js("latency = 14; showLive()")
    await shot(c, f"{out}/phone-1-pad.png")
    await tap(c, "#bKeys"); await shot(c, f"{out}/phone-2-keys.png")
    await c.js("showTab('t-short')"); await shot(c, f"{out}/phone-3-shortcuts.png")
    await c.js("closeTopLayer()"); await asyncio.sleep(0.3)
    await tap(c, "#bSet"); await shot(c, f"{out}/phone-4-settings.png")
    await c.js("closeTopLayer()"); await asyncio.sleep(0.3)
    await c.js("setPill('', 'Sin conexión'); notice('wait','Buscando el PC…','Comprueba que Remote Trackpad siga abierto en el PC y que ambos estén en el mismo Wi-Fi.')")
    await shot(c, f"{out}/phone-5-retrying.png")
    await c.js("setPill('', 'Desconectado'); notice('info','Desconectado desde el PC','Alguien cerró esta sesión en la ventana del PC.','Volver a conectar',()=>{})")
    await shot(c, f"{out}/phone-6-kicked.png")
    await c.js("notice(null); paused = true; showLive()")
    await shot(c, f"{out}/phone-7-paused.png")
    return {"ok": True, "layers_left": await c.js("layers.length")}

async def kbbug(c):
    await c.js(FAKE_WS); await asyncio.sleep(0.3)
    res = {}
    await tap(c, "#bKb")
    res["1_open_focused"] = await c.js("document.activeElement.id")
    await set_h(c, 520)                                   # keyboard slides up
    res["2_kbShown"] = await c.js("kbShown")
    await c.call("Input.insertText", text="hi")
    await asyncio.sleep(0.1)
    await set_h(c, 915)                                   # Android back: keyboard hides, focus stays
    res["3_after_back_focused"] = await c.js("document.activeElement.id")
    # IME commits its composition after hiding: this used to move the caret and reopen the keyboard
    await c.js("kb.dispatchEvent(new CompositionEvent('compositionend')); kb.dispatchEvent(new Event('input'))")
    await asyncio.sleep(0.1)
    res["4_still_closed"] = await c.js("document.activeElement !== kb")
    # toggle button: open, then close with ONE more tap
    await tap(c, "#bKb"); await set_h(c, 520)
    res["5_reopened"] = await c.js("document.activeElement.id")
    await tap(c, "#bKb")
    res["6_closed_by_button"] = await c.js("document.activeElement !== kb")
    await set_h(c, 915)
    res["sent"] = await c.js("window.__SENT")
    return res

DESK_STATE = {"type": "state", "lan": True, "paused": False, "port": 8765, "ip": "192.168.0.116",
              "url": "http://192.168.0.116:8765/?t=EXAMPLEtokenXXXXXXXXXX", "qr": None,
              "phones": [{"id": 1, "ip": "192.168.0.149", "device": "Galaxy S23", "since": 0}]}

async def desk_shots(c, out, qr):
    await c.call("Emulation.setDeviceMetricsOverride", width=460, height=820, deviceScaleFactor=1.5, mobile=False)
    await c.call("Emulation.setTouchEmulationEnabled", enabled=False)
    fake = """(st => { window.WebSocket = class { constructor(){ this.readyState = 1;
      setTimeout(() => this.onmessage && this.onmessage({data: JSON.stringify(st)}), 0); } send(){} close(){} };
      connect(); })(%s)"""
    st = dict(DESK_STATE, qr=qr); st["phones"][0]["since"] = int(__import__("time").time()) - 300
    await c.js(fake % json.dumps(st)); await asyncio.sleep(0.4)
    await shot(c, f"{out}/desk-1-lan-on.png")
    off = dict(st, lan=False, url=None, qr=None, phones=[])
    await c.js(f"st = {json.dumps(off)}; render()"); await asyncio.sleep(0.2)
    await shot(c, f"{out}/desk-2-local-only.png")
    await c.js(f"st = {json.dumps(dict(st, phones=[], paused=True))}; render()"); await asyncio.sleep(0.2)
    await shot(c, f"{out}/desk-3-lan-empty-paused.png")
    await c.js("quitting = false; veil('error','No se encuentra el servidor','El proceso de Remote Trackpad se cerró. Vuelve a abrir la app.', true)")
    await shot(c, f"{out}/desk-4-error.png")
    return {"ok": True}

def main():
    if sys.argv[1] == "kbbug":
        print(json.dumps(asyncio.run(session((HERE / "index.html").as_uri() + "?t=test", kbbug)), ensure_ascii=False, indent=1))
    elif sys.argv[1] == "shots":
        out = sys.argv[2]; Path(out).mkdir(parents=True, exist_ok=True)
        print(asyncio.run(session((HERE / "index.html").as_uri() + "?t=test", lambda c: phone_shots(c, out))))
        import server
        qr = server.qr_svg(DESK_STATE["url"])
        print(asyncio.run(session((HERE / "desktop.html").as_uri() + "?k=x", lambda c: desk_shots(c, out, qr))))

if __name__ == "__main__":
    main()

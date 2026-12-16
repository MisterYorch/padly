"""Screenshots of the real desktop window for the README.

Starts app/server.py on 127.0.0.1 only (never the Wi-Fi), with a fixed admin key, takes the shots,
and stops that server by its own PID. The "connected" state is drawn with sample data injected into
the page, so no phone and no network are involved and no input is ever sent.
"""
import os, subprocess, sys, time, urllib.request
from pathlib import Path
import shot

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
PORT, KEY = 8799, "readme-shot-key"

sys.path.insert(0, str(ROOT / "app"))
import server  # noqa: E402  only for its QR drawing; nothing is started from here
URL = "http://192.168.1.20:8765/?t=ejemplo-de-enlace"


def state(phones=True, paused=False):
    ph = "[{id:1, ip:'192.168.1.34', device:'Galaxy S23', since: Date.now()/1000 - 130}]" if phones else "[]"
    return (f"st = {{type:'state', lan:true, paused:{str(paused).lower()}, port:8765, ip:'192.168.1.20', url:{URL!r}, "
            f"qr:{server.qr_svg(URL)!r}, phones:{ph}}}; render(); veil(null); true")

# phone page with a FAKE WebSocket: it shows "Conectado" but nothing ever reaches the PC
FAKE_PHONE = """window.WebSocket = class { constructor(){ this.readyState = 1; this.bufferedAmount = 0;
  setTimeout(() => this.onopen && this.onopen(), 0); }
  send(d){ if (d[0] === "p") setTimeout(() => this.onmessage && this.onmessage({data: "P" + d.slice(1)}), 14); } close(){} };"""

env = dict(os.environ, RT_TEST_ADMIN_KEY=KEY)
srv = subprocess.Popen([sys.executable, str(ROOT / "app" / "server.py"), "--port", str(PORT)], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{PORT}/icon.svg", timeout=.5); break
        except Exception:
            time.sleep(.2)
    url = f"http://127.0.0.1:{PORT}/app?k={KEY}"
    wait = "new Promise(r => setTimeout(() => r(true), 600))"
    phone = f"http://127.0.0.1:{PORT}/?t=sample"
    shot.run([
        (url, OUT / "desktop-start.png", 460, 820, 2, False, wait),
        (url, OUT / "desktop-qr.png", 460, 820, 2, False, state(phones=False)),
        (url, OUT / "desktop-connected.png", 460, 820, 2, False, state()),
        (url, OUT / "desktop-paused.png", 460, 820, 2, False, state(paused=True)),
        (phone, OUT / "phone.png", 390, 780, 2, False, "", FAKE_PHONE),
        (phone, OUT / "phone-keys.png", 390, 780, 2, False, "$('#bKeys').click(); true", FAKE_PHONE),
        (phone, OUT / "phone-landscape.png", 780, 360, 2, False, "$('#bKeys').click(); true", FAKE_PHONE),
    ])
    page = (ROOT / "tools" / "store_shots.html").as_uri()
    shot.run([(ROOT / "tools" / "banner.html", OUT / "banner.png", 1280, 640, 1, False, "")]
             + [(f"{page}?s{n}", ROOT / "store" / f"screenshot-{n}.png", 1920, 1080, 1, False, "") for n in (1, 2, 3, 4)]
             + [(ROOT / "tools" / "store_logos.html", ROOT / "store" / name, w, h, 1, False, "")
                for name, w, h in (("logo-300.png", 300, 300), ("logo-1080.png", 1080, 1080), ("poster-720x1080.png", 720, 1080))])
finally:
    srv.kill(); srv.wait()

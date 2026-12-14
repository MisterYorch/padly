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

SAMPLE_QR = "".join(
    f'<rect x="{x}" y="{y}" width="1" height="1"/>' for y in range(29) for x in range(29)
    if ((x * 7 + y * 13) ^ (x * y)) % 3 == 0 and not ((x < 8 and y < 8) or (x > 20 and y < 8) or (x < 8 and y > 20)))
FINDER = "".join(f'<path d="M{x} {y}h7v7h-7zM{x + 1} {y + 1}v5h5v-5zM{x + 2} {y + 2}h3v3h-3z" fill-rule="evenodd"/>'
                 for x, y in ((0, 0), (22, 0), (0, 22)))
QR_SVG = f'<svg viewBox="-1 -1 31 31" xmlns="http://www.w3.org/2000/svg"><g fill="#000">{SAMPLE_QR}{FINDER}</g></svg>'

ON_STATE = ("st = {type:'state', lan:true, paused:false, port:8765, ip:'192.168.1.20',"
            "url:'http://192.168.1.20:8765/?t=ejemplo-de-enlace', qr:" + repr(QR_SVG) + ","
            "phones:[{id:1, ip:'192.168.1.34', device:'Galaxy S23', since: Date.now()/1000 - 120}]};"
            "render(); veil(null); true")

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
    shot.run([
        (url, OUT / "desktop-start.png", 480, 900, 2, False, "new Promise(r => setTimeout(() => r(true), 600))"),
        (url, OUT / "desktop-connected.png", 480, 900, 2, False, ON_STATE),
        (f"http://127.0.0.1:{PORT}/?t=sample", OUT / "phone.png", 390, 844, 2, False, "", FAKE_PHONE),
    ])
    shot.run([(ROOT / "tools" / "banner.html", OUT / "banner.png", 1280, 640, 1, False, "")])
finally:
    srv.kill(); srv.wait()

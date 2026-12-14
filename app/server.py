"""Remote Trackpad - control mouse & keyboard of this PC from a phone/tablet browser.

Run:  py server.py --app     desktop window (QR, devices, pause)
      py server.py --lan     console only, open to the Wi-Fi (asks first)
"""
import argparse
import asyncio
import ctypes
import ctypes.wintypes as wt
import http
import itertools
import json
import math
import os
import re
import secrets
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed
from websockets.datastructures import Headers
from websockets.http11 import Response

FROZEN = getattr(sys, "frozen", False)           # running as the single-file RemoteTrackpad.exe
HERE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))   # bundled pages and icons
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", str(HERE))) / "RemoteTrackpad"   # token, log, window profile

# --------------------------------------------------------------------------- #
#  Win32 SendInput
# --------------------------------------------------------------------------- #
user32 = ctypes.WinDLL("user32", use_last_error=True)
ULONG_PTR = ctypes.c_size_t

INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP = 0x0008, 0x0010
MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP = 0x0020, 0x0040
MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP = 0x0080, 0x0100
MOUSEEVENTF_WHEEL, MOUSEEVENTF_HWHEEL = 0x0800, 0x1000
MOUSEEVENTF_VIRTUALDESK, MOUSEEVENTF_ABSOLUTE = 0x4000, 0x8000
KEYEVENTF_EXTENDEDKEY, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0001, 0x0002, 0x0004


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]


class _U(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wt.DWORD), ("u", _U)]


user32.SendInput.argtypes = (wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wt.UINT
user32.VkKeyScanExW.argtypes = (wt.WCHAR, wt.HKL)
user32.VkKeyScanExW.restype = ctypes.c_short
user32.GetKeyboardLayout.restype = wt.HKL
user32.GetWindowThreadProcessId.argtypes = (wt.HWND, ctypes.c_void_p)
user32.GetKeyState.restype = ctypes.c_short

# Clipboard (CF_UNICODETEXT)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.GlobalAlloc.argtypes = (wt.UINT, ctypes.c_size_t)
kernel32.GlobalAlloc.restype = wt.HGLOBAL
kernel32.GlobalLock.argtypes = (wt.HGLOBAL,)
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = (wt.HGLOBAL,)
kernel32.GlobalFree.argtypes = (wt.HGLOBAL,)
kernel32.GlobalFree.restype = wt.HGLOBAL
user32.MapVirtualKeyExW.argtypes = (wt.UINT, wt.UINT, wt.HKL)
user32.MapVirtualKeyExW.restype = wt.UINT
user32.OpenClipboard.argtypes = (wt.HWND,)
user32.SetClipboardData.argtypes = (wt.UINT, wt.HANDLE)
user32.SetClipboardData.restype = wt.HANDLE


def set_clipboard(text):
    """Returns True only if the clipboard now holds `text`."""
    data = text.encode("utf-16-le") + b"\0\0"
    for _ in range(10):                       # clipboard may be briefly locked by another app
        if user32.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        return False
    try:
        if not user32.EmptyClipboard():
            return False
        h = kernel32.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        if not h:
            return False
        p = kernel32.GlobalLock(h)
        if not p:
            kernel32.GlobalFree(h)
            return False
        ctypes.memmove(p, data, len(data))
        kernel32.GlobalUnlock(h)
        if not user32.SetClipboardData(13, h):       # CF_UNICODETEXT; on success system owns h
            kernel32.GlobalFree(h)
            return False
        return True
    finally:
        user32.CloseClipboard()



def _send(inputs):
    n = len(inputs)
    if n:
        arr = (INPUT * n)(*inputs)
        user32.SendInput(n, arr, ctypes.sizeof(INPUT))


def _mouse(flags, dx=0, dy=0, data=0):
    i = INPUT(type=INPUT_MOUSE)
    i.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, 0)
    return i


def _key(vk=0, scan=0, flags=0):
    i = INPUT(type=INPUT_KEYBOARD)
    i.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return i


BUTTONS = {
    "l": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP, 0),
    "r": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, 0),
    "m": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP, 0),
    "x1": (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, 1),
    "x2": (MOUSEEVENTF_XDOWN, MOUSEEVENTF_XUP, 2),
}

VK = {
    "bksp": 0x08, "tab": 0x09, "enter": 0x0D, "shift": 0x10, "ctrl": 0x11, "alt": 0x12,
    "pause": 0x13, "caps": 0x14, "esc": 0x1B, "space": 0x20, "pgup": 0x21, "pgdn": 0x22,
    "end": 0x23, "home": 0x24, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "prtsc": 0x2C, "ins": 0x2D, "del": 0x2E, "win": 0x5B, "apps": 0x5D,
    "mute": 0xAD, "voldn": 0xAE, "volup": 0xAF, "next": 0xB0, "prev": 0xB1,
    "stop": 0xB2, "play": 0xB3, "browserback": 0xA6, "browserfwd": 0xA7,
    ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF, "`": 0xC0,
    "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE,
}
VK.update({f"f{n}": 0x6F + n for n in range(1, 25)})
VK.update({c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"})
EXTENDED = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2C, 0x2D, 0x2E, 0x5B, 0x5D,
            0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB2, 0xB3, 0xA6, 0xA7}
MODS = ("ctrl", "shift", "alt", "win")


def _vk_inputs(vk, up=False):
    flags = (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0) | (KEYEVENTF_KEYUP if up else 0)
    return _key(vk=vk, flags=flags)


class Injector:
    """Translates protocol commands into SendInput calls (sub-pixel accurate)."""

    def __init__(self):
        self.rx = self.ry = 0.0      # fractional mouse remainder
        self.sx = self.sy = 0.0      # fractional wheel remainder
        self.held = set()            # buttons held (drag)
        self.cx = self.cy = 0        # tracked cursor position (absolute mode)
        self.vd = (0, 0, 1, 1)
        self.last_move = 0.0

    relative = False  # True: raw relative events (games). False: exact pixels, no Windows accel.

    def move(self, dx, dy):
        self.rx += dx
        self.ry += dy
        ix, iy = int(self.rx), int(self.ry)
        if not (ix or iy):
            return
        self.rx -= ix
        self.ry -= iy
        if self.relative:
            _send([_mouse(MOUSEEVENTF_MOVE, ix, iy)])
            return
        # SendInput is async, so GetCursorPos lags behind; track our own position and only
        # resync from the real cursor after a pause (the local mouse may have moved it).
        now = time.monotonic()
        if now - self.last_move > 0.15:
            p = wt.POINT()
            user32.GetCursorPos(ctypes.byref(p))
            self.cx, self.cy = p.x, p.y
            self.vd = [user32.GetSystemMetrics(i) for i in (76, 77, 78, 79)]  # virtual desktop
        self.last_move = now
        vx, vy, vw, vh = self.vd
        x = self.cx = min(max(self.cx + ix, vx), vx + vw - 1)
        y = self.cy = min(max(self.cy + iy, vy), vy + vh - 1)
        nx = ((2 * (x - vx) + 1) * 65536) // (2 * vw)   # map to pixel centre: no drift
        ny = ((2 * (y - vy) + 1) * 65536) // (2 * vh)
        _send([_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, nx, ny)])

    def scroll(self, dx, dy):
        """dx/dy in wheel units (120 = one notch). Positive dy = scroll down content."""
        self.sx += dx
        self.sy += dy
        out = []
        iy, ix = int(self.sy), int(self.sx)
        if iy:
            self.sy -= iy
            out.append(_mouse(MOUSEEVENTF_WHEEL, data=-iy))
        if ix:
            self.sx -= ix
            out.append(_mouse(MOUSEEVENTF_HWHEEL, data=ix))
        _send(out)

    def zoom(self, dz):
        vk = VK["ctrl"]
        _send([_vk_inputs(vk), _mouse(MOUSEEVENTF_WHEEL, data=int(dz)), _vk_inputs(vk, True)])

    def click(self, b, n=1):
        down, up, data = BUTTONS[b]
        seq = []
        for _ in range(n):
            seq += [_mouse(down, data=data), _mouse(up, data=data)]
        _send(seq)

    def button(self, b, pressed):
        down, up, data = BUTTONS[b]
        if pressed:
            self.held.add(b)
        else:
            self.held.discard(b)
        _send([_mouse(down if pressed else up, data=data)])

    def release_all(self):
        for b in list(self.held):
            self.button(b, False)

    # Some apps (notably Windows 11 Notepad) read modifier state asynchronously and scramble
    # bursts of input, so text is paced per character. ~60 chars/s, faster than thumb typing;
    # long text should use paste() instead.
    CHAR_PAUSE = 0.016

    def text_chunks(self, s):
        """Yield (inputs, pause_after) per character."""
        hkl = user32.GetKeyboardLayout(user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None))
        caps = user32.GetKeyState(0x14) & 1
        for ch in s:
            if ch in "\n\t":
                vk = 0x0D if ch == "\n" else 0x09
                yield [_vk_inputs(vk), _vk_inputs(vk, True)], self.CHAR_PAUSE
                continue
            r = user32.VkKeyScanExW(ch, hkl) if ord(ch) < 0x10000 else -1
            vk, state = r & 0xFF, (r >> 8) & 0xFF
            # Plain (unmodified) keys go as real keystrokes. Anything needing Shift/AltGr goes
            # as Unicode: synthesizing modifiers races with apps that read key state async.
            shift_needed = bool(state & 1) != bool(caps and ch.isalpha())
            dead = r != -1 and bool(user32.MapVirtualKeyExW(vk, 2, hkl) & 0x80000000)  # ' ` ~ ^ on intl layouts
            if r != -1 and vk != 0xFF and not (state & 6) and not shift_needed and not dead:
                yield [_vk_inputs(vk), _vk_inputs(vk, True)], self.CHAR_PAUSE
                continue
            data = ch.encode("utf-16-le")
            units = [int.from_bytes(data[k:k + 2], "little") for k in range(0, len(data), 2)]
            yield ([_key(scan=x, flags=KEYEVENTF_UNICODE) for x in units] +
                   [_key(scan=x, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP) for x in units]), self.CHAR_PAUSE

    def paste(self, s):
        """Put text on the clipboard and press Ctrl+V: instant for long text / dictation."""
        if not set_clipboard(s.replace("\n", "\r\n")):
            print("[!] clipboard unavailable; paste skipped (old clipboard NOT pasted)")
            return
        time.sleep(0.03)
        self.combo("ctrl+v")

    def text(self, s):
        for chunk, pause in self.text_chunks(s):
            _send(chunk)
            if pause:
                time.sleep(pause)

    async def text_async(self, s):
        for chunk, pause in self.text_chunks(s):
            _send(chunk)
            if pause:
                await asyncio.sleep(pause)

    def combo(self, spec):
        """'ctrl+shift+t', 'enter', 'alt+f4', 'volup' ..."""
        parts = [p for p in spec.lower().split("+") if p] or ["+"]
        if spec.endswith("++"):
            parts.append("=")  # 'ctrl++' -> ctrl and '=' key (zoom in)
        mods = [p for p in parts if p in MODS]
        keys = [p for p in parts if p not in MODS]
        if not keys and not mods or any(k not in VK for k in keys):
            return                          # unknown key: never tap a bare modifier (Win -> Start menu)
        vks = [VK[m] for m in mods] + [VK[k] for k in keys]
        seq = [_vk_inputs(v) for v in vks] + [_vk_inputs(v, True) for v in reversed(vks)]
        _send(seq)


INJ = Injector()


def _num(x):
    v = float(x)
    if not math.isfinite(v):
        raise ValueError("non-finite number")
    return max(-10000.0, min(10000.0, v))


async def handle(line: str):
    op, _, rest = line.partition(" ")
    if op == "m":
        a, b = rest.split()
        INJ.move(_num(a), _num(b))
    elif op == "s":
        a, b = rest.split()
        INJ.scroll(_num(a), _num(b))
    elif op == "z":
        INJ.zoom(_num(rest))
    elif op == "c":
        parts = rest.split()
        INJ.click(parts[0], max(1, min(3, int(parts[1]))) if len(parts) > 1 else 1)
    elif op == "d":
        INJ.button(rest, True)
    elif op == "u":
        INJ.button(rest, False)
    elif op == "t":
        await INJ.text_async(rest)
    elif op == "v":
        INJ.paste(rest.replace("\x1e", "\n"))   # client encodes newlines as RS (0x1E)
    elif op == "k":
        INJ.combo(rest)


# --------------------------------------------------------------------------- #
#  Network
# --------------------------------------------------------------------------- #
TOKEN_FILE = (DATA_DIR if FROZEN else HERE) / "token.txt"   # the .exe's own folder is temporary


def new_token():
    t = secrets.token_urlsafe(16)
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(t)
    return t


def load_token():
    if TOKEN_FILE.exists() and TOKEN_FILE.read_text().strip():
        return TOKEN_FILE.read_text().strip()
    return new_token()


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


TOKEN = ""
ADMIN_KEY = os.environ.get("RT_TEST_ADMIN_KEY") or secrets.token_urlsafe(18)   # per run, in memory only
STATE = {"lan": False, "port": 8765, "paused": False, "quit": False}
PHONES = {}                              # websocket -> {"id", "ip", "device", "since"}
ADMINS = set()
RESTART = None                           # asyncio.Event: rebind (LAN toggle) or quit
_ids = itertools.count(1)

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/manifest.json": ("manifest.json", "application/manifest+json"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/icon-192.png": ("icon-192.png", "image/png"),
    "/icon-512.png": ("icon-512.png", "image/png"),
    "/apple-touch-icon.png": ("apple-touch-icon.png", "image/png"),
    "/favicon.ico": ("icon.ico", "image/x-icon"),
}
LOCAL_ONLY = {"/app": ("desktop.html", "text/html; charset=utf-8")}

# Close codes the phone page understands
CLOSE_BAD_TOKEN, CLOSE_KICKED, CLOSE_NEW_TOKEN = 4003, 4001, 4002


def phone_url():
    host = lan_ip() if STATE["lan"] else "127.0.0.1"
    return f"http://{host}:{STATE['port']}/?t={TOKEN}"


def _is_loopback(connection):
    ra = connection.remote_address
    return bool(ra) and ra[0] in ("127.0.0.1", "::1")


def _host_ok(request):
    # Blocks DNS-rebinding: a web page on another origin can't reach the admin endpoints.
    return request.headers.get("Host", "") in (f"127.0.0.1:{STATE['port']}", f"localhost:{STATE['port']}")


def _query(query, key):
    return next((q[len(key) + 1:] for q in query.split("&") if q.startswith(key + "=")), "")


def _file_response(name, ctype, cache="no-cache"):
    body = (HERE / name).read_bytes()
    headers = Headers([("Content-Type", ctype), ("Content-Length", str(len(body))),
                       ("Cache-Control", cache), ("X-Content-Type-Options", "nosniff"),
                       ("Referrer-Policy", "no-referrer")])
    return Response(200, "OK", headers, body)


def process_request(connection, request):
    path, _, query = request.path.partition("?")
    if path == "/ws":
        return None                          # token checked after upgrade so the page can explain
    if path in ("/admin", "/qr") or path in LOCAL_ONLY:
        if not _is_loopback(connection) or not _host_ok(request):
            return connection.respond(http.HTTPStatus.FORBIDDEN, "only available on this PC\n")
        if path == "/admin":
            if not secrets.compare_digest(_query(query, "k"), ADMIN_KEY):
                return connection.respond(http.HTTPStatus.FORBIDDEN, "bad key\n")
            return None
        if path == "/qr":
            body = qr_page(phone_url()).encode("utf-8")
            headers = Headers([("Content-Type", "text/html; charset=utf-8"),
                               ("Content-Length", str(len(body))), ("Cache-Control", "no-store")])
            return Response(200, "OK", headers, body)
        return _file_response(*LOCAL_ONLY[path], cache="no-store")
    if path in STATIC:
        return _file_response(*STATIC[path])
    return connection.respond(http.HTTPStatus.NOT_FOUND, "not found\n")


def device_name(ua):
    """Short human label from a User-Agent string."""
    m = re.search(r"Android [\d.]+; ([^;)]+?)(?: Build/[^;)]*)?\)", ua)
    if m and m.group(1).strip() not in ("K", "wv"):
        return m.group(1).strip()
    for key, label in (("iPad", "iPad"), ("iPhone", "iPhone"), ("Android", "Android"),
                       ("Windows", "PC con Windows"), ("Mac OS", "Mac"), ("Linux", "Linux")):
        if key in ua:
            return label
    return "Navegador"


def snapshot():
    st = {"type": "state", "lan": STATE["lan"], "paused": STATE["paused"], "port": STATE["port"],
          "ip": lan_ip(), "url": None, "qr": None,
          "phones": [{"id": p["id"], "ip": p["ip"], "device": p["device"], "since": p["since"]}
                     for p in PHONES.values()]}
    if STATE["lan"]:
        st["url"] = phone_url()
        st["qr"] = qr_svg(st["url"])
    return st


async def broadcast_admin():
    if not ADMINS:
        return
    msg = json.dumps(snapshot())
    for a in list(ADMINS):
        try:
            await a.send(msg)
        except Exception:
            ADMINS.discard(a)


async def tell_phones(msg):
    for w in list(PHONES):
        try:
            await w.send(msg)
        except Exception:
            pass


async def admin(ws):
    global TOKEN
    ADMINS.add(ws)
    try:
        await ws.send(json.dumps(snapshot()))
        async for raw in ws:
            try:
                cmd = json.loads(raw)
                c = cmd.get("cmd")
            except Exception:
                continue
            if c == "lan":
                on = bool(cmd.get("on"))
                if on != STATE["lan"]:
                    STATE["lan"] = on
                    print(f"[admin] LAN {'ON' if on else 'OFF'}")
                    RESTART.set()             # rebinds; every socket (this one too) reconnects
            elif c == "pause":
                STATE["paused"] = bool(cmd.get("on"))
                INJ.release_all()
                await tell_phones("S " + ("paused" if STATE["paused"] else "live"))
            elif c == "kick":
                for w, p in list(PHONES.items()):
                    if p["id"] == cmd.get("id"):
                        await w.close(CLOSE_KICKED, "disconnected from the PC")
            elif c == "new_token":
                TOKEN = new_token()
                print("[admin] new token: old links no longer work")
                for w in list(PHONES):
                    await w.close(CLOSE_NEW_TOKEN, "link changed")
            elif c == "quit":
                STATE["quit"] = True
                RESTART.set()
            await broadcast_admin()
    except ConnectionClosed:
        pass
    finally:
        ADMINS.discard(ws)


async def phone(ws):
    _, _, query = ws.request.path.partition("?")
    if not secrets.compare_digest(_query(query, "t"), TOKEN):
        await ws.close(CLOSE_BAD_TOKEN, "bad token")
        return
    peer = ws.remote_address[0] if ws.remote_address else "?"
    PHONES[ws] = {"id": next(_ids), "ip": peer, "since": int(time.time()),
                  "device": device_name(ws.request.headers.get("User-Agent", ""))}
    print(f"[+] connected: {peer} ({PHONES[ws]['device']})")
    await broadcast_admin()
    try:
        if STATE["paused"]:
            await ws.send("S paused")
        async for msg in ws:
            if isinstance(msg, bytes):
                msg = msg.decode("utf-8", "replace")
            for line in msg.split("\n"):
                if not line:
                    continue
                if line[0] == "p":          # latency ping -> echo
                    await ws.send("P" + line[1:])
                    continue
                if STATE["paused"]:
                    continue
                try:
                    await handle(line)
                except Exception as e:     # never let one bad packet kill the session
                    print(f"[!] bad command {line!r}: {e}")
    except ConnectionClosed:
        pass                               # kicked, link changed, or network dropped
    finally:
        PHONES.pop(ws, None)
        INJ.release_all()
        print(f"[-] disconnected: {peer}")
        await broadcast_admin()


async def router(ws):
    if ws.request.path.partition("?")[0] == "/admin":
        await admin(ws)
    else:
        await phone(ws)


def qr_svg(url):
    try:
        import qrcode
        import qrcode.image.svg
        return qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10,
                           border=0).to_string(encoding="unicode")
    except Exception:
        return None


def qr_page(url):
    svg = qr_svg(url) or "<p>(instala el paquete 'qrcode': py -m pip install qrcode)</p>"
    return f"""<!doctype html><html lang="es"><meta charset="utf-8"><title>Remote Trackpad - QR</title>
<style>body{{margin:0;min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
background:#101114;color:#e7e8ea;font:16px system-ui,Segoe UI,sans-serif;text-align:center}}
.qr{{background:#fff;padding:20px;border-radius:14px}} .qr svg{{width:min(70vmin,420px);height:auto;display:block}}
code{{background:#1a1c20;padding:6px 10px;border-radius:8px;word-break:break-all}}</style>
<h2>Escanea con la cámara del teléfono</h2><div class="qr">{svg}</div>
<p>El teléfono debe estar en el mismo Wi-Fi que este PC.</p><p><code>{url}</code></p>
<p style="color:#8b8f97">Para apagar el trackpad, cierra la ventana del servidor (o Ctrl+C).</p></html>"""


def print_qr(url):
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.make(fit=True)
        qr.print_ascii(invert=True)
    except Exception:
        pass


# --------------------------------------------------------------------------- #
#  Desktop window (Chromium "app" mode: no tabs, no address bar)
# --------------------------------------------------------------------------- #
def find_chromium():
    env = os.environ
    for base in (env.get("PROGRAMFILES", ""), env.get("PROGRAMFILES(X86)", ""), env.get("LOCALAPPDATA", "")):
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe",
                    r"BraveSoftware\Brave-Browser\Application\brave.exe"):
            p = Path(base) / rel
            if base and p.exists():
                return str(p)
    return None


APPDATA_DIR = DATA_DIR
SESSION_FILE = APPDATA_DIR / "session.json"     # lets a second launch reopen the running window


def open_desktop_window(port, key):
    url = f"http://127.0.0.1:{port}/app?k={key}"
    exe = find_chromium()
    if not exe:
        webbrowser.open(url)                 # fallback: a normal tab; "Apagar" in the page quits
        return
    subprocess.Popen([exe, f"--app={url}", f"--user-data-dir={APPDATA_DIR / 'window'}",
                      "--window-size=460,820", "--no-first-run", "--no-default-browser-check",
                      "--disable-sync", "--disable-features=Translate"])


def reopen_existing_window(port):
    """True if an instance is already running here: just show its window again."""
    try:
        info = json.loads(SESSION_FILE.read_text())
        with socket.create_connection(("127.0.0.1", info["port"]), timeout=0.5):
            pass
    except Exception:
        return False
    if not focus_existing_window():
        open_desktop_window(info["port"], info["key"])
    return True


def focus_existing_window():
    """Bring the already-open control window to the front instead of opening a second one."""
    u = ctypes.windll.user32
    found = []
    buf = ctypes.create_unicode_buffer(256)
    cls = ctypes.create_unicode_buffer(64)

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        if u.IsWindowVisible(hwnd):
            u.GetWindowTextW(hwnd, buf, 256)
            u.GetClassNameW(hwnd, cls, 64)
            if buf.value.startswith("Remote Trackpad") and cls.value == "Chrome_WidgetWin_1":
                found.append(hwnd)
        return True
    u.EnumWindows(cb, 0)
    if not found:
        return False
    if u.IsIconic(found[0]):
        u.ShowWindow(found[0], 9)            # SW_RESTORE
    u.SetForegroundWindow(found[0])
    return True


async def window_watchdog():
    """Desktop mode: stop when the control window is closed (its socket gone for a few seconds),
    or if no window ever connected (so no server is left running unseen)."""
    t0, seen, gone = time.monotonic(), False, None
    while not STATE["quit"]:
        await asyncio.sleep(1)
        now = time.monotonic()
        if ADMINS:
            seen, gone = True, None
            continue
        gone = gone or now
        if (seen and now - gone > 6) or (not seen and now - t0 > 90):
            print("[app] window closed: stopping")
            STATE["quit"] = True
            RESTART.set()


def alert(text):
    ctypes.windll.user32.MessageBoxW(None, text, "Remote Trackpad", 0x30)


async def main():
    global TOKEN, RESTART
    ap = argparse.ArgumentParser(description="Remote Trackpad server")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--app", action="store_true",
                    help="open the desktop control window (starts local-only; enable Wi-Fi there)")
    ap.add_argument("--lan", action="store_true",
                    help="listen on all interfaces so phones on your Wi-Fi can connect "
                         "(asks for confirmation). Default: 127.0.0.1 only")
    ap.add_argument("--yes", action="store_true", help="skip the --lan confirmation prompt")
    ap.add_argument("--no-browser", action="store_true",
                    help="don't open the QR page in the browser when starting with --lan")
    ap.add_argument("--relative", action="store_true",
                    help="send raw relative mouse moves (for games; Windows pointer accel applies)")
    ap.add_argument("--new-token", action="store_true",
                    help="generate a new access token and exit (old links stop working)")
    args = ap.parse_args(sys.argv[1:] or (["--app"] if FROZEN else []))   # double-clicked .exe = window

    if args.new_token:
        new_token()
        print("New token written to token.txt. Old links/bookmarks no longer work.")
        return

    if args.lan and not args.yes:
        if not sys.stdin or not sys.stdin.isatty():
            print("--lan needs confirmation: run it in a console, or add --yes.")
            return
        try:
            ans = input(f"This lets any device on your network that has the token control "
                        f"this PC's mouse and keyboard (port {args.port}). Continue? [y/N] ")
        except EOFError:
            ans = ""
        if ans.strip().lower() not in ("y", "yes", "s", "si", "sí"):
            print("Cancelled.")
            return

    if args.app:
        APPDATA_DIR.mkdir(parents=True, exist_ok=True)
        if reopen_existing_window(args.port):
            return
        log = open(APPDATA_DIR / "app.log", "w", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = log         # no console in desktop mode; the token is never printed

    TOKEN = load_token()
    Injector.relative = args.relative
    STATE.update(lan=args.lan, port=args.port)
    RESTART = asyncio.Event()
    tty = bool(sys.stdout and sys.stdout.isatty())
    first = True
    watchdog = asyncio.create_task(window_watchdog()) if args.app else None
    while not STATE["quit"]:
        host = "0.0.0.0" if STATE["lan"] else "127.0.0.1"
        RESTART.clear()
        try:
            srv = await serve(router, host, args.port, process_request=process_request,
                              compression=None, max_size=1 << 20, ping_interval=10, ping_timeout=10)
        except OSError as e:
            msg = f"El puerto {args.port} ya está en uso por otro programa. ({e.strerror})"
            print(msg)
            if args.app:
                alert(msg)
            break
        async with srv:
            shown = phone_url() if tty else phone_url().replace(TOKEN, "<see token.txt>")
            print("=" * 60)
            print(f" Remote Trackpad listening on {host}:{args.port}"
                  + (" (your Wi-Fi)" if STATE["lan"] else " (this PC only)"))
            print(f"   {shown}")
            print("=" * 60)
            if first:
                first = False
                if args.app:
                    SESSION_FILE.write_text(json.dumps({"port": args.port, "key": ADMIN_KEY}))
                    open_desktop_window(args.port, ADMIN_KEY)
                elif args.lan:
                    if tty:
                        print_qr(phone_url())
                    if not args.no_browser:
                        webbrowser.open(f"http://127.0.0.1:{args.port}/qr")
                print("Ctrl+C to stop.")
            await RESTART.wait()
        INJ.release_all()
    if watchdog:
        watchdog.cancel()
        SESSION_FILE.unlink(missing_ok=True)
    print("Stopped.")


if __name__ == "__main__":
    ctypes.windll.winmm.timeBeginPeriod(1)   # 1 ms timer resolution for accurate pacing
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception as e:
        if "--app" in sys.argv or (FROZEN and len(sys.argv) == 1):   # no console to show it in: tell the user
            import traceback
            traceback.print_exc()
            alert(f"Remote Trackpad se cerró por un error:\n{e}\n\nDetalles en {APPDATA_DIR / 'app.log'}")
        raise

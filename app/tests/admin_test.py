"""Protocol test against a LOOPBACK server (start it with: py server.py --port 8799).
Sends NO mouse/keyboard input: phones only connect, get paused and kicked."""
import asyncio, json, os, re, sys, urllib.request
from pathlib import Path
from websockets.asyncio.client import connect
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8799
# Padly.exe keeps its own token: RT_TEST_TOKEN_FILE=%LOCALAPPDATA%\\Padly\\token.txt
TOKEN = Path(os.environ.get("RT_TEST_TOKEN_FILE") or Path(__file__).resolve().parent.parent / "token.txt").read_text().strip()
fails = 0
def check(name, cond):
    global fails; fails += not cond; print(("PASS " if cond else "FAIL ") + name)

def http(path, host=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}")
    if host: req.add_header("Host", host)
    try: return urllib.request.urlopen(req, timeout=3).status
    except urllib.error.HTTPError as e: return e.code

async def main():
    check("/ served", http("/") == 200)
    check("/icon.svg served", http("/icon.svg") == 200)
    check("/app served on loopback", http("/app") == 200)
    check("/app refused with foreign Host (DNS rebinding)", http("/app", "evil.example:8799") == 403)
    check("/admin without key refused", http("/admin") == 403)
    key = sys.argv[2]
    ua = {"User-Agent": "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/131 Mobile"}
    async with connect(f"ws://127.0.0.1:{PORT}/admin?k={key}") as adm:
        st = json.loads(await adm.recv())
        check("admin gets state", st["type"] == "state" and st["lan"] is False and st["phones"] == [])
        bad = await connect(f"ws://127.0.0.1:{PORT}/ws?t=nope")
        try: await bad.recv()
        except Exception: pass
        check("bad token closes with 4003", bad.close_code == 4003)
        ph = await connect(f"ws://127.0.0.1:{PORT}/ws?t={TOKEN}", additional_headers=ua)
        st = json.loads(await adm.recv())
        check("phone listed with device name", len(st["phones"]) == 1 and st["phones"][0]["device"] == "Pixel 8")
        await adm.send(json.dumps({"cmd": "pause", "on": True}))
        check("phone told paused", await asyncio.wait_for(ph.recv(), 2) == "S paused")
        st = json.loads(await adm.recv()); check("state paused", st["paused"] is True)
        await ph.send("p123.0")
        check("ping still answered while paused", await asyncio.wait_for(ph.recv(), 2) == "P123.0")
        await adm.send(json.dumps({"cmd": "pause", "on": False}))
        check("phone told live", await asyncio.wait_for(ph.recv(), 2) == "S live")
        await adm.recv()
        await adm.send(json.dumps({"cmd": "kick", "id": st["phones"][0]["id"]}))
        try: await asyncio.wait_for(ph.recv(), 2)
        except Exception: pass
        check("kick closes with 4001", ph.close_code == 4001)
        for _ in range(3):
            st = json.loads(await asyncio.wait_for(adm.recv(), 2))
            if not st["phones"]: break
        check("phone removed from list", st["phones"] == [])
    print("FAILED" if fails else "ALL PASSED")
asyncio.run(main())

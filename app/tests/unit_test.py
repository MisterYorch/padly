"""Pure unit tests: SendInput is replaced by a recorder, so NO real input is sent."""
import asyncio, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server

sent = []
server._send = lambda inputs: sent.append(list(inputs))
server.time.sleep = lambda s: None
async def _nosleep(s): pass
server.asyncio.sleep = _nosleep

def run(line):
    sent.clear(); asyncio.run(server.handle(line)); return sum(len(x) for x in sent)

fails = 0
def check(name, cond):
    global fails; fails += not cond; print(("PASS " if cond else "FAIL ") + name)

check("ctrl+c sends 4 events", run("k ctrl+c") == 4)
check("unknown key with mod sends nothing", run("k win+\u00f1") == 0)
check("bare 'ctrl+' does not tap win/alt", run("k alt+?") == 0)
check("win alone still works (Start button)", run("k win") == 2)
check("click count clamped to 3", run("c l 99999") == 6)
for bad in ("m nan 0", "m inf 1", "s 0 -inf"):
    try: asyncio.run(server.handle(bad)); check(f"rejects {bad!r}", False)
    except ValueError: check(f"rejects {bad!r}", True)
server.INJ.relative = True
check("relative move ok", run("m 3.5 2") == 1)
check("huge move clamped, no crash", run("m 1e300 0") == 1)
check("text a,B,enye,emoji = 4 chunks", (sent.clear(), asyncio.run(server.INJ.text_async("aB\u00f1\U0001F600")), len(sent))[2] == 4)
print("FAILED" if fails else "ALL PASSED")

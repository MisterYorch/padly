"""Safe keyboard-injection test for Remote Trackpad.

WARNING: this test takes over the keyboard for a few seconds. Do not touch the PC while it runs.

Safety rules:
  * Types only into its OWN Tk window (never Notepad or other apps).
  * Checks the foreground window before EVERY keystroke chunk; if focus is not its
    own window it aborts immediately without typing anything more.
  * Fixed number of attempts (default 1, max 3). No loops, no retries.
  * Closes only its own window. Never runs taskkill. Starts no server.

Run:  py tests\\kb_test.py --i-understand [--attempts N]
"""
import argparse
import ctypes
import sys
import threading
import time
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server  # noqa: E402  (only the Injector is used; no network)

u32 = ctypes.windll.user32
# Every injected test text starts with this label so that, if it ever lands in the wrong
# window, it is obvious who typed it and why.
LABEL = "[Claude - prueba automatica de remote-trackpad, no es una intrusion] "
TEXT = LABEL + "Hola ñandú ¿qué tal? @#{}|~ ABC \U0001F600! € The Quick Fox."


def run_attempt(n):
    result = {"status": "?", "got": ""}
    root = tk.Tk()
    root.title(f"CLAUDE - prueba de teclado remote-trackpad #{n} (no tocar el PC)")
    root.attributes("-topmost", True)
    tk.Label(root, text="Esta ventana la abrio Claude para probar remote-trackpad.\n"
                        "Se escribira texto aqui durante unos segundos. No toques el PC.",
             fg="white", bg="#b91c1c", font=("Segoe UI", 11, "bold"), padx=10, pady=8).pack(fill="x")
    box = tk.Text(root, width=80, height=4)
    box.pack()

    def worker():
        time.sleep(0.8)
        root.after(0, lambda: (root.focus_force(), box.focus_set()))
        time.sleep(0.5)
        own = int(root.wm_frame(), 16)
        inj = server.Injector()
        for chunk, pause in inj.text_chunks(TEXT):
            if u32.GetForegroundWindow() != own:
                result["status"] = "ABORTED (focus is not the test window; nothing more typed)"
                break
            server._send(chunk)
            time.sleep(pause)
        else:
            time.sleep(0.5)
            result["status"] = "typed"
        root.after(0, finish)

    def finish():
        result["got"] = box.get("1.0", "end-1c")
        root.destroy()

    threading.Thread(target=worker, daemon=True).start()
    root.mainloop()
    if result["status"] == "typed":
        result["status"] = "OK" if result["got"] == TEXT else "MISMATCH"
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--i-understand", action="store_true",
                    help="confirm you know this test takes the keyboard for a few seconds")
    ap.add_argument("--attempts", type=int, default=1, choices=(1, 2, 3))
    a = ap.parse_args()
    if not a.i_understand:
        print(__doc__)
        return 2
    print("CLAUDE: prueba de teclado remote-trackpad. Toma el teclado unos segundos; no toques el PC.")
    ctypes.windll.winmm.timeBeginPeriod(1)
    passed = 0
    for n in range(1, a.attempts + 1):
        r = run_attempt(n)
        print(f"attempt {n}: {r['status']}" + ("" if r["status"] == "OK" else f"  got={r['got']!r}"))
        passed += r["status"] == "OK"
        if r["status"].startswith("ABORTED"):
            break
    print(f"{passed}/{a.attempts} passed")
    return 0 if passed == a.attempts else 1


if __name__ == "__main__":
    sys.exit(main())

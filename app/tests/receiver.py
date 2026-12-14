"""Labeled target window for phone-to-PC typing demos. Shows what arrives, then closes itself.

Usage: py tests\\receiver.py SECONDS OUTFILE
Writes the received text and whether the window kept focus to OUTFILE.
"""
import ctypes
import sys
import tkinter as tk

secs, out = float(sys.argv[1]), sys.argv[2]
u32 = ctypes.windll.user32
root = tk.Tk()
root.title("CLAUDE - prueba remote-trackpad (texto enviado desde el 'telefono')")
root.attributes("-topmost", True)
tk.Label(root, text="Ventana abierta por Claude para probar remote-trackpad.\n"
                    "Aqui llega lo que se escribe en el telefono. Se cierra sola.",
         fg="white", bg="#b91c1c", font=("Segoe UI", 11, "bold"), padx=10, pady=8).pack(fill="x")
box = tk.Text(root, width=80, height=5, font=("Segoe UI", 12))
box.pack()
focus_lost = []


def grab():
    root.focus_force()
    box.focus_set()


def watch():
    if u32.GetForegroundWindow() != int(root.wm_frame(), 16):
        focus_lost.append(1)
        grab()
    root.after(100, watch)


def finish():
    with open(out, "w", encoding="utf-8") as f:
        f.write(box.get("1.0", "end-1c") + "\n---\nfocus_lost_ticks=%d\n" % len(focus_lost))
    root.destroy()


root.after(300, grab)
root.after(1200, watch)
root.after(int(secs * 1000), finish)
root.mainloop()

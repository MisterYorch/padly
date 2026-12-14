"""Build the single-file Windows program: dist/RemoteTrackpad.exe

  py -m pip install -r requirements.txt pyinstaller
  py tools/build_exe.py

Everything the app needs (pages, icons, Python, websockets, qrcode) goes inside the .exe.
"""
import subprocess, sys
from pathlib import Path

VERSION = "1.0.0"
ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
BUILD = ROOT / "build"
DATA = ["index.html", "desktop.html", "manifest.json", "icon.svg", "icon-192.png", "icon-512.png",
        "apple-touch-icon.png", "icon.ico"]

v = tuple(int(x) for x in VERSION.split(".")) + (0,)
BUILD.mkdir(exist_ok=True)
vfile = BUILD / "version.txt"
vfile.write_text(f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={v}, prodvers={v}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[StringFileInfo([StringTable('040904B0', [
    StringStruct('CompanyName', 'Jorge Stalin Ortega'),
    StringStruct('FileDescription', 'Remote Trackpad'),
    StringStruct('FileVersion', '{VERSION}'),
    StringStruct('InternalName', 'RemoteTrackpad'),
    StringStruct('LegalCopyright', 'MIT License'),
    StringStruct('OriginalFilename', 'RemoteTrackpad.exe'),
    StringStruct('ProductName', 'Remote Trackpad'),
    StringStruct('ProductVersion', '{VERSION}')])]),
  VarFileInfo([VarStruct('Translation', [1033, 1200])])])
""", encoding="utf-8")

cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
       "--name", "RemoteTrackpad", "--icon", str(APP / "icon.ico"), "--version-file", str(vfile),
       "--distpath", str(ROOT / "dist"), "--workpath", str(BUILD / "work"), "--specpath", str(BUILD),
       "--collect-submodules", "websockets", "--hidden-import", "qrcode.image.svg",
       # the app only makes SVG QR codes: keep big optional libraries out of the download
       "--exclude-module", "tkinter", "--exclude-module", "PIL", "--exclude-module", "numpy",
       "--exclude-module", "qrcode.image.pil"]
for name in DATA:
    cmd += ["--add-data", f"{APP / name};."]
cmd.append(str(APP / "server.py"))
subprocess.run(cmd, check=True)
exe = ROOT / "dist" / "RemoteTrackpad.exe"
print(f"\nListo: {exe}  ({exe.stat().st_size / 1e6:.1f} MB)")

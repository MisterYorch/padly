"""Build every icon file from app/icon.svg: PNGs for the phone page and the multi-size .ico for the .exe."""
import tempfile
from pathlib import Path
from PIL import Image
import shot

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"
svg = (APP / "icon.svg").read_text(encoding="utf-8")
tmp = Path(tempfile.mkdtemp(prefix="rticons_"))


def page(size, pad=0, bg="transparent"):
    p = tmp / f"i{size}_{pad}.html"
    p.write_text(f"<html><body style='margin:0;background:{bg}'><div style='width:{size}px;height:{size}px;"
                 f"padding:{pad}px;box-sizing:border-box'>{svg}</div></body></html>", encoding="utf-8")
    return p


jobs = [
    (page(512), tmp / "512.png", 512, 512, 1, True, ""),
    (page(192), APP / "icon-192.png", 192, 192, 1, True, ""),
    (page(512), APP / "icon-512.png", 512, 512, 1, True, ""),
    # iOS rounds the corners itself and dislikes transparency: full-bleed square on the brand colour
    (page(180, 0, "#f6b44f"), APP / "apple-touch-icon.png", 180, 180, 1, False, ""),
]
for s in (16, 20, 24, 32, 40, 48, 64, 128, 256):
    jobs.append((page(s), tmp / f"ico{s}.png", s, s, 1, True, ""))
shot.run(jobs)

frames = [Image.open(tmp / f"ico{s}.png").convert("RGBA") for s in (256, 128, 64, 48, 40, 32, 24, 20, 16)]
frames[0].save(APP / "icon.ico", format="ICO", sizes=[f.size for f in frames], append_images=frames[1:])
print("icon.ico ok")

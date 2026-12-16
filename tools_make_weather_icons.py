"""Gera os PNGs dos icones de clima a partir do Meteocons (MIT, Bas Milius).
Rodar so no desenvolvimento (precisa de resvg-py e do pacote npm @meteocons/svg-static extraido).
Tambem gera o estilo "lucide" (Lucide, ISC) a partir do pacote npm lucide-static extraido.
Uso: python tools_make_weather_icons.py <package do meteocons> [<package do lucide-static>]"""
import io, os, shutil, sys
import resvg_py
from PIL import Image

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "weather_icons")
NAMES = ["clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "cloudy", "fog",
         "drizzle", "rain", "snow", "thunderstorms-rain"]
STYLES = {"fill": "fill", "line": "line", "monochrome": "monochrome"}
R = 384
ims = {}
for st, folder in STYLES.items():
    for n in NAMES:
        png = bytes(resvg_py.svg_to_bytes(svg_path=os.path.join(SRC, folder, n + ".svg"), width=R, height=R))
        ims[(st, n)] = Image.open(io.BytesIO(png)).convert("RGBA")
# recorte comum (mesma escala pra todos os icones), quadrado e centrado
boxes = [im.getbbox() for im in ims.values() if im.getbbox()]
l, t = min(b[0] for b in boxes), min(b[1] for b in boxes)
r, b = max(b[2] for b in boxes), max(b[3] for b in boxes)
side = max(r - l, b - t) + 4
cx, cy = (l + r) / 2, (t + b) / 2
box = (int(cx - side / 2), int(cy - side / 2), int(cx - side / 2) + side, int(cy - side / 2) + side)
os.makedirs(OUT, exist_ok=True)
for (st, n), im in ims.items():
    os.makedirs(os.path.join(OUT, st), exist_ok=True)
    im.crop(box).save(os.path.join(OUT, st, n + ".png"), optimize=True)
shutil.copy(os.path.join(SRC, "LICENSE"), os.path.join(OUT, "LICENSE-meteocons.txt"))
print("ok", box, side)


# ---- Lucide (ISC): so contorno; desenhado em branco e tingido na cor do widget pelo renderer ----
if len(sys.argv) > 2:
    LSRC = sys.argv[2]
    LUC = {"clear-day": "sun", "clear-night": "moon", "partly-cloudy-day": "cloud-sun", "partly-cloudy-night": "cloud-moon",
           "cloudy": "cloudy", "fog": "cloud-fog", "drizzle": "cloud-drizzle", "rain": "cloud-rain", "snow": "cloud-snow",
           "thunderstorms-rain": "cloud-lightning"}
    lims = {}
    for ours, theirs in LUC.items():
        svg = open(os.path.join(LSRC, "icons", theirs + ".svg"), encoding="utf-8").read().replace("currentColor", "#ffffff")
        png = bytes(resvg_py.svg_to_bytes(svg_string=svg, width=R, height=R))
        lims[ours] = Image.open(io.BytesIO(png)).convert("RGBA")
    bx = [im.getbbox() for im in lims.values()]
    l, t, r, b = min(q[0] for q in bx), min(q[1] for q in bx), max(q[2] for q in bx), max(q[3] for q in bx)
    side = max(r - l, b - t) + 4
    cx, cy = (l + r) / 2, (t + b) / 2
    box = (int(cx - side / 2), int(cy - side / 2), int(cx - side / 2) + side, int(cy - side / 2) + side)
    os.makedirs(os.path.join(OUT, "lucide"), exist_ok=True)
    for ours, im in lims.items():
        im.crop(box).save(os.path.join(OUT, "lucide", ours + ".png"), optimize=True)
    shutil.copy(os.path.join(LSRC, "LICENSE"), os.path.join(OUT, "LICENSE-lucide.txt"))
    print("lucide ok", box)

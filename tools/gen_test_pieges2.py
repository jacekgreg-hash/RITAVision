"""Génère 5 images pièges n°2 (ambiguïtés différentes du premier lot)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'data' / 'test_pieges2'
OUT.mkdir(parents=True, exist_ok=True)

CASES = [
    ("lunettes_vue.jpg", (245, 245, 240), "rect", (60, 60, 70), "# LUNETTES\nLunettes de vue correctrices", "lunettes de vue -> 9004 (piège vs 9003 solaires)"),
    ("sac_dos.jpg", (240, 240, 235), "rect", (90, 70, 50), "# SAC A DOS\nSac à dos randonnée 30L", "sac à dos -> 4202 92 (piège vs 4202 11 sac à main)"),
    ("trottinette.jpg", (235, 240, 245), "rect", (50, 50, 60), "# TROTTINETTE\nTrottinette pliante", "trottinette -> 8711 00 (piège vs vélo 8712)"),
    ("visseuse.jpg", (245, 240, 235), "rect", (200, 140, 40), "# VISSEUSE\nVisseuse-perceuse sans fil 18V", "visseuse -> 8467 21/29 (piège vs perceuse 8467 11)"),
    ("lunettes_soleil.jpg", (250, 245, 230), "rect", (30, 30, 35), "# LUNETTES\nLunettes de soleil Ray-Ban Aviator", "lunettes de soleil -> 9003 19 (piège vs 9004 vue)"),
]

try:
    font = ImageFont.truetype("arial.ttf", 28)
    font_big = ImageFont.truetype("arial.ttf", 34)
except Exception:
    font = ImageFont.load_default(); font_big = font

for name, bg, forme, fg, texte, attendu in CASES:
    img = Image.new("RGB", (512, 512), bg)
    d = ImageDraw.Draw(img)
    cx, cy = 256, 250
    if forme == "rect":
        d.rounded_rectangle([cx-110, cy-80, cx+110, cy+80], radius=20, fill=fg)
    for i, line in enumerate(texte.split("\n")):
        w = d.textlength(line, font=font_big if i == 0 else font)
        d.text(((512 - w) / 2, 40 + i * 46), line,
               fill=(20, 20, 20) if sum(bg) > 400 else (240, 240, 240),
               font=font_big if i == 0 else font)
    img.save(OUT / name, quality=92)
    print(f"{name}: {attendu}")
print(f"\n{len(CASES)} images dans {OUT}")

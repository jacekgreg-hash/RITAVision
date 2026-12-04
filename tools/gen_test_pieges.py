"""Génère 10 images pièges synthétiques (512x512, forme + texte) pour stress-tester
l'identification et le classement tarifaire sur les ambiguïtés connues."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / 'data' / 'test_pieges'
OUT.mkdir(parents=True, exist_ok=True)

# (nom, fond, forme, couleur forme, texte, attendu expert)
CASES = [
    ("casque_antibruit.jpg", (240, 240, 235), "arc", (30, 60, 120), "# CASQUE\nAnti-bruit 3M", "casque de protection -> 6506 (piège vs 8518)"),
    ("casque_musique.jpg", (20, 20, 25), "arc", (200, 60, 60), "# CASQUE\nSony WH-1000", "casque audio -> 8518"),
    ("ballon_baudruche.jpg", (250, 250, 245), "cercle", (230, 180, 40), "BALLON\nBallon de baudruche", "ballon jouet -> 9506 (piège vs 8801)"),
    ("ballon_montgolfiere.jpg", (200, 220, 245), "cercle", (180, 80, 60), "MONTGOLFIERE\nBallon dirigeable", "aérostat -> 8801"),
    ("montre_meca.jpg", (245, 245, 240), "cercle", (120, 120, 130), "# MONTRE\nSeiko 5 mécanique", "montre mécanique -> 9101"),
    ("montre_smart.jpg", (30, 30, 35), "rect", (90, 160, 230), "# MONTRE\nApple Watch connectée", "montre connectée -> 9102"),
    ("raquette_tennis.jpg", (240, 245, 240), "ovale", (60, 140, 60), "RAQUETTE\nTennis Wilson Pro Staff", "tennis -> 9506 61 (piège vs 9506 11)"),
    ("raquette_pingpong.jpg", (245, 240, 240), "cercle", (200, 60, 60), "RAQUETTE\nTennis de table", "ping-pong -> 9506 11"),
    ("enceinte_bt.jpg", (25, 25, 30), "rect", (80, 80, 90), "# ENCEINTE\nJBL Flip 6 bluetooth", "enceinte -> 8518 22/30 (piège vs casque 8518 10)"),
    ("smartphone.jpg", (240, 240, 245), "rect", (40, 40, 50), "# SMARTPHONE\niPhone 15", "téléphone -> 8517 13"),
]

try:
    font = ImageFont.truetype("arial.ttf", 28)
    font_big = ImageFont.truetype("arial.ttf", 34)
except Exception:
    font = ImageFont.load_default()
    font_big = font

for name, bg, forme, fg, texte, attendu in CASES:
    img = Image.new("RGB", (512, 512), bg)
    d = ImageDraw.Draw(img)
    cx, cy = 256, 230
    if forme == "cercle":
        d.ellipse([cx-110, cy-110, cx+110, cy+110], fill=fg)
    elif forme == "rect":
        d.rounded_rectangle([cx-90, cy-130, cx+90, cy+130], radius=25, fill=fg)
    else:  # arc de casque
        d.arc([cx-120, cy-140, cx+120, cy+140], start=180, end=360, fill=fg, width=28)
        d.rectangle([cx-135, cy-20, cx-95, cy+120], fill=fg)
        d.rectangle([cx+95, cy-20, cx+135, cy+120], fill=fg)
    # texte en haut
    for i, line in enumerate(texte.split("\n")):
        w = d.textlength(line, font=font_big if i == 0 else font)
        d.text(((512 - w) / 2, 30 + i * 44), line, fill=(20, 20, 20) if sum(bg) > 400 else (240, 240, 240),
               font=font_big if i == 0 else font)
    img.save(OUT / name, quality=92)
    print(f"{name}: {attendu}")

print(f"\n{len(CASES)} images générées dans {OUT}")

"""Draws the town plan from the data written by Program.cs. Needs numpy and pillow."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
S = 1400
h = np.fromfile(f"{src}/height.f32", "<f4").reshape(1025, 1025)[::-1]
gy, gx = np.gradient(h, 1400 / 1024)
light = np.clip(0.72 + (gx * 0.5 + gy * 0.6), 0.35, 1.25)[..., None]
t = np.clip(h / 95, 0, 1)[..., None]
rgb = np.array([54, 60, 78]) * (1 - t) + np.array([176, 150, 160]) * t
img = Image.fromarray(np.clip(rgb * light, 0, 255).astype("uint8")).resize((S, S), Image.LANCZOS)
d = ImageDraw.Draw(img, "RGBA")
P = lambda x, z: (float(x) + 700, 700 - float(z))
rows = [l.strip().split("|") for l in open(f"{src}/plan.txt")]
font = ImageFont.load_default(19)
small = ImageFont.load_default(13)
d.rectangle([P(-190, 700), P(470, 655)], fill=(58, 110, 140, 255))
d.line([P(*r[1:3]) for r in rows if r[0] == "W"], fill=(70, 130, 160, 255), width=15, joint="curve")
for r in rows:
    if r[0] == "R": d.line([P(r[1], r[2]), P(r[3], r[4])], fill=(214, 196, 168, 255), width=8)
for r in rows:
    if r[0] == "G": d.line([P(r[1], r[2]), P(r[3], r[4])], fill=(120, 78, 52, 255), width=9)
col = {"Building": (60, 48, 56), "Landmark": (188, 84, 60), "Tree": (246, 176, 196), "Lamp": (255, 224, 130), "Low": (110, 104, 100)}
for r in rows:
    if r[0] != "B": continue
    x, z, sx, sz = map(float, r[2:6])
    if r[1] in ("Tree", "Lamp"): sx = sz = 6 if r[1] == "Tree" else 3
    d.rectangle([P(x - sx / 2, z + sz / 2), P(x + sx / 2, z - sz / 2)], fill=col[r[1]])
for r in rows:
    if r[0] == "E":
        x, y = P(r[2], r[3]); c = (255, 255, 255) if r[4] == "Main" else (150, 235, 200)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=c, outline=(20, 20, 30))
for r in rows:
    if r[0] == "D":
        x, z, sx, sz = map(float, r[3:7])
        d.rectangle([P(x - sx / 2, z + sz / 2), P(x + sx / 2, z - sz / 2)], outline=(255, 210, 160) if r[7] == "1" else (170, 180, 255), width=2)
        px, py = P(x - sx / 2, z + sz / 2)
        d.text((px + 2, py - 24), f"{r[1]} {r[2]}", font=font, fill="white", stroke_width=3, stroke_fill=(20, 20, 30))
d.rectangle([14, 1290, 520, 1386], fill=(20, 20, 30, 215))
d.text((26, 1298), "HOLLOWMERE  1400 x 1400 m, north up", font=font, fill="white")
d.text((26, 1328), "Orange outline: Part 1 district.  Blue outline: Part 2 district.", font=small, fill="white")
d.text((26, 1346), "White dot: main beat.  Green dot: side event.  Red: landmark.", font=small, fill="white")
d.text((26, 1364), "Pink: cherry tree.  Yellow: street lamp.  Brown: bridge.", font=small, fill="white")
img.save(out)

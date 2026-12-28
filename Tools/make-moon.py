#!/usr/bin/env python3
"""Paints the moon both skies use: Assets/_Project/Resources/Sky/Moon.png. Needs numpy, scipy and Pillow."""
import pathlib
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

N, r = 1024, np.random.default_rng(22)
noise = lambda cells: zoom(r.random((cells + 3, cells + 3)), (N + 4) / (cells + 3) * 1.0, order=3)[:N, :N]
y, x = np.mgrid[-1:1:N * 1j, -1:1:N * 1j]
d = np.hypot(x, y); z = np.sqrt(np.clip(1 - d * d, 0, 1))
rough = sum(noise(c) / 2 ** i for i, c in enumerate((6, 12, 24, 48, 96, 180))) / 2
seas = np.zeros((N, N))  # the dark plains, in roughly their real places
for sx, sy, s in ((-.42, -.38, .3), (.12, -.42, .2), (.36, -.2, .2), (.5, .02, .17), (.28, .12, .16), (-.55, .05, .33), (-.28, .4, .2), (-.6, .38, .13), (.68, -.3, .09)):
    seas = np.maximum(seas, np.clip(1.25 - np.hypot(x - sx, y - sy) / s + (rough - .5) * 4, 0, 1))
m = .82 - .42 * gaussian_filter(seas, 5) + (rough - .5) * .42
for _ in range(520):
    a, q = r.uniform(0, 2 * np.pi), np.sqrt(r.random()) * .97
    cx, cy, s = q * np.cos(a), q * np.sin(a), .006 + .05 * r.random() ** 6
    e = np.hypot((x - cx), (y - cy)) / s / max(.35, np.sqrt(1 - q * q)) ** .3
    m += .028 * np.exp(-((e - 1) * 4) ** 2) * (1 + .8 * ((x - cx) / s).clip(-1, 1)) - .035 * np.exp(-(e * 1.3) ** 4)
for cx, cy, s in ((-.12, .72, .05), (-.33, -.12, .032), (-.62, -.1, .022)):  # bright young craters with rays
    a = np.arctan2(y - cy, x - cx); e = np.hypot(x - cx, y - cy)
    rays = np.clip(np.sin(a * 9 + 3 * np.sin(a * 4)) * .5 + .5, 0, 1) ** 3
    m += .13 * (rays * .6 + .4) * (.6 + .8 * rough) * np.exp(-e / (s * 5)) + .12 * np.exp(-(e / s) ** 2)
m = np.clip(m, .12, 1) * (.72 + .28 * z ** .5)          # a full moon barely darkens at the edge
m *= np.clip((1 - d) * N / 5, 0, 1)
out = pathlib.Path(__file__).resolve().parent.parent / "Assets/_Project/Resources/Sky/Moon.png"
out.parent.mkdir(parents=True, exist_ok=True)
Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")).resize((512, 512), Image.LANCZOS).convert("RGB").save(out)

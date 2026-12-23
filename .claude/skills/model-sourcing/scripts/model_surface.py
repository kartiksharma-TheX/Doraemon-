"""Tiling PBR surfaces for model_kit.py's realistic finish, computed with the standard library.

A surface is a height field, a tint and a roughness over one tile; from them come the three
glTF maps: base colour (a light, neutral picture that the material's colour multiplies), normal
(OpenGL, Y up) and occlusion-roughness-metallic. The same name, size and seed give the same bytes.
The grain of wood, bark, hair and brushed metal runs along V. Not a command.
"""

from __future__ import annotations

import math
import random
import re
import struct
import zlib
from pathlib import Path

from make_model import InputError

# surface: (metres one tile covers, metallic, bump strength in metres)
SURFACES = {
    "skin": (0.06, 0, 0.0001), "cloth": (0.05, 0, 0.00025), "leather": (0.20, 0, 0.0008),
    "wood": (0.60, 0, 0.0022), "bark": (0.70, 0, 0.022), "metal": (0.40, 1, 0.0004),
    "paint": (0.90, 0, 0.0006), "rust": (0.60, 0, 0.0025), "stone": (1.00, 0, 0.012),
    "blocks": (1.40, 0, 0.030),
    "brick": (0.96, 0, 0.012), "plaster": (1.50, 0, 0.004), "ground": (1.20, 0, 0.020),
    "rubber": (0.30, 0, 0.0008), "plastic": (0.40, 0, 0.0002), "hair": (0.16, 0, 0.0025),
    "fur": (0.25, 0, 0.0030), "scales": (0.22, 0, 0.0040), "bone": (0.30, 0, 0.0010),
    "foliage": (0.25, 0, 0.0040), "thatch": (0.60, 0, 0.0140), "tiles": (0.80, 0, 0.0160),
    "gem": (0.50, 0, 0.0004), "glass": (1.00, 0, 0.0), "plain": (1.00, 0, 0.0)}

# the first match in a palette name decides its surface when the spec does not
GUESS = (
    ("skin|face|flesh|belly|tongue|gum", "skin"), ("hair|beard|brow|mane", "hair"),
    ("fur|feather|wool|coat_animal", "fur"), ("scale|hide", "scales"),
    ("glass|window|lens|visor|canopy", "glass"),
    ("steel|iron|metal|gold|silver|brass|bronze|copper|chrome|blade|hoop", "metal"),
    ("rust", "rust"), ("rubber|tyre|tire", "rubber"), ("bark|trunk", "bark"),
    ("wood|plank|timber|oak|pine|handle|shaft", "wood"), ("brick", "brick"),
    ("roof|tile|shingle", "tiles"), ("straw|hay|thatch", "thatch"),
    ("plaster|wall|stucco|concrete", "plaster"), ("stone|rock|cliff|slate|marble", "stone"),
    ("mud|dirt|soil|ground|sand|earth", "ground"), ("leaf|leaves|grass|moss|foliage", "foliage"),
    ("bone|horn|tooth|teeth|claw|ivory|nail|beak", "bone"),
    ("crystal|gem|ice|ruby|slime", "gem"),
    ("leather|belt|boot|strap|shoe|glove|saddle", "leather"),
    ("paint|body|hull|car", "paint"), ("plastic|shell", "plastic"),
    ("eye|white|pupil|iris|light|lamp|flame|fire|glow", "plain"))
ROLES = {"main": "cloth", "accent": "cloth", "skin": "skin", "dark": "leather", "hair": "hair",
         "light": "cloth"}
FILES = {"colour": r"(base_?colou?r|albedo|diff(use)?|colou?r|col)",
         "normal": r"(nor(mal)?(_?gl)?)",
         "orm": r"(orm|arm)"}
NEAREST, LINEAR = 9728, 9729


def guess(name: str) -> str:
    if name in ROLES:
        return ROLES[name]
    for words, surface in GUESS:
        if re.search(words, name.lower()):
            return surface
    return "plain" if name.startswith("#") else "paint"


# ---------------------------------------------------------------- fields that tile

def waves(size: int, across: int, along: int, rng) -> list[float]:
    """Smooth value noise, 0 to 1, with across x along bumps in the tile."""
    grid = [[rng.random() for _ in range(across)] for _ in range(along)]

    def steps(count):
        out = []
        for i in range(size):
            p = i * count / size
            k = int(p)
            t = p - k
            out.append((k, (k + 1) % count, t * t * (3 - 2 * t)))
        return out
    columns, out = steps(across), []
    for a, b, t in steps(along):
        row = [p + (q - p) * t for p, q in zip(grid[a], grid[b])]
        out += [row[i] + (row[j] - row[i]) * s for i, j, s in columns]
    return out


def clouds(size: int, start: int, octaves: int, rng, stretch: int = 1) -> list[float]:
    """Layered noise, 0 to 1; stretch makes it longer along V."""
    total, weight, amount = None, 0.0, 1.0
    for k in range(octaves):
        cells = start * 2 ** k
        if cells > size // 2:
            break
        layer = waves(size, cells, max(1, cells // stretch), rng)
        total = [v * amount for v in layer] if total is None else \
            [a + v * amount for a, v in zip(total, layer)]
        weight += amount
        amount *= 0.5
    return [v / weight for v in total]


def cracks(size: int, cells: int, rng, jitter=0.85) -> tuple[list[float], list[float]]:
    """Cells of a jittered grid: distance to the nearest border (0 on it) and a value per cell."""
    points = [[((x + 0.5 + jitter * (rng.random() - 0.5)),
                (y + 0.5 + jitter * (rng.random() - 0.5)),
                rng.random()) for x in range(cells)] for y in range(cells)]
    edge, tone, scale = [], [], cells / size
    for y in range(size):
        v = (y + 0.5) * scale
        cy = int(v)
        for cx in range(cells):
            near = [(p[0] + (cx + i - (cx + i) % cells), p[1] + (cy + j - (cy + j) % cells), p[2])
                    for j in (-1, 0, 1) for i in (-1, 0, 1)
                    for p in [points[(cy + j) % cells][(cx + i) % cells]]]
            for x in range(cx * size // cells, (cx + 1) * size // cells):
                u = (x + 0.5) * scale
                first = second = 9.0
                value = 0.0
                for px, py, t in near:
                    d = (px - u) * (px - u) + (py - v) * (py - v)
                    if d < first:
                        first, second, value = d, first, t
                    elif d < second:
                        second = d
                edge.append(math.sqrt(second) - math.sqrt(first))
                tone.append(value)
    return edge, tone


def step(low: float, high: float, value: float) -> float:
    t = min(1.0, max(0.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def courses(size: int, columns: int, rows: int, gap: float, rng, lean=0.0):
    """Rows of offset blocks (bricks, roof tiles): height, a tone per block."""
    tones = [[rng.random() for _ in range(columns)] for _ in range(rows)]
    height, tone = [], []
    for y in range(size):
        v = y * rows / size
        r = int(v)
        fv = v - r
        side_v = min(fv, 1 - fv) / rows
        for x in range(size):
            u = x * columns / size + (0.5 if r % 2 else 0.0)
            c = int(u)
            fu = u - c
            rise = step(0, gap, min(min(fu, 1 - fu) / columns, side_v))
            height.append(rise * (1 - lean + lean * (1 - fv)))
            tone.append(tones[r][c % columns])
    return height, tone


# ---------------------------------------------------------------- the surfaces

def fields(surface: str, size: int, seed: int) -> tuple[list, list, list, list | None]:
    """(height 0-1, tint 0-1 or RGB, roughness 0-1, metallic or None) of one tile."""
    rng = random.Random(f"{surface}-{seed}")
    fine = clouds(size, 16, 4, rng)
    broad = clouds(size, 3, 4, rng)
    if surface == "skin":
        edge, _ = cracks(size, size // 14, rng)
        height = [0.55 * step(0, 0.35, e) + 0.45 * f for e, f in zip(edge, fine)]
        tint = [(0.93 + 0.07 * b, 0.86 + 0.12 * b, 0.84 + 0.13 * b) for b in broad]
        return height, tint, [0.58 - 0.12 * h + 0.1 * b for h, b in zip(height, broad)], None
    if surface == "cloth":
        threads, height = 20, []
        for y in range(size):
            v = y * threads / size
            for x in range(size):
                u = x * threads / size
                over = (int(u) + int(v)) % 2
                a, b = abs(math.sin(math.pi * u)), abs(math.sin(math.pi * v))
                height.append(a * (0.6 + 0.4 * b) if over else b * (0.6 + 0.4 * a))
        height = [0.85 * h + 0.15 * f for h, f in zip(height, fine)]
        return height, [0.70 + 0.2 * h + 0.10 * b for h, b in zip(height, broad)], \
            [0.92 - 0.08 * h for h in height], None
    if surface == "leather":
        edge, tone = cracks(size, 26, rng)
        height = [0.75 * step(0, 0.3, e) + 0.25 * b for e, b in zip(edge, broad)]
        return height, [0.62 + 0.20 * h + 0.18 * b for h, b in zip(height, broad)], \
            [0.72 - 0.22 * h + 0.12 * f for h, f in zip(height, fine)], None
    if surface in ("wood", "metal", "hair", "fur", "thatch", "bark"):
        return grained(surface, size, rng, fine, broad)
    if surface in ("paint", "rust"):
        # rust: flaking plates; paint: whole, with a few chips down to bare metal
        level = (0.70, 0.74) if surface == "paint" else (0.42, 0.62)
        spots = [step(*level, 0.6 * b + 0.4 * f) for b, f in zip(broad, fine)]
        if surface == "paint":
            return [1 - s for s in spots], \
                [(0.94 + 0.06 * b) * (1 - s) + 0.45 * s for b, s in zip(broad, spots)], \
                [0.36 + 0.16 * f + 0.2 * s for f, s in zip(fine, spots)], None
        return [0.4 * f + 0.6 * s for f, s in zip(fine, spots)], \
            [(0.95 - 0.35 * s + 0.05 * f, 0.72 - 0.38 * s + 0.2 * f, 0.55 - 0.35 * s + 0.2 * f)
             for s, f in zip(spots, fine)], [0.78 + 0.18 * f for f in fine], None
    if surface in ("stone", "ground", "plaster", "foliage"):
        rough = clouds(size, 5, 6, rng)
        ridge = [1 - abs(2 * v - 1) for v in rough]
        if surface == "stone":
            height = [0.6 * v + 0.4 * r * r for v, r in zip(rough, ridge)]
            return height, [0.40 + 0.40 * h + 0.20 * b for h, b in zip(height, broad)], \
                [0.95 - 0.2 * h for h in height], None
        if surface == "ground":
            edge, tone = cracks(size, 14, rng)
            stones = [step(0.12, 0.5, e) if t > 0.72 else 0.0 for e, t in zip(edge, tone)]
            height = [0.6 * v + 0.4 * s for v, s in zip(rough, stones)]
            return height, [0.45 + 0.4 * h + 0.15 * s for h, s in zip(height, stones)], \
                [0.95 - 0.15 * s for s in stones], None
        if surface == "foliage":
            edge, tone = cracks(size, 12, rng, 1.0)
            height = [step(0, 0.5, e) * (0.5 + 0.5 * t) for e, t in zip(edge, tone)]
            return height, [(0.38 + 0.4 * h + 0.2 * t, 0.45 + 0.5 * h, 0.35 + 0.35 * h)
                            for h, t in zip(height, tone)], [0.75 - 0.2 * h for h in height], None
        return [0.7 * v + 0.3 * f for v, f in zip(rough, fine)], \
            [0.80 + 0.14 * b + 0.06 * f for b, f in zip(broad, fine)], \
            [0.88 + 0.08 * f for f in fine], None
    if surface in ("brick", "tiles", "blocks"):
        if surface == "brick":
            lay, tone = courses(size, 4, 12, 0.012, rng)
        elif surface == "blocks":
            lay, tone = courses(size, 2, 4, 0.03, rng)
            fine = [0.5 * f + 0.5 * v for f, v in zip(fine, clouds(size, 5, 6, rng))]
        else:
            lay, tone = courses(size, 5, 6, 0.010, rng, lean=0.6)
        share = 0.5 if surface == "blocks" else 0.8
        height = [share * h + (1 - share) * f for h, f in zip(lay, fine)]
        if surface == "brick":
            tint = [(0.55 + 0.28 * t + 0.17 * f,) * 3 if h > 0.5 else (0.78, 0.86, 0.90)
                    for h, t, f in zip(lay, tone, fine)]
        else:
            tint = [(0.25 + 0.75 * min(1, h * 2)) * (0.62 + 0.28 * t + 0.1 * b)
                    for h, t, b in zip(lay, tone, broad)]
        return height, tint, [0.92 - 0.12 * f for f in fine], None
    if surface == "scales":
        rows, height, tone = 14, [], []
        for y in range(size):
            for x in range(size):
                best, value = 0.0, 0.0
                v = y * rows / size
                for r in (int(v) + 1, int(v)):  # each row lies over the one before it
                    u = x * rows / size + (0.5 if r % 2 else 0)
                    fu = u - int(u) - 0.5
                    d = math.hypot(fu * 1.15, (v - r) * 0.62)
                    if d < 0.62 and v >= r:
                        best, value = 0.35 + 0.65 * (1 - d / 0.62), (int(u) * 7 + r * 13) % 11 / 11
                        break
                height.append(best)
                tone.append(value)
        return height, [0.38 + 0.45 * h + 0.17 * t for h, t in zip(height, tone)], \
            [0.62 - 0.25 * h for h in height], None
    if surface == "bone":
        lines = clouds(size, 8, 4, rng, 8)
        return lines, [(0.80 + 0.2 * v, 0.76 + 0.22 * v, 0.68 + 0.26 * v) for v in lines], \
            [0.5 + 0.15 * v for v in fine], None
    wide = {"rubber": (0.85, 0.12, 0.85), "plastic": (0.95, 0.05, 0.38),
            "gem": (0.75, 0.25, 0.12), "glass": (1.0, 0.0, 0.06), "plain": (1.0, 0.0, 0.5)}
    low, spread, matte = wide[surface]
    return (fine if surface != "plain" else [0.5] * size * size), \
        [low + spread * b for b in broad], [matte + 0.06 * f for f in fine], None


def grained(surface: str, size: int, rng, fine, broad):
    """Surfaces with a direction: fibres, strands and brush marks along V."""
    lines = clouds(size, 24, 3, rng, 16)
    if surface == "metal":
        scratch = clouds(size, size // 8, 2, rng, 16)
        smear = [0.6 * b + 0.4 * f for b, f in zip(broad, fine)]
        return scratch, [0.84 + 0.10 * s + 0.06 * v for s, v in zip(scratch, smear)], \
            [0.22 + 0.30 * s + 0.10 * v for s, v in zip(smear, scratch)], None
    if surface == "wood":
        bend = clouds(size, 2, 2, rng, 2)
        rings = []
        for y in range(size):
            for x in range(size):
                i = y * size + x
                p = (x / size * 9 + bend[i] * 2.2) % 1.0
                rings.append(p ** 2.2 if p < 0.92 else (1 - p) * 10.4)
        pores = clouds(size, size // 6, 1, rng, 20)
        height = [1 - 0.45 * r - 0.35 * v * v - 0.2 * p for r, v, p in zip(rings, lines, pores)]
        tint = [(0.98 - 0.30 * r - 0.16 * v - 0.12 * p, 0.95 - 0.38 * r - 0.18 * v - 0.13 * p,
                 0.90 - 0.44 * r - 0.18 * v - 0.13 * p) for r, v, p in zip(rings, lines, pores)]
        return height, tint, [0.62 + 0.22 * r for r in rings], None
    if surface == "bark":
        warp = clouds(size, 4, 3, rng)
        plates = []
        for y in range(size):
            for x in range(size):
                i = y * size + x
                p = (x / size * 7 + warp[i] * 1.8) % 1.0
                plates.append(step(0, 0.42, min(p, 1 - p)))
        height = [0.7 * p * (0.6 + 0.4 * v) + 0.3 * f for p, v, f in zip(plates, lines, fine)]
        return height, [0.30 + 0.58 * h + 0.12 * b for h, b in zip(height, broad)], \
            [0.96 - 0.1 * h for h in height], None
    if surface == "fur":  # short tufts of fine strands, lighter at the tips
        tufts, fibres = clouds(size, 10, 3, rng, 2), clouds(size, 48, 2, rng, 6)
        height = [0.45 * t + 0.55 * f for t, f in zip(tufts, fibres)]
        height = [step(0.22, 0.78, h) for h in height]
        return height, [0.50 + 0.30 * h + 0.20 * b for h, b in zip(height, broad)], \
            [0.97 - 0.1 * h for h in height], None
    count, wave = {"hair": (40, 0.6), "thatch": (26, 1.0)}[surface]
    bend, tone = clouds(size, 3, 2, rng), clouds(size, count, 1, rng, 12)
    strands = []
    for y in range(size):
        for x in range(size):
            i = y * size + x
            strands.append(abs(math.sin(math.pi * (x / size * count + bend[i] * wave * 3))))
    height = [0.65 * s + 0.35 * t for s, t in zip(strands, tone)]
    return height, [0.42 + 0.33 * h + 0.25 * t for h, t in zip(height, tone)], \
        [0.80 - 0.25 * h if surface == "hair" else 0.95 - 0.1 * h for h in height], None


# ---------------------------------------------------------------- pictures

def png(width: int, height: int, data: bytes) -> bytes:
    """An RGB picture; each row stores differences to the pixel on its left."""
    rows, stride = [], width * 3
    for y in range(height):
        row = data[y * stride:(y + 1) * stride]
        rows.append(b"\1" + bytes([(a - b) & 255 for a, b in zip(row, b"\0\0\0" + row)]))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(
        b"IDAT", zlib.compress(b"".join(rows), 7)) + chunk(b"IEND", b"")


def to_byte(value: float) -> int:
    return max(0, min(255, round(value * 255)))


def maps(surface: str, size: int, seed: int = 1) -> dict[str, tuple[bytes, str]]:
    """{"colour", "normal", "orm"} as (PNG bytes, mime type)."""
    height, tint, rough, _ = fields(surface, size, seed)
    tile, metallic, bump = SURFACES[surface]
    colour = bytes([to_byte(c) for t in tint for c in (t if isinstance(t, tuple) else (t, t, t))])
    out = {"colour": (png(size, size, colour), "image/png")}
    shine, orm = round(metallic * 255), bytearray()
    for h, r in zip(height, rough):
        orm += bytes((to_byte(0.55 + 0.45 * min(1, h * 1.6)), max(10, to_byte(r)), shine))
    out["orm"] = (png(size, size, bytes(orm)), "image/png")
    if bump:
        slope, data = bump * size / (2 * tile), bytearray()
        for y in range(size):
            here = height[y * size:(y + 1) * size]
            above, below = ((y - 1) % size) * size, ((y + 1) % size) * size
            for x in range(size):
                dx = (here[x - 1] - here[(x + 1) % size]) * slope
                dy = (height[below + x] - height[above + x]) * slope  # rows go down, V up
                k = 127.5 / math.sqrt(dx * dx + dy * dy + 1)
                data += bytes((int(127.5 + dx * k), int(127.5 + dy * k), int(127.5 + k)))
        out["normal"] = (png(size, size, bytes(data)), "image/png")
    return out


def folder_maps(folder: Path) -> dict[str, tuple[bytes, str]]:
    """The maps of a downloaded PBR material: base colour, normal (OpenGL) and ORM or ARM."""
    if not folder.is_dir():
        raise InputError(f"no material folder {folder}")
    out = {}
    for path in sorted(folder.iterdir()):
        mime = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(
            path.suffix.lower())
        for kind, words in FILES.items():
            if mime and kind not in out and re.search(
                    rf"(^|[_\-. ]){words}([_\-. ]|\d+k|$)", path.stem.lower()) \
                    and "_dx" not in path.stem.lower():
                out[kind] = (path.read_bytes(), mime)
                break
    if "colour" not in out:
        raise InputError(f"{folder} has no base colour map (PNG or JPG named color, albedo, diff)")
    return out

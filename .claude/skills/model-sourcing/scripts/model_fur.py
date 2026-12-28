"""Turns a low-poly rigged animal into a realistic one, for creature_model.py.

Loop subdivision that keeps the volume, a coat whose colours run into each other, and fur as
shells: copies of the surface pushed out along the hair, each showing fewer strands than the one
below. The strands are holes in one small texture (alpha mask), so any engine draws them without
sorting. Not a command.
"""

from __future__ import annotations

import math
import random
import re
import struct
import zlib

from make_model import add, dot, mul, norm, sub
from model_skin import Surface

STRANDS = 256          # pixels of the strand texture
STRAND_TILE = 3.2      # lengths of hair it covers
TUFTS = 13             # clumps of hair across the texture
# how long the hair is on each part of an animal, as a share of the coat's length
LENGTHS = (("ear", 0.22), ("head|jaw|snout|nose|eye", 0.30), ("neck", 1.15), ("tail", 1.25),
           ("foot|ff|paw|toe|hoof", 0.10), ("lower", 0.22), ("upper|shoulder|backleg", 0.60),
           ("wing", 0.2), ("body|back|torso|spine|hips", 0.85))


def weld(surface: Surface, gap: float) -> Surface:
    """Corners at one place become one point, so a flat-shaded model can be made round."""
    index: dict[tuple, int] = {}
    remap, points, weights, colours = [], [], [], []
    for i, p in enumerate(surface.points):
        key = tuple(round(c / gap) for c in p)
        if key not in index:
            index[key] = len(points)
            points.append(p)
            weights.append(surface.weights[i])
            colours.append([])
        remap.append(index[key])
        if surface.colours:
            colours[index[key]].append(surface.colours[i])
    faces = [f for f in (tuple(remap[i] for i in f) for f in surface.faces) if len(set(f)) == 3]
    mean = [tuple(sum(c) / len(row) for c in zip(*row)) for row in colours] \
        if surface.colours else None
    return Surface(points, faces, weights, colours=mean)


def subdivide(surface: Surface, keep: float = 0.75) -> Surface:
    """One round of Loop subdivision; keep moves the result back out to the points it had."""
    old = surface.points
    wings: dict[tuple, list] = {}
    for a, b, c in surface.faces:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            wings.setdefault((min(i, j), max(i, j)), []).append(k)
    rim: dict[int, list] = {}
    for (i, j), far in wings.items():
        if len(far) == 1:
            rim.setdefault(i, []).append(j)
            rim.setdefault(j, []).append(i)
    near = surface.neighbours()
    points = []
    for i, p in enumerate(old):
        ring = rim.get(i) or list(near[i])
        if not ring:
            points.append(p)
            continue
        middle = mul(tuple(map(sum, zip(*(old[k] for k in ring)))), 1 / len(ring))
        pull = 0.25 if i in rim else 0.375
        points.append(add(mul(p, 1 - pull * (1 - keep)), mul(middle, pull * (1 - keep))))
    middles = {}
    weights, colours = list(surface.weights), list(surface.colours or [])
    normals = surface.normals()
    for (i, j), far in wings.items():
        middles[i, j] = len(points)
        half = mul(add(old[i], old[j]), 0.5)
        if len(far) == 2:
            smooth = add(mul(add(old[i], old[j]), 0.375), mul(add(old[far[0]], old[far[1]]), 0.125))
            # the arc two corners span bulges out from their chord by what their normals differ
            way = sub(old[j], old[i])
            bulge = (dot(normals[i], way) - dot(normals[j], way)) / 8
            arc = add(half, mul(norm(add(normals[i], normals[j])), -bulge))
            half = add(mul(smooth, 1 - keep), mul(arc, keep))
        points.append(half)
        row: dict[int, float] = {}
        for k in (i, j):
            for joint, w in surface.weights[k].items():
                row[joint] = row.get(joint, 0) + w / 2
        weights.append(row)
        if colours:
            colours.append(mul(add(colours[i], colours[j]), 0.5))
    faces = []
    for a, b, c in surface.faces:
        ab, bc, ca = (middles[min(p, q), max(p, q)] for p, q in ((a, b), (b, c), (c, a)))
        faces += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
    return Surface(points, faces, weights, colours=colours or None)


class Noise:
    """Smooth value noise in space, -1 to 1."""

    def __init__(self, seed: int) -> None:
        rng = random.Random(seed)
        self.table = [rng.random() * 2 - 1 for _ in range(4096)]

    def __call__(self, p, size: float) -> float:
        x, y, z = (c / size for c in p)
        i, j, k = math.floor(x), math.floor(y), math.floor(z)
        u, v, w = x - i, y - j, z - k
        u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
        t = self.table
        total = 0.0
        for di, a in ((0, 1 - u), (1, u)):
            for dj, b in ((0, 1 - v), (1, v)):
                n = (i + di) * 73 + (j + dj) * 179 + k * 283
                total += a * b * (t[n & 4095] * (1 - w) + t[n + 283 & 4095] * w)
        return total


def coat(surface: Surface, seed: int, blend: int, amount: float, size: float) -> None:
    """Runs the coat's flat colours into each other and breaks them up with large soft patches."""
    near, noise = surface.neighbours(), Noise(seed)
    for _ in range(blend):
        old = surface.colours
        surface.colours = [mul(add(old[i], mul(tuple(map(sum, zip(*(old[k] for k in ring)))),
                                               1 / len(ring))), 0.5) if ring else old[i]
                           for i, ring in enumerate(near)]
    out = []
    for p, c in zip(surface.points, surface.colours):
        shade = 1 + amount * (0.6 * noise(p, size) + 0.4 * noise(p, size / 3.1))
        out.append(tuple(min(1.0, v * shade) for v in c))
    surface.colours = out


def markings(surface: Surface, back: float, belly: float) -> None:
    """Dark along the back and pale below and inside, as most wild animals are."""
    normals = surface.normals()
    near = surface.neighbours()
    share = [n[1] for n in normals]
    for _ in range(6):
        share = [0.4 * v + 0.6 * sum(share[k] for k in ring) / len(ring) if ring else v
                 for v, ring in zip(share, near)]
    for i, up in enumerate(share):
        rate = 1 + (back - 1) * min(1.0, max(0.0, up * 1.5 - 0.1)) if up > 0 else \
            1 + (belly - 1) * min(1.0, -up * 1.6)
        surface.colours[i] = tuple(min(0.9, c * rate) for c in surface.colours[i])


def occlude(surface: Surface, floor: float, height: float) -> None:
    """Darkens the belly and the insides of the legs, where little sky reaches."""
    for i, n in enumerate(surface.normals()):
        sky = 0.62 + 0.38 * (n[1] * 0.5 + 0.5) ** 0.7
        up = min(1.0, 0.8 + 0.2 * (surface.points[i][1] - floor) / height * 2)
        surface.colours[i] = mul(surface.colours[i], sky * up)


def flow(surface: Surface, joints: list, normals: list) -> list[tuple]:
    """The way the hair lies: from the nose to the tail, and down every limb.

    joints: (name, place, parent index or -1) in the order the weights use."""
    children: dict[int, list] = {}
    for j, (_, _, parent) in enumerate(joints):
        children.setdefault(parent, []).append(j)
    head = next((j for j, (n, *_) in enumerate(joints) if "head" in n.lower()), None)
    spine, at = set(), head
    while at is not None and at >= 0:
        spine.add(at)
        at = joints[at][2]
    ways = []
    for j, (_, place, parent) in enumerate(joints):
        if j in spine:
            way = sub(joints[parent][1], place) if parent in spine else (0, -0.2, -1)
        else:
            tips = children.get(j)
            way = sub(joints[tips[0]][1], place) if tips else \
                sub(place, joints[parent][1]) if parent >= 0 else (0, -1, 0)
        ways.append(norm(way) if any(way) else (0.0, -0.5, -0.8))
    out = []
    for row, n in zip(surface.weights, normals):
        way = (0.0, -0.25, 0.0)
        for j, w in row.items():
            way = add(way, mul(ways[j], w))
        out.append(sub(way, mul(n, dot(way, n))))
    near = surface.neighbours()
    for _ in range(6):
        out = [add(mul(v, 0.4), mul(tuple(map(sum, zip(*(out[k] for k in ring)))),
                                    0.6 / len(ring))) if ring else v for v, ring in zip(out, near)]
    return [norm(v) if dot(v, v) > 1e-9 else (0.0, -1.0, 0.0) for v in out]


def lengths(surface: Surface, joints: list) -> list[float]:
    rates = []
    for name, *_ in joints:
        rates.append(next((v for words, v in LENGTHS if re.search(words, name.lower())), 0.8))
    out = [sum(rates[j] * w for j, w in row.items()) / (sum(row.values()) or 1)
           for row in surface.weights]
    near = surface.neighbours()
    for _ in range(3):
        out = [0.5 * v + 0.5 * sum(out[k] for k in ring) / len(ring) if ring else v
               for v, ring in zip(out, near)]
    return out


def box_uvs(surface: Surface, normals: list, tile: float) -> None:
    """Texture coordinates from the side each face looks to; the grain runs along the body."""
    surface.uvs, surface.corners, index = [], [], {}
    for face in surface.faces:
        n = tuple(map(sum, zip(*(normals[i] for i in face))))
        side = max(range(3), key=lambda a: abs(n[a]))
        u, v = ((1, 2), (0, 2), (0, 1))[side]
        row = []
        for i in face:
            if (i, side) not in index:
                index[i, side] = len(surface.uvs)
                p = surface.points[i]
                surface.uvs.append((p[u] / tile, p[v] / tile))
            row.append(index[i, side])
        surface.corners.append(tuple(row))


def shells(surface: Surface, joints: list, count: int, length: float, comb: float,
           seed: int) -> tuple[Surface, list]:
    """count copies of the coat, from the skin to the tips of the hair, and their normals."""
    normals = surface.normals()
    ways, longs = flow(surface, joints, normals), lengths(surface, joints)
    noise = Noise(seed + 5)
    base = Surface(surface.points, surface.faces, surface.weights, colours=surface.colours)
    box_uvs(base, normals, STRAND_TILE * length)
    out, bends = Surface([], [], [], [], [], []), []
    for layer in range(1, count + 1):
        t = layer / count
        first, uv_first = len(out.points), len(out.uvs)
        shade = 0.62 + 0.46 * t  # dark at the roots, light at the tips
        for i, p in enumerate(base.points):
            reach = length * longs[i] * (0.85 + 0.45 * noise(p, length * 2.2))
            clump = mul(ways[i], reach * comb * t * t)
            out.points.append(add(add(p, clump), mul(normals[i],
                                                     reach * t * (1 - 0.35 * comb * t))))
            out.colours.append((*(min(1.0, c * shade) for c in base.colours[i]), 1 - 0.62 * t))
            bends.append(norm(add(normals[i], mul(ways[i], 0.35 * t))))
        out.weights += base.weights
        out.faces += [tuple(i + first for i in f) for f in base.faces]
        out.uvs += base.uvs
        out.corners += [tuple(i + uv_first for i in f) for f in base.corners]
    return out, bends


def strand_png(seed: int) -> bytes:
    """Strands seen from above: alpha is how far up each one still grows (RGBA, tiling)."""
    rng, size = random.Random(seed), STRANDS
    cell = size / TUFTS
    spots = [((i % TUFTS + rng.random()) * cell, (i // TUFTS + rng.random()) * cell,
              0.75 + 0.25 * rng.random(), 0.66 + 0.34 * rng.random()) for i in range(TUFTS ** 2)]

    def tuft(x, y):
        """(height, tone) of the clump at a place: tall in its middle, low between clumps."""
        best = (9e9, 0, 0)
        column, line = int(x / cell), int(y / cell)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                px, py, high, light = spots[(line + dy) % TUFTS * TUFTS + (column + dx) % TUFTS]
                ax, ay = (abs(a - b) for a, b in ((x, px), (y, py)))
                away = math.hypot(min(ax, size - ax), min(ay, size - ay)) / cell
                best = min(best, (away, high, light))
        return best[1] * min(1.0, max(0.35, 1.12 - 0.8 * best[0])), best[2]
    alpha, tone = [0.0] * (size * size), [0.8] * (size * size)
    for _ in range(size * size // 11):
        x, y, high, light = rng.randrange(size), rng.randrange(size), rng.random() ** 0.7, \
            0.72 + 0.28 * rng.random()
        rise, dye = tuft(x, y)
        high, light = high * rise, light * dye
        for dx, dy, share in ((0, 0, 1.0), (1, 0, 0.72), (0, 1, 0.72), (-1, 0, 0.6), (0, -1, 0.6)):
            i = (y + dy) % size * size + (x + dx) % size
            if high * share > alpha[i]:
                alpha[i], tone[i] = high * share, light
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            i = y * size + x
            grey = round(tone[i] * 255)
            row += bytes((grey, grey, grey, round((0.35 + 0.65 * alpha[i]) * 255)))
        rows.append(bytes(row))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(
            ">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    head = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(
        b"IDAT", zlib.compress(b"".join(rows), 7)) + chunk(b"IEND", b"")

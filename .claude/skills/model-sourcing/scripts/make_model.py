#!/usr/bin/env python3
"""Build a stylised low-poly game model as a .glb with nothing installed (standard library only).

The last rung of the model chain before a placeholder: when no CC0 model fits and Blender is not
available, this still gives a real model instead of an engine capsule or cube. Characters come
rigged and animated; props are shaped from a profile, never a plain cylinder, sphere or box.

  python make_model.py humanoid --out characters/player/player.glb --name Player \
      --bible docs/style-bible.md --height 1.6 --head 1.3 --top hood --seed 7
  python make_model.py quadruped --out characters/fox/fox.glb --name Fox --height 0.6
  python make_model.py lantern --out props/lantern/lantern.glb --height 0.5
  python make_model.py --list

Kinds: humanoid and quadruped (skinned, clips idle, walk, run, jump, attack, hit
and death), and the props barrel, lantern, bottle, mushroom, tree and rock. For anything else
(weapons, vehicles, buildings, other creatures) use model_kit.py.
Colours: --palette "#rrggbb,..." or the `## Palette` section of --bible, in the order
main, accent, skin, dark, hair; missing ones are derived.
Shape: --height in metres, --build (0.7 slim to 1.4 heavy), --head (head size, 1 = realistic
eighth of the height, 1.5 = cartoon), --top (none, hair, hood, hat, ears) and --seed for small
differences between characters of one cast.

The file is glTF 2.0: one mesh, one material with an embedded palette texture (nearest filter,
so each part keeps a flat palette colour), flat-shaded triangles, Y up, front +Z, metres, the
origin at the feet. Prints one JSON object with --json. --dry-run writes nothing.
Exit codes: 0 written, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import re
import struct
import sys
import traceback
import zlib
from pathlib import Path

PROPS = ("barrel", "lantern", "bottle", "mushroom", "tree", "rock")
CHARACTERS = ("humanoid", "quadruped")
KINDS = CHARACTERS + PROPS
TOPS = ("none", "hair", "hood", "hat", "ears")
ROLES = ("main", "accent", "skin", "dark", "hair", "light")
DEFAULT_PALETTE = ("#55687a", "#c8823a", "#e0b48c", "#2a2630", "#5a3a2a", "#f2d27a")
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
CELL_PX, GRID = 4, 4  # palette texture: 4 x 4 cells of 4 px = 16 px (glTF needs no power of 2)
RING_SIDES = 8        # low-poly look; common practice for stylised characters
FLOAT, UBYTE, USHORT, UINT = 5126, 5121, 5123, 5125
ARRAY_BUFFER, ELEMENT_ARRAY_BUFFER = 34962, 34963
NEAREST = 9728
GLOW = 0.65            # emission of a glowing colour; below 1 the facets still read


class InputError(Exception):
    pass


# ---------------------------------------------------------------- small vector helpers

def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    length = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / length, a[1] / length, a[2] / length)


def lerp(a, b, t):
    return add(a, mul(sub(b, a), t))


# ---------------------------------------------------------------- mesh building

class Mesh:
    """Triangles with a palette colour and up to two joints per vertex."""

    def __init__(self) -> None:
        self.tris: list[tuple] = []  # (p0, p1, p2, colour, (w0, w1, w2)) w = ((j, w), (j, w))

    def tri(self, a, b, c, colour, weights, outward) -> None:
        normal = cross(sub(b, a), sub(c, a))
        centre = mul(add(add(a, b), c), 1 / 3)
        if dot(normal, sub(centre, outward)) < 0:
            a, b = b, a
            weights = (weights[1], weights[0], weights[2])
        self.tris.append((a, b, c, colour, weights))

    def tube(self, rings, colour, cap_start=True, cap_end=True) -> None:
        """rings: list of (centre, (rx, rz), ((joint, w), (joint, w))) along a path."""
        loops = []
        for index, (centre, (rx, rz), weight) in enumerate(rings):
            ahead = rings[min(index + 1, len(rings) - 1)][0]
            behind = rings[max(index - 1, 0)][0]
            direction = norm(sub(ahead, behind))
            side = (1.0, 0.0, 0.0) if abs(direction[0]) < 0.9 else (0.0, 0.0, 1.0)
            u = norm(sub(side, mul(direction, dot(side, direction))))
            v = cross(direction, u)
            loop = [add(centre, add(mul(u, rx * math.cos(a)), mul(v, rz * math.sin(a))))
                    for a in (2 * math.pi * k / RING_SIDES for k in range(RING_SIDES))]
            loops.append((loop, weight, centre))
        for (ring_a, wa, ca), (ring_b, wb, cb) in itertools.pairwise(loops):
            mid = mul(add(ca, cb), 0.5)
            for k in range(RING_SIDES):
                n = (k + 1) % RING_SIDES
                self.tri(ring_a[k], ring_b[k], ring_b[n], colour, (wa, wb, wb), mid)
                self.tri(ring_a[k], ring_b[n], ring_a[n], colour, (wa, wb, wa), mid)
        for (ring, weight, centre), other, wanted in ((loops[0], loops[1][2], cap_start),
                                                       (loops[-1], loops[-2][2], cap_end)):
            if not wanted:
                continue
            tip = add(centre, mul(sub(centre, other), 0.25))
            inside = add(centre, mul(sub(other, centre), 0.5))
            for k in range(RING_SIDES):
                self.tri(ring[k], ring[(k + 1) % RING_SIDES], tip, colour,
                         (weight, weight, weight), inside)

    def blob(self, centre, radii, colour, weight, rng, rough=0.0, rows=5) -> None:
        """A faceted ellipsoid with per-vertex roughness (heads, crowns, rocks)."""
        rings, rows = [], rows * RING_SIDES // 8
        for r in range(1, rows):
            lat = math.pi * r / rows - math.pi / 2
            rings.append([(math.cos(lat) * math.cos(2 * math.pi * k / RING_SIDES),
                           math.sin(lat),
                           math.cos(lat) * math.sin(2 * math.pi * k / RING_SIDES))
                          for k in range(RING_SIDES)])
        rough_of = {}

        def place(p):
            key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
            if key not in rough_of:
                rough_of[key] = 1.0 + rough * (rng.random() * 2 - 1)
            s = rough_of[key]
            return (centre[0] + p[0] * radii[0] * s, centre[1] + p[1] * radii[1] * s,
                    centre[2] + p[2] * radii[2] * s)
        bottom, top = place((0, -1, 0)), place((0, 1, 0))
        w = (weight, weight, weight)
        for k in range(RING_SIDES):
            n = (k + 1) % RING_SIDES
            self.tri(bottom, place(rings[0][k]), place(rings[0][n]), colour, w, centre)
            self.tri(top, place(rings[-1][n]), place(rings[-1][k]), colour, w, centre)
            for a, b in itertools.pairwise(rings):
                self.tri(place(a[k]), place(b[k]), place(b[n]), colour, w, centre)
                self.tri(place(a[k]), place(b[n]), place(a[n]), colour, w, centre)


def one(joint):
    return ((joint, 1.0), (joint, 0.0))


def blend(first, second, t):
    return ((first, 1.0 - t), (second, t))


# ---------------------------------------------------------------- palette

def read_palette(text: str | None, bible: str | None) -> dict[str, str]:
    values: list[str] = []
    if text:
        values = [v.strip().lower() for v in text.split(",") if v.strip()]
    elif bible:
        try:
            markdown = Path(bible).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"cannot read the style bible {bible}: {exc}") from exc
        section, current = [], None
        for line in markdown.splitlines():
            heading = re.match(r"^##\s+(.+?)\s*$", line)
            if heading:
                current = heading.group(1).strip().lower()
            elif current == "palette":
                section.append(line)
        values = [f"#{v.lower()}" for v in HEX_RE.findall("\n".join(section))]
        if not values:
            raise InputError(f"{bible} has no #rrggbb colours in its '## Palette' section")
    for value in values:
        if not re.fullmatch(r"#[0-9a-f]{6}", value):
            raise InputError(f"palette colour {value!r} is not #rrggbb")
    chosen = dict(zip(ROLES, values))
    for role, fallback in zip(ROLES, DEFAULT_PALETTE):
        if role not in chosen:
            chosen[role] = shade(values[0], role) if values else fallback
    return chosen


def shade(base: str, role: str) -> str:
    """A colour derived from the first palette colour for a role the palette did not name."""
    r, g, b = (int(base[i:i + 2], 16) for i in (1, 3, 5))
    factor = {"accent": 1.35, "skin": 1.6, "dark": 0.35, "hair": 0.6, "light": 1.8}[role]
    return "#" + "".join(f"{min(255, int(c * factor)):02x}" for c in (r, g, b))


def palette_png(colours: list[str]) -> bytes:
    grid = grid_for(len(colours))
    size = CELL_PX * grid
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            index = (y // CELL_PX) * grid + x // CELL_PX
            value = colours[index] if index < len(colours) else colours[0]
            row += bytes(int(value[i:i + 2], 16) for i in (1, 3, 5))
        rows.append(bytes(row))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def grid_for(count: int) -> int:
    """Cells per side of the palette texture: 4 holds 16 colours, 8 holds 64."""
    if count > 64:
        raise InputError(f"{count} colours; a palette texture holds 64")
    return GRID if count <= GRID * GRID else GRID * 2


def cell_uv(index: int, grid: int = GRID) -> tuple[float, float]:
    return (((index % grid) + 0.5) / grid, ((index // grid) + 0.5) / grid)


# ---------------------------------------------------------------- skeletons and bodies

class Rig:
    def __init__(self) -> None:
        self.names: list[str] = []
        self.parents: list[int] = []
        self.world: list[tuple] = []

    def joint(self, name: str, position, parent: str | None = None) -> int:
        self.names.append(name)
        self.parents.append(self.names.index(parent) if parent else -1)
        self.world.append(position)
        return len(self.names) - 1

    def __getitem__(self, name: str) -> int:
        return self.names.index(name)


def humanoid(args, colours, rng) -> tuple[Mesh, Rig]:
    h, b, jitter = args.height, args.build, lambda: 1.0 + (rng.random() - 0.5) * 0.08
    head_h = h / 8 * args.head
    rest = h - head_h
    hip, knee, ankle = rest * 0.55 * jitter(), rest * 0.29, rest * 0.06
    shoulder, chest, spine, neck = rest * 0.93, rest * 0.80, rest * 0.67, rest * 0.97
    sw, hw = 0.115 * h * b * jitter(), 0.085 * h * b * jitter()
    leg_x = hw * 0.6
    rig = Rig()
    rig.joint("hips", (0, hip, 0))
    rig.joint("spine", (0, spine, 0), "hips")
    rig.joint("chest", (0, chest, 0), "spine")
    rig.joint("neck", (0, neck, 0), "chest")
    rig.joint("head", (0, rest, 0), "neck")
    mesh, c = Mesh(), colours
    depth = 0.065 * h * b
    mesh.tube([((0, hip - 0.05 * h, 0), (hw * 0.75, depth * 0.9), one(rig["hips"])),
               ((0, hip, 0), (hw, depth), one(rig["hips"])),
               ((0, spine, 0.004 * h), (hw * 0.92, depth * 0.95), one(rig["spine"])),
               ((0, chest, 0.01 * h), (sw * 0.9, depth * 1.15), one(rig["chest"])),
               ((0, shoulder, 0), (sw * 0.95, depth), one(rig["chest"])),
               ((0, neck, 0), (0.04 * h, 0.04 * h), one(rig["neck"]))], c["main"])
    mesh.tube([((0, hip - 0.02 * h, 0), (hw * 1.04, depth * 1.06), one(rig["hips"])),
               ((0, hip + 0.035 * h, 0), (hw * 1.02, depth * 1.04), one(rig["hips"]))],
              c["accent"])  # belt
    mesh.tube([((0, shoulder, 0), (0.036 * h, 0.036 * h), one(rig["neck"])),
               ((0, rest + head_h * 0.2, 0.004 * h), (0.034 * h, 0.034 * h), one(rig["head"]))],
              c["skin"])
    centre = (0, rest + head_h * 0.48, 0.01 * h)
    mesh.blob(centre, (head_h * 0.42, head_h * 0.52, head_h * 0.45), c["skin"], one(rig["head"]),
              rng, rough=0.02, rows=6)
    for side in (1, -1):
        mesh.blob((side * head_h * 0.17, centre[1] + head_h * 0.04, centre[2] + head_h * 0.4),
                  (head_h * 0.07, head_h * 0.09, head_h * 0.04), c["dark"], one(rig["head"]), rng)
    mesh.blob((0, centre[1] - head_h * 0.08, centre[2] + head_h * 0.46),
              (head_h * 0.06, head_h * 0.07, head_h * 0.06), c["skin"], one(rig["head"]), rng)
    head_top(mesh, rig, args.top, centre, head_h, c, rng)
    for side, tag in ((1, "L"), (-1, "R")):
        upper = rig.joint(f"upperarm_{tag}", (side * sw, shoulder, 0), "chest")
        elbow_at = (side * (sw + 0.025 * h), shoulder - rest * 0.19, -0.01 * h)
        fore = rig.joint(f"forearm_{tag}", elbow_at, f"upperarm_{tag}")
        wrist_at = (side * (sw + 0.04 * h), shoulder - rest * 0.36, 0.01 * h)
        hand = rig.joint(f"hand_{tag}", wrist_at, f"forearm_{tag}")
        arm_r = 0.034 * h * b
        mesh.tube([((side * sw * 0.92, shoulder + 0.01 * h, 0), (arm_r * 1.2, arm_r * 1.2),
                    one(rig["chest"])),
                   (lerp(rig.world[upper], elbow_at, 0.5), (arm_r, arm_r), one(upper)),
                   (elbow_at, (arm_r * 0.9, arm_r * 0.9), blend(upper, fore, 0.5))], c["main"])
        mesh.tube([(lerp(rig.world[upper], elbow_at, 0.85), (arm_r * 0.85, arm_r * 0.85),
                    blend(upper, fore, 0.3)),
                   (lerp(elbow_at, wrist_at, 0.5), (arm_r * 0.8, arm_r * 0.75), one(fore)),
                   (wrist_at, (arm_r * 0.65, arm_r * 0.6), one(fore))], c["skin"])
        mesh.blob(add(wrist_at, (0, -0.035 * h, 0)), (arm_r * 0.75, 0.045 * h, arm_r * 0.9),
                  c["skin"], one(hand), rng, rows=4)
        thigh = rig.joint(f"thigh_{tag}", (side * leg_x, hip - 0.03 * h, 0), "hips")
        shin = rig.joint(f"shin_{tag}", (side * leg_x, knee, 0.005 * h), f"thigh_{tag}")
        foot = rig.joint(f"foot_{tag}", (side * leg_x, ankle, 0), f"shin_{tag}")
        leg_r = 0.05 * h * b
        mesh.tube([(rig.world[thigh], (leg_r * 1.1, leg_r * 1.1), one(thigh)),
                   ((side * leg_x, (hip + knee) / 2, 0), (leg_r, leg_r), one(thigh)),
                   (rig.world[shin], (leg_r * 0.8, leg_r * 0.8), blend(thigh, shin, 0.5)),
                   ((side * leg_x, (knee + ankle) / 2, 0), (leg_r * 0.75, leg_r * 0.72),
                    one(shin)),
                   ((side * leg_x, ankle + 0.02 * h, 0), (leg_r * 0.7, leg_r * 0.68), one(shin))],
                  c["accent"])
        mesh.tube([((side * leg_x, ankle + 0.035 * h, -0.025 * h), (leg_r * 0.85, leg_r * 0.7),
                    one(foot)),
                   ((side * leg_x, 0.035 * h, 0.03 * h), (leg_r * 0.8, 0.035 * h), one(foot)),
                   ((side * leg_x, 0.03 * h, 0.1 * h), (leg_r * 0.65, 0.025 * h), one(foot))],
                  c["dark"])
    return mesh, rig


def head_top(mesh, rig, top, centre, head_h, c, rng) -> None:
    head = one(rig["head"])
    if top == "hair":
        mesh.blob(add(centre, (0, head_h * 0.12, -head_h * 0.05)),
                  (head_h * 0.47, head_h * 0.45, head_h * 0.5), c["hair"], head, rng, rough=0.1)
    elif top == "hood":
        mesh.blob(add(centre, (0, head_h * 0.08, -head_h * 0.1)),
                  (head_h * 0.52, head_h * 0.6, head_h * 0.5), c["main"], head, rng, rough=0.04)
    elif top == "hat":
        y = centre[1] + head_h * 0.3
        mesh.tube([((0, y, 0), (head_h * 0.8, head_h * 0.8), head),
                   ((0, y + head_h * 0.05, 0), (head_h * 0.78, head_h * 0.78), head),
                   ((0, y + head_h * 0.07, 0), (head_h * 0.42, head_h * 0.42), head),
                   ((0, y + head_h * 0.5, -head_h * 0.05), (head_h * 0.25, head_h * 0.25), head),
                   ((0, y + head_h * 0.85, -head_h * 0.2), (head_h * 0.05, head_h * 0.05), head)],
                  c["accent"])
    elif top == "ears":
        for side in (1, -1):
            base = add(centre, (side * head_h * 0.28, head_h * 0.35, -head_h * 0.05))
            mesh.tube([(base, (head_h * 0.14, head_h * 0.07), head),
                       (add(base, (side * head_h * 0.08, head_h * 0.25, 0)),
                        (head_h * 0.08, head_h * 0.04), head),
                       (add(base, (side * head_h * 0.12, head_h * 0.42, 0)),
                        (head_h * 0.01, head_h * 0.01), head)], c["hair"])


def quadruped(args, colours, rng) -> tuple[Mesh, Rig]:
    h, b, c = args.height, args.build, colours
    leg = 0.55 * h
    rig = Rig()
    rig.joint("hips", (0, leg, -0.4 * h))
    rig.joint("spine", (0, leg + 0.02 * h, 0), "hips")
    rig.joint("chest", (0, leg + 0.03 * h, 0.4 * h), "spine")
    rig.joint("neck", (0, leg + 0.12 * h, 0.55 * h), "chest")
    rig.joint("head", (0, leg + 0.3 * h, 0.66 * h), "neck")
    rig.joint("tail1", (0, leg + 0.06 * h, -0.6 * h), "hips")
    rig.joint("tail2", (0, leg + 0.2 * h, -0.85 * h), "tail1")
    mesh = Mesh()
    body = 0.17 * h * b
    mesh.tube([((0, leg, -0.62 * h), (body * 0.6, body * 0.6), one(rig["hips"])),
               ((0, leg, -0.4 * h), (body * 0.95, body), one(rig["hips"])),
               ((0, leg + 0.02 * h, 0), (body * 0.9, body * 0.95), one(rig["spine"])),
               ((0, leg + 0.04 * h, 0.4 * h), (body, body * 1.1), one(rig["chest"])),
               ((0, leg + 0.12 * h, 0.58 * h), (body * 0.55, body * 0.6), one(rig["neck"]))],
              c["main"])
    head_at = add(rig.world[rig["head"]], (0, 0.04 * h, 0.02 * h))
    mesh.blob(head_at, (0.13 * h, 0.12 * h, 0.14 * h), c["main"], one(rig["head"]), rng,
              rough=0.03)
    mesh.tube([(add(head_at, (0, -0.02 * h, 0.08 * h)), (0.08 * h, 0.07 * h), one(rig["head"])),
               (add(head_at, (0, -0.04 * h, 0.22 * h)), (0.04 * h, 0.035 * h),
                one(rig["head"]))], c["light"])
    mesh.blob(add(head_at, (0, -0.035 * h, 0.235 * h)), (0.025 * h, 0.02 * h, 0.02 * h),
              c["dark"], one(rig["head"]), rng)
    for side in (1, -1):
        mesh.blob(add(head_at, (side * 0.07 * h, 0.03 * h, 0.11 * h)),
                  (0.022 * h, 0.026 * h, 0.012 * h), c["dark"], one(rig["head"]), rng)
        ear = add(head_at, (side * 0.07 * h, 0.09 * h, -0.02 * h))
        mesh.tube([(ear, (0.05 * h, 0.025 * h), one(rig["head"])),
                   (add(ear, (side * 0.02 * h, 0.1 * h, -0.01 * h)), (0.01 * h, 0.006 * h),
                    one(rig["head"]))], c["accent"])
    mesh.tube([(add(rig.world[rig["tail1"]], (0, 0, 0.03 * h)), (0.05 * h, 0.05 * h),
                one(rig["tail1"])),
               (rig.world[rig["tail2"]], (0.07 * h, 0.07 * h), blend(rig["tail1"], rig["tail2"],
                                                                    0.5)),
               (add(rig.world[rig["tail2"]], (0, 0.05 * h, -0.15 * h)), (0.02 * h, 0.02 * h),
                one(rig["tail2"]))], c["accent"])
    for z, parent, tag in ((0.4 * h, "chest", "front"), (-0.4 * h, "hips", "hind")):
        for side, s in ((1, "L"), (-1, "R")):
            x = side * body * 0.6
            upper = rig.joint(f"{tag}_upper_{s}", (x, leg - 0.04 * h, z), parent)
            lower = rig.joint(f"{tag}_lower_{s}", (x, leg * 0.48, z + 0.01 * h),
                              f"{tag}_upper_{s}")
            paw = rig.joint(f"{tag}_paw_{s}", (x, 0.05 * h, z), f"{tag}_lower_{s}")
            r = 0.055 * h * b
            mesh.tube([(add(rig.world[upper], (0, 0.06 * h, 0)), (r * 1.3, r * 1.4), one(upper)),
                       (rig.world[lower], (r * 0.8, r * 0.8), blend(upper, lower, 0.5)),
                       (add(rig.world[paw], (0, 0.03 * h, 0)), (r * 0.65, r * 0.65),
                        one(lower))], c["main"])
            mesh.tube([(add(rig.world[paw], (0, 0.04 * h, -0.01 * h)), (r * 0.7, r * 0.7),
                        one(paw)),
                       (add(rig.world[paw], (0, 0.0, 0.05 * h)), (r * 0.8, 0.025 * h),
                        one(paw))], c["dark"])
    return mesh, rig


# ---------------------------------------------------------------- props

def lathe(mesh, profile, height, radius, colour, base=(0.0, 0.0, 0.0), wobble=None) -> None:
    rings = []
    for index, (y, r) in enumerate(profile):
        shift = wobble[index] if wobble else (0.0, 0.0)
        rings.append(((base[0] + shift[0], base[1] + y * height, base[2] + shift[1]),
                      (r * radius, r * radius), one(0)))
    mesh.tube(rings, colour)


def prop(kind, args, c, rng) -> Mesh:
    mesh, h = Mesh(), args.height
    if kind == "barrel":
        lathe(mesh, [(0, .8), (.06, .86), (.5, 1), (.94, .86), (1, .8)], h, 0.32 * h, c["hair"])
        for y in (0.15, 0.85):
            lathe(mesh, [(y - .03, .95), (y + .03, .95)], h, 0.33 * h * 1.0, c["dark"])
    elif kind == "bottle":
        lathe(mesh, [(0, .85), (.05, 1), (.5, 1), (.62, .62), (.75, .3), (.93, .3), (.95, .36)],
              h, 0.18 * h, c["main"])
        lathe(mesh, [(.93, .26), (1, .24)], h, 0.18 * h, c["hair"])
    elif kind == "lantern":
        lathe(mesh, [(0, .9), (.08, 1), (.14, .75)], h, 0.3 * h, c["dark"])
        lathe(mesh, [(.12, .62), (.4, .72), (.65, .62)], h, 0.3 * h, c["light"])
        lathe(mesh, [(.63, .82), (.7, .9), (.85, .35), (.92, .12)], h, 0.3 * h, c["dark"])
        mesh.tube([((-.12 * h, .9 * h, 0), (.02 * h, .02 * h), one(0)),
                   ((0, 1.0 * h, 0), (.02 * h, .02 * h), one(0)),
                   ((.12 * h, .9 * h, 0), (.02 * h, .02 * h), one(0))], c["dark"])
    elif kind == "mushroom":
        lathe(mesh, [(0, .9), (.1, .7), (.55, .55), (.65, .65)], h, 0.22 * h, c["light"])
        mesh.blob((0, .72 * h, 0), (.5 * h, .3 * h, .5 * h), c["accent"], one(0), rng,
                  rough=0.06, rows=5)
        for _ in range(5):
            a = rng.random() * 2 * math.pi
            mesh.blob((math.cos(a) * .3 * h, .93 * h, math.sin(a) * .3 * h),
                      (.06 * h, .03 * h, .06 * h), c["light"], one(0), rng)
    elif kind == "tree":
        wobble = [((rng.random() - .5) * .1 * h, (rng.random() - .5) * .1 * h) for _ in range(5)]
        lathe(mesh, [(0, 1.4), (.08, 1), (.3, .85), (.5, .7), (.62, .6)], h, 0.07 * h,
              c["hair"], wobble=wobble)
        for i in range(4):
            a = i * 2.1 + rng.random()
            mesh.blob((math.cos(a) * .17 * h * (i > 0), (.62 + .06 * i) * h,
                       math.sin(a) * .17 * h * (i > 0)),
                      ((.3 - .03 * i) * h, (.2 - .02 * i) * h, (.3 - .03 * i) * h),
                      c["main"], one(0), rng, rough=0.15, rows=5)
    elif kind == "rock":
        mesh.blob((0, .45 * h, 0), (.75 * h, .5 * h, .65 * h), c["dark"], one(0), rng,
                  rough=0.22, rows=6)
    return mesh


# ---------------------------------------------------------------- glTF writing

class Builder:
    def __init__(self) -> None:
        self.blob = bytearray()
        self.views: list[dict] = []
        self.accessors: list[dict] = []

    def view(self, data: bytes, target: int | None = None) -> int:
        while len(self.blob) % 4:
            self.blob.append(0)
        entry = {"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)}
        if target:
            entry["target"] = target
        self.blob += data
        self.views.append(entry)
        return len(self.views) - 1

    def accessor(self, values, kind: str, component: int, target=None, bounds=False,
                 normalized=False) -> int:
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[kind]
        fmt = {FLOAT: "f", UBYTE: "B", USHORT: "H", UINT: "I"}[component]
        flat = [v for item in values for v in (item if width > 1 else (item,))]
        entry = {"bufferView": self.view(struct.pack(f"<{len(flat)}{fmt}", *flat), target),
                 "componentType": component, "count": len(values), "type": kind}
        if normalized:
            entry["normalized"] = True
        if bounds:
            columns = list(zip(*values)) if width > 1 else [values]
            entry["min"] = [min(col) for col in columns]
            entry["max"] = [max(col) for col in columns]
        self.accessors.append(entry)
        return len(self.accessors) - 1


def build_gltf(name: str, mesh: Mesh, rig: Rig | None, colours: dict, animations: dict | None,
               glow: frozenset[str] = frozenset()) -> bytes:
    """glow: colour names that light themselves (an emissive cell in a second palette)."""
    roles = list(colours)
    grid = grid_for(len(roles))
    cell = {colours[role]: cell_uv(index, grid) for index, role in
            reversed(list(enumerate(roles)))}
    lift = -min(p[1] for tri in mesh.tris for p in tri[:3])  # origin at the feet
    index_of: dict[tuple, int] = {}
    order: list[int] = []
    positions, normals, uvs, joints, weights = [], [], [], [], []
    for a, b, c, colour, wts, *given in mesh.tris:
        a, b, c = (add(p, (0, lift, 0)) for p in (a, b, c))
        face = norm(cross(sub(b, a), sub(c, a)))
        uv = cell[colour] if colour in cell else cell_uv(roles.index(colour), grid)
        for point, weight, normal in zip((a, b, c), wts, given[0] if given else (face,) * 3):
            (j0, w0), (j1, w1) = weight
            total = (w0 + w1) or 1.0
            vertex = (point, normal, uv, (j0, j1 if w1 > 0 else 0, 0, 0),
                      (w0 / total, w1 / total if w1 > 0 else 0.0, 0.0, 0.0))
            if vertex not in index_of:
                index_of[vertex] = len(positions)
                for store, value in zip((positions, normals, uvs, joints, weights), vertex):
                    store.append(value)
            order.append(index_of[vertex])
    out = Builder()
    attributes = {
        "POSITION": out.accessor(positions, "VEC3", FLOAT, ARRAY_BUFFER, bounds=True),
        "NORMAL": out.accessor(normals, "VEC3", FLOAT, ARRAY_BUFFER),
        "TEXCOORD_0": out.accessor(uvs, "VEC2", FLOAT, ARRAY_BUFFER)}
    count = len(positions)
    index_type = USHORT if count < 65536 else UINT
    indices = out.accessor(order, "SCALAR", index_type, ELEMENT_ARRAY_BUFFER)
    image_view = out.view(palette_png([colours[r] for r in roles]))
    doc: dict = {
        "asset": {"version": "2.0", "generator": "forjia model-sourcing make_model.py"},
        "scene": 0, "scenes": [{"name": name, "nodes": [0]}],
        "nodes": [{"name": name, "children": []}],
        "materials": [{"name": f"M_{name}", "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.9}}],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": NEAREST, "minFilter": NEAREST}],
        "images": [{"name": f"T_{name}_palette", "bufferView": image_view,
                    "mimeType": "image/png"}],
    }
    if glow:
        lit = out.view(palette_png([colours[r] if r in glow else "#000000" for r in roles]))
        doc["images"].append({"name": f"T_{name}_glow", "bufferView": lit,
                              "mimeType": "image/png"})
        doc["textures"].append({"sampler": 0, "source": 1})
        doc["materials"][0].update({"emissiveTexture": {"index": 1},
                                    "emissiveFactor": [GLOW] * 3})
    primitive = {"attributes": attributes, "indices": indices, "material": 0}
    if rig:
        attributes["JOINTS_0"] = out.accessor(joints, "VEC4", UBYTE, ARRAY_BUFFER)
        attributes["WEIGHTS_0"] = out.accessor(weights, "VEC4", FLOAT, ARRAY_BUFFER)
    return finish_gltf(name, doc, out, [primitive], rig, animations, lift)


def finish_gltf(name: str, doc: dict, out: Builder, primitives: list, rig: Rig | None,
                animations: dict | None, lift: float, face: tuple = ((), ())) -> bytes:
    """Adds the mesh, the skeleton and its clips to a document and packs the file.

    face: primitives with morph targets, which become a mesh of their own, and the names."""
    mesh_node = {"name": f"{name}_mesh", "mesh": 0}
    if rig:
        first = len(doc["nodes"])
        world = [add(p, (0, lift, 0)) for p in rig.world]
        for index, joint_name in enumerate(rig.names):
            parent = rig.parents[index]
            local = sub(world[index], world[parent]) if parent >= 0 else world[index]
            node = {"name": joint_name, "translation": list(local)}
            doc["nodes"].append(node)
            if parent >= 0:
                doc["nodes"][first + parent].setdefault("children", []).append(first + index)
            else:
                doc["nodes"][0]["children"].append(first + index)
        inverse = [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -p[0], -p[1], -p[2], 1) for p in world]
        doc["skins"] = [{"name": f"{name}_rig", "joints": list(range(first, first + len(world))),
                         "skeleton": first + rig.parents.index(-1),
                         "inverseBindMatrices": out.accessor(inverse, "MAT4", FLOAT)}]
        mesh_node["skin"] = 0
        if animations:
            doc["animations"] = animation_list(out, animations, first, rig, world)
    doc["meshes"] = [{"name": name, "primitives": primitives}]
    doc["nodes"][0]["children"].append(len(doc["nodes"]))
    doc["nodes"].append(mesh_node)
    if face[0]:
        doc["meshes"].append({"name": f"{name}_face", "primitives": list(face[0]),
                              "weights": [0.0] * len(face[1]),
                              "extras": {"targetNames": list(face[1])}})
        doc["nodes"][0]["children"].append(len(doc["nodes"]))
        doc["nodes"].append({**mesh_node, "name": f"{name}_face", "mesh": 1})
    return pack_glb(doc, out)


def pack_glb(doc: dict, out: Builder) -> bytes:
    """The bytes of a .glb file: the document, then the data the builder collected."""
    doc["accessors"], doc["bufferViews"] = out.accessors, out.views
    while len(out.blob) % 4:
        out.blob.append(0)
    doc["buffers"] = [{"byteLength": len(out.blob)}]
    text = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(out.blob)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<II", len(text), 0x4E4F534A)
            + text + struct.pack("<II", len(out.blob), 0x004E4942) + bytes(out.blob))


def animation_list(out: Builder, animations: dict, first: int, rig: Rig, world) -> list[dict]:
    """glTF animations from clips baked by model_clips.bake."""
    result = []
    for name, clip in animations.items():
        keys = clip["keys"]
        times = out.accessor([clip["length"] * k / (keys - 1) for k in range(keys)], "SCALAR",
                             FLOAT, bounds=True)
        samplers, channels = [], []
        for part, path, kind in (("rot", "rotation", "VEC4"), ("move", "translation", "VEC3"),
                                 ("scale", "scale", "VEC3")):
            for joint, values in clip[part].items():
                if part == "move":
                    parent = rig.parents[joint]
                    rest = sub(world[joint], world[parent]) if parent >= 0 else world[joint]
                    values = [add(rest, v) for v in values]
                samplers.append({"input": times, "interpolation": "LINEAR",
                                 "output": out.accessor(values, kind, FLOAT)})
                channels.append({"sampler": len(samplers) - 1,
                                 "target": {"node": first + joint, "path": path}})
        result.append({"name": name, "samplers": samplers, "channels": channels})
    return result


# ---------------------------------------------------------------- command line

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("kind", nargs="?", choices=KINDS)
    p.add_argument("--out", help=".glb file to write")
    p.add_argument("--name", help="object name (default: the file name)")
    p.add_argument("--height", type=float, help="metres (default by kind)")
    p.add_argument("--build", type=float, default=1.0, help="0.7 slim to 1.4 heavy")
    p.add_argument("--head", type=float, default=1.4, help="head size: 1 realistic, 1.5 cartoon")
    p.add_argument("--top", choices=TOPS, default="hair")
    p.add_argument("--palette", help="#rrggbb list: main, accent, skin, dark, hair, light")
    p.add_argument("--bible", help="style bible whose '## Palette' gives the colours")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--list", action="store_true", help="list the kinds and options")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--json", action="store_true")
    return p


DEFAULT_HEIGHT = {"humanoid": 1.7, "quadruped": 0.8, "barrel": 0.9, "bottle": 0.3,
                  "lantern": 0.45, "mushroom": 0.4, "tree": 4.0, "rock": 1.0}


def make(args) -> dict:
    if not args.kind or not args.out:
        raise InputError("give a kind and --out (or --list)")
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    if not 0.5 <= args.build <= 1.6 or not 0.8 <= args.head <= 2.5:
        raise InputError("--build must be 0.5-1.6 and --head 0.8-2.5")
    args.height = args.height or DEFAULT_HEIGHT[args.kind]
    if not 0.05 <= args.height <= 50:
        raise InputError("--height must be 0.05-50 metres")
    name = args.name or re.sub(r"[^A-Za-z0-9_]", "_", Path(args.out).stem) or "Model"
    colours = read_palette(args.palette, args.bible)
    rng = random.Random(args.seed)
    rig, anims = None, None
    if args.kind == "humanoid":
        mesh, rig = humanoid(args, colours, rng)
    elif args.kind == "quadruped":
        mesh, rig = quadruped(args, colours, rng)
    else:
        mesh = prop(args.kind, args, colours, rng)
    if rig:
        import model_clips  # it imports this module
        kind = "biped" if args.kind == "humanoid" else "quadruped"
        anims = model_clips.bake(model_clips.presets(kind, rig), rig, mesh, args.height)
    data = build_gltf(name, mesh, rig, colours, anims)
    if not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "kind": args.kind, "name": name, "triangles": len(mesh.tris),
            "joints": len(rig.names) if rig else 0, "animations": sorted(anims or {}),
            "height_m": args.height, "palette": colours, "bytes": len(data),
            "written": not args.dry_run}


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.list:
        data = {"characters": list(CHARACTERS), "props": list(PROPS), "tops": list(TOPS),
                "palette_roles": list(ROLES), "default_height_m": DEFAULT_HEIGHT}
        print(json.dumps({"ok": True, "data": data}, indent=2) if args.json else
              "\n".join(f"{k}: {v}" for k, v in data.items()))
        return 0
    try:
        data = make(args)
    except InputError as exc:
        print(json.dumps({"ok": False, "summary": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    summary = (f"{'Would write' if args.dry_run else 'Wrote'} {data['out']}: {data['kind']}, "
               f"{data['triangles']} triangles, {data['joints']} joints, "
               f"clips {', '.join(data['animations']) or 'none'}.")
    print(json.dumps({"ok": True, "summary": summary, "data": data}, indent=2) if args.json
          else summary)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)

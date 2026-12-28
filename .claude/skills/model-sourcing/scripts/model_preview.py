#!/usr/bin/env python3
"""Draw a .glb as a PNG sheet with no engine, browser or Blender, so an agent can look at it.

  python model_preview.py hero.glb --out hero.png                front, side, back, three-quarter
  python model_preview.py hero.glb --out hero-clips.png --clips  one row per clip, 6 poses each
  python model_preview.py hero.glb --out walk.png --clips walk,run --view side --poses 8
  python model_preview.py hero.glb --out shape.png --silhouette  black on white, for readability

Reads glTF 2.0 binary files whose buffers are inside the file: triangles, base colour (factor or
PNG texture), emissive palette, skins and animations. Every cell of a sheet has one scale, so
sizes compare. The grid is described in the JSON result (rows and columns). This is a check of
shape, colour and pose, not of the engine's light: capture the engine for the final look.
Prints one JSON object with --json. Exit codes: 0 written, 2 bad input. Python 3.10+, standard
library only.
"""

from __future__ import annotations

import argparse
import io
import json
import math
import struct
import sys
import traceback
import zlib
from pathlib import Path

from make_model import InputError, add, cross, dot, mul, norm, sub
from model_clips import qmul, turn

VIEWS = {"front": (0, 0), "side": (90, 0), "back": (180, 0), "three-quarter": (35, 18),
         "top": (0, 89)}
BACKGROUND, LINE = (214, 219, 226), (176, 184, 194)
LIGHT = norm((0.45, 0.8, 0.6))
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
CODES = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
MAX_TRIANGLES = 120000


# ---------------------------------------------------------------- reading

class Model:
    def __init__(self, path: Path) -> None:
        try:
            raw = path.read_bytes()
            magic, _, _ = struct.unpack_from("<4sII", raw)
            size, _ = struct.unpack_from("<II", raw, 12)
            self.doc = json.loads(raw[20:20 + size].decode("utf-8"))
            self.blob = raw[28 + size:]
        except (OSError, struct.error, ValueError) as exc:
            raise InputError(f"cannot read {path}: {exc}") from exc
        if magic != b"glTF":
            raise InputError(f"{path} is not a binary glTF (.glb)")
        self.images: dict[int, tuple] = {}
        self.parts = [part for i, node in enumerate(self.doc.get("nodes", [])) if "mesh" in node
                      for part in self.read_mesh(i, node)]
        if not self.parts:
            raise InputError(f"{path} has no triangles")
        if sum(len(p["index"]) for p in self.parts) // 3 > MAX_TRIANGLES:
            raise InputError(f"{path} has more than {MAX_TRIANGLES} triangles")

    def values(self, index: int) -> list:
        acc = self.doc["accessors"][index]
        view = self.doc["bufferViews"][acc["bufferView"]]
        width, code = WIDTH[acc["type"]], CODES[acc["componentType"]]
        fmt = struct.Struct(f"<{width}{code}")
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride", fmt.size)
        rows = [fmt.unpack_from(self.blob, start + i * stride) for i in range(acc["count"])]
        if acc.get("normalized"):
            top = {"b": 127, "B": 255, "h": 32767, "H": 65535}[code]
            rows = [tuple(v / top for v in row) for row in rows]
        return [row[0] for row in rows] if width == 1 else rows

    def read_mesh(self, node_index: int, node: dict) -> list[dict]:
        out = []
        for prim in self.doc["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4:
                continue
            attrs = prim["attributes"]
            points = self.values(attrs["POSITION"])
            index = self.values(prim["indices"]) if "indices" in prim else range(len(points))
            material = self.doc.get("materials", [{}])[prim.get("material", 0)]
            uv = self.values(attrs["TEXCOORD_0"]) if "TEXCOORD_0" in attrs else None
            pbr = material.get("pbrMetallicRoughness", {})
            factor = pbr.get("baseColorFactor", [0.8, 0.8, 0.8, 1]
                             if "baseColorTexture" not in pbr else [1, 1, 1, 1])
            out.append({
                "cut": {"MASK": material.get("alphaCutoff", 0.5), "BLEND": 0.4}.get(
                    material.get("alphaMode")),
                "node": node_index, "skin": node.get("skin"), "points": points,
                "index": list(index), "uv": uv, "factor": factor[:3],
                "normals": self.values(attrs["NORMAL"]) if "NORMAL" in attrs else None,
                "image": self.image(pbr.get("baseColorTexture")) if uv else None,
                "glow": self.image(material.get("emissiveTexture")) if uv else None,
                "shine": material.get("emissiveFactor", [0, 0, 0]),
                "joints": self.values(attrs["JOINTS_0"]) if "JOINTS_0" in attrs else None,
                "colours": self.values(attrs["COLOR_0"]) if "COLOR_0" in attrs else None,
                "bumps": self.image(material.get("normalTexture")) if uv else None,
                "orm": self.image(pbr.get("metallicRoughnessTexture")) if uv else None,
                "metal": pbr.get("metallicFactor", 1.0), "rough": pbr.get("roughnessFactor", 1.0),
                "weights": self.values(attrs["WEIGHTS_0"]) if "WEIGHTS_0" in attrs else None})
            part = out[-1]
            if part["image"] and part["image"][0] > 64 and part["normals"] and not part["colours"]:
                part["colours"] = [(1.0, 1.0, 1.0, 1.0)] * len(points)  # a photo: draw every pixel
        return out

    def image(self, ref: dict | None):
        if not ref:
            return None
        source = self.doc["textures"][ref["index"]].get("source")
        entry = self.doc["images"][source] if source is not None else {}
        if "bufferView" not in entry:
            return None  # a picture outside the file: the factor alone is drawn
        if source not in self.images:
            view = self.doc["bufferViews"][entry["bufferView"]]
            start = view.get("byteOffset", 0)
            self.images[source] = read_picture(self.blob[start:start + view["byteLength"]])
        return self.images[source]

    # ------------------------------------------------------------ posing

    def pose(self, clip: dict | None, share: float) -> dict[int, tuple]:
        """World (rotation, translation, scale) of every node at a share of a clip."""
        nodes = self.doc.get("nodes", [])
        local = [[tuple(n.get("rotation", (0, 0, 0, 1))), tuple(n.get("translation", (0, 0, 0))),
                  tuple(n.get("scale", (1, 1, 1)))] for n in nodes]
        if clip:
            tracks = [(c, clip["samplers"][c["sampler"]]) for c in clip["channels"]]
            end = max(self.values(s["input"])[-1] for _, s in tracks)
            for channel, sampler in tracks:
                times, values = self.values(sampler["input"]), self.values(sampler["output"])
                t, i = share * end, 0
                while i < len(times) - 2 and times[i + 1] < t:
                    i += 1
                if len(times) == 1:
                    value = values[0]
                else:
                    s = min(1.0, max(0.0, (t - times[i]) / ((times[i + 1] - times[i]) or 1)))
                    a, b = values[i], values[i + 1]
                    if len(a) == 4 and sum(x * y for x, y in zip(a, b)) < 0:
                        b = tuple(-x for x in b)
                    value = tuple(x + (y - x) * s for x, y in zip(a, b))
                    if len(value) == 4:
                        size = math.sqrt(sum(x * x for x in value)) or 1.0
                        value = tuple(x / size for x in value)
                slot = {"rotation": 0, "translation": 1, "scale": 2}.get(
                    channel["target"]["path"])
                if slot is not None:
                    local[channel["target"]["node"]][slot] = value
        world: dict[int, tuple] = {}
        children = {c for n in nodes for c in n.get("children", [])}
        stack = [(i, ((0, 0, 0, 1), (0, 0, 0), (1, 1, 1))) for i in range(len(nodes))
                 if i not in children]
        while stack:
            i, (pq, pt, ps) = stack.pop()
            q, t, s = local[i]
            world[i] = (qmul(pq, q), add(pt, turn(pq, tuple(a * b for a, b in zip(t, ps)))),
                        tuple(a * b for a, b in zip(ps, s)))
            stack += [(c, world[i]) for c in nodes[i].get("children", [])]
        return world

    def posed(self, clip: dict | None, share: float) -> list[tuple]:
        """Per part: world points, world normals (or None)."""
        world, out = self.pose(clip, share), []
        for part in self.parts:
            normals = part["normals"]
            if part["skin"] is None or not part["joints"]:
                q, t, s = world[part["node"]]
                points = [add(t, turn(q, tuple(a * b for a, b in zip(p, s))))
                          for p in part["points"]]
                out.append((points, [turn(q, n) for n in normals] if normals else None))
                continue
            skin = self.doc["skins"][part["skin"]]
            inverse = self.values(skin["inverseBindMatrices"])
            bones = [(*world[j], m) for j, m in zip(skin["joints"], inverse)]
            points, turned = [], []
            for i, p in enumerate(part["points"]):
                total, facing = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
                for joint, w in zip(part["joints"][i], part["weights"][i]):
                    if w <= 0:
                        continue
                    q, t, s, m = bones[joint]
                    local = tuple(m[a] * p[0] + m[4 + a] * p[1] + m[8 + a] * p[2] + m[12 + a]
                                  for a in range(3))
                    total = add(total, mul(add(t, turn(q, tuple(
                        a * b for a, b in zip(local, s)))), w))
                    if normals:
                        facing = add(facing, mul(turn(q, normals[i]), w))
                points.append(total)
                turned.append(facing)
            out.append((points, turned if normals else None))
        return out


def read_picture(data: bytes) -> tuple[int, int, int, list[bytes]]:
    """Any texture: PNG with the standard library, JPEG and the rest with Pillow when it is
    installed, else one neutral colour, so the shape can still be judged."""
    if data[:4] == b"\x89PNG" and data[24] == 8 and data[25] in (2, 6) and not data[28]:
        return read_png(data)
    try:
        from PIL import Image
    except ImportError:
        return 1, 1, 3, [bytes((176, 150, 134))]
    with Image.open(io.BytesIO(data)) as opened:
        opened.thumbnail((512, 512))
        picture = opened.convert("RGBA")
    raw, stride = picture.tobytes(), picture.width * 4
    return picture.width, picture.height, 4, [raw[y * stride:(y + 1) * stride]
                                              for y in range(picture.height)]


def read_png(data: bytes) -> tuple[int, int, int, list[bytes]]:
    """(width, height, channels, rows) of an 8-bit RGB or RGBA PNG without interlace."""
    width, height, depth, kind, _, _, lace = struct.unpack(">IIBBBBB", data[16:29])
    if depth != 8 or kind not in (2, 6) or lace:
        raise InputError("a texture is not an 8-bit RGB or RGBA PNG")
    pos, packed = 8, b""
    while pos + 8 <= len(data):
        size = int.from_bytes(data[pos:pos + 4], "big")
        if data[pos + 4:pos + 8] == b"IDAT":
            packed += data[pos + 8:pos + 8 + size]
        pos += 12 + size
    raw, n = zlib.decompress(packed), 3 if kind == 2 else 4
    stride, rows, last = width * n, [], bytes(width * n)
    for y in range(height):
        start = y * (stride + 1)
        method, row = raw[start], bytearray(raw[start + 1:start + 1 + stride])
        for x in range(stride):
            left, up = row[x - n] if x >= n else 0, last[x]
            corner = last[x - n] if x >= n else 0
            if method == 1:
                guess = left
            elif method == 2:
                guess = up
            elif method == 3:
                guess = (left + up) // 2
            elif method == 4:
                p = left + up - corner
                guess = min((abs(p - left), 0, left), (abs(p - up), 1, up),
                            (abs(p - corner), 2, corner))[2]
            else:
                break
            row[x] = (row[x] + guess) & 255
        last = bytes(row)
        rows.append(last)
    return width, height, n, rows


def texel(image, uv) -> tuple:
    width, height, n, rows = image
    x, y = int(uv[0] % 1.0 * width), int(uv[1] % 1.0 * height)
    return tuple(rows[y][x * n:x * n + 3])


def alpha(image, uv) -> float:
    width, height, n, rows = image
    if n < 4:
        return 1.0
    return rows[int(uv[1] % 1.0 * height)][int(uv[0] % 1.0 * width) * n + 3] / 255


# ---------------------------------------------------------------- drawing

def camera(view: str):
    yaw, pitch = (math.radians(a) for a in VIEWS[view])

    def look(p):
        x, z = p[0] * math.cos(yaw) - p[2] * math.sin(yaw), \
            p[0] * math.sin(yaw) + p[2] * math.cos(yaw)
        return (x, p[1] * math.cos(pitch) - z * math.sin(pitch),
                p[1] * math.sin(pitch) + z * math.cos(pitch))
    return look


def draw_cell(model: Model, posed, view: str, size: int, frame, silhouette: bool) -> list:
    """One cell as rows of RGB; frame is (centre x, centre y, metres across)."""
    look = camera(view)
    scale = size * 0.9 / frame[2]
    yaw, pitch = (math.radians(v) for v in VIEWS[view])
    eye = (math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))
    paper = (255, 255, 255) if silhouette else BACKGROUND
    canvas = [[paper] * size for _ in range(size)]
    depth = [[-1e9] * size for _ in range(size)]
    if not silhouette and view != "top":
        floor = int(size / 2 + frame[1] * scale)
        if 0 <= floor < size:
            canvas[floor] = [LINE] * size
    for part, (points, normals) in zip(model.parts, posed):
        seen = [look(p) for p in points]
        flat = [(size / 2 + (p[0] - frame[0]) * scale, size / 2 - (p[1] - frame[1]) * scale, p[2])
                for p in seen]
        index = part["index"]
        for f in range(0, len(index) - 2, 3):
            i, j, k = index[f:f + 3]
            a, b, c = flat[i], flat[j], flat[k]
            if part["colours"] and not silhouette:
                shade_triangle(canvas, depth, part, points, normals, (i, j, k), (a, b, c), eye)
                continue
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if area >= 0:  # back face (screen Y points down)
                continue
            colour = (0, 0, 0)
            if not silhouette:
                face = norm(cross(sub(points[j], points[i]), sub(points[k], points[i])))
                if normals:
                    face = norm(add(add(normals[i], normals[j]), normals[k]))
                base = [v * 255 for v in part["factor"]]
                if part["image"]:
                    tint = texel(part["image"], part["uv"][i])
                    base = [t * v for t, v in zip(tint, part["factor"])]
                lit = 0.5 + 0.12 * face[1] + 0.5 * max(0.0, dot(face, LIGHT))
                colour = tuple(min(255, int(v * lit)) for v in base)
                if part["glow"]:
                    shine = texel(part["glow"], part["uv"][i])
                    if any(shine):
                        colour = tuple(min(255, int(v * .5 + g * f)) for v, g, f in
                                       zip(colour, shine, part["shine"]))
            top, bottom = max(0, math.ceil(min(a[1], b[1], c[1]) - .5)), \
                min(size - 1, math.floor(max(a[1], b[1], c[1]) - .5))
            for y in range(top, bottom + 1):
                cuts = []
                for p, q in ((a, b), (b, c), (c, a)):
                    if (p[1] <= y + .5) != (q[1] <= y + .5):
                        t = (y + .5 - p[1]) / (q[1] - p[1])
                        cuts.append((p[0] + (q[0] - p[0]) * t, p[2] + (q[2] - p[2]) * t))
                if len(cuts) < 2:
                    continue
                (x0, z0), (x1, z1) = sorted(cuts)
                slope = (z1 - z0) / (x1 - x0) if x1 - x0 > 1e-9 else 0.0
                line, near = canvas[y], depth[y]
                for x in range(max(0, math.ceil(x0 - .5)), min(size - 1, math.ceil(x1 - 1.5)) + 1):
                    z = z0 + (x + .5 - x0) * slope
                    if z > near[x]:
                        near[x], line[x] = z, colour
    return canvas


def shade_triangle(canvas, depth, part, points, normals, corners, flat, eye) -> None:
    """A PBR triangle, pixel by pixel: textures, vertex colours, bumps and a soft highlight."""
    a, b, c = flat
    area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if area >= 0:
        return
    size, i, j, k = len(canvas), *corners
    uv, bumps = part["uv"], part["bumps"]
    if bumps:  # directions of U and V on the surface
        e1, e2 = sub(points[j], points[i]), sub(points[k], points[i])
        (u0, v0), (u1, v1), (u2, v2) = uv[i], uv[j], uv[k]
        det = (u1 - u0) * (v2 - v0) - (u2 - u0) * (v1 - v0)
        if abs(det) < 1e-12:
            bumps = None
        else:
            along = norm(mul(sub(mul(e1, v2 - v0), mul(e2, v1 - v0)), 1 / det))
            # texture rows go down, so +Y of a normal map points towards smaller V
            across = norm(mul(sub(mul(e2, u1 - u0), mul(e1, u2 - u0)), -1 / det))
    half = norm(add(LIGHT, eye))
    top, bottom = max(0, math.ceil(min(a[1], b[1], c[1]) - .5)), \
        min(size - 1, math.floor(max(a[1], b[1], c[1]) - .5))
    left, right = max(0, math.ceil(min(a[0], b[0], c[0]) - .5)), \
        min(size - 1, math.floor(max(a[0], b[0], c[0]) - .5))
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            px, py = x + .5, y + .5
            r = ((px - a[0]) * (c[1] - a[1]) - (py - a[1]) * (c[0] - a[0])) / area
            s = ((b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])) / area
            q = 1 - r - s
            if r < -1e-6 or s < -1e-6 or q < -1e-6:
                continue
            z = a[2] * q + b[2] * r + c[2] * s
            if z <= depth[y][x]:
                continue
            if part["cut"] and uv and part["image"]:  # hair, lashes and fur are cut out
                shade = part["colours"][i][3] if len(part["colours"][i]) > 3 else 1
                if shade * alpha(part["image"], tuple(
                        uv[i][m] * q + uv[j][m] * r + uv[k][m] * s for m in (0, 1))) < part["cut"]:
                    continue
            depth[y][x] = z
            n = norm(add(add(mul(normals[i], q), mul(normals[j], r)), mul(normals[k], s)))
            colour = [f * (part["colours"][i][m] * q + part["colours"][j][m] * r
                           + part["colours"][k][m] * s) for m, f in enumerate(part["factor"])]
            metal, rough, at = part["metal"], part["rough"], None
            if uv:
                at = tuple(uv[i][m] * q + uv[j][m] * r + uv[k][m] * s for m in (0, 1))
            if at and part["image"]:
                colour = [v * (t / 255) ** 2.2 for v, t in zip(colour, texel(part["image"], at))]
            if at and part["orm"]:
                _, g, m = texel(part["orm"], at)
                rough, metal = rough * g / 255, metal * m / 255
            if at and bumps:
                nx, ny, nz = (v / 127.5 - 1 for v in texel(bumps, at))
                n = norm(add(add(mul(along, nx), mul(across, ny)), mul(n, nz)))
            lit = 0.42 + 0.16 * n[1] + 1.1 * max(0.0, dot(n, LIGHT))
            power = 2 / max(0.02, rough) ** 3
            shine = max(0.0, dot(n, half)) ** power * (1 - rough) ** 2 * 2.5
            sky = 0.25 + 0.75 * max(0.0, 2 * n[1] * dot(n, eye) - eye[1] + 0.35)  # what it mirrors
            canvas[y][x] = tuple(min(255, int(255 * min(1.0, (
                v * lit * (1 - 0.75 * metal) + v * metal * sky * 0.9
                + shine * (v * metal + 0.3 * (1 - metal)) + v * e) ** (1 / 2.2))))
                                 for v, e in zip(colour, part["shine"]))


def png(rows: list) -> bytes:
    raw = b"".join(b"\0" + bytes(v for px in row for v in px) for row in rows)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b""))


def preview(args) -> dict:
    model = Model(Path(args.model))
    clips = {a.get("name", f"clip{i}"): a for i, a in enumerate(model.doc.get("animations", []))}
    if args.clips is not None:
        names = [n.strip() for n in args.clips.split(",") if n.strip()] or list(clips)
        unknown = sorted(set(names) - set(clips))
        if unknown or not names:
            raise InputError(f"no clip {', '.join(unknown) or 'at all'}; the model has "
                             f"{', '.join(clips) or 'none'}")
        view = args.view or "three-quarter"
        shares = [i / (args.poses - 1) if args.poses > 1 else 0 for i in range(args.poses)]
        rows = names
        columns = [f"{round(s * 100)} %" for s in shares]
        cells = [[(model.posed(clips[n], s), view) for s in shares] for n in names]
    else:
        views = [args.view] if args.view else ["front", "side", "back", "three-quarter"]
        rest = model.posed(None, 0)
        rows, columns, cells = ["rest"], views, [[(rest, v) for v in views]]
    boxes = []
    for posed, view in (cell for row in cells for cell in row):
        look = camera(view)
        flat = [look(p) for points, _ in posed for p in points]
        boxes.append([f(p[a] for p in flat) for a in (0, 1) for f in (min, max)])
    low_y, high_y = min(b[2] for b in boxes), max(b[3] for b in boxes)
    across = max([high_y - low_y] + [b[1] - b[0] for b in boxes]) or 1.0
    grid = []
    for r, row in enumerate(cells):
        drawn = []
        for c, (posed, view) in enumerate(row):
            box = boxes[r * len(row) + c]
            frame = ((box[0] + box[1]) / 2, (low_y + high_y) / 2, across)
            drawn.append(draw_cell(model, posed, view, args.size, frame, args.silhouette))
        grid += [[px for cell in drawn for px in cell[y]] for y in range(args.size)]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(png(grid))
    return {"out": args.out, "rows": rows, "columns": columns, "clips": list(clips),
            "metres_per_cell": round(across / 0.9, 3)}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    p.add_argument("model")
    p.add_argument("--out", required=True)
    p.add_argument("--clips", nargs="?", const="", metavar="A,B",
                   help="draw clips instead of views (default: every clip)")
    p.add_argument("--poses", type=int, default=6, help="poses per clip (default 6)")
    p.add_argument("--view", choices=sorted(VIEWS))
    p.add_argument("--size", type=int, default=256, help="pixels per cell (default 256)")
    p.add_argument("--silhouette", action="store_true")
    p.add_argument("--json", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if not 32 <= args.size <= 1024 or not 1 <= args.poses <= 24:
            raise InputError("--size must be 32-1024 and --poses 1-24")
        data = preview(args)
    except (InputError, KeyError, IndexError, struct.error, zlib.error) as exc:
        message = str(exc) if isinstance(exc, InputError) else f"cannot draw this file: {exc!r}"
        print(json.dumps({"ok": False, "summary": message}) if args.json else f"error: {message}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    summary = (f"Wrote {data['out']}: rows {', '.join(data['rows'])}; columns "
               f"{', '.join(data['columns'])}.")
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

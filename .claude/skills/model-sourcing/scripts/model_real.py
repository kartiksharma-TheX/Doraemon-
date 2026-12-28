"""The realistic finish of model_kit.py: denser rounded shapes, PBR materials and soft occlusion.

One primitive per material. A material is a surface of model_surface.py (or a downloaded PBR
folder) multiplied by a palette colour; its + and - shades and the baked ambient occlusion are
vertex colours, so a model keeps few materials. Not a command.
"""

from __future__ import annotations

import itertools
import json
import math
import random
import zlib
from pathlib import Path

import make_model as base
import model_surface
from make_model import FLOAT, InputError, add, cross, dot, mul, norm, sub

AO_CELLS = 44         # cells of the occlusion grid along the longest side
AO_RAYS = 14
AO_DARK = 0.62        # how much of the light a fully hidden point loses
WRAPPED = {"tube", "lathe"}
STEPS = {"tube": 3, "lathe": 4, "torus": 3}


# ---------------------------------------------------------------- denser shapes

def spline(rows: list[tuple], pieces: int) -> list[tuple]:
    """Rows of numbers joined by a curve (monotone, so a radius never overshoots)."""
    if len(rows) < 3:
        return rows
    slopes = []
    for i in range(len(rows)):
        a, b, c = rows[max(i - 1, 0)], rows[i], rows[min(i + 1, len(rows) - 1)]
        row = []
        for x, y, z in zip(a, b, c):
            one, two = y - x, z - y
            row.append(0.0 if one * two <= 0 else 2 * one * two / (one + two))
        slopes.append(row)
    out = []
    for i in range(len(rows) - 1):
        for k in range(pieces):
            t = k / pieces
            h1, h2 = 2 * t ** 3 - 3 * t * t + 1, t ** 3 - 2 * t * t + t
            h3, h4 = -2 * t ** 3 + 3 * t * t, t ** 3 - t * t
            out.append(tuple(h1 * p + h2 * m + h3 * q + h4 * n for p, m, q, n in
                             zip(rows[i], slopes[i], rows[i + 1], slopes[i + 1])))
    return [*out, tuple(rows[-1])]


def rounded(points: list, corner: float = 0.55) -> list:
    """An outline with its blunt corners cut into curves; sharp points stay sharp."""
    for _ in range(2):
        new = []
        for i, p in enumerate(points):
            a, c = points[i - 1], points[(i + 1) % len(points)]
            one, two = (p[0] - a[0], p[1] - a[1], 0), (c[0] - p[0], c[1] - p[1], 0)
            if dot(norm(one), norm(two)) < corner:
                new.append(p)
            else:
                new += [(p[0] - one[0] * 0.25, p[1] - one[1] * 0.25),
                        (p[0] + two[0] * 0.25, p[1] + two[1] * 0.25)]
        points = new
    return points


def denser(part: dict, own: bool) -> dict:
    """own: the spec was written for this finish, so its blends keep their detail.

    The part with more sides and curved paths; a part keeps "sides" under 6 (planks, prisms)."""
    kind, out = part["shape"], dict(part)
    if kind in STEPS and part.get("sides", 8) >= 6:
        out["sides"] = min(48, int(part.get("sides", 8) * STEPS[kind]))
        if kind == "torus":
            out["tube_sides"] = min(24, int(part.get("tube_sides", 6) * 2))
    if kind == "tube" and part.get("sides", 8) >= 6 and len(part.get("path", [])) > 2 \
            and not part.get("joints"):
        out["path"] = [list(r) for r in spline([tuple(r) for r in part["path"]], 4)]
    if kind == "blob":
        rough = part.get("rough", 0)
        out["detail"] = 4 if not rough else part.get("detail", 2)
    if kind == "blend" and not own:
        out["detail"] = min(96, round(part.get("detail", 26) * 1.7))
    if kind == "extrude" and len(part.get("points", [])) > 5:
        out["points"] = [list(p) for p in rounded([tuple(p) for p in part["points"]])]
    if kind == "box" and "bevel" not in part and isinstance(part.get("size"), list):
        out["bevel"] = min(0.012, min(part["size"]) * 0.08)
    return out


def bump(shape, normals, amount: float, size: float, seed: int):
    """Push every vertex along its normal by smooth noise with bumps of a size."""
    rng = random.Random(seed)
    table = [rng.random() * 2 - 1 for _ in range(4096)]

    def noise(p):
        cell = [math.floor(c) for c in p]
        part = [c - f for c, f in zip(p, cell)]
        soft = [t * t * (3 - 2 * t) for t in part]
        total = 0.0
        for i, j, k in itertools.product((0, 1), repeat=3):
            value = table[((cell[0] + i) * 73 + (cell[1] + j) * 179 + (cell[2] + k) * 283) & 4095]
            total += value * (soft[0] if i else 1 - soft[0]) * (soft[1] if j else 1 - soft[1]) \
                * (soft[2] if k else 1 - soft[2])
        return total
    sums = [(0.0, 0.0, 0.0)] * len(shape.verts)
    for face, given in zip(shape.faces, normals):
        for i, n in zip(face, given):
            sums[i] = add(sums[i], n)
    shape.verts = [add(p, mul(norm(n), amount * (noise(mul(p, 1 / size)) + 0.5 * noise(
        mul(p, 2.1 / size))))) for p, n in zip(shape.verts, sums)]


# ---------------------------------------------------------------- texture coordinates

def face_uvs(kind: str, local: list, faces: list) -> list[tuple]:
    """Three (u, v) in metres per triangle: wrapped about a long round part, else flat on the
    side it faces. V runs along the part's longest axis, the way the grain goes."""
    low = [min(p[a] for p in local) for a in range(3)]
    high = [max(p[a] for p in local) for a in range(3)]
    spans = [h - lo for lo, h in zip(low, high)]
    long = max(range(3), key=lambda a: (spans[a], a == 1))
    if kind == "lathe":
        long = 1
    others = [a for a in range(3) if a != long]
    middle = [(lo + h) / 2 for lo, h in zip(low, high)]
    wrap = kind in WRAPPED and spans[long] > 1.2 * max(spans[a] for a in others)
    radius = sum(spans[a] for a in others) / 4
    around = 2 * math.pi * radius
    out = []
    for face in faces:
        a, b, c = (local[i] for i in face)
        normal = cross(sub(b, a), sub(c, a))
        facing = max(range(3), key=lambda x: abs(normal[x]))
        if wrap and facing != long:
            turns = [math.atan2(p[others[1]] - middle[others[1]], p[others[0]] - middle[others[0]])
                     / (2 * math.pi) for p in (a, b, c)]
            if max(turns) - min(turns) > 0.5:
                turns = [t + 1 if t < 0 else t for t in turns]
            out.append(tuple((t, p[long], around) for t, p in zip(turns, (a, b, c))))
            continue
        v_axis = long if facing != long else others[1]
        u_axis = next(x for x in range(3) if x not in (facing, v_axis))
        out.append(tuple((p[u_axis], p[v_axis], 0.0) for p in (a, b, c)))
    return out


# ---------------------------------------------------------------- occlusion

def occlusion(tris: list[tuple]) -> dict:
    """{(point, normal) rounded: light 0-1} from rays through a grid of the filled cells."""
    points = [p for t in tris for p in t[:3]]
    low = [min(p[a] for p in points) for a in range(3)]
    span = max(max(p[a] for p in points) - low[a] for a in range(3)) or 1.0
    cell = span / AO_CELLS
    filled = set()
    for a, b, c, *_ in tris:
        steps = max(1, math.ceil(max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
                                 / cell * 1.3))
        for i in range(steps + 1):
            for j in range(steps + 1 - i):
                u, v = i / steps, j / steps
                w = 1 - u - v
                filled.add((int((a[0] * w + b[0] * u + c[0] * v - low[0]) / cell),
                            int((a[1] * w + b[1] * u + c[1] * v - low[1]) / cell),
                            int((a[2] * w + b[2] * u + c[2] * v - low[2]) / cell)))
    rays = []
    for i in range(AO_RAYS):  # even directions over the half-sphere, more of them near the normal
        z = math.sqrt(1 - (i + 0.5) / AO_RAYS * 0.92)
        r, turn = math.sqrt(1 - z * z), i * 2.399963
        rays.append((r * math.cos(turn), r * math.sin(turn), z))
    light = {}
    for tri in tris:
        for p, n in zip(tri[:3], tri[5]):
            key = ao_key(p, n)
            if key in light:
                continue
            side = norm(cross((0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0), n))
            up = cross(n, side)
            start = [(p[a] - low[a]) / cell + n[a] * 1.9 for a in range(3)]
            hidden = 0.0
            for x, y, z in rays:
                d = [side[a] * x + up[a] * y + n[a] * z for a in range(3)]
                for k in range(8):
                    reach = k * 1.1
                    if (int(start[0] + d[0] * reach), int(start[1] + d[1] * reach),
                            int(start[2] + d[2] * reach)) in filled:
                        hidden += 1 - k / 9
                        break
            light[key] = 1 - AO_DARK * min(1.0, hidden / AO_RAYS * 1.15)
    # the grid is coarse: average each corner with its neighbours a few times
    links: dict[tuple, set] = {}
    for tri in tris:
        keys = [ao_key(p, n) for p, n in zip(tri[:3], tri[5])]
        if max(math.dist(tri[0], tri[1]), math.dist(tri[1], tri[2])) < cell * 1.5:
            for i in range(3):
                links.setdefault(keys[i], set()).update((keys[i - 1], keys[i - 2]))
    for _ in range(4):
        light = {**light, **{k: 0.4 * light[k] + 0.6 * sum(light[n] for n in near) / len(near)
                             for k, near in links.items()}}
    return light


def ao_key(p, n) -> tuple:
    return (round(p[0], 4), round(p[1], 4), round(p[2], 4),
            round(n[0] * 3), round(n[1] * 3), round(n[2] * 3))


# ---------------------------------------------------------------- materials

def linear(value: str) -> tuple:
    def channel(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(channel(int(value[i:i + 2], 16)) for i in (1, 3, 5))


class Materials:
    """What each colour name is made of, and the glTF materials a model ends up with."""

    def __init__(self, chosen: dict, folder: Path | None, texture: int, seed: int) -> None:
        if not isinstance(chosen, dict):
            raise InputError("materials maps colour names to a surface or an object")
        self.chosen, self.folder, self.texture, self.seed = chosen, folder, texture, seed
        self.entries: dict[str, dict] = {}
        for name, value in chosen.items():
            self.check(name, value)

    def child(self, chosen: dict) -> Materials:
        """The materials of a model used inside this one: its own choices, the same registry."""
        inner = Materials(chosen, self.folder, self.texture, self.seed)
        inner.entries = self.entries
        return inner

    @staticmethod
    def check(name, value) -> None:
        entry = value if isinstance(value, dict) else {"surface": value}
        if set(entry) - {"surface", "folder", "tile", "rough", "metal", "bump", "alpha"}:
            raise InputError(f"material {name}: surface or folder, with tile, rough, metal, bump, "
                             "alpha")
        if "folder" not in entry and entry.get("surface") not in model_surface.SURFACES:
            raise InputError(f"material {name}: surface must be one of "
                             f"{', '.join(model_surface.SURFACES)}")
        for key, top in (("rough", 1), ("metal", 1), ("alpha", 1), ("bump", 4), ("tile", 100)):
            if key in entry and (not isinstance(entry[key], (int, float))
                                 or not 0 <= entry[key] <= top
                                 or (key == "tile" and not entry[key])):
                raise InputError(f"material {name}: {key} is a number from 0 to {top}")

    def key(self, stem: str, glow: bool) -> str:
        """surface|colour name|glow, the name of one glTF material."""
        value = self.chosen.get(stem, model_surface.guess(stem))
        entry = {"surface": value} if isinstance(value, str) else value
        surface = "plain" if glow else entry.get("surface", "folder")
        key = f"{surface}|{stem}|{'glow' if glow else ''}"
        self.entries[key] = {} if glow else entry
        return key


def build_gltf(name: str, mesh, rig, cells: dict, animations: dict, materials: Materials,
               scale: float) -> bytes:
    """cells: triangle colour key -> (material key, shaded colour)."""
    lift = -min(p[1] for tri in mesh.tris for p in tri[:3])
    light = occlusion(mesh.tris)
    groups: dict[str, list] = {}
    for tri in mesh.tris:
        groups.setdefault(cells[tri[3]][0], []).append(tri)
    # one material per surface, whatever the colours: every material is one more draw call.
    # What gives light keeps its own, because vertex colours do not tint it.
    merged: dict[tuple, list] = {}
    for key, tris in groups.items():
        surface, stem, glow = key.split("|")
        own = stem if glow or surface == "gem" else ""
        merged.setdefault((surface, json.dumps(materials.entries[key], sort_keys=True), own),
                          []).append((key, tris))
    out = base.Builder()
    doc = {"asset": {"version": "2.0", "generator": "forjia model-sourcing model_kit.py"},
           "scene": 0, "scenes": [{"name": name, "nodes": [0]}],
           "nodes": [{"name": name, "children": []}], "materials": [], "textures": [],
           "samplers": [{"magFilter": model_surface.LINEAR, "minFilter": 9987,
                         "wrapS": 10497, "wrapT": 10497}], "images": []}
    pictures: dict[tuple, int] = {}
    primitives = []
    for members in merged.values():
        tris = [t for _, some in members for t in some]
        surface, stem, glow = max(members, key=lambda m: len(m[1]))[0].split("|")
        entry = materials.entries[members[0][0]]
        metal = entry.get("metal", model_surface.SURFACES.get(surface, (1, 0, 0))[1])
        shades = {}
        for _, some in members:
            own = {t[3]: linear(cells[t[3]][1]) for t in some}
            top = max(max(s) for s in own.values())
            if metal and 0 < top < 0.45:  # bare metal is never dark: roughness makes it dull
                own = {k: tuple(min(1.0, c * 0.45 / top) for c in s) for k, s in own.items()}
            shades |= own
        # the brightest shade in use is the material's colour; the others are darker vertices
        factor = tuple(max(1e-3, *(s[a] for s in shades.values())) for a in range(3))
        tile = float(entry.get("tile", model_surface.SURFACES.get(surface, (1.0,))[0]))
        index_of, order = {}, []
        store = [[], [], [], [], [], []]  # position, normal, uv, colour, joints, weights
        for a, b, c, colour, wts, normals, uvs, label in tris:
            shift = (zlib.crc32(label.encode()) % 997 / 997, zlib.crc32(label.encode()) % 991 / 991)
            tint = tuple(s / f for s, f in zip(shades[colour], factor))
            for p, weight, n, (u, v, around) in zip((a, b, c), wts, normals, uvs):
                (j0, w0), (j1, w1) = weight
                total = (w0 + w1) or 1.0
                if around:  # whole tiles about a round part, so it has no seam
                    u *= max(1, round(around * scale / tile))
                else:
                    u = u * scale / tile
                shade = light[ao_key(p, n)]
                vertex = (add(p, (0, lift, 0)), n,
                          (round(u + shift[0], 5), round(shift[1] - v * scale / tile, 5)),
                          (*(max(0, min(65535, round(t * shade * 65535))) for t in tint), 65535),
                          (j0, j1 if w1 > 0 else 0, 0, 0),
                          (w0 / total, w1 / total if w1 > 0 else 0.0, 0.0, 0.0))
                if vertex not in index_of:
                    index_of[vertex] = len(store[0])
                    for column, value in zip(store, vertex):
                        column.append(value)
                order.append(index_of[vertex])
        attributes = {
            "POSITION": out.accessor(store[0], "VEC3", FLOAT, base.ARRAY_BUFFER, bounds=True),
            "NORMAL": out.accessor(store[1], "VEC3", FLOAT, base.ARRAY_BUFFER),
            "COLOR_0": out.accessor(store[3], "VEC4", base.USHORT, base.ARRAY_BUFFER,
                                    normalized=True)}
        if surface not in ("plain", "glass"):
            attributes["TEXCOORD_0"] = out.accessor(store[2], "VEC2", FLOAT, base.ARRAY_BUFFER)
        if rig:
            attributes["JOINTS_0"] = out.accessor(store[4], "VEC4", base.UBYTE, base.ARRAY_BUFFER)
            attributes["WEIGHTS_0"] = out.accessor(store[5], "VEC4", FLOAT, base.ARRAY_BUFFER)
        kind = base.USHORT if len(store[0]) < 65536 else base.UINT
        primitives.append({"attributes": attributes, "material": len(doc["materials"]),
                           "indices": out.accessor(order, "SCALAR", kind,
                                                   base.ELEMENT_ARRAY_BUFFER)})
        doc["materials"].append(material(f"M_{name}_{stem.strip('#')}", surface, entry, factor,
                                         glow, metal, materials, doc, out, pictures))
    if not doc["textures"]:
        for unused in ("textures", "images", "samplers"):
            del doc[unused]
    return base.finish_gltf(name, doc, out, primitives, rig, animations, lift)


def material(title, surface, entry, colour, glow, metal, materials, doc, out, pictures):
    """One glTF material; its pictures are shared by every material of the same surface."""
    pbr = {"baseColorFactor": [round(c, 5) for c in colour] + [1.0],
           "metallicFactor": float(metal), "roughnessFactor": float(entry.get("rough", 1.0))}
    made = {"name": title, "pbrMetallicRoughness": pbr}
    if glow:
        pbr["roughnessFactor"] = 0.6
        made["emissiveFactor"] = [round(c * base.GLOW, 5) for c in colour]
        return made
    if surface in ("plain", "glass"):
        pbr["roughnessFactor"] = float(entry.get("rough", 0.06 if surface == "glass" else 0.35))
        alpha = float(entry.get("alpha", 0.45 if surface == "glass" else 1.0))
        if alpha < 1:
            pbr["baseColorFactor"][3] = alpha
            made["alphaMode"] = "BLEND"
        return made
    source = entry.get("folder", surface)
    if source not in pictures:
        if "folder" in entry:
            found = model_surface.folder_maps((materials.folder or Path()) / entry["folder"])
        else:
            found = model_surface.maps(surface, materials.texture, materials.seed)
        pictures[source] = {}
        for kind, (data, mime) in found.items():
            pictures[source][kind] = len(doc["textures"])
            doc["textures"].append({"sampler": 0, "source": len(doc["images"])})
            doc["images"].append({"name": f"T_{Path(str(source)).name}_{kind}",
                                  "bufferView": out.view(data), "mimeType": mime})
    found = pictures[source]
    pbr["baseColorTexture"] = {"index": found["colour"]}
    if "orm" in found:
        pbr["metallicRoughnessTexture"] = {"index": found["orm"]}
        made["occlusionTexture"] = {"index": found["orm"]}
        if "folder" in entry and "metal" not in entry:
            pbr["metallicFactor"] = 1.0
    elif "folder" in entry:
        pbr["roughnessFactor"] = float(entry.get("rough", 0.8))
    if "normal" in found:
        made["normalTexture"] = {"index": found["normal"], "scale": float(entry.get("bump", 1.0))}
    if surface == "gem":
        made["emissiveFactor"] = [round(c * 0.12, 5) for c in colour]
    return made

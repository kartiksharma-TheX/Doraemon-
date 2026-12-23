#!/usr/bin/env python3
"""Build almost any object, creature or vehicle as a .glb from a JSON list of parts.

  python model_kit.py list                                 ready recipes, shapes and rigs
  python model_kit.py recipe spider --out art-source/spider/spider.json
  python model_kit.py build art-source/spider/spider.json --out creatures/spider/spider.glb \
      --bible docs/style-bible.md --height 0.8
  python model_kit.py joints art-source/knight/knight.json  joint names and positions
  python model_preview.py creatures/spider/spider.glb --out spider.png --clips

Start from the nearest recipe, change its parts and colours to the game's own design, build,
look at the preview, repeat. The spec format (shapes, colours, joints, clips) is in
references/model-kit-spec.md. The .glb is glTF 2.0 like make_model.py's: one mesh, Y up, front
+Z, metres, origin at the feet, clips by rig. The stylised finish (default) has one material with
a palette texture; --finish realistic rounds the shapes and gives each surface (skin, cloth, bark,
steel...) a PBR material with relief, and shades the creases.

build reports triangles, joints and clips, and fails on a part that floats in the air away from
the rest (mark a deliberate one "floats": true) or a model over --max-triangles.
Prints one JSON object with --json. --dry-run writes nothing. Exit codes: 0 written, 1 a check
failed (nothing written), 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import traceback
import zlib
from pathlib import Path

import make_model as base
import model_clips
import model_real
import model_shapes as shapes
from make_model import InputError, add, mul, sub

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes"
SHAPES = ("tube", "lathe", "box", "extrude", "blob", "torus", "leaves", "blend", "use")
SPEC_KEYS = {"name", "about", "height", "palette", "base", "rig", "joints", "parts", "clips",
             "shading", "finish", "materials"}
COMMON_KEYS = {"shape", "note", "colour", "glow", "joint", "anchor", "at", "rot", "scale",
               "mirror", "repeat", "ring", "paint", "shading", "floats", "bump"}
SHAPE_KEYS = {"tube": {"path", "sides", "caps", "joints", "spin"}, "lathe": {"profile", "sides"},
              "box": {"size", "bevel", "taper"}, "extrude": {"points", "depth", "bevel"},
              "blob": {"radii", "detail", "rough", "seed"},
              "torus": {"radius", "thickness", "sides", "tube_sides", "arc"},
              "leaves": {"radii", "count", "leaf", "hollow", "seed"},
              "blend": {"items", "smooth", "detail"}, "use": {"model", "colours"}}
MAX_USE_DEPTH = 4
MAX_COPIES = 64
FINISHES = {"stylised": 20000, "realistic": 80000}  # triangle limit of a hero, common practice
TEXTURES = (128, 256, 512, 1024)
FLOAT_GAP = 0.015      # share of the model's size two parts may be apart and still touch


# ---------------------------------------------------------------- reading the spec

def read_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the spec {path}: {exc}") from exc
    if not isinstance(spec, dict) or not (spec.get("parts") or spec.get("base")):
        raise InputError(f"{path}: a spec is an object with 'parts' (or a 'base')")
    unknown = sorted(set(spec) - SPEC_KEYS)
    if unknown:
        raise InputError(f"{path}: unknown keys {', '.join(unknown)}")
    return spec


def recipe_path(name: str, near: Path | None = None) -> Path:
    if near and name.endswith(".json"):
        return near / name
    path = RECIPES / f"{name}.json"
    if not re.fullmatch(r"[a-z0-9-]+", name) or not path.is_file():
        raise InputError(f"no recipe {name!r}; run 'model_kit.py list'")
    return path


def vector(value, what: str, size: int = 3) -> tuple:
    if not isinstance(value, (list, tuple)) or len(value) != size or not all(
            isinstance(v, (int, float)) and math.isfinite(v) for v in value):
        raise InputError(f"{what} must be {size} numbers")
    return tuple(float(v) for v in value)


def number(part: dict, key: str, default=None) -> float:
    value = part.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise InputError(f"{part.get('shape', 'spec')}: '{key}' must be a number")
    return float(value)


# ---------------------------------------------------------------- colours

class Colours:
    """Named palette colours, their + and - shades, and the cells the model really uses."""

    def __init__(self, named: dict[str, str]) -> None:
        self.named = named
        self.cells: dict[str, str] = {}
        self.glow: set[str] = set()
        self.materials: model_real.Materials | None = None  # set for the realistic finish
        self.surfaces: dict[str, tuple] = {}  # colour key -> (material key, shaded colour)
        self.alias: dict[str, str] = {}       # renamed colours keep the outer model's material

    def child(self, own: dict, renamed: dict, materials: dict) -> Colours:
        """The colours of a used model: roles follow this palette, its other names keep theirs."""
        named = {**{k: v for k, v in own.items() if k not in base.ROLES}, **self.named}
        for name, target in renamed.items():
            named[name] = self.hex(target)
        inner = Colours(named)
        inner.cells, inner.glow, inner.surfaces = self.cells, self.glow, self.surfaces
        if self.materials:
            inner.materials = self.materials.child(materials)
            inner.alias = {k: self.material(v.rstrip("+-")) for k, v in renamed.items()}
        return inner

    def hex(self, name: str) -> str:
        stem = str(name).rstrip("+-")
        steps = str(name)[len(stem):]
        value = stem if re.fullmatch(r"#[0-9a-fA-F]{6}", stem) else self.named.get(stem)
        if value is None:
            raise InputError(f"no colour {stem!r}; use {', '.join(self.named)} or #rrggbb")
        for step in steps:
            rgb = [int(value[i:i + 2], 16) for i in (1, 3, 5)]
            rgb = [c + (255 - c) * 0.22 for c in rgb] if step == "+" else [c * 0.72 for c in rgb]
            value = "#" + "".join(f"{round(c):02x}" for c in rgb)
        return value.lower()

    def material(self, stem: str, glow: bool = False) -> str:
        if stem in self.alias and not glow:
            return self.alias[stem]
        return self.materials.key(stem, glow)

    def use(self, name: str, glow: bool = False) -> str:
        value = self.hex(name)
        key = value + ("*" if glow else "")
        if self.materials:
            material = self.material(str(name).rstrip("+-"), glow)
            key += f"|{material}"
            self.surfaces[key] = (material, value)
        self.cells[key] = value
        if glow:
            self.glow.add(key)
        return key


# ---------------------------------------------------------------- parts

def turned(point, degrees):
    return model_clips.turn(model_clips.quat(degrees), point)


def swap_side(joint):
    if isinstance(joint, str) and joint.endswith(("_L", "_R")):
        return joint[:-1] + ("R" if joint.endswith("L") else "L")
    return joint


def make_shape(part: dict):
    """(shape, colour index per triangle or None) in the part's own space."""
    kind = part["shape"]
    if kind == "tube":
        path, joints = part.get("path"), part.get("joints")
        if not isinstance(path, list):
            raise InputError("tube: 'path' must be a list of [x, y, z, radius]")
        rings = []
        for row in path:
            row = vector(row, "tube path point", 5 if len(row) == 5 else 4)
            rings.append((row[:3], row[3], row[-1]))
        if joints and len(joints) != len(rings):
            raise InputError("tube: 'joints' needs one joint per path point")
        weights = [[(j, 1.0)] for j in joints] if joints else None
        return shapes.tube(rings, int(number(part, "sides", 8)), part.get("caps", "round"),
                           weights, number(part, "spin", 0)), None
    if kind == "lathe":
        profile = [vector(p, "lathe profile point", 2) for p in part.get("profile", [])]
        return shapes.lathe(profile, int(number(part, "sides", 10))), None
    if kind == "box":
        bevel = number(part, "bevel") if "bevel" in part else None
        return shapes.box(vector(part.get("size"), "box size"), bevel,
                          vector(part.get("taper", [1, 1]), "box taper", 2)), None
    if kind == "extrude":
        points = [vector(p, "extrude point", 2) for p in part.get("points", [])]
        return shapes.extrude(points, number(part, "depth"), number(part, "bevel", 0)), None
    if kind == "blob":
        return shapes.blob(vector(part.get("radii"), "blob radii"), int(number(part, "detail", 2)),
                           number(part, "rough", 0), int(number(part, "seed", 1))), None
    if kind == "leaves":
        return shapes.leaves(vector(part.get("radii"), "leaves radii"), number(part, "count", 200),
                             vector(part.get("leaf", [0.12, 0.06]), "leaf", 2),
                             number(part, "hollow", 0.55), int(number(part, "seed", 1))), None
    if kind == "torus":
        return shapes.torus(number(part, "radius"), number(part, "thickness"),
                            int(number(part, "sides", 14)), int(number(part, "tube_sides", 6)),
                            number(part, "arc", 360)), None
    items = []
    for item in part.get("items", []):
        items += blend_item(item, part)
    if not items:
        raise InputError("blend: 'items' is empty")
    smooth = number(part, "smooth", 0.05)
    shape, owners = shapes.blend(items, smooth, int(number(part, "detail", 26)))
    return shape, [items[i]["colour"] for i in owners]


def blend_item(item: dict, part: dict) -> list[dict]:
    """A blend item (ball, limb or block) checked, and its mirrored twin."""
    known = {"ball", "limb", "block", "at", "joint", "colour", "cut", "mirror", "round", "note"}
    kinds = [k for k in ("ball", "limb", "block") if k in item]
    if len(kinds) != 1 or set(item) - known:
        raise InputError("blend: an item is one of ball, limb or block, with at, joint, colour, "
                         "cut, mirror, round")
    kind, value = kinds[0], item[kinds[0]]
    out = {"kind": kind, "joint": item.get("joint", part.get("joint")),
           "colour": item.get("colour", part.get("colour", "main")), "cut": item.get("cut", False)}
    if kind == "limb":
        rows = [vector(p, "limb point", 4) for p in value]
        if len(rows) < 2:
            raise InputError("blend: a limb needs two or more [x, y, z, radius] points")
        out["path"] = [(r[:3], r[3]) for r in rows]
    else:
        out["at"] = vector(item.get("at", [0, 0, 0]), "item at")
        out["radii" if kind == "ball" else "size"] = \
            (float(value),) * 3 if isinstance(value, (int, float)) else vector(value, kind)
        out["round"] = float(item.get("round", 0.02))
    if not item.get("mirror"):
        return [out]
    twin = {**out, "joint": swap_side(out["joint"])}
    if kind == "limb":
        twin["path"] = [((-p[0], p[1], p[2]), r) for p, r in out["path"]]
    else:
        twin["at"] = (-out["at"][0], *out["at"][1:])
    return [out, twin]


def placements(part: dict) -> list:
    """Point functions, one per copy, from scale, rot, ring, repeat, at (in that order)."""
    scale = part.get("scale", 1)
    scale = (float(scale),) * 3 if isinstance(scale, (int, float)) else vector(scale, "scale")
    if 0 in scale:
        raise InputError("scale must not be 0")
    rot, at = vector(part.get("rot", [0, 0, 0]), "rot"), vector(part.get("at", [0, 0, 0]), "at")
    ring, repeat = part.get("ring", {}), part.get("repeat", {})
    around, row = int(ring.get("count", 1)), int(repeat.get("count", 1))
    if around < 1 or row < 1 or around * row > MAX_COPIES:
        raise InputError(f"ring and repeat make 1 to {MAX_COPIES} copies")
    axis = "xyz".find(ring.get("axis", "y"))
    if axis < 0:
        raise InputError("ring axis must be x, y or z")
    radius, arc = float(ring.get("radius", 0)), float(ring.get("arc", 360))
    out_dir = (0.0, 0.0, 1.0) if axis != 2 else (0.0, 1.0, 0.0)
    step = vector(repeat.get("step", [0, 0, 0]), "repeat step")
    twist = vector(repeat.get("turn", [0, 0, 0]), "repeat turn")
    grow = float(repeat.get("scale", 1))
    made = []
    for i in range(around):
        angle = arc * i / (around if arc >= 360 else max(1, around - 1)) + float(
            ring.get("start", 0))
        spin = tuple(angle if a == axis else 0.0 for a in range(3))
        for k in range(row):
            def place(p, spin=spin, k=k):
                p = tuple(a * b * grow ** k for a, b in zip(p, scale))
                p = turned(p, add(rot, mul(twist, k)))
                p = turned(add(p, mul(out_dir, radius)), spin)
                return add(add(p, mul(step, k)), at)
            made.append(place)
    return made


class Assembly:
    """Collects the triangles of every part and the rig they hang on."""

    def __init__(self, colours: Colours, rig: base.Rig) -> None:
        self.colours, self.rig = colours, rig
        self.mesh = base.Mesh()
        self.solids: list[dict] = []  # one per connected part, for the floating check

    def joint(self, name) -> int:
        if name is None:
            return self.rig.parents.index(-1)
        if name not in self.rig.names:
            raise InputError(f"no joint {name!r}; the rig has {', '.join(self.rig.names)}")
        return self.rig[name]

    def bones(self) -> list[tuple]:
        rig = self.rig
        out = [(rig.world[p], rig.world[j], p) for j, p in enumerate(rig.parents) if p >= 0]
        return out + [(at, at, j) for j, at in enumerate(rig.world) if j not in rig.parents]

    def auto_weights(self, point) -> tuple:
        near: dict[int, float] = {}
        for a, b, joint in self.bones():
            ab = sub(b, a)
            t = min(1.0, max(0.0, base.dot(sub(point, a), ab) / (base.dot(ab, ab) or 1.0)))
            d = math.dist(point, add(a, mul(ab, t)))
            near[joint] = min(near.get(joint, 1e9), d)
        best = sorted(near.items(), key=lambda kv: kv[1])[:2]
        return pair([(j, 1 / (d + 1e-3) ** 4) for j, d in best])

    def add_part(self, part: dict, label: str, colours: Colours, outer=None, joint=None,
                 near: Path | None = None, depth: int = 0) -> None:
        kind = part.get("shape")
        if kind not in SHAPES:
            raise InputError(f"{label}: shape must be one of {', '.join(SHAPES)}")
        unknown = sorted(set(part) - COMMON_KEYS - SHAPE_KEYS[kind])
        if unknown:
            raise InputError(f"{label}: unknown keys {', '.join(unknown)}")
        joint = joint or part.get("joint") or part.get("anchor")
        offset = self.rig.world[self.joint(part["anchor"])] if part.get("anchor") else (0, 0, 0)
        spots = [lambda p, f=f: add(f(p), offset) for f in placements(part)]
        flips = (False, True) if part.get("mirror") else (False,)
        if kind == "use":
            if depth >= MAX_USE_DEPTH:
                raise InputError(f"{label}: models used inside models go {MAX_USE_DEPTH} deep")
            path = recipe_path(str(part.get("model")), near)
            inner = read_spec(path)
            if inner.get("base"):
                raise InputError(f"{label}: a model with a 'base' cannot be used as a part")
            child = colours.child(inner.get("palette", {}), part.get("colours", {}),
                                  inner.get("materials", {}))
            for place in spots:
                for flip in flips:
                    def change(p, place=place, flip=flip):
                        p = place(p)
                        p = (-p[0], p[1], p[2]) if flip else p
                        return outer(p) if outer else p
                    for i, sub_part in enumerate(inner.get("parts", [])):
                        plain = {k: v for k, v in sub_part.items()
                                 if k not in ("joint", "joints", "anchor")}
                        self.add_part(plain, f"{label} > {i}", child, change,
                                      swap_side(joint) if flip else joint, path.parent, depth + 1)
            return
        real = colours.materials is not None
        try:
            shape, owners = make_shape(model_real.denser(part, self.own_finish) if real else part)
        except InputError as exc:
            raise InputError(f"{label}: {exc}") from exc
        style = part.get("shading", "smooth" if real or kind == "blend" else None) or self.shading
        for place in spots:
            for flip in flips:
                def change(p, place=place, flip=flip):
                    p = place(p)
                    p = (-p[0], p[1], p[2]) if flip else p
                    return outer(p) if outer else p
                self.emit(part, label, shape, owners, change, style,
                          swap_side(joint) if flip else joint, flip, colours)

    shading = "flat"
    own_finish = False  # the spec itself asks for the realistic finish

    def add_body(self, body: base.Mesh) -> None:
        """The triangles of a make_model.py body, smooth and with textures when realistic."""
        if self.colours.materials is None:
            for a, b, c, role, weights in body.tris:
                self.mesh.tris.append((a, b, c, self.colours.use(role), weights))
            return
        index: dict[tuple, int] = {}
        verts, faces = [], []
        for tri in body.tris:
            face = []
            for p in tri[:3]:
                key = tuple(round(c, 6) for c in p)
                if key not in index:
                    index[key] = len(verts)
                    verts.append(p)
                face.append(index[key])
            faces.append(tuple(face))
        shape = shapes.Shape(verts, faces)
        uvs = model_real.face_uvs("base", verts, faces)
        for tri, normals, uv in zip(body.tris, shapes.smooth_normals(shape), uvs):
            self.mesh.tris.append((*tri[:3], self.colours.use(tri[3]), tri[4], normals, uv, "base"))

    def emit(self, part, label, shape, owners, change, style, joint, flip, colours) -> None:
        moved = shape.moved(change)
        real = colours.materials is not None
        moved.local = shape.verts if real else None
        # a mirrored or negatively scaled copy is inside out: turn it back
        volume = sum(base.dot(moved.verts[a], base.cross(moved.verts[b], moved.verts[c]))
                     for a, b, c in moved.faces)
        middle = mul(tuple(map(sum, zip(*moved.verts))), 1 / len(moved.verts))
        volume -= sum(base.dot(middle, base.cross(sub(moved.verts[b], moved.verts[a]),
                                                  sub(moved.verts[c], moved.verts[a])))
                      for a, b, c in moved.faces)
        if volume < 0 and part["shape"] != "leaves":
            moved.faces = [(a, c, b) for a, b, c in moved.faces]
        for rule in part.get("paint", []):
            for level in {rule.get("above"), rule.get("below")} - {None}:
                moved, owners = shapes.split(moved, owners, "xyz".index(rule.get("axis", "y")),
                                             float(level))
        if joint == "auto":
            weights = [self.auto_weights(v) for v in moved.verts]
        elif moved.weights:
            weights = [pair([(self.joint(swap_side(j) if flip else j), w) for j, w in row])
                       for row in moved.weights]
        else:
            weights = [base.one(self.joint(joint))] * len(moved.verts)
        normals = shapes.smooth_normals(moved) if style == "smooth" or part.get("bump") else None
        if part.get("bump"):
            amount, size = vector(part["bump"], "bump", 2)
            if size <= 0:
                raise InputError(f"{label}: bump is [height, size of a bump], both in metres")
            model_real.bump(moved, normals, amount, size, zlib.crc32(label.encode()))
            normals = shapes.smooth_normals(moved) if style == "smooth" else None
        if real:
            grown = math.dist(change((0, 0, 0)), change((1, 1, 1))) / math.sqrt(3)
            uvs = model_real.face_uvs(part["shape"], [mul(p, grown) for p in moved.local],
                                      moved.faces)
        if part["shape"] == "leaves" and style == "smooth":  # a crown is lit as one round mass
            normals = [tuple(base.norm(sub(moved.verts[i], middle)) for i in face)
                       for face in moved.faces]
        glow, main = bool(part.get("glow")), part.get("colour", "main")
        for f, (a, b, c) in enumerate(moved.faces):
            points = (moved.verts[a], moved.verts[b], moved.verts[c])
            name = painted(part, points, owners[f] if owners else main)
            tri = (*points, colours.use(name, glow), (weights[a], weights[b], weights[c]))
            if real:
                flat = (base.norm(base.cross(sub(points[1], points[0]),
                                             sub(points[2], points[0]))),) * 3
                tri = (*tri, normals[f] if normals else flat, uvs[f], label)
            elif normals:
                tri = (*tri, normals[f])
            self.mesh.tris.append(tri)
        self.solids.append({"label": label, "floats": bool(part.get("floats")),
                            "low": tuple(map(min, zip(*moved.verts))),
                            "high": tuple(map(max, zip(*moved.verts)))})


def pair(row) -> tuple:
    """Two (joint, weight) entries that add up to one, whatever the input holds."""
    merged: dict[int, float] = {}
    for joint, w in row:
        merged[joint] = merged.get(joint, 0.0) + w
    best = sorted(merged.items(), key=lambda kv: -kv[1])[:2]
    total = sum(w for _, w in best) or 1.0
    best = [(j, round(w / total, 4)) for j, w in best]
    return (best[0], best[1]) if len(best) > 1 and best[1][1] > 0.02 else base.one(best[0][0])


def painted(part: dict, points, colour: str) -> str:
    """The colour of a triangle after the part's paint rules (world space, last match wins)."""
    middle = mul(add(add(points[0], points[1]), points[2]), 1 / 3)
    for rule in part.get("paint", []):
        if set(rule) - {"axis", "above", "below", "near", "radius", "facing", "colour"}:
            raise InputError("paint: a rule has axis, above, below, near, radius, facing, colour")
        value = middle["xyz".index(rule.get("axis", "y"))]
        if value < rule.get("above", -1e9) or value > rule.get("below", 1e9):
            continue
        if "near" in rule and math.dist(middle, rule["near"]) > rule.get("radius", 0.1):
            continue
        if "facing" in rule:
            normal = base.norm(base.cross(sub(points[1], points[0]), sub(points[2], points[0])))
            if base.dot(normal, base.norm(vector(rule["facing"], "facing"))) < 0.5:
                continue
        colour = rule.get("colour", colour)
    return colour


# ---------------------------------------------------------------- building

def finish_of(spec: dict, args) -> str:
    finish = getattr(args, "finish", None) or spec.get("finish", "stylised")
    if finish not in FINISHES:
        raise InputError(f"finish must be one of {', '.join(FINISHES)}")
    return finish


def make_rig(spec: dict, args) -> tuple[base.Rig, base.Mesh | None, str, dict]:
    """The rig, a make_model.py body when the spec has a base, and the clip preset."""
    rig, body, kind, roles = base.Rig(), None, spec.get("rig", "none"), {}
    if spec.get("base"):
        options = {"kind": "humanoid", "height": 1.0, "build": 1.0, "head": 1.0, "top": "none",
                   "seed": 1, **spec["base"]}
        if options["kind"] not in base.CHARACTERS or set(options) - {
                "kind", "height", "build", "head", "top", "seed"} or \
                options["top"] not in base.TOPS:
            raise InputError("base: kind humanoid or quadruped, with height, build, head, top "
                             "and seed as in make_model.py")
        made = argparse.Namespace(**options)
        roles = {r: r for r in base.ROLES}
        maker = base.humanoid if options["kind"] == "humanoid" else base.quadruped
        sides = base.RING_SIDES
        base.RING_SIDES = 24 if finish_of(spec, args) == "realistic" else sides
        try:
            body, rig = maker(made, roles, base.random.Random(options["seed"]))
        finally:
            base.RING_SIDES = sides
        kind = "biped" if options["kind"] == "humanoid" else "quadruped"
        lift = (0, -min(p[1] for tri in body.tris for p in tri[:3]), 0)
        body.tris = [(*(add(p, lift) for p in tri[:3]), *tri[3:]) for tri in body.tris]
        rig.world = [add(p, lift) for p in rig.world]
    for name, value in spec.get("joints", {}).items():
        value = value if isinstance(value, dict) else {"at": value}
        parent = value.get("parent")
        if name in rig.names or (parent is not None and parent not in rig.names):
            raise InputError(f"joint {name}: names are unique and a parent is listed first")
        if parent is None and rig.names:
            raise InputError(f"joint {name}: only the first joint has no parent")
        rig.joint(name, vector(value.get("at"), f"joint {name}"), parent)
    if not rig.names:
        rig.joint("root", (0.0, 0.0, 0.0))
    return rig, body, kind, roles


def floating_parts(solids: list[dict], size: float) -> list[str]:
    """Parts whose bounding box touches nothing connected to the biggest one."""
    gap = size * FLOAT_GAP

    def touch(a, b) -> bool:
        return all(a["low"][i] - gap <= b["high"][i] and b["low"][i] - gap <= a["high"][i]
                   for i in range(3))
    left = [s for s in solids if not s["floats"]]
    if len(left) < 2:
        return []
    start = max(left, key=lambda s: math.dist(s["low"], s["high"]))
    left.remove(start)
    queue = [start]
    while queue:
        here = queue.pop()
        joined = [s for s in left if touch(here, s)]
        left = [s for s in left if s not in joined]
        queue += joined
    return sorted({s["label"] for s in left})


def assemble(spec: dict, args, folder: Path | None = None) -> dict:
    """Everything build_gltf needs, plus the report."""
    named = base.read_palette(args.palette, args.bible)
    given = bool(args.palette or args.bible)
    for name, value in spec.get("palette", {}).items():
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
            raise InputError(f"palette {name}: {value!r} is not #rrggbb")
        if not given or name not in base.ROLES:
            named[name] = value.lower()
    colours = Colours(named)
    real = finish_of(spec, args) == "realistic"
    if real:
        colours.materials = model_real.Materials(dict(spec.get("materials", {})), folder,
                                                 args.texture, 1)
    rig, body, kind, _ = make_rig(spec, args)
    made = Assembly(colours, rig)
    made.shading = spec.get("shading", "flat")
    if made.shading not in ("flat", "smooth"):
        raise InputError("shading must be flat or smooth")
    made.own_finish = spec.get("finish") == "realistic"
    if body:
        made.add_body(body)
        points = [p for tri in body.tris for p in tri[:3]]
        made.solids.append({"label": "base", "floats": False,
                            "low": tuple(map(min, zip(*points))),
                            "high": tuple(map(max, zip(*points)))})
    for i, part in enumerate(spec.get("parts", [])):
        label = f"part {i}" + (f" ({part['note']})" if part.get("note") else "")
        made.add_part(part, label, colours, near=folder)
    points = [p for tri in made.mesh.tris for p in tri[:3]]
    low, high = [tuple(f(p[a] for p in points) for a in range(3)) for f in (min, max)]
    height = args.height or spec.get("height")
    scale = float(height) / (high[1] - low[1]) if height else 1.0
    floor = (0, -low[1], 0)

    def fit(p):
        return mul(add(p, floor), scale)
    made.mesh.tris = [(fit(t[0]), fit(t[1]), fit(t[2]), *t[3:]) for t in made.mesh.tris]
    rig.world = [fit(p) for p in rig.world]
    size = [round((h - lo) * scale, 3) for lo, h in zip(low, high)]
    clips = {}
    if kind != "none" or spec.get("clips"):
        clips = {**model_clips.presets(kind, rig), **custom_clips(spec.get("clips", {}))}
    problems = [f"{label} floats away from the rest; move it until it touches, or mark it "
                "\"floats\": true" for label in floating_parts(made.solids,
                                                               math.dist(low, high))]
    limit = args.max_triangles or FINISHES[finish_of(spec, args)]
    if len(made.mesh.tris) > limit:
        problems.append(f"{len(made.mesh.tris)} triangles, over {limit}; lower "
                        "'detail' and 'sides'")
    warnings = []
    if given:
        known = {named[r] for r in base.ROLES}
        extra = sorted(k for k in spec.get("palette", {}) if k not in base.ROLES
                       and named[k] not in known)
        if extra:
            warnings.append(f"colours outside the bible palette: {', '.join(extra)}")
    return {"mesh": made.mesh, "rig": rig if clips else None, "clips": clips, "size": size,
            "colours": colours, "scale": scale, "problems": problems, "warnings": warnings}


def custom_clips(clips: dict) -> dict:
    """The spec's own clips; null removes a preset (see model_clips.py for the track format)."""
    out = {}
    for name, value in clips.items():
        if value is None:
            continue
        if not isinstance(value, dict) or set(value) - {"length", "loop", "rot", "move", "scale",
                                                        "lift", "ground"}:
            raise InputError(f"clip {name}: length, loop, rot, move, scale, lift, ground")
        for part, width in (("rot", 4), ("move", 4), ("scale", 4)):
            for joint, track in value.get(part, {}).items():
                for row in track:
                    vector(row, f"clip {name}, {part} of {joint}: a key [t, x, y, z]", width)
        for row in value.get("lift", []):
            vector(row, f"clip {name}: a lift key [t, height]", 2)
        out[name] = {"length": number(value, "length", 1.0), "loop": bool(value.get("loop")),
                     **{k: value[k] for k in ("rot", "move", "scale", "lift", "ground")
                        if k in value}}
    return out


def build(args) -> dict:
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    path = Path(args.spec)
    spec = read_spec(path)
    if args.height is not None and not 0.02 <= args.height <= 200:
        raise InputError("--height must be 0.02-200 metres")
    made = assemble(spec, args, path.parent)
    name = args.name or spec.get("name") or re.sub(r"[^A-Za-z0-9_]", "_", Path(args.out).stem)
    colours, rig = made["colours"], made["rig"]
    skip = {k for k, v in spec.get("clips", {}).items() if v is None}
    wanted = {k: v for k, v in made["clips"].items() if k not in skip}
    baked = model_clips.bake(wanted, rig, made["mesh"], made["size"][1]) if wanted else {}
    if colours.materials:
        data = model_real.build_gltf(name, made["mesh"], rig, colours.surfaces, baked,
                                     colours.materials, made["scale"])
    else:
        data = base.build_gltf(name, made["mesh"], rig, colours.cells, baked,
                               frozenset(colours.glow))
    written = not made["problems"] and not args.dry_run
    if written:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "name": name, "triangles": len(made["mesh"].tris),
            "joints": len(rig.names) if rig else 0, "size_m": made["size"],
            "animations": sorted(baked),
            "loops": sorted(n for n, c in wanted.items() if c.get("loop")),
            "finish": finish_of(spec, args),
            "materials": sorted({v[0].rstrip("|") for v in colours.surfaces.values()}),
            "colours": len(colours.cells), "glows": bool(colours.glow), "bytes": len(data),
            "problems": made["problems"], "warnings": made["warnings"], "written": written}


# ---------------------------------------------------------------- command line

def recipes() -> dict[str, str]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8")).get("about", "")
            for p in sorted(RECIPES.glob("*.json"))}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog=__doc__.split("\n\n", 1)[1])
    sub_ = p.add_subparsers(dest="command", required=True)
    one = sub_.add_parser("build", help="write the .glb of a spec")
    one.add_argument("spec")
    one.add_argument("--out", required=True)
    one.add_argument("--name")
    one.add_argument("--height", type=float, help="metres; the whole model is scaled to it")
    one.add_argument("--max-triangles", type=int,
                     help=f"default {', '.join(f'{v} {k}' for k, v in FINISHES.items())}")
    one.add_argument("--texture", type=int, choices=TEXTURES, default=512,
                     help="pixels of a realistic surface's tile (default 512)")
    one.add_argument("--dry-run", action="store_true")
    joints = sub_.add_parser("joints", help="joint names and positions of a spec")
    joints.add_argument("spec")
    for cmd in (one, joints):
        cmd.add_argument("--finish", choices=sorted(FINISHES),
                         help="stylised (flat palette colours) or realistic (PBR materials)")
        cmd.add_argument("--palette", help='"#rrggbb,..." in the order ' + ", ".join(base.ROLES))
        cmd.add_argument("--bible", help="docs/style-bible.md, for its ## Palette")
    copy = sub_.add_parser("recipe", help="copy a ready spec to start from")
    copy.add_argument("recipe")
    copy.add_argument("--out", help="where to write it (default: print it)")
    copy.add_argument("--force", action="store_true", help="overwrite --out")
    for cmd in (one, joints, copy, sub_.add_parser("list", help="recipes, shapes and rigs")):
        cmd.add_argument("--json", action="store_true")
    return p


def run(args) -> tuple[int, str, dict]:
    if args.command == "list":
        found = recipes()
        text = "\n".join(f"{k}: {v}" for k, v in found.items())
        return 0, f"{text}\nshapes: {', '.join(SHAPES)}\nrigs: {', '.join(model_clips.RIGS)}", \
            {"recipes": found, "shapes": list(SHAPES), "rigs": list(model_clips.RIGS)}
    if args.command == "recipe":
        text = recipe_path(args.recipe).read_text(encoding="utf-8")
        if not args.out:
            return 0, text, {"spec": json.loads(text)}
        out = Path(args.out)
        if out.exists() and not args.force:
            raise InputError(f"{out} exists; --force overwrites it")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        return 0, f"Wrote {out}; change it to the game's design, then build it.", {"out": args.out}
    if args.command == "joints":
        rig = make_rig(read_spec(Path(args.spec)), args)[0]
        data = {n: [round(c, 3) for c in p] for n, p in zip(rig.names, rig.world)}
        return 0, "\n".join(f"{n}: {p}" for n, p in data.items()), {"joints": data}
    data = build(args)
    if data["problems"]:
        return 1, "Not written: " + "; ".join(data["problems"]), data
    return 0, (f"{'Wrote' if data['written'] else 'Would write'} {data['out']}: "
               f"{data['triangles']} triangles, {data['joints']} joints, "
               f"{'x'.join(map(str, data['size_m']))} m, clips "
               f"{', '.join(data['animations']) or 'none'}. Look at it with model_preview.py."
               + "".join(f"\n  warning: {w}" for w in data["warnings"])), data


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        code, summary, data = run(args)
    except (InputError, TypeError, KeyError, AttributeError) as exc:
        message = str(exc) if isinstance(exc, InputError) else f"bad spec: {exc!r}"
        print(json.dumps({"ok": False, "summary": message}) if args.json else f"error: {message}",
              file=sys.stdout if args.json else sys.stderr)
        return 2
    print(json.dumps({"ok": code == 0, "summary": summary, "data": data}, indent=2) if args.json
          else summary)
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)

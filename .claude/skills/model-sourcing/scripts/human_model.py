#!/usr/bin/env python3
"""Build a realistic person, or a creature with a human body, as a rigged and animated .glb.

  python human_model.py list                                 recipes, hair, clothes, skins, shapes
  python human_model.py recipe soldier --out art-source/kane/kane.json
  python human_model.py build art-source/kane/kane.json --out characters/kane/kane.glb
  python model_preview.py characters/kane/kane.glb --out kane.png --clips

The body is MakeHuman's: real anatomy, hands and face, about 1,000 shape controls, photographic
skins, 23 hair models, 27 outfits and 6 pairs of shoes, all CC0, downloaded once (131 MB with the
animations) and then used offline. The same body stretched past human limits gives orcs, goblins,
zombies, elves, demons and aliens. The clips are hand-made CC0 animations moved to this skeleton.
Copy the nearest recipe, change it to the game's character sheet, build, look at the preview,
repeat. The spec format is in references/people-and-creatures.md.

A character is always dressed: with no outfit it gets trousers, and a shirt unless it is a male
adult. The .glb is glTF 2.0: Y up, front +Z, metres, origin at the feet, no extensions.
Prints one JSON object with --json. --dry-run writes nothing. Exit codes: 0 written, 1 a check
failed (nothing written), 2 bad input. Python 3.10+. The close finish (the default) needs Pillow
and numpy (`uv run --with pillow --with numpy python human_model.py ...`); --finish plain needs only
the standard library and is for crowds and characters seen from far.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

import make_model as base
import model_clips
import model_kit
import model_packs as packs
import model_real
import model_skin
import model_surface
from make_model import InputError, add, cross, dot, mul, norm, sub
from model_skin import Surface

RECIPES = Path(__file__).resolve().parents[1] / "assets" / "people"
SKINS = ("african", "asian", "caucasian")
SHAPE_LIMIT = 2.0      # past 1 a shape is exaggerated: right for a creature, not for a person
MAX_TRIANGLES = 80000  # a realistic hero, as in model_kit.py
SPEC_KEYS = {"name", "about", "height", "male", "age", "muscle", "weight", "proportions", "origin",
             "shape", "expression", "size", "posture", "skin", "skin_colour", "skin_rough", "eyes",
             "eye_glow", "brows", "brow_colour",
             "lashes", "hair", "hair_colour", "outfit", "outfit_colour",
             "shoes", "shoes_colour", "hat", "covers", "gear", "palette", "materials", "clips",
             "skin_marks", "cloth", "hair_style", "faces"}
COVER_KEYS = {"area", "colour", "surface", "out", "depth", "smooth", "from", "to", "note", "mirror",
              "rough", "metal", "bump"}
SIZES = {"head": ("head",), "arms": ("upperarm_L", "upperarm_R"), "hands": ("hand_L", "hand_R"),
         "legs": ("thigh_L", "thigh_R"), "feet": ("foot_L", "foot_R"), "torso": ("spine",),
         "neck": ("neck",)}

# our clip: (the clip of the free character it comes from, does it loop)
MOTIONS = {"idle": ("Idle", True), "walk": ("Walk", True), "run": ("Run", True),
           "attack": ("Sword_Slash", False), "hit": ("HitRecieve", False),
           "death": ("Death", False), "punch": ("Punch_Right", False),
           "kick": ("Kick_Right", False), "aim": ("Idle_Gun_Pointing", True),
           "shoot": ("Gun_Shoot", False), "run_shoot": ("Run_Shoot", True),
           "guard": ("Idle_Sword", True), "interact": ("Interact", False), "wave": ("Wave", False),
           "roll": ("Roll", False), "run_back": ("Run_Back", True),
           "run_left": ("Run_Left", True), "run_right": ("Run_Right", True)}
DEFAULT_CLIPS = ("idle", "walk", "run", "jump", "attack", "hit", "death")
BOOT = "shoes04"
ACTOR = "library/lowpoly/adventurer.glb"

# game joint: (parent, source joint whose head places it)
JOINTS = [("hips", None, "root"), ("spine", "hips", "spine04"), ("chest", "spine", "spine02"),
          ("neck", "chest", "neck01"), ("head", "neck", "head"), ("jaw", "head", "jaw")]
for _s in "LR":
    JOINTS += [(f"eye_{_s}", "head", f"eye.{_s}"), (f"clavicle_{_s}", "chest", f"clavicle.{_s}"),
               (f"upperarm_{_s}", f"clavicle_{_s}", f"upperarm01.{_s}"),
               (f"forearm_{_s}", f"upperarm_{_s}", f"lowerarm01.{_s}"),
               (f"hand_{_s}", f"forearm_{_s}", f"wrist.{_s}")]
    for _n, _f in enumerate(("thumb", "index", "middle", "ring", "little"), 1):
        for _k in (1, 2, 3):
            JOINTS.append((f"{_f}{_k}_{_s}", f"{_f}{_k - 1}_{_s}" if _k > 1 else f"hand_{_s}",
                           f"finger{_n}-{_k}.{_s}"))
    JOINTS += [(f"thigh_{_s}", "hips", f"upperleg01.{_s}"),
               (f"shin_{_s}", f"thigh_{_s}", f"lowerleg01.{_s}"),
               (f"foot_{_s}", f"shin_{_s}", f"foot.{_s}"),
               (f"toe_{_s}", f"foot_{_s}", f"toe2-1.{_s}")]
# two points of the body and their distance when a garment was made, for each axis: how much a
# garment that names none of its own grows with the body
FIT = ((5399, 11998, 1.434), (791, 881, 2.4098), (962, 5320, 2.0001))
# the usual colour of each kind of skin picture; skin_colour is divided by it
TONES = {"caucasian": "#d3a78a", "asian": "#cd9f7d", "african": "#663d2b"}
TAKES = {"spine05": "spine", "spine04": "spine", "spine03": "spine", "spine02": "chest",
         "spine01": "chest"}


class Body:
    """The MakeHuman base mesh, shaped, with the joints of a game."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder / "assets"
        self.meta, self.data = packs.read_pack(self.folder / "base.pack")
        self.catalog = json.loads((self.folder / "catalog.json").read_text(encoding="utf-8"))
        flat = self.data["positions"]
        self.points = [tuple(flat[i:i + 3]) for i in range(0, len(flat), 3)]
        self.targets = None

    def morph(self, weights: dict[str, float]) -> None:
        if self.targets is None:
            self.targets = packs.read_pack(self.folder / "targets.pack")
        meta, data = self.targets
        moved = [list(p) for p in self.points]
        for name, weight in weights.items():
            if name not in meta["targets"]:
                raise InputError(f"no body shape {name!r}")
            first, count, size = meta["targets"][name]
            size *= weight
            stop = first + count
            place = x = y = z = 0
            for di, xl, xh, yl, yh, zl, zh in zip(*(data[k][first:stop] for k in (
                    "idx", "xlo", "xhi", "ylo", "yhi", "zlo", "zhi"))):
                place += di
                x, y, z = x + xl + (xh << 8) & 65535, y + yl + (yh << 8) & 65535, \
                    z + zl + (zh << 8) & 65535
                p = moved[place]
                p[0] += (x - 65536 if x > 32767 else x) * size
                p[1] += (y - 65536 if y > 32767 else y) * size
                p[2] += (z - 65536 if z > 32767 else z) * size
        self.points = [tuple(p) for p in moved]

    def spot(self, joint: str) -> tuple:
        bone = self.bones[joint]
        verts = self.meta["joints"][bone["head"]]
        return mul(tuple(map(sum, zip(*(self.points[v] for v in verts)))), 1 / len(verts))

    def rig(self) -> base.Rig:
        """The game's joints, and every point's weights on them."""
        self.bones = {b["name"]: b for b in self.meta["bones"]}
        rig = base.Rig()
        for name, parent, source in JOINTS:
            rig.joint(name, self.spot(source), parent)
        owner = {source: rig[name] for name, _, source in JOINTS}
        owner.update({s: rig[n] for s, n in TAKES.items()})

        def find(bone):
            while bone not in owner:
                bone = self.bones[bone]["parent"]
            return owner[bone]
        table = [find(b["name"]) for b in self.meta["bones"]]
        starts, which, values = self.data["wOff"], self.data["wBone"], self.data["wVal"]
        self.weights = []
        for v in range(len(self.points)):
            row: dict[int, float] = {}
            for k in range(starts[v], starts[v + 1]):
                j = table[which[k]]
                row[j] = row.get(j, 0) + values[k]
            self.weights.append(row or {0: 1.0})
        return rig

    def skin_surface(self, hidden: set) -> Surface:
        fv, ft, uv = self.data["faceVerts"], self.data["faceUVs"], self.data["uvs"]
        faces, corners = [], []
        for i in range(0, len(fv), 4):
            face = tuple(fv[i:i + 4])
            if not hidden.intersection(face):
                faces.append(face)
                corners.append(tuple(ft[i:i + 4]))
        return Surface(self.points, faces, self.weights,
                       [(uv[i], 1 - uv[i + 1]) for i in range(0, len(uv), 2)], corners)

    def fitted(self, file: str) -> tuple[Surface, set, dict]:
        """A garment, hair or eye mesh wrapped on this body."""
        meta, d = packs.read_pack(self.folder / file)
        grow = []
        for axis, (own, usual) in enumerate(zip(meta["scale"], FIT)):
            first, second, size = own or usual
            grow.append(abs(self.points[first][axis] - self.points[second][axis]) / size)
        points, weights = [], []
        refs, shares, offs = d["refs"], d["weights"], d["offsets"]
        for i in range(0, len(refs), 3):
            at, row = [0.0, 0.0, 0.0], {}
            for k in range(3):
                share = shares[i + k]
                if share:
                    p = self.points[refs[i + k]]
                    for a in range(3):
                        at[a] += p[a] * share
                    for j, w in self.weights[refs[i + k]].items():
                        row[j] = row.get(j, 0) + w * max(share, 0)
            points.append(tuple(at[a] + offs[i + a] * grow[a] for a in range(3)))
            weights.append(row)
        faces, corners, at = [], [], 0
        for size in d["faceSizes"]:
            faces.append(tuple(d["faceVerts"][at:at + size]))
            corners.append(tuple(d["faceUVs"][at:at + size]))
            at += size
        uv = d["uvs"]
        faces, corners = zip(*((f[:3], c[:3]) if len(set(f)) == 3 else (f, c)
                               for f, c in zip(faces, corners)))
        surface = Surface(points, list(faces), weights,
                          [(uv[i], 1 - uv[i + 1]) for i in range(0, len(uv), 2)], list(corners))
        return surface, set(d["deleteVerts"]), meta


def thirds(value: float, low: str, mid: str, high: str) -> list[tuple[str, float]]:
    return [(low, 1 - 2 * value), (mid, 2 * value)] if value < 0.5 else \
        [(mid, 2 - 2 * value), (high, 2 * value - 1)]


def macro(look: dict) -> dict[str, float]:
    """MakeHuman's main shape: every mix of sex, age, build and origin, by its share."""
    years, male = look["age"], look["male"]
    if years < 25:
        young = max(0.0, (years - 10) / 15)
        ages = [("child", 1 - young), ("young", young)]
    else:
        old = min(1.0, (years - 25) / 65)
        ages = [("young", 1 - old), ("old", old)]
    out: dict[str, float] = {}
    total = sum(look["origin"].values())
    for sex, s in (("female", 1 - male), ("male", male)):
        for age, a in ages:
            for origin, o in look["origin"].items():
                out[f"macrodetails/{origin}-{sex}-{age}"] = s * a * o / total
            for muscle, m in thirds(look["muscle"], "minmuscle", "averagemuscle", "maxmuscle"):
                for weight, w in thirds(look["weight"], "minweight", "averageweight", "maxweight"):
                    share, build = s * a * m * w, f"{sex}-{age}-{muscle}-{weight}"
                    out[f"macrodetails/universal-{build}"] = share
                    ideal = look["proportions"] * 2 - 1
                    kind = "idealproportions" if ideal > 0 else "uncommonproportions"
                    out[f"macrodetails/proportions/{build}-{kind}"] = share * abs(ideal)
    return {k: v for k, v in out.items() if v > 1e-4}


class CheckError(Exception):
    """The model is valid but breaks a limit; nothing is written."""


class Person:
    """One character being built: the body first, then what it wears, then its clips."""

    def __init__(self, spec: dict, name: str, texture: int = 512) -> None:
        self.spec, self.name = spec, name
        self.body = Body(packs.ensure("humans"))
        self.sheet = model_skin.Sheet(name, "human_model.py")
        self.hidden: set[int] = set()
        self.surfaces: dict[str, dict] = {}
        self.pieces: dict[tuple, list] = {}
        self.texture, self.near = texture, []
        self.palette = model_kit.Colours({**base.read_palette(None, None),
                                          **spec.get("palette", {})})
        self.shape_body()

    def face_parts(self) -> tuple:
        """The primitives that carry facial expressions and the names of those."""
        return (), ()

    # ------------------------------------------------ the body

    def shape_body(self) -> None:
        spec, body = self.spec, self.body
        self.male = share(spec, "male", 1.0)
        self.age = number(spec, "age", 28, 10, 90)
        origin = spec.get("origin", "caucasian")
        origin = {origin: 1.0} if isinstance(origin, str) else origin
        if not origin or set(origin) - set(SKINS) or not sum(origin.values()) > 0:
            raise InputError(f"origin is one of {', '.join(SKINS)}, or shares of them")
        self.origin = max(origin, key=origin.get)
        weights = macro({"male": self.male, "age": self.age, "origin": origin,
                         "muscle": share(spec, "muscle", 0.6), "weight": share(spec, "weight", 0.5),
                         "proportions": share(spec, "proportions", 0.75)})
        for name, value in spec.get("shape", {}).items():
            if self.age < 18 and re.match("breast|buttocks|stomach/stomach-pregnant", name):
                raise InputError(f"shape {name} is for adults (age 18 or more)")
            for target, amount in self.slider(name, value):
                weights[target] = weights.get(target, 0) + amount
        for name, value in spec.get("expression", {}).items():
            weights[f"expression/units/{self.origin}/{name}"] = float(value)
        body.morph(weights)
        self.rig = body.rig()
        if spec.get("size"):
            self.resize(spec["size"])
        shown = [body.points[i] for i in range(self.skin_count())]
        floor, top = min(p[1] for p in shown), max(p[1] for p in shown)
        self.height = number(spec, "height", 1.78, 0.2, 12)
        self.scale = self.height / (top - floor)

        def place(p):
            return ((p[0]) * self.scale, (p[1] - floor) * self.scale, p[2] * self.scale)
        body.points = [place(p) for p in body.points]
        self.rig.world = [place(p) for p in self.rig.world]

    def skin_count(self) -> int:
        return max(self.body.data["faceVerts"]) + 1

    def slider(self, name: str, value) -> list[tuple[str, float]]:
        """The body shapes a control moves, on both sides of the body."""
        if isinstance(value, bool) or not isinstance(value, (int, float)) \
                or not abs(value) <= SHAPE_LIMIT:
            raise InputError(f"shape {name}: a number from -{SHAPE_LIMIT:g} to {SHAPE_LIMIT:g}")
        controls = {s["id"]: s for g in self.body.catalog["sliders"] for s in g["sliders"]}
        if name not in controls:
            near = [c for c in controls if name.split("/")[-1].split("-")[0] in c]
            raise InputError(f"no shape {name!r}; near it: {', '.join(near[:12]) or 'see list'}")
        pairs = list(controls[name]["targets"])
        mirrored = {tuple(swap(t) for t in pair) for pair in pairs}
        for control in controls.values():
            pairs += [p for p in control["targets"] if tuple(p) in mirrored and p not in pairs]
        side = 1 if value > 0 else 0
        return [(pair[side], abs(value)) for pair in pairs if pair[side]]

    def resize(self, sizes: dict) -> None:
        """Bigger or smaller heads, hands, arms...: each group keeps its place on its parent."""
        if set(sizes) - set(SIZES):
            raise InputError(f"size has {', '.join(SIZES)}")
        rig, wanted = self.rig, {}
        for group, value in sizes.items():
            for joint in SIZES[group]:
                wanted[joint] = number(sizes, group, value, 0.3, 3)
        grow, at = [], []
        for j, name in enumerate(rig.names):
            p = rig.parents[j]
            grow.append(wanted.get(name, 1.0 if name in ("neck", "clavicle_L", "clavicle_R")
                                   and "torso" not in sizes else grow[p] if p >= 0 else 1.0))
            at.append(add(at[p], mul(sub(rig.world[j], rig.world[p]), grow[p])) if p >= 0
                      else rig.world[j])
        if "torso" in sizes:  # what hangs on the torso keeps its own size
            for j, name in enumerate(rig.names):
                p = rig.parents[j]
                if name in ("neck", "upperarm_L", "upperarm_R") and name not in wanted:
                    grow[j] = 1.0
                elif p >= 0 and name not in wanted and name != "spine":
                    grow[j] = grow[p]
                if p >= 0:
                    at[j] = add(at[p], mul(sub(rig.world[j], rig.world[p]), grow[p]))
        out = []
        for point, row in zip(self.body.points, self.body.weights):
            new = (0.0, 0.0, 0.0)
            total = sum(row.values())
            for j, w in row.items():
                new = add(new, mul(add(at[j], mul(sub(point, rig.world[j]), grow[j])), w / total))
            out.append(new)
        self.body.points, rig.world = out, at

    # ------------------------------------------------ what it wears

    def item(self, kind: str, name: str) -> dict:
        found = {i["id"]: i for i in self.body.catalog[kind]}
        if name not in found:
            raise InputError(f"no {kind} {name!r}; there are {', '.join(found)}")
        return found[name]

    def file(self, name: str) -> int:
        path = self.body.folder / "textures" / name
        return self.sheet.picture(path.stem, path.read_bytes())

    def wear(self, kind: str, name: str, colour: str | None = None, **more) -> None:
        item = self.item(kind, name)
        surface, hidden, _ = self.body.fitted(item["file"])
        self.hidden |= hidden
        if kind == "hats":  # hair above the band would come out through the hat
            rows = sorted(p[1] for p in surface.points)
            self.band = rows[len(rows) // 3]
        if kind == "hair" and self.band is not None:
            surface = under(surface, self.band)
        look = item["material"]
        picture = look.get("solid") or look.get("dye") if colour else look.get("diffuse")
        settings = {"mask": 0.4 if look["alpha"] == "mask" else None, "both": look["doubleSided"]}
        if picture or look.get("diffuse"):
            settings["base"] = self.file(picture or look["diffuse"])
        if look.get("normal"):
            settings["normal"] = self.file(look["normal"])
        self.sheet.add(surface, self.sheet.material(
            name, linear(self.palette.hex(colour) if colour else look["color"]),
            look["roughness"], look["metalness"], **{**settings, **more}))

    def dress(self) -> None:
        spec = self.spec
        outfits = spec.get("outfit") or []
        for outfit in [outfits] if isinstance(outfits, str) else outfits:
            self.wear("outfits", outfit, spec.get("outfit_colour"))
        covers = list(spec.get("covers", []))
        areas = {c.get("area") for c in covers}
        if not outfits:
            if not areas & {"trousers", "shorts"}:
                covers.append({"area": "trousers", "colour": "dark", "surface": "cloth"})
            if not areas & {"shirt", "chest", "vest"} and not (self.male >= 0.5 and self.age >= 18):
                covers.append({"area": "shirt", "colour": "main", "surface": "cloth"})
        for cover in covers:
            if cover.get("area") == "boots" and not spec.get("shoes"):
                self.wear("shoes", BOOT, cover.get("colour", "dark"))
        self.band = None
        for kind, key in (("shoes", "shoes"), ("hats", "hat")):
            if spec.get(key):
                self.wear(kind, spec[key], spec.get(f"{key}_colour"))
        if spec.get("hair") and "helmet" not in areas:
            self.wear("hair", spec["hair"], spec.get("hair_colour"))
        if spec.get("brows", True):
            years = "eyebrow001" if self.male >= 0.5 else "eyebrow006"
            self.wear("eyebrows", years if spec.get("brows", True) is True else spec["brows"],
                      spec.get("brow_colour"), blend=True)
        if spec.get("lashes", True):
            self.wear("eyelashes", "eyelashes01" if self.male >= 0.5 else "eyelashes02",
                      blend=True)
        self.eyes()
        for cover in covers:
            self.cover(cover)
        self.sew()
        self.skin()
        if spec.get("gear"):
            self.gear(spec["gear"])

    def eyes(self) -> None:
        surface, _, _ = self.body.fitted(self.body.catalog["eyeMesh"])
        look = self.item("eyes", self.spec.get("eyes", "darkbrown"))["material"]
        more = {}
        if self.spec.get("eye_glow"):
            more["glow"] = linear(self.palette.hex(self.spec["eye_glow"]))
        self.sheet.add(surface, self.sheet.material(
            "eyes", rough=0.12, base=self.file(look["diffuse"]), mask=0.5, **more))

    def skin_look(self) -> tuple:
        """The skin's picture file, its tint and its roughness."""
        spec = self.spec
        age = "young" if self.age < 38 else "middleage" if self.age < 62 else "old"
        name = spec.get("skin") or f"{age}_{self.origin}_{'fe' if self.male < 0.5 else ''}male"
        look = self.item("skins", name)["material"]
        shaved = "bare" if not spec.get("hair") and look.get("bare") else "diffuse"
        colour = spec.get("skin_colour")
        tint = (1.0, 1.0, 1.0)
        if colour:
            tone = next((t for k, t in TONES.items() if k in name), TONES["caucasian"])
            tint = tuple(a / b for a, b in zip(linear(self.palette.hex(colour)), linear(tone)))
            tint = mul(tint, 1 / max(1.0, *tint))
        return look[shaved], tint, number(spec, "skin_rough", 0.52, 0.05, 1)

    def skin(self) -> None:
        picture, tint, rough = self.skin_look()
        self.sheet.add(self.body.skin_surface(self.hidden), self.sheet.material(
            "skin", tint, rough, base=self.file(picture)))

    # ------------------------------------------------ covers cut from the body's own surface

    def along(self, joint: str, following: str, point) -> float:
        a, b = self.rig.world[self.rig[joint]], self.rig.world[self.rig[following]]
        way = sub(b, a)
        return dot(sub(point, a), way) / dot(way, way)

    def area(self, name: str, low, high):
        """A test for the points an area covers. low and high cut a limb: 0 its start, 1 its end."""
        rig, points = self.rig, self.body.points
        owner = [rig.names[max(row, key=row.get)] for row in self.body.weights]

        def level(i, joint, following, *cuts):
            """How far to move point i along a limb to reach the nearest cut."""
            a, b = (rig.world[rig[f"{j}_{owner[i][-1]}"]] for j in (joint, following))
            t = self.along(f"{joint}_{owner[i][-1]}", f"{following}_{owner[i][-1]}", points[i])
            cut = min(cuts, key=lambda c: abs(c - t))
            return mul(sub(b, a), cut - t) if abs(cut - t) < 0.14 else None

        def limb(joint, following, a, b):
            a, b = low if low is not None else a, high if high is not None else b

            def test(i):
                own = owner[i]
                return own[:-2] == joint and a <= self.along(
                    f"{joint}_{own[-1]}", f"{following}_{own[-1]}", points[i]) <= b
            test.snap = lambda i: level(i, joint, following, a, b) if owner[i][:-2] == joint \
                else None
            return test

        def height(joint):
            return rig.world[rig[joint]][1]
        hips, chest, neck = height("hips"), height("chest"), height("neck")
        torso = ("hips", "spine", "chest", "clavicle_L", "clavicle_R", "neck")

        def trunk(a, b, arms=0.0, legs=0.0):
            def test(i):
                own, y = owner[i], points[i][1]
                if own in torso:
                    return a <= y <= b
                side = own[-1]
                if own.startswith(("upperarm", "forearm")) and arms:
                    t = self.along(f"upperarm_{side}", f"hand_{side}", points[i])
                    return t <= arms
                if own.startswith(("thigh", "shin")) and legs:
                    return self.along(f"thigh_{side}", f"foot_{side}", points[i]) <= legs
                return False

            def snap(i):
                own, y = owner[i], points[i][1]
                if own in torso:
                    near = min((a, b), key=lambda c: abs(c - y))
                    return (0, near - y, 0) if abs(near - y) < 0.02 * self.height else None
                if own.startswith(("upperarm", "forearm")) and arms:
                    return level(i, "upperarm", "hand", arms)
                return level(i, "thigh", "foot", legs) if own.startswith(("thigh", "shin")) \
                    and legs else None
            test.snap = snap
            return test
        waist, collar = hips + (chest - hips) * 0.25, neck + (height("head") - neck) * 0.15
        head = self.head_box()

        def helmet(i):
            if owner[i] not in ("head", "jaw") and not owner[i].startswith("eye"):
                return False
            x, y, z = head(points[i])
            return not (z > 0.35 and y < 0.72 and abs(x) < 0.72) and y > 0.12

        def beard(i):
            if owner[i] not in ("head", "jaw"):
                return False
            x, y, z = head(points[i])
            mouth = abs(x) < 0.34 and y > 0.17
            return y < 0.36 and z > -0.05 and not mouth and (z > 0.15 or y > 0.04)

        makers = {
            "chest": lambda: trunk(waist, collar), "vest": lambda: trunk(waist, collar, 0.06),
            "shirt": lambda: trunk(hips * 0.98, collar, high or 0.9),
            "tee": lambda: trunk(hips * 0.98, collar, high or 0.28),
            "trousers": lambda: trunk(0, waist, legs=high or 0.98),
            "shorts": lambda: trunk(0, waist, legs=high or 0.42),
            "belt": lambda: trunk(waist - 0.02 * self.height, waist + 0.02 * self.height),
            "shoulders": lambda: limb("upperarm", "forearm", -0.6, 0.42),
            "bracers": lambda: limb("forearm", "hand", 0.2, 0.96),
            "thighs": lambda: limb("thigh", "shin", 0.3, 0.9),
            "greaves": lambda: limb("shin", "foot", 0.02, 0.9),
            "helmet": lambda: helmet,
            "beard": lambda: beard,
            "gloves": lambda: lambda i: owner[i].startswith(
                ("hand", "thumb", "index", "middle", "ring", "little")),
            "boots": lambda: limb("shin", "foot", 0.4, 1.0)}
        if name not in makers:
            raise InputError(f"cover area must be one of {', '.join(makers)}")
        return makers[name]()

    def head_box(self):
        """Head coordinates: x and z from -1 to 1 across it, y from 0 at the chin to 1 on top."""
        rows = [p for i, p in enumerate(self.body.points[:self.skin_count()])
                if self.rig.names[max(self.body.weights[i], key=self.body.weights[i].get)]
                in ("head", "jaw")]
        low = [min(p[a] for p in rows) for a in range(3)]
        high = [max(p[a] for p in rows) for a in range(3)]
        return lambda p: ((2 * p[0] - low[0] - high[0]) / (high[0] - low[0]),
                          (p[1] - low[1]) / (high[1] - low[1]),
                          (2 * p[2] - low[2] - high[2]) / (high[2] - low[2]))

    def cover(self, cover: dict) -> None:
        unknown = set(cover) - COVER_KEYS
        if unknown or "area" not in cover:
            raise InputError(f"a cover has {', '.join(sorted(COVER_KEYS))}")
        area = cover["area"]
        if area in ("trousers", "shorts") and number(cover, "to", 1, 0, 1) < 0.25:
            raise InputError(f"cover {area}: 'to' is at least 0.25 of the leg")
        inside = self.area(area, cover.get("from"), cover.get("to"))
        whole = self.body.skin_surface(set())
        whole.points = list(whole.points)
        good = [inside(i) for i in range(len(whole.points))]
        # clothes may lie where the body is already hidden, so they are cut from the whole body
        faces = [f for f in whole.faces if sum(good[i] for i in f) * 2 > len(f)]
        snap = getattr(inside, "snap", None)
        if snap:  # a cut across a limb follows a straight line, not the edges of the mesh
            for i in {i for e in Surface([], faces, []).border() for i in e}:
                whole.points[i] = add(whole.points[i], snap(i) or (0, 0, 0))
        keep = set(faces)
        surface = whole.part(keep.__contains__)
        if not surface.faces:
            raise InputError(f"cover {area}: nothing left between 'from' and 'to'")
        near = self.links()
        covered = {i for i in range(len(good)) if good[i]}
        for _ in range(2):  # the skin still reaches two rows under the edge
            covered = {i for i in covered if near[i] <= covered}
        helmet = area == "helmet"
        ears: set[int] = set()
        if helmet:  # the face shows the skin beside its edge; only the crown and the ears must go
            head = self.head_box()
            ears = {i for i in covered if abs(head(whole.points[i])[0]) > 0.76
                    and head(whole.points[i])[2] < 0.3}
            covered = ears | {i for i in covered if head(whole.points[i])[1] > 0.8}
        self.hidden |= covered
        cloth = area in ("shirt", "tee", "trousers", "shorts", "gloves")
        size = self.height / 1.8
        rounds = 2 if cloth else 40 if helmet else 8
        body, outward = surface.points, surface.normals()
        surface.smooth(int(number(cover, "smooth", rounds, 0, 60)))
        flat = {whole.points[i] for i in ears}
        surface.points = [
            p if q in flat else sub(p, mul(n, min(0.0, dot(sub(p, q), n))))  # never into the body
            for p, q, n in zip(surface.points, body, outward)]
        ring = surface.neighbours()
        loose = [i for i, q in enumerate(body) if q in flat]
        for _ in range(60 if loose else 0):  # a sheet stretched over the ears
            for i in loose:
                surface.points[i] = mul(tuple(map(sum, zip(*(surface.points[k] for k in ring[i])))),
                                        1 / len(ring[i]))
        surface.thicken(number(cover, "out", 0.007 if cloth else 0.018, 0.001, 0.2) * size,
                        number(cover, "depth", 0.006 if cloth else 0.012, 0.001, 0.2) * size)
        name = cover.get("colour", "main")
        kind = cover.get("surface", "cloth" if cloth else "fur" if area == "beard"
                         else "metal")
        if kind not in model_surface.SURFACES:
            raise InputError(f"cover {area}: surface is one of {', '.join(model_surface.SURFACES)}")
        self.boxed(surface, model_surface.SURFACES[kind][0])
        colour = linear(self.palette.hex(name))
        surface.colours = [colour] * len(surface.points)
        look = (kind, number(cover, "rough", 1.0, 0, 1),
                number(cover, "metal", float(model_surface.SURFACES[kind][1]), 0, 1),
                number(cover, "bump", 1.0, 0, 4))
        self.pieces.setdefault(look, []).append((area, surface))

    def sew(self) -> None:
        """Covers of one surface become one mesh: every material is one more draw call."""
        for (kind, rough, metal, bump), pieces in self.pieces.items():
            whole = Surface([], [], [], [], [], [])
            for _, piece in pieces:
                first, first_uv = len(whole.points), len(whole.uvs)
                whole.points += piece.points
                whole.weights += piece.weights
                whole.colours += piece.colours
                whole.uvs += piece.uvs
                whole.faces += [tuple(i + first for i in f) for f in piece.faces]
                whole.corners += [tuple(i + first_uv for i in f) for f in piece.corners]
            name = "_".join(dict.fromkeys(area for area, _ in pieces))
            self.sheet.add(whole, self.sheet.material(
                f"{name}_{kind}", rough=rough, metal=metal, both=True, bump=bump,
                **self.surface_maps(kind)))

    def links(self) -> list[set]:
        """The neighbours of every point of the body, worked out once."""
        if not self.near:
            self.near = self.body.skin_surface(set()).neighbours()
        return self.near

    def surface_maps(self, kind: str) -> dict:
        if kind not in self.surfaces:
            made = {} if kind in ("plain", "glass") else model_surface.maps(kind, self.texture)
            self.surfaces[kind] = {
                {"colour": "base"}.get(k, k): self.sheet.picture(f"{kind}_{k}", data)
                for k, (data, _) in made.items()}
        return self.surfaces[kind]

    @staticmethod
    def boxed(surface: Surface, tile: float) -> None:
        """Texture coordinates from the side each face looks to, in metres over the tile."""
        surface.uvs, surface.corners = [], []
        index: dict[tuple, int] = {}
        for face in surface.faces:
            a, b, c = (surface.points[i] for i in face[:3])
            n = cross(sub(b, a), sub(c, a))
            side = 0 if abs(n[0]) > abs(n[2]) else 2
            row = []
            for i in face:
                p = surface.points[i]
                key = (i, side)
                if key not in index:
                    index[key] = len(surface.uvs)
                    surface.uvs.append((p[2 - side] / tile, -p[1] / tile))
                row.append(index[key])
            surface.corners.append(tuple(row))

    # ------------------------------------------------ things it carries

    def grip(self, side: str):
        """Puts a model that stands on its grip along Y into a closed hand."""
        rig = self.rig
        wrist, middle, first, last = (rig.world[rig[f"{j}_{side}"]] for j in (
            "hand", "middle1", "index1", "little1"))
        up = norm(sub(first, last))
        out = sub(middle, wrist)
        ahead = norm(sub(out, mul(up, dot(out, up))))
        across = cross(up, ahead)
        palm = mul(across, (-1 if side == "L" else 1) * 0.02 * self.height)
        if palm[1] > 0:
            palm = mul(palm, -1)
        centre = add(add(wrist, mul(out, 0.95)), palm)
        return lambda p: add(centre, add(add(mul(across, p[0]), mul(up, p[1])), mul(ahead, p[2])))

    def gear(self, parts: list) -> None:
        """model_kit.py parts on the character's joints, with that tool's PBR surfaces."""
        colours = self.palette
        colours.materials = model_real.Materials(self.spec.get("materials", {}), None,
                                                 self.texture, 1)
        kit = model_kit.Assembly(colours, self.rig)
        kit.shading = "smooth"
        for i, part in enumerate(parts):
            part = dict(part)
            held, joint = part.pop("hold", None), None
            if held not in (None, "L", "R"):
                raise InputError(f"gear {i}: hold is L or R")
            outer = self.grip(held) if held else None
            if held:
                joint = f"hand_{held}"
            kit.add_part(part, f"gear {i} ({part.get('note', part.get('shape'))})", colours,
                         outer, joint)
        groups: dict[str, list] = {}
        for tri in kit.mesh.tris:
            groups.setdefault(colours.surfaces[tri[3]][0], []).append(tri)
        merged: dict[tuple, tuple] = {}
        for key, tris in groups.items():
            surface, stem, glow = key.split("|")
            alike = (surface, json.dumps(colours.materials.entries[key], sort_keys=True),
                     stem if glow or surface == "gem" else "")
            merged.setdefault(alike, (key, []))[1].extend(tris)
        pictures: dict = {}
        for key, tris in merged.values():
            self.gear_material(key, tris, pictures)

    def gear_material(self, key: str, tris: list, pictures: dict) -> None:
        colours, sheet = self.palette, self.sheet
        surface, stem, glow = key.split("|")
        entry = colours.materials.entries[key]
        metal = entry.get("metal", model_surface.SURFACES.get(surface, (1, 0, 0))[1])
        shades = {t[3]: linear(colours.surfaces[t[3]][1]) for t in tris}
        factor = tuple(max(1e-3, *(s[a] for s in shades.values())) for a in range(3))
        tile = float(entry.get("tile", model_surface.SURFACES.get(surface, (1.0,))[0]))
        sheet.doc["materials"].append(model_real.material(
            f"M_{self.name}_gear_{stem.strip('#')}", surface, entry, factor, glow, metal,
            colours.materials, sheet.doc, sheet.out, pictures))
        index, order, store = {}, [], [[], [], [], [], [], []]
        for a, b, c, shade, weights, normals, uvs, _ in tris:
            tint = tuple(min(65535, round(s / f * 65535)) for s, f in zip(shades[shade], factor))
            for p, row, n, (u, v, around) in zip((a, b, c), weights, normals, uvs):
                u = u * max(1, round(around / tile)) if around else u / tile
                joints, shares = model_skin.four({j: w for j, w in row if w > 0})
                vertex = (p, n, (u, -v / tile), (*tint, 65535), joints, shares)
                if vertex not in index:
                    index[vertex] = len(store[0])
                    for column, value in zip(store, vertex):
                        column.append(value)
                order.append(index[vertex])
        sheet.triangle_count += len(tris)
        sheet.write(len(sheet.doc["materials"]) - 1, order, *store)

    # ------------------------------------------------ clips

    def clips(self, wanted) -> dict:
        rig = self.rig
        unknown = [c for c in wanted if c not in MOTIONS and c != "jump"]
        if unknown:
            raise InputError(f"no clip {', '.join(unknown)}; there are {', '.join(MOTIONS)}, jump")
        bones = {"hips": "Body", "spine": "Abdomen", "chest": "Torso", "neck": "Neck",
                 "head": "Head"}
        limbs = {}
        for s in "LR":
            bones.update({f"clavicle_{s}": f"Shoulder.{s}", f"upperarm_{s}": f"UpperArm.{s}",
                          f"forearm_{s}": f"LowerArm.{s}", f"hand_{s}": f"Wrist.{s}",
                          f"thigh_{s}": f"UpperLeg.{s}", f"shin_{s}": f"LowerLeg.{s}",
                          f"foot_{s}": f"Foot.{s}"})
            limbs.update({f"upperarm_{s}": (f"forearm_{s}", f"LowerArm.{s}"),
                          f"forearm_{s}": (f"hand_{s}", f"Wrist.{s}"),
                          f"hand_{s}": (f"middle1_{s}", f"Middle2.{s}"),
                          f"thigh_{s}": (f"shin_{s}", f"LowerLeg.{s}"),
                          f"shin_{s}": (f"foot_{s}", f"Foot.{s}")})
            for ours, theirs in (("index", "Index"), ("middle", "Middle"), ("ring", "Ring"),
                                 ("little", "Pinky")):
                for k in (1, 2, 3):
                    bones[f"{ours}{k}_{s}"] = f"{theirs}{k + 1}.{s}"
                for k in (1, 2):
                    limbs[f"{ours}{k}_{s}"] = (f"{ours}{k + 1}_{s}", f"{theirs}{k + 2}.{s}")
                limbs[f"{ours}3_{s}"] = limbs[f"{ours}2_{s}"]
            for k in (1, 2, 3):
                bones[f"thumb{k}_{s}"] = f"Thumb{k}.{s}"
        player = model_skin.Player(packs.Glb(packs.ensure("creatures") / ACTOR))
        feet = ["foot_L", "foot_R"]
        out = {}
        for name in wanted:
            if name == "jump":
                out[name] = self.own_jump()
            else:
                out[name] = model_skin.retarget(player, MOTIONS[name][0], rig, bones, limbs,
                                                "thigh_L", feet)
        for joint, degrees in self.spec.get("posture", {}).items():
            if joint not in rig.names:
                raise InputError(f"posture: no joint {joint!r}")
            lean = model_clips.quat(model_kit.vector(degrees, f"posture {joint}"))
            for clip in out.values():
                rows = clip["rot"].get(rig[joint], [model_skin.STILL] * clip["keys"])
                clip["rot"][rig[joint]] = [model_clips.qmul(row, lean) for row in rows]
        return out

    def own_jump(self) -> dict:
        """make_model.py's jump, made for arms that hang, on a body whose arms stand out."""
        rig = self.rig
        clip = model_clips.presets("biped", rig)["jump"]
        straight = {}
        for s, x in (("L", 1), ("R", -1)):
            for joint, following in (("upperarm", "forearm"), ("forearm", "hand")):
                way = sub(rig.world[rig[f"{following}_{s}"]], rig.world[rig[f"{joint}_{s}"]])
                straight[f"{joint}_{s}"] = model_skin.between(way, (x * 0.06, -1.0, 0.0))
            straight[f"hand_{s}"] = straight[f"forearm_{s}"]
        whole = []
        for j, name in enumerate(rig.names):
            p = rig.parents[j]
            whole.append(straight.get(name, whole[p] if p >= 0 else model_skin.STILL))
        keys, baked = model_clips.KEYS, {"length": clip["length"], "keys": model_clips.KEYS,
                                         "rot": {}, "move": {}, "scale": {}}
        root, legs = rig.parents.index(-1), []
        for j, name in enumerate(rig.names):
            above = whole[rig.parents[j]] if rig.parents[j] >= 0 else model_skin.STILL
            track = clip["rot"].get(name, [[0, 0, 0, 0]])
            if "arm" in name:  # half as high: raised hands look like a surrender on a real body
                track = [[t, *(a * 0.45 for a in turns)] for t, *turns in track]
            baked["rot"][j] = [model_clips.qmul(model_clips.qmul(model_skin.back(above),
                               model_clips.quat(model_clips.sample(track, k / (keys - 1)))),
                               whole[j]) for k in range(keys)]
        for k in range(keys):
            turns: list = []
            for j, p in enumerate(rig.parents):
                turns.append(model_clips.qmul(turns[p], baked["rot"][j][k]) if p >= 0
                             else baked["rot"][j][k])
            legs.append(model_skin.low_point(rig, turns, ["toe_L", "toe_R", "foot_L", "foot_R"],
                                             root))
        baked["move"][root] = [(0.0, -low, 0.0) for low in legs]
        return baked


def under(surface: Surface, height: float) -> Surface:
    """The faces of a surface with every corner below a height."""
    keep = [i for i, f in enumerate(surface.faces)
            if all(surface.points[p][1] < height for p in f)]
    return Surface(surface.points, [surface.faces[i] for i in keep], surface.weights, surface.uvs,
                   [surface.corners[i] for i in keep])


def swap(target: str | None) -> str | None:
    if not target:
        return target
    folder, name = target.rsplit("/", 1)
    return f"{folder}/{ {'l-': 'r-', 'r-': 'l-'}.get(name[:2], name[:2])}{name[2:]}"


def linear(value: str) -> tuple:
    return model_real.linear(value)


def number(spec: dict, key: str, default: float, low: float, high: float) -> float:
    value = spec.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise InputError(f"{key} must be a number from {low:g} to {high:g}")
    return float(value)


def share(spec: dict, key: str, default: float) -> float:
    return number(spec, key, default, 0, 1)


# ---------------------------------------------------------------- command line

def recipes() -> dict[str, dict]:
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(RECIPES.glob("*.json"))}


def read_spec(path: Path) -> dict:
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read the spec {path}: {exc}") from exc
    if not isinstance(spec, dict) or set(spec) - SPEC_KEYS:
        raise InputError(f"{path}: a spec is an object with only {', '.join(sorted(SPEC_KEYS))}")
    return spec


def build(args) -> dict:
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    spec = read_spec(Path(args.spec))
    if args.height:
        spec["height"] = args.height
    name = re.sub(r"[^A-Za-z0-9_]", "_", str(spec.get("name") or Path(args.out).stem))
    if args.finish == "close":
        import model_close
        model_close.ready()
        from human_close import ClosePerson
        person = ClosePerson(spec, name, args.texture, args.detail)
    else:
        if isinstance(spec.get("outfit_colour"), dict):
            spec["outfit_colour"] = next(iter(spec["outfit_colour"].values()), None)
        person = Person(spec, name, args.texture)
    person.dress()
    if person.sheet.triangle_count > args.max_triangles:
        raise CheckError(f"{person.sheet.triangle_count} triangles, over {args.max_triangles}")
    clips = person.clips(args.clips.split(",") if args.clips else
                         spec.get("clips", DEFAULT_CLIPS))
    data = base.finish_gltf(name, person.sheet.tidy(), person.sheet.out, person.sheet.primitives,
                            person.rig, clips, 0.0, person.face_parts())
    if not args.dry_run:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    return {"out": args.out, "name": name, "triangles": person.sheet.triangle_count,
            "materials": len(person.sheet.doc["materials"]), "joints": len(person.rig.names),
            "animations": list(clips), "height_m": person.height, "bytes": len(data),
            "record": [packs.notice("humans"), packs.notice("creatures")],
            "written": not args.dry_run}


def listing() -> dict:
    out = {"recipes": {k: v.get("about", "") for k, v in recipes().items()},
           "clips": [*MOTIONS, "jump"]}
    folder = packs.pack_folder("humans")
    if not (folder / packs.PACKS["humans"]["check"]).is_file():
        out["more"] = "build once to download the packs; list then shows hair, clothes and shapes"
        return out
    catalog = json.loads((folder / "assets" / "catalog.json").read_text(encoding="utf-8"))
    for kind in ("hair", "outfits", "shoes", "hats", "skins", "eyes", "eyebrows"):
        out[kind] = [i["id"] for i in catalog[kind]]
    out["shapes"] = [s["id"] for g in catalog["sliders"] for s in g["sliders"]
                     if "|" not in s["id"]]
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split(
        "\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    sub_parsers = p.add_subparsers(dest="command", required=True)
    sub_parsers.add_parser("list", parents=[common])
    r = sub_parsers.add_parser("recipe", parents=[common])
    r.add_argument("recipe")
    r.add_argument("--out", required=True)
    r.add_argument("--dry-run", action="store_true")
    b = sub_parsers.add_parser("build", parents=[common])
    b.add_argument("spec")
    b.add_argument("--out", required=True)
    b.add_argument("--height", type=float, help="metres; wins over the spec")
    b.add_argument("--clips", help="comma list; wins over the spec")
    b.add_argument("--texture", type=int, choices=model_kit.TEXTURES, default=512,
                   help="pixels of the generated surfaces (covers and gear)")
    b.add_argument("--finish", choices=("close", "plain"), default="close",
                   help="close: skin, cloth and hair for a camera near the character (needs Pillow "
                        "and numpy); plain: the raw model, for crowds and far away")
    b.add_argument("--detail", type=int, choices=(512, 1024, 2048), default=1024,
                   help="close finish: pixels of the outfit, the skin and the hair")
    b.add_argument("--max-triangles", type=int, default=MAX_TRIANGLES)
    b.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "list":
            data = listing()
            text = "\n".join(f"{k}: " + ("\n  ".join(["", *(f"{a}: {b}" for a, b in v.items())])
                                         if isinstance(v, dict) else
                                         v if isinstance(v, str) else ", ".join(v))
                             for k, v in data.items())
        elif args.command == "recipe":
            found = RECIPES / f"{args.recipe}.json"
            if args.recipe not in recipes():
                raise InputError(f"no recipe {args.recipe!r}; there are {', '.join(recipes())}")
            if not args.dry_run:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(found.read_text(encoding="utf-8"), encoding="utf-8")
            data = {"out": args.out, "written": not args.dry_run}
            text = (f"{'Would write' if args.dry_run else 'Wrote'} {args.out}: "
                    "change it to the character sheet, then build it.")
        else:
            data = build(args)
            text = (f"{'Wrote' if data['written'] else 'Would write'} {data['out']}: "
                    f"{data['triangles']} triangles, {data['materials']} materials, "
                    f"{data['joints']} joints, clips {', '.join(data['animations'])}.")
    except (InputError, CheckError) as exc:
        code = 1 if isinstance(exc, CheckError) else 2
        print(json.dumps({"ok": False, "summary": str(exc)}) if args.json else f"error: {exc}",
              file=sys.stdout if args.json else sys.stderr)
        return code
    print(json.dumps({"ok": True, "summary": text, "data": data}, indent=2) if args.json else text)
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

#!/usr/bin/env python3
"""Take a rigged, animated CC0 creature from the free library and make it the game's own.

  python creature_model.py list                              creatures, by kind, with their clips
  python creature_model.py info wolf                         its colours, joints, clips
  python creature_model.py build wolf --out creatures/fang/fang.glb --height 0.95 \
      --finish realistic --colours "Main=#5b5148,Main_Light=#b9ab98"
  python model_preview.py creatures/fang/fang.glb --out fang.png --clips

80 creatures with hand-made animation: wolves, deer, foxes, dinosaurs, dragons, orcs,
zombies, slimes, robots, mechs and cartoon people, downloaded once (34 MB) and then used offline.
--finish stylised (default) keeps the flat-colour look. --finish realistic makes the shape round
and gives it a fur coat with real strands, scales or skin with relief, wet eyes and bone claws; it
suits the ones with true proportions (marked "natural" in the list). Always change the colours and
the size to the style bible: a library creature as it comes is a stock look.

The .glb is glTF 2.0 with no extensions: Y up, front +Z, metres, feet on the floor, clips renamed
to idle, walk, run, attack, hit, death... Prints one JSON object with --json. --dry-run writes
nothing. Exit codes: 0 written, 1 a check failed (nothing written), 2 bad input. Python 3.10+,
standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import make_model as base
import model_clips
import model_fur
import model_packs as packs
import model_real
import model_skin
import model_surface
from make_model import FLOAT, InputError
from model_skin import Surface

FOLDER = "library/lowpoly"
MAX_TRIANGLES = 90000
SMOOTH_LIMIT = 45000   # triangles of one surface after smoothing, unless --detail says more
# coat: (surface, hair length and tile in metres for a creature one metre tall)
NATURAL = {"wolf": ("fur", 0.075), "husky": ("fur", 0.075), "fox": ("fur", 0.075),
           "shiba": ("fur", 0.05), "deer": ("fur", 0.014), "stag": ("fur", 0.016),
           "raptor": ("scales", 0), "trex": ("scales", 0), "triceratops": ("scales", 0),
           "wyvern": ("scales", 0), "frog": ("skin", 0)}
KINDS = {"animals": "wolf husky fox shiba pug cat wolf_cartoon deer stag frog bat bee crab",
         "dinosaurs and dragons": "raptor trex triceratops wyvern dragon dragon_whelp dino",
         "monsters": "orc_brute yeti demon demon_blue goblin zombie zombie_grunt skeleton "
                     "skeleton_grunt skeleton_crew ghost ghost_skull imp mushroom_imp "
                     "mushroom_king alien_big ninja_brute skull_hopper blob_alien blob_bird "
                     "blob_ninja blob_orc blob_wizard blob_yeti slime_drop slime_green "
                     "slime_horned slime_pink slime_spiky armored_bee fluffy_flyer jelly_flyer "
                     "pebble_flyer",
         "robots and machines": "robot_flyer robot_flyer_gun robot_gunner robot_large "
                                "robot_walker mech mech_heavy",
         "people": "adventurer hooded_adventurer monarch soldier rogue pirate astronaut worker "
                   "mini_male_a mini_male_b mini_male_c mini_male_d mini_male_e mini_male_f "
                   "mini_female_a mini_female_b mini_female_c mini_female_d mini_female_e "
                   "mini_female_f"}
# the first match names a clip; a clip nothing matches keeps its own name in lower case
CLIPS = ((r"idle(_neutral)?$|flying_idle$", "idle"), (r"walk(ing)?$", "walk"),
         (r"(gallop|run(ning)?|sprint|fast_flying)$", "run"), (r"flying$", "fly"),
         (r"(attack|bite_front|punch|headbutt|attack_headbutt|sword_slash|dagger_attack|"
          r"punch_right)$", "attack"),
         (r"(hit_?reci?e?ve?(_1)?|hitrecieve(_1)?|hitreact|hit|recievehit|idle_hitreact_left)$",
          "hit"),
         (r"(death|dead|die|dea)$", "death"), (r"(jump|gallop_jump)$", "jump"))
PARTS = ((r"eye.*white", "eye_white"), (r"eye", "eye"), (r"claw|hoof|hooves|horn|teeth|tooth",
                                                      "bone"),
         (r"nose|mouth|tongue|gum", "wet"))


class CheckError(Exception):
    """The model is valid but breaks a limit; nothing is written."""


class Creature:
    def __init__(self, name: str) -> None:
        self.name = name
        folder = packs.ensure("creatures") / FOLDER
        path = folder / f"{name}.glb"
        if not re.fullmatch(r"[a-z0-9_]+", name) or not path.is_file():
            raise InputError(f"no creature {name!r}; see 'creature_model.py list'")
        self.glb = packs.Glb(path)
        self.player = model_skin.Player(self.glb)
        doc = self.glb.doc
        if not doc.get("skins"):
            raise InputError(f"{name} has no skeleton")
        self.clips = self.named_clips(doc)
        self.colours = {m.get("name", f"colour{i}"): m.get("pbrMetallicRoughness", {}).get(
            "baseColorFactor", [1, 1, 1, 1])[:3] for i, m in enumerate(doc["materials"])}
        self.textured = any("baseColorTexture" in m.get("pbrMetallicRoughness", {})
                            for m in doc["materials"])

    @staticmethod
    def named_clips(doc: dict) -> dict[str, str]:
        """our clip name -> the clip's name in the file."""
        out: dict[str, str] = {}
        plain = list(dict.fromkeys(a["name"].split("|")[-1] for a in doc.get("animations", ())))
        for wanted in (True, False):
            for clip in plain:
                short = clip.lower()
                ours = next((n for rule, n in CLIPS if re.search(rf"(^|_){rule}", short)), None)
                if wanted and ours and ours not in out:
                    exact = [c for c in plain if re.fullmatch(CLIPS[[n for _, n in CLIPS].index(
                        ours)][0], c.lower())]
                    out[ours] = exact[0] if exact else clip
                elif not wanted and clip not in out.values() and short:
                    out[re.sub(r"[^a-z0-9]+", "_", short)] = clip
        return out

    def gather(self, height: float | None) -> None:
        """Every mesh in one bind pose, in metres, and the matrices that go with it."""
        doc, player, rows = self.glb.doc, self.player, self.glb.rows
        first = doc["skins"][0]
        self.joints = list(first["joints"])
        for skin in doc["skins"][1:]:
            self.joints += [j for j in skin["joints"] if j not in self.joints]
        where = {j: i for i, j in enumerate(self.joints)}
        bind = dict(zip(first["joints"], rows(first["inverseBindMatrices"])))
        for skin in doc["skins"][1:]:  # other meshes may count in other units
            own = dict(zip(skin["joints"], rows(skin["inverseBindMatrices"])))
            shared = next((j for j in own if j in bind), None)
            if shared is None:
                raise InputError(f"{self.name}: its meshes share no joint")
            change = model_skin.times(model_skin.inverse(own[shared]), bind[shared])
            for j, m in own.items():
                bind.setdefault(j, model_skin.times(m, change))
        rest = player.pose()
        pieces = []
        for i, node in enumerate(player.nodes):
            if "mesh" not in node:
                continue
            for primitive in doc["meshes"][node["mesh"]]["primitives"]:
                pieces.append(self.piece(i, node, primitive, bind, where, rest))
        top = next(j for j in first["joints"] if player.parent.get(j) not in where)
        stand = model_skin.turn_of(rest[player.parent[top]]) if top in player.parent \
            else model_skin.STILL
        unit = math.dist((0, 0, 0), rest[top][:3]) / math.dist(
            (0, 0, 0), model_skin.inverse(bind[top])[:3])
        now = self.tallness(pieces, bind)
        self.grow = height / now if height else 1.0
        self.height = now * self.grow
        size = unit * self.grow
        whole = model_skin.matrix((0, 0, 0), stand, (size, size, size))
        undo, big = model_skin.inverse(whole), self.grow
        for piece in pieces:
            piece.points = [apply(whole, p) for p in piece.points]
        self.top, self.stand = top, stand
        above = rest[player.parent[top]] if top in player.parent else model_skin.matrix(
            (0, 0, 0), model_skin.STILL, (1, 1, 1))
        self.stretch = math.dist((0, 0, 0), above[:3]) * big  # centimetres and the like, undone
        self.lift = base.mul(above[12:15], big)
        spread = model_skin.matrix((0, 0, 0), model_skin.STILL, (self.stretch,) * 3)
        self.bind = [model_skin.times(model_skin.times(spread, bind[j]), undo)
                     for j in self.joints]
        self.pieces = pieces
        places = [model_skin.inverse(m)[12:15] for m in self.bind]
        self.skeleton = [(player.nodes[j].get("name", str(j)), p,
                          where.get(player.parent.get(j), -1))
                         for j, p in zip(self.joints, places)]

    def piece(self, index, node, primitive, bind, where, rest) -> Surface:
        rows, doc = self.glb.rows, self.glb.doc
        attributes = primitive["attributes"]
        points = [tuple(p) for p in rows(attributes["POSITION"])]
        order = [i[0] for i in rows(primitive["indices"])]
        if "skin" in node:
            skin = doc["skins"][node["skin"]]
            names, shares = rows(attributes["JOINTS_0"]), rows(attributes["WEIGHTS_0"])
            weights = []
            for js, ws in zip(names, shares):
                row: dict[int, float] = {}
                for j, w in zip(js, ws):
                    if w > 0:
                        k = where[skin["joints"][j]]
                        row[k] = row.get(k, 0) + w
                weights.append(row or {0: 1.0})
            own = dict(zip(skin["joints"], rows(skin["inverseBindMatrices"])))
            shared = next(j for j in own if j in bind)
            change = model_skin.times(model_skin.inverse(bind[shared]), own[shared])
        else:  # a thing that hangs on a joint, such as a club
            holder = index
            while holder not in where:
                if holder not in self.player.parent:
                    raise InputError(f"{self.name}: a mesh hangs on nothing")
                holder = self.player.parent[holder]
            weights = [{where[holder]: 1.0}] * len(points)
            change = model_skin.times(model_skin.inverse(bind[holder]), model_skin.times(
                model_skin.inverse(rest[holder]), rest[index]))
        points = [apply(change, p) for p in points]
        surface = Surface(points, [tuple(order[i:i + 3]) for i in range(0, len(order), 3)], weights)
        surface.material = primitive.get("material", 0)
        surface.given = rows(attributes["NORMAL"]) if "NORMAL" in attributes else None
        surface.turn = change
        if "TEXCOORD_0" in attributes:
            surface.uvs, surface.corners = rows(attributes["TEXCOORD_0"]), surface.faces
        return surface

    def tallness(self, pieces, bind) -> float:
        """Height of the first frame of its idle clip; the bind pose can be a stretched one."""
        pose = self.player.pose(self.clips.get("idle") or next(iter(self.clips.values())), 0.0)
        ready = [model_skin.times(pose[j], bind[j]) for j in self.joints]
        ys = []
        for piece in pieces:
            for p, row in zip(piece.points, piece.weights):
                ys.append(sum(w * (ready[j][1] * p[0] + ready[j][5] * p[1] + ready[j][9] * p[2]
                                   + ready[j][13]) for j, w in row.items()) / sum(row.values()))
        self.floor = min(ys)
        return max(ys) - min(ys)

    # ------------------------------------------------ looks

    def plain(self, sheet: model_skin.Sheet, colours: dict) -> None:
        """The library's own look, in the game's colours."""
        doc, made = self.glb.doc, {}
        for piece in self.pieces:
            if piece.material not in made:
                source = doc["materials"][piece.material]
                pbr = source.get("pbrMetallicRoughness", {})
                more = {"both": source.get("doubleSided")}
                if "baseColorTexture" in pbr:
                    image = doc["images"][doc["textures"][pbr["baseColorTexture"]["index"]][
                        "source"]]
                    more["base"] = sheet.picture(f"skin{piece.material}",
                                                 self.glb.view(image["bufferView"]))
                name = source.get("name", f"colour{piece.material}")
                made[piece.material] = sheet.material(name, colours[name], 0.75, **more)
            if not self.textured:
                piece.uvs = piece.corners = None
            sheet.add(piece, made[piece.material], self.bent(piece))

    def bent(self, piece: Surface) -> list[tuple] | None:
        """The file's normals in the new bind pose, so hard edges stay hard."""
        if not piece.given:
            return None
        turn = model_clips.qmul(self.stand, model_skin.turn_of(piece.turn))
        return [base.norm(model_clips.turn(turn, n)) for n in piece.given]

    def realistic(self, sheet: model_skin.Sheet, colours: dict, args) -> None:
        coat, hair = NATURAL.get(self.name, ("skin", 0))
        if args.coat:
            coat = args.coat
            hair = hair or 0.03
        hair = (args.hair if args.hair is not None else hair) * self.height
        groups: dict[str, list] = defaultdict(list)
        for piece in self.pieces:
            name = self.glb.doc["materials"][piece.material].get("name", "")
            rule = next((k for words, k in PARTS if re.search(words, name.lower())), None)
            if rule is None and max(self.colours[name]) < 0.025:
                rule = "eye"  # the library's plain black: eyes, noses and claws
            piece.colours = [colours[name]] * len(piece.points)
            groups[rule or coat].append(piece)
        gap = self.height * 2e-4
        for kind, pieces in groups.items():
            surface = model_fur.weld(joined(pieces), gap)
            rounds = 2 if kind in ("scales", "skin") else 1
            for _ in range(rounds if args.detail is None else args.detail):
                if args.detail is not None or len(surface.faces) * 4 <= SMOOTH_LIMIT:
                    surface = model_fur.subdivide(surface)
            if kind == coat:
                self.hide(sheet, surface, coat, hair, args)
            else:
                colour = {"eye": (0.012, 0.009, 0.007), "eye_white": (0.75, 0.72, 0.66)}.get(kind)
                rough = {"eye": 0.06, "eye_white": 0.15, "wet": 0.25, "bone": 0.45}[kind]
                if colour:
                    surface.colours = None
                sheet.add(surface, sheet.material(kind, colour or (1, 1, 1), rough))

    def hide(self, sheet, surface: Surface, coat: str, hair: float, args) -> None:
        low = min(p[1] for p in surface.points)
        model_fur.coat(surface, args.seed, 2 if coat == "fur" else 5, 0.16, self.height * 0.12)
        if args.markings:
            model_fur.markings(surface, 0.42 if coat == "fur" else 0.6, 2.0 if coat == "fur"
                               else 1.7)
        model_fur.occlude(surface, low, self.height)
        normals = surface.normals()
        tile = model_surface.SURFACES[coat][0] * (1 if coat == "fur" else max(
            0.4, self.height / 2.2))
        model_fur.box_uvs(surface, normals, tile)
        maps = {{"colour": "base"}.get(k, k): sheet.picture(f"{coat}_{k}", data)
                for k, (data, _) in model_surface.maps(coat, args.texture, args.seed).items()}
        lift = 1.75 if coat == "fur" else 1.3  # the pictures are darker than white
        surface.colours = [tuple(min(1.0, c * lift) for c in row) for row in surface.colours]
        sheet.add(surface, sheet.material(coat, rough=1.0, **maps), normals)
        count = args.shells if args.shells is not None else min(
            8 if hair > 0.02 * self.height else 4, 60000 // len(surface.faces))
        if coat == "fur" and count and hair > 0:
            layers, bends = model_fur.shells(surface, self.skeleton, count, hair, 0.9, args.seed)
            strands = sheet.picture("strands", model_fur.strand_png(args.seed))
            sheet.add(layers, sheet.material("strands", rough=0.85, base=strands, mask=0.36),
                      bends)

    # ------------------------------------------------ the file

    def save(self, name: str, sheet: model_skin.Sheet, wanted: list[str]) -> bytes:
        """The surfaces on the library's own skeleton, in metres, with its clips renamed."""
        doc, out, player = sheet.tidy(), sheet.out, self.player
        used: set[int] = set()
        for j in self.joints:
            while j not in used and player.parent.get(self.top) != j:
                used.add(j)
                if j not in player.parent:
                    break
                j = player.parent[j]
        new = {old: i + 2 for i, old in enumerate(i for i in player.order if i in used)}
        doc["nodes"] = [{"name": name, "children": [1]},
                        {"name": "rig", "children": [], "rotation": list(self.stand),
                         "translation": [self.lift[0], self.lift[1] - self.floor * self.grow,
                                         self.lift[2]]}]
        for old in new:
            source = player.nodes[old]
            node = {"name": source.get("name", f"joint_{old}")}
            if "matrix" in source:
                raise InputError(f"{self.name}: a joint stores a matrix")
            for key in ("rotation", "scale"):
                if key in source:
                    node[key] = list(source[key])
            node["translation"] = list(base.mul(source.get("translation", (0, 0, 0)), self.stretch))
            doc["nodes"].append(node)
            parent = doc["nodes"][new.get(player.parent.get(old), 1)]
            parent.setdefault("children", []).append(new[old])
        doc["skins"] = [{"name": f"{name}_rig", "joints": [new[j] for j in self.joints],
                         "skeleton": 1, "inverseBindMatrices": out.accessor(
                             [(*m[:3], 0.0, *m[4:7], 0.0, *m[8:11], 0.0, *m[12:15], 1.0)
                              for m in self.bind], "MAT4", FLOAT)}]
        doc["animations"] = [self.animation(clip, new, out) for clip in wanted]
        doc["meshes"] = [{"name": name, "primitives": sheet.primitives}]
        doc["nodes"][0]["children"].append(len(doc["nodes"]))
        doc["nodes"].append({"name": f"{name}_mesh", "mesh": 0, "skin": 0})
        return base.pack_glb(doc, out)

    def animation(self, clip: str, new: dict, out: base.Builder) -> dict:
        samplers, channels, times = [], [], {}
        for old, paths in self.player.track(self.clips[clip]).items():
            for path, (keys, rows, how) in paths.items():
                if old not in new:
                    continue
                if tuple(keys) not in times:
                    times[tuple(keys)] = out.accessor(keys, "SCALAR", FLOAT, bounds=True)
                if path == "translation":
                    rows = [base.mul(r, self.stretch) for r in rows]
                samplers.append({"input": times[tuple(keys)], "interpolation": how,
                                 "output": out.accessor(rows, "VEC4" if path == "rotation"
                                                        else "VEC3", FLOAT)})
                channels.append({"sampler": len(samplers) - 1,
                                 "target": {"node": new[old], "path": path}})
        return {"name": clip, "samplers": samplers, "channels": channels}


def joined(pieces: list[Surface]) -> Surface:
    out = Surface([], [], [], colours=[])
    for piece in pieces:
        first = len(out.points)
        out.points += piece.points
        out.weights += piece.weights
        out.colours += piece.colours
        out.faces += [tuple(i + first for i in f) for f in piece.faces]
    return out


def apply(m, p) -> tuple:
    return tuple(m[a] * p[0] + m[4 + a] * p[1] + m[8 + a] * p[2] + m[12 + a] for a in range(3))


def colours_of(text: str | None, own: dict) -> dict[str, tuple]:
    """--colours "Main=#5b5148,..." over the library's own; values are linear."""
    out = {name: tuple(c) for name, c in own.items()}
    for item in (text or "").split(","):
        if not item.strip():
            continue
        name, _, value = item.partition("=")
        if name.strip() not in out or not re.fullmatch(r"#[0-9a-fA-F]{6}", value.strip()):
            raise InputError(f"--colours takes NAME=#rrggbb with the names {', '.join(out)}")
        out[name.strip()] = model_real.linear(value.strip())
    return out


# ---------------------------------------------------------------- command line

def build(args) -> dict:
    if not args.out.lower().endswith(".glb"):
        raise InputError("--out must end in .glb")
    if args.height is not None and not 0.05 <= args.height <= 60:
        raise InputError("--height is metres, from 0.05 to 60")
    creature = Creature(args.creature)
    if args.finish == "realistic" and creature.textured:
        raise InputError(f"{args.creature} is painted with one texture; it has no realistic finish")
    colours = colours_of(args.colours, creature.colours)
    wanted = args.clips.split(",") if args.clips else list(creature.clips)
    if set(wanted) - set(creature.clips):
        raise InputError(f"{args.creature} has the clips {', '.join(creature.clips)}")
    creature.gather(args.height)
    name = re.sub(r"[^A-Za-z0-9_]", "_", Path(args.out).stem)
    sheet = model_skin.Sheet(name, "creature_model.py")
    if args.finish == "realistic":
        creature.realistic(sheet, colours, args)
    else:
        creature.plain(sheet, colours)
    if sheet.triangle_count > args.max_triangles:
        raise CheckError(f"{sheet.triangle_count} triangles, over {args.max_triangles}: use fewer "
                         "--shells or a smaller --detail")
    data = creature.save(name, sheet, wanted)
    if not args.dry_run:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_bytes(data)
    return {"out": args.out, "creature": args.creature, "finish": args.finish,
            "triangles": sheet.triangle_count, "materials": len(sheet.doc["materials"]),
            "joints": len(creature.joints), "animations": wanted,
            "height_m": round(creature.height, 3), "bytes": len(data),
            "record": [packs.notice("creatures")], "written": not args.dry_run}


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split(
        "\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true")
    commands = p.add_subparsers(dest="command", required=True)
    commands.add_parser("list", parents=[common])
    i = commands.add_parser("info", parents=[common])
    i.add_argument("creature")
    b = commands.add_parser("build", parents=[common])
    b.add_argument("creature")
    b.add_argument("--out", required=True)
    b.add_argument("--height", type=float, help="metres from the floor to the highest point")
    b.add_argument("--finish", choices=("stylised", "realistic"), default="stylised")
    b.add_argument("--colours", help="NAME=#rrggbb,...; 'info' shows the names")
    b.add_argument("--coat", choices=("fur", "scales", "skin", "metal", "paint", "stone", "bark"),
                   help="surface of the realistic finish; default: what the animal has")
    b.add_argument("--hair", type=float, help="length of the fur as a share of the height")
    b.add_argument("--no-markings", dest="markings", action="store_false",
                   help="leave out the dark back and the pale belly")
    b.add_argument("--shells", type=int, choices=range(17), metavar="0-16",
                   help="layers of the fur: 4 for a crowd, 16 for a close-up; default 8, 4 "
                        "for short hair")
    b.add_argument("--detail", type=int, choices=(0, 1, 2),
                   help="rounds of smoothing; each makes four times the triangles; default: what "
                        "suits the coat")
    b.add_argument("--clips", help="comma list; default: all")
    b.add_argument("--texture", type=int, choices=(128, 256, 512, 1024), default=512)
    b.add_argument("--seed", type=int, default=1)
    b.add_argument("--max-triangles", type=int, default=MAX_TRIANGLES)
    b.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "list":
            data = {"creatures": {k: v.split() for k, v in KINDS.items()},
                    "natural": sorted(NATURAL)}
            text = "\n".join(f"{k}: " + ", ".join(f"{n} (natural)" if n in NATURAL else n
                                                  for n in v.split()) for k, v in KINDS.items())
        elif args.command == "info":
            creature = Creature(args.creature)
            creature.gather(None)
            data = {"creature": args.creature, "height_m": round(creature.height, 3),
                    "clips": creature.clips, "natural": args.creature in NATURAL,
                    "triangles": sum(len(p.faces) for p in creature.pieces),
                    "joints": [n for n, *_ in creature.skeleton],
                    "colours": {k: base_hex(v) for k, v in creature.colours.items()}}
            text = "\n".join(f"{k}: {', '.join(v) if isinstance(v, (list, dict)) else v}"
                             for k, v in data.items() if k != "colours")
            text += "\ncolours: " + ",".join(f"{k}={v}" for k, v in data["colours"].items())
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


def base_hex(colour) -> str:
    """Linear 0-1 to #rrggbb."""
    shown = (12.92 * c if c < 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in colour)
    return "#" + "".join(f"{round(255 * c):02x}" for c in shown)


if __name__ == "__main__":
    sys.exit(main())

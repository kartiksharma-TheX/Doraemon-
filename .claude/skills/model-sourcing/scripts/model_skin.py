"""Skinned meshes with four joints per vertex for human_model.py and creature_model.py.

A Surface is welded geometry (points, texture corners, weights) that can be smoothed, thickened and
subdivided; Sheet collects surfaces and materials into one .glb with make_model.py's writer.
retarget() moves hand-made clips from one two-legged skeleton to another. Not a command.
"""

from __future__ import annotations

import math
from collections import defaultdict

import make_model as base
import model_clips
from make_model import FLOAT, add, cross, dot, mul, norm, sub

TURN = tuple[float, float, float, float]
STILL: TURN = (0.0, 0.0, 0.0, 1.0)


class Surface:
    """points; faces as point indices; corners as texture indices (same shape as faces)."""

    def __init__(self, points, faces, weights, uvs=None, corners=None, colours=None) -> None:
        self.points, self.faces, self.weights = points, faces, weights
        self.uvs, self.corners, self.colours = uvs, corners, colours

    def normals(self) -> list[tuple]:
        """One smooth normal per point, weighted by face area."""
        sums = [[0.0, 0.0, 0.0] for _ in self.points]
        pts = self.points
        for face in self.faces:
            a, b, c = pts[face[0]], pts[face[1]], pts[face[2]]
            if len(face) == 4:
                d = pts[face[3]]
                n = cross(sub(c, a), sub(d, b))
            else:
                n = cross(sub(b, a), sub(c, a))
            for i in face:
                s = sums[i]
                s[0] += n[0]
                s[1] += n[1]
                s[2] += n[2]
        return [norm(s) if any(s) else (0.0, 1.0, 0.0) for s in sums]

    def neighbours(self) -> list[set]:
        near = [set() for _ in self.points]
        for face in self.faces:
            for i, p in enumerate(face):
                near[p].update((face[i - 1], face[(i + 1) % len(face)]))
        return near

    def border(self) -> list[tuple[int, int]]:
        """Edges with one face, in the direction the face runs."""
        seen = set()
        for face in self.faces:
            seen.update((face[i - 1], face[i]) for i in range(len(face)))
        return [(a, b) for a, b in seen if (b, a) not in seen]

    def smooth(self, rounds: int, amount: float = 0.5) -> None:
        near = self.neighbours()
        edges: dict[int, set] = defaultdict(set)
        for a, b in self.border():  # an edge is smoothed along itself, so it stays a clean line
            edges[a].add(b)
            edges[b].add(a)
        near = [edges.get(i, ring) for i, ring in enumerate(near)]
        for _ in range(rounds):
            old = self.points
            self.points = [add(mul(p, 1 - amount), mul(tuple(map(sum, zip(
                *(old[k] for k in ring)))), amount / len(ring))) if ring else p
                for p, ring in zip(old, near)]

    def part(self, keep) -> Surface:
        """The faces keep(face) accepts, with only the points they use."""
        faces = [f for f in self.faces if keep(f)]
        index = {p: i for i, p in enumerate(dict.fromkeys(p for f in faces for p in f))}
        return Surface([self.points[p] for p in index],
                       [tuple(index[p] for p in f) for f in faces],
                       [self.weights[p] for p in index])

    def thicken(self, out: float, depth: float) -> None:
        """Push the surface out along its normals and close it with a rim depth metres deep."""
        normals = self.normals()
        inner = [add(p, mul(n, out - depth)) for p, n in zip(self.points, normals)]
        self.points = [add(p, mul(n, out)) for p, n in zip(self.points, normals)]
        rim: dict[int, tuple[int, int]] = {}  # its own copies, so the rim keeps a hard edge
        for edge in self.border():
            for i in edge:
                if i not in rim:
                    rim[i] = (len(self.points), len(self.points) + 1)
                    self.points += [self.points[i], inner[i]]
                    self.weights += [self.weights[i]] * 2
            (a, a2), (b, b2) = rim[edge[0]], rim[edge[1]]
            self.faces.append((b, a, a2, b2))

    def triangles(self) -> list[tuple]:
        """(point index, texture index) triples; quads split on the shorter diagonal."""
        out = []
        corners = self.corners or self.faces
        for face, tex in zip(self.faces, corners):
            both = list(zip(face, tex))
            if len(face) == 3:
                out.append(tuple(both))
                continue
            p = [self.points[i] for i in face]
            if math.dist(p[0], p[2]) <= math.dist(p[1], p[3]):
                out += [(both[0], both[1], both[2]), (both[0], both[2], both[3])]
            else:
                out += [(both[0], both[1], both[3]), (both[1], both[2], both[3])]
        return out


def four(row) -> tuple[tuple, tuple]:
    """(joints, weights) with the four strongest joints of a {joint: weight} row."""
    best = sorted(row.items(), key=lambda kv: -kv[1])[:4]
    total = sum(w for _, w in best) or 1.0
    best = [(j, w / total) for j, w in best if w / total > 0.004] or [(best[0][0], 1.0)]
    total = sum(w for _, w in best)
    best += [(0, 0.0)] * (4 - len(best))
    return tuple(j for j, _ in best), tuple(w / total for _, w in best)


class Sheet:
    """The materials, pictures and primitives of one model."""

    def __init__(self, name: str, generator: str) -> None:
        self.name, self.out = name, base.Builder()
        self.doc = {
            "asset": {"version": "2.0", "generator": f"forjia model-sourcing {generator}"},
            "scene": 0, "scenes": [{"name": name, "nodes": [0]}],
            "nodes": [{"name": name, "children": []}], "materials": [], "textures": [],
            "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
            "images": []}
        self.primitives: list[dict] = []
        self.pictures: dict[str, int] = {}
        self.triangle_count = 0

    def picture(self, name: str, data: bytes) -> int:
        """The texture index of an image; the same name is stored once."""
        if name not in self.pictures:
            mime = "image/png" if data[:4] == b"\x89PNG" else "image/jpeg"
            self.pictures[name] = len(self.doc["textures"])
            self.doc["textures"].append({"sampler": 0, "source": len(self.doc["images"])})
            self.doc["images"].append({"name": f"T_{name}", "bufferView": self.out.view(data),
                                       "mimeType": mime})
        return self.pictures[name]

    def material(self, name: str, colour=(1, 1, 1), rough=0.6, metal=0.0, **more) -> int:
        """more: base, normal, orm (texture indices), bump, mask, blend, both, glow."""
        pbr = {"baseColorFactor": [*(round(c, 5) for c in colour[:3]), 1.0],
               "metallicFactor": metal, "roughnessFactor": rough}
        made = {"name": f"M_{self.name}_{name}", "pbrMetallicRoughness": pbr}
        if "base" in more:
            pbr["baseColorTexture"] = {"index": more["base"]}
        if "orm" in more:
            pbr["metallicRoughnessTexture"] = {"index": more["orm"]}
            made["occlusionTexture"] = {"index": more["orm"]}
        if "normal" in more:
            made["normalTexture"] = {"index": more["normal"], "scale": more.get("bump", 1.0)}
        if more.get("blend"):
            made["alphaMode"] = "BLEND"
        elif more.get("mask"):
            made["alphaMode"], made["alphaCutoff"] = "MASK", more["mask"]
        if more.get("both"):
            made["doubleSided"] = True
        if more.get("glow"):
            made["emissiveFactor"] = [round(c, 5) for c in more["glow"]]
        self.doc["materials"].append(made)
        return len(self.doc["materials"]) - 1

    def add(self, surface: Surface, material: int, normals=None) -> None:
        normals = normals or surface.normals()
        index, order = {}, []
        points, bends, uvs, shades, joints, weights = [], [], [], [], [], []
        packed: dict[int, tuple] = {}
        for tri in surface.triangles():
            for p, t in tri:
                key = (p, t) if surface.uvs else p
                if key not in index:
                    index[key] = len(points)
                    points.append(surface.points[p])
                    bends.append(normals[p])
                    if surface.uvs:
                        uvs.append(surface.uvs[t])
                    if surface.colours:
                        shade = (*surface.colours[p], 1.0)[:4]
                        shades.append(tuple(max(0, min(65535, round(c * 65535))) for c in shade))
                    if p not in packed:
                        packed[p] = four(surface.weights[p])
                    joints.append(packed[p][0])
                    weights.append(packed[p][1])
                order.append(index[key])
        if not order:
            return
        self.triangle_count += len(order) // 3
        self.write(material, order, points, bends, uvs, shades, joints, weights)

    def write(self, material, order, points, bends, uvs, shades, joints, weights) -> None:
        out, buffer = self.out, base.ARRAY_BUFFER
        attributes = {"POSITION": out.accessor(points, "VEC3", FLOAT, buffer, bounds=True),
                      "NORMAL": out.accessor(bends, "VEC3", FLOAT, buffer),
                      "JOINTS_0": out.accessor(joints, "VEC4", base.UBYTE, buffer),
                      "WEIGHTS_0": out.accessor(weights, "VEC4", FLOAT, buffer)}
        if uvs:
            attributes["TEXCOORD_0"] = out.accessor(uvs, "VEC2", FLOAT, buffer)
        if shades:
            attributes["COLOR_0"] = out.accessor(shades, "VEC4", base.USHORT, buffer,
                                                 normalized=True)
        kind = base.USHORT if len(points) < 65536 else base.UINT
        self.primitives.append({"attributes": attributes, "material": material,
                                "indices": out.accessor(order, "SCALAR", kind,
                                                        base.ELEMENT_ARRAY_BUFFER)})

    def tidy(self) -> dict:
        if not self.doc["textures"]:
            for unused in ("textures", "images", "samplers"):
                del self.doc[unused]
        return self.doc


# ---------------------------------------------------------------- clips from another skeleton

def back(q: TURN) -> TURN:
    return (-q[0], -q[1], -q[2], q[3])


def between(a, b) -> TURN:
    """The shortest turn from direction a to direction b."""
    a, b = norm(a), norm(b)
    w = 1 + dot(a, b)
    if w < 1e-6:
        side = cross(a, (1.0, 0.0, 0.0) if abs(a[0]) < 0.9 else (0.0, 1.0, 0.0))
        return (*norm(side), 0.0)
    q = (*cross(a, b), w)
    size = math.sqrt(sum(c * c for c in q))
    return tuple(c / size for c in q)


def turn_of(m) -> TURN:
    """The rotation of a column-major 4 x 4 matrix, whatever its scale."""
    x, y, z = (norm(m[i:i + 3]) for i in (0, 4, 8))
    trace = x[0] + y[1] + z[2]
    if trace > 0:
        s = math.sqrt(trace + 1) * 2
        return ((y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4)
    if x[0] > y[1] and x[0] > z[2]:
        s = math.sqrt(1 + x[0] - y[1] - z[2]) * 2
        return (s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s)
    if y[1] > z[2]:
        s = math.sqrt(1 + y[1] - x[0] - z[2]) * 2
        return ((y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s)
    s = math.sqrt(1 + z[2] - x[0] - y[1]) * 2
    return ((z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s)


def times(a, b) -> tuple:
    """Column-major 4 x 4 product a b."""
    return tuple(sum(a[k * 4 + r] * b[c * 4 + k] for k in range(4))
                 for c in range(4) for r in range(4))


def inverse(m) -> tuple:
    """The inverse of an affine column-major matrix."""
    a, b, c, t = m[0:3], m[4:7], m[8:11], m[12:15]
    det = dot(a, cross(b, c)) or 1e-30
    rows = [mul(cross(b, c), 1 / det), mul(cross(c, a), 1 / det), mul(cross(a, b), 1 / det)]
    return (rows[0][0], rows[1][0], rows[2][0], 0.0, rows[0][1], rows[1][1], rows[2][1], 0.0,
            rows[0][2], rows[1][2], rows[2][2], 0.0, *(-dot(r, t) for r in rows), 1.0)


def matrix(move, turn, scale) -> tuple:
    x, y, z = (mul(model_clips.turn(turn, axis), s) for axis, s in
               zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), scale))
    return (*x, 0.0, *y, 0.0, *z, 0.0, *move, 1.0)


class Player:
    """World matrices of a .glb's joints at any time of one of its clips."""

    def __init__(self, glb) -> None:
        self.glb, doc = glb, glb.doc
        self.nodes = doc["nodes"]
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get("children", ())}
        self.order: list[int] = []
        todo = [i for i in range(len(self.nodes)) if i not in self.parent]
        while todo:
            i = todo.pop()
            self.order.append(i)
            todo += self.nodes[i].get("children", ())
        self.clips = {a["name"].split("|")[-1]: a for a in doc.get("animations", ())}
        self.tracks: dict[str, dict] = {}

    def track(self, clip: str) -> dict:
        if clip not in self.tracks:
            out, animation = defaultdict(dict), self.clips[clip]
            for channel in animation["channels"]:
                sampler = animation["samplers"][channel["sampler"]]
                node = channel["target"].get("node")
                if node is not None and channel["target"]["path"] != "weights":
                    out[node][channel["target"]["path"]] = (
                        [t[0] for t in self.glb.rows(sampler["input"])],
                        self.glb.rows(sampler["output"]), sampler.get("interpolation", "LINEAR"))
            self.tracks[clip] = out
        return self.tracks[clip]

    def length(self, clip: str) -> float:
        return max(times[-1] for paths in self.track(clip).values() for times, *_ in paths.values())

    def pose(self, clip: str | None = None, at: float = 0.0) -> dict[int, tuple]:
        tracks = self.track(clip) if clip else {}
        world: dict[int, tuple] = {}
        for i in self.order:
            node = self.nodes[i]
            value = {"translation": node.get("translation", (0, 0, 0)),
                     "rotation": node.get("rotation", STILL), "scale": node.get("scale", (1, 1, 1))}
            for path, (keys, rows, how) in tracks.get(i, {}).items():
                value[path] = sample(keys, rows, how, at, path == "rotation")
            local = tuple(node["matrix"]) if "matrix" in node else matrix(
                value["translation"], value["rotation"], value["scale"])
            world[i] = times(world[self.parent[i]], local) if i in self.parent else local
        return world


def sample(keys, rows, how, at, turns) -> tuple:
    if how == "CUBICSPLINE":
        rows = rows[1::3]
    if at <= keys[0]:
        return rows[0]
    for i in range(1, len(keys)):
        if at <= keys[i]:
            t = (at - keys[i - 1]) / ((keys[i] - keys[i - 1]) or 1)
            a, b = rows[i - 1], rows[i]
            if how == "STEP":
                return a if t < 1 else b
            if turns and sum(x * y for x, y in zip(a, b)) < 0:
                b = tuple(-c for c in b)
            mixed = tuple(x + (y - x) * t for x, y in zip(a, b))
            if turns:
                size = math.sqrt(sum(c * c for c in mixed)) or 1
                mixed = tuple(c / size for c in mixed)
            return mixed
    return rows[-1]


def bind_pose(player: Player) -> dict[int, tuple]:
    """The joints where the mesh was bound, turned the way the skeleton stands in the world.

    The nodes' own transforms can hold any pose; the skin's matrices hold the true one."""
    skin = player.glb.doc["skins"][0]
    joints = set(skin["joints"])
    top = next(j for j in skin["joints"] if player.parent.get(j) not in joints)
    stand = turn_of(player.pose()[player.parent[top]]) if top in player.parent else STILL
    world = matrix((0, 0, 0), stand, (1, 1, 1))
    return {j: times(world, inverse(m)) for j, m in
            zip(skin["joints"], player.glb.rows(skin["inverseBindMatrices"]))}


def retarget(player: Player, clip: str, rig, bones: dict, limbs: dict, legs: str, feet: list,
             rate: float = 20, still: bool = True) -> dict:
    """A clip of another skeleton as a baked clip (model_clips.bake's form) of this rig.

    bones: rig joint -> source node name. limbs: rig joint -> (its next joint, the source's next
    joint); those are first turned to the direction the source's bone has at rest, so an arm that
    hangs and an arm held out give the same pose. legs: the joint whose height sets the scale of
    the body's movement. feet: rig joints that stand on the floor."""
    names = {n.get("name"): i for i, n in enumerate(player.nodes)}
    rest = bind_pose(player)
    base_node = names[bones[rig.names[rig.parents.index(-1)]]]
    keys = max(3, round(player.length(clip) * rate) + 1)
    root = rig.parents.index(-1)
    start = {j: rest[names[n]] for j, n in bones.items() if n in names}
    straight = {}
    for joint, (following, source_next) in limbs.items():
        a, b = rest[names[bones[joint]]], rest[names[source_next]]
        straight[joint] = between(sub(rig.world[rig[following]], rig.world[rig[joint]]),
                                  sub(b[12:15], a[12:15]))
    unit = math.dist((0, 0, 0), player.pose()[base_node][:3]) / math.dist(
        (0, 0, 0), rest[base_node][:3])  # world metres per unit of the bind pose
    floor = min(rest[names[n]][13] for n in bones.values())
    scale = rig.world[rig[legs]][1] / ((rest[names[bones[legs]]][13] - floor) or 1)
    out = {"length": player.length(clip), "keys": keys, "rot": defaultdict(list),
           "move": {root: []}, "scale": {}}
    lows = []
    for k in range(keys):
        pose = player.pose(clip, out["length"] * k / (keys - 1))
        whole: list[TURN] = []
        for j, joint in enumerate(rig.names):
            p = rig.parents[j]
            above = whole[p] if p >= 0 else STILL
            if joint in start:
                moved = model_clips.qmul(turn_of(pose[names[bones[joint]]]),
                                         back(turn_of(start[joint])))
                turn = model_clips.qmul(moved, straight.get(joint, STILL))
            else:
                turn = above
            whole.append(turn)
            local = model_clips.qmul(back(above), turn)
            track = out["rot"][j]
            if track and sum(a * b for a, b in zip(track[-1], local)) < 0:
                local = tuple(-c for c in local)
            track.append(local)
        body = mul(pose[base_node][12:15], scale / unit)
        if still:
            body = (body[0], body[1], 0.0)
        out["move"][root].append(body)
        lows.append(low_point(rig, whole, feet, root) + body[1])
    drop = min(lows)
    out["move"][root] = [(x, y - drop, z) for x, y, z in out["move"][root]]
    out["rot"] = dict(out["rot"])
    return out


def low_point(rig, whole, feet, root) -> float:
    """The lowest foot joint less its height at rest, for turns about every joint."""
    at = [rig.world[root]] * len(rig.names)
    for j, p in enumerate(rig.parents):
        if p >= 0:
            at[j] = add(at[p], model_clips.turn(whole[p], sub(rig.world[j], rig.world[p])))
    return min(at[rig[f]][1] - rig.world[rig[f]][1] for f in feet)

"""Shapes for model_kit.py: closed low-poly solids and smooth blended bodies, pure Python.

Every function returns a Shape (vertices, triangles that face outwards, optional normals and
joint weights). Metres, Y up, front +Z. Not a command; model_kit.py documents each shape.
"""

from __future__ import annotations

import itertools
import math
import random

import make_model as base
from make_model import add, cross, dot, lerp, mul, norm, sub

WELD = 1e-6           # vertices closer than this are one vertex
CREASE_COS = 0.5      # smooth shading keeps an edge sharper than 60 degrees
MAX_CELLS = 96        # cells along the longest side of a blended body
GOLDEN = (1 + math.sqrt(5)) / 2


class ShapeError(base.InputError):
    pass


class Shape:
    def __init__(self, verts, faces, weights=None, normals=None) -> None:
        self.verts, self.faces, self.weights, self.normals = verts, faces, weights, normals
        self.local = None  # where each vertex is in the part's own space, for its texture

    def moved(self, change) -> Shape:
        """The shape with every vertex passed through change (normals are dropped)."""
        return Shape([change(v) for v in self.verts], self.faces, self.weights)


def clean(verts, faces, weights=None) -> Shape:
    """Weld equal vertices, drop empty triangles and turn the surface outwards."""
    index, new, new_weights, remap = {}, [], [], []
    for i, v in enumerate(verts):
        key = tuple(round(c / WELD) for c in v)
        if key not in index:
            index[key] = len(new)
            new.append(v)
            new_weights.append(weights[i] if weights else None)
        remap.append(index[key])
    kept = []
    for a, b, c in ((remap[a], remap[b], remap[c]) for a, b, c in faces):
        if len({a, b, c}) == 3:
            n = cross(sub(new[b], new[a]), sub(new[c], new[a]))
            if dot(n, n) > 1e-18:
                kept.append((a, b, c))
    if not kept:
        raise ShapeError("a shape has no surface: check its sizes")
    volume = sum(dot(new[a], cross(new[b], new[c])) for a, b, c in kept)
    if volume < 0:
        kept = [(a, c, b) for a, b, c in kept]
    return Shape(new, kept, new_weights if weights else None)


# ---------------------------------------------------------------- swept and turned solids

def _bridge(loops, faces) -> None:
    sides = len(loops[0])
    for ring_a, ring_b in itertools.pairwise(loops):
        for k in range(sides):
            n = (k + 1) % sides
            faces += [(ring_a[k], ring_b[k], ring_b[n]), (ring_a[k], ring_b[n], ring_a[n])]


def tube(path, sides=8, caps="round", ring_weights=None, spin=0.0) -> Shape:
    """A solid along a path of (point, radius_u, radius_v); u starts along X."""
    if len(path) < 2:
        raise ShapeError("a tube path needs at least two points")
    count = len(path)
    rings, u = [], None
    for i, (centre, ru, rv) in enumerate(path):
        ahead, behind = path[min(i + 1, count - 1)][0], path[max(i - 1, 0)][0]
        direction = norm(sub(ahead, behind))
        if u is None:
            u = (1.0, 0.0, 0.0) if abs(direction[0]) < 0.9 else (0.0, 0.0, 1.0)
        u = norm(sub(u, mul(direction, dot(u, direction))))
        rings.append((centre, ru, rv, u, cross(direction, u), direction,
                      ring_weights[i] if ring_weights else None))
    if caps == "round":
        for end, sign in ((0, -1), (-1, 1)):
            centre, ru, rv, u, v, d, w = rings[end]
            reach = min(ru, rv)
            domes = [(add(centre, mul(d, sign * reach * math.sin(a))), ru * math.cos(a),
                      rv * math.cos(a), u, v, d, w) for a in (math.pi / 5, math.pi / 2.6)]
            rings = domes[::-1] + rings if end == 0 else rings + domes
    elif caps != "flat":
        raise ShapeError("caps must be round or flat")
    verts, faces, weights, loops = [], [], [], []
    for centre, ru, rv, u, v, _, w in rings:
        loops.append(list(range(len(verts), len(verts) + sides)))
        for k in range(sides):
            a = 2 * math.pi * (k + 0.5) / sides + math.radians(spin)
            verts.append(add(centre, add(mul(u, ru * math.cos(a)), mul(v, rv * math.sin(a)))))
            weights.append(w)
    _bridge(loops, faces)
    for loop, ring in ((loops[0], rings[0]), (loops[-1], rings[-1])):
        verts.append(ring[0])
        weights.append(ring[6])
        order = loop if loop is loops[0] else loop[::-1]
        faces += [(order[k], order[(k + 1) % sides], len(verts) - 1) for k in range(sides)]
    return clean(verts, faces, weights if ring_weights else None)


def lathe(profile, sides=10) -> Shape:
    """A solid turned about Y from (y, radius) pairs, bottom to top."""
    if len(profile) < 2:
        raise ShapeError("a lathe profile needs at least two [y, radius] pairs")
    verts, faces, loops = [], [], []
    for y, r in profile:
        loops.append(list(range(len(verts), len(verts) + sides)))
        verts += [(r * math.cos(a), y, r * math.sin(a))
                  for a in (2 * math.pi * (k + 0.5) / sides for k in range(sides))]
    _bridge(loops, faces)
    for loop, y in ((loops[0], profile[0][0]), (loops[-1][::-1], profile[-1][0])):
        verts.append((0.0, y, 0.0))
        faces += [(loop[k], loop[(k + 1) % sides], len(verts) - 1) for k in range(sides)]
    return clean(verts, faces)


def torus(radius, thickness, sides=14, tube_sides=6, arc=360.0) -> Shape:
    """A ring about Y; arc below 360 gives a handle or a horseshoe with closed ends."""
    closed = arc >= 360
    steps = sides if closed else sides + 1
    verts, faces, loops = [], [], []
    for i in range(steps):
        a = math.radians(arc) * i / sides
        loops.append(list(range(len(verts), len(verts) + tube_sides)))
        for k in range(tube_sides):
            b = 2 * math.pi * (k + 0.5) / tube_sides
            r = radius + thickness * math.cos(b)
            verts.append((r * math.cos(a), thickness * math.sin(b), r * math.sin(a)))
    _bridge(loops + ([loops[0]] if closed else []), faces)
    if not closed:
        for loop in (loops[0], loops[-1][::-1]):
            faces += [(loop[0], loop[k], loop[k + 1]) for k in range(1, tube_sides - 1)]
    return clean(verts, faces)


def box(size, bevel=None, taper=(1.0, 1.0)) -> Shape:
    """A box with chamfered edges, centred; taper scales the top's X and Z."""
    half = [s / 2 for s in size]
    cut = min(half) * 0.12 if bevel is None else bevel
    if min(half) <= 0 or not 0 <= cut <= min(half):
        raise ShapeError("a box needs a positive size and a bevel of at most half its "
                         "thinnest side")
    verts, faces, at = [], [], {}
    for signs in itertools.product((-1, 1), repeat=3):
        for axis in range(3):
            p = [s * (h if a == axis else h - cut) for a, (s, h) in enumerate(zip(signs, half))]
            t = (p[1] + half[1]) / (2 * half[1])
            at[signs, axis] = len(verts)
            verts.append((p[0] * (1 + (taper[0] - 1) * t), p[1],
                          p[2] * (1 + (taper[1] - 1) * t)))

    def quad(ids):
        # order the four corners around their centre, then face away from the box's centre
        centre = mul(add(add(verts[ids[0]], verts[ids[1]]), add(verts[ids[2]], verts[ids[3]])), .25)
        out = norm(centre)
        u = norm(sub(verts[ids[0]], centre))
        v = cross(out, u)
        ids = sorted(ids, key=lambda i: math.atan2(dot(sub(verts[i], centre), v),
                                                   dot(sub(verts[i], centre), u)))
        faces.extend([(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])])
    corners = list(itertools.product((-1, 1), repeat=3))
    for axis in range(3):
        for sign in (-1, 1):
            quad([at[c, axis] for c in corners if c[axis] == sign])
    if cut > 0:
        for a, b in ((0, 1), (0, 2), (1, 2)):
            for sa, sb in itertools.product((-1, 1), repeat=2):
                quad([at[c, x] for c in corners if c[a] == sa and c[b] == sb for x in (a, b)])
        for c in corners:
            ids = [at[c, 0], at[c, 1], at[c, 2]]
            faces.append(tuple(ids if c[0] * c[1] * c[2] > 0 else ids[::-1]))
    return clean(verts, faces)


def _area(points) -> float:
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])) / 2


def triangulate(points) -> list[tuple[int, int, int]]:
    """Ear clipping of a simple counter-clockwise polygon."""
    left, out = list(range(len(points))), []

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(left) > 3:
        for i, here in enumerate(left):
            before, after = left[i - 1], left[(i + 1) % len(left)]
            a, b, c = points[before], points[here], points[after]
            if side(a, b, c) <= 1e-12:
                continue
            if any(side(a, b, points[p]) >= 0 and side(b, c, points[p]) >= 0
                   and side(c, a, points[p]) >= 0
                   for p in left if p not in (before, here, after)):
                continue
            out.append((before, here, after))
            left.pop(i)
            break
        else:
            flat = [i for i, here in enumerate(left)
                    if abs(side(points[left[i - 1]], points[here],
                                points[left[(i + 1) % len(left)]])) <= 1e-12]
            if not flat:
                raise ShapeError("extrude points cross themselves; list them around the outline")
            left.pop(flat[0])
    return [*out, tuple(left)]


def extrude(points, depth, bevel=0.0) -> Shape:
    """An outline in X and Y given depth along Z; a bevel of half the depth makes a sharp edge."""
    points = [tuple(map(float, p)) for p in points]
    if len(points) < 3 or abs(_area(points)) < 1e-12:
        raise ShapeError("extrude needs at least three points that enclose an area")
    if _area(points) < 0:
        points.reverse()
    count, half = len(points), depth / 2
    bevel = min(bevel, half)
    inner = points
    if bevel > 0:
        inner = []
        for i, p in enumerate(points):
            a, c = points[i - 1], points[(i + 1) % count]
            d1, d2 = norm((p[0] - a[0], p[1] - a[1], 0)), norm((c[0] - p[0], c[1] - p[1], 0))
            n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
            m = (n1[0] + n2[0], n1[1] + n2[1])
            scale = bevel / max(0.5, 1 + n1[0] * n2[0] + n1[1] * n2[1])
            inner.append((p[0] + m[0] * scale, p[1] + m[1] * scale))
        if _area(inner) <= 0:
            raise ShapeError("the extrude bevel is wider than the outline")
    rings = [(inner, -half)]
    if bevel > 0:
        rings += [(points, -half + bevel)] + ([(points, half - bevel)] if half > bevel else [])
    rings.append((inner, half))
    verts, faces, loops = [], [], []
    for ring, z in rings:
        loops.append(list(range(len(verts), len(verts) + count)))
        verts += [(x, y, z) for x, y in ring]
    _bridge(loops[::-1], faces)
    # the caps keep the outline's triangulation, so a bevelled concave outline stays closed
    for a, b, c in triangulate(points):
        faces += [(loops[-1][a], loops[-1][b], loops[-1][c]),
                  (loops[0][c], loops[0][b], loops[0][a])]
    return clean(verts, faces)


def blob(radii, detail=2, rough=0.0, seed=1) -> Shape:
    """An ellipsoid of even triangles (icosphere); rough moves each vertex in or out."""
    verts = [norm(p) for p in
             [(s, t * GOLDEN, 0) for s in (-1, 1) for t in (-1, 1)]
             + [(0, s, t * GOLDEN) for s in (-1, 1) for t in (-1, 1)]
             + [(t * GOLDEN, 0, s) for s in (-1, 1) for t in (-1, 1)]]
    edge = min(math.dist(verts[0], v) for v in verts[1:])
    near = [[math.dist(a, b) < edge * 1.01 for b in verts] for a in verts]
    faces = [(a, b, c) for a, b, c in itertools.combinations(range(12), 3)
             if near[a][b] and near[b][c] and near[a][c]]
    faces = [f if dot(cross(sub(verts[f[1]], verts[f[0]]), sub(verts[f[2]], verts[f[0]])),
                      verts[f[0]]) > 0 else f[::-1] for f in faces]
    for _ in range(max(0, min(int(detail), 4)) - 1):
        cache, finer = {}, []

        def middle(a, b, cache=cache):
            key = (min(a, b), max(a, b))
            if key not in cache:
                cache[key] = len(verts)
                verts.append(norm(lerp(verts[a], verts[b], 0.5)))
            return cache[key]
        for a, b, c in faces:
            ab, bc, ca = middle(a, b), middle(b, c), middle(c, a)
            finer += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        faces = finer
    rng = random.Random(seed)
    sizes = [1 + rough * (rng.random() * 2 - 1) for _ in verts]
    return clean([tuple(c * r * s for c, r in zip(v, radii)) for v, s in zip(verts, sizes)], faces)


def leaves(radii, count=200, leaf=(0.12, 0.06), hollow=0.55, seed=1) -> Shape:
    """Loose folded leaves in an ellipsoid (a tree crown, a bush, a tuft); both sides are drawn."""
    count = int(count)
    if not 1 <= count <= 5000 or min(leaf) <= 0 or min(radii) <= 0:
        raise ShapeError("leaves needs 1 to 5000 leaves and positive sizes")
    rng, verts, faces, normals = random.Random(seed), [], [], []
    for _ in range(count):
        out = norm(tuple(rng.gauss(0, 1) for _ in range(3)))
        at = tuple(c * r * (hollow + (1 - hollow) * rng.random() ** 0.6)
                   for c, r in zip(out, radii))
        along = norm(add(mul(out, 0.7), tuple(rng.uniform(-1, 1) for _ in range(3))))
        side = norm(cross(along, norm(tuple(rng.gauss(0, 1) for _ in range(3)))))
        fold, size = cross(side, along), rng.uniform(0.7, 1.2)
        long, wide = mul(along, leaf[0] * size), mul(side, leaf[1] * size / 2)
        middle, lift = add(at, mul(long, 0.45)), mul(fold, leaf[1] * size * 0.2)
        for back in (0.0, -0.002):  # two thin sheets, so no renderer hides a side
            base_ = len(verts)
            shift = mul(fold, back)
            verts += [add(p, shift) for p in (at, add(add(middle, wide), lift), add(at, long),
                                              add(sub(middle, wide), lift))]
            normals += [out] * 4
            pair_ = [(0, 1, 2), (0, 2, 3)]
            faces += [tuple(base_ + i for i in (f if not back else f[::-1])) for f in pair_]
    shape = Shape(verts, faces)
    shape.normals = normals
    return shape


# ---------------------------------------------------------------- smooth blended bodies

def _field(item):
    """(distance function, low corner, high corner) of one ball, limb or block."""
    kind = item["kind"]
    if kind == "ball":
        centre, radii = item["at"], item["radii"]
        small = min(radii)

        def ball(p):
            q = [(a - c) / r for a, c, r in zip(p, centre, radii)]
            k0 = math.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2)
            k1 = math.sqrt(sum((v / r) ** 2 for v, r in zip(q, radii)))
            return k0 * (k0 - 1) / k1 if k1 > 1e-9 else -small
        return ball, [c - r for c, r in zip(centre, radii)], [c + r for c, r in zip(centre, radii)]
    if kind == "limb":
        points = item["path"]

        def limb(p):
            best = 1e9
            for (a, ra), (b, rb) in itertools.pairwise(points):
                ab, ap = sub(b, a), sub(p, a)
                t = min(1.0, max(0.0, dot(ap, ab) / (dot(ab, ab) or 1.0)))
                best = min(best, math.dist(ap, mul(ab, t)) - (ra + (rb - ra) * t))
            return best
        return limb, [min(a[i] - r for a, r in points) for i in range(3)], \
            [max(a[i] + r for a, r in points) for i in range(3)]
    centre, half, soft = item["at"], [s / 2 for s in item["size"]], item["round"]

    def block(p):
        q = [abs(a - c) - h + soft for a, c, h in zip(p, centre, half)]
        out = math.sqrt(sum(max(v, 0.0) ** 2 for v in q))
        return out + min(max(q), 0.0) - soft
    return block, [c - h for c, h in zip(centre, half)], [c + h for c, h in zip(centre, half)]


def blend(items, smooth, detail=26) -> tuple[Shape, list[int]]:
    """One skin over many balls, limbs and blocks (smooth union, then naive surface nets).

    Returns the shape and, per triangle, the index of the item it belongs to (for colours).
    Items with "cut" are carved out. Weights follow the items' joints near each vertex.
    """
    solid = [i for i, item in enumerate(items) if not item.get("cut")]
    if not solid:
        raise ShapeError("a blend needs at least one item that is not a cut")
    fields = [_field(item) for item in items]
    low = [min(fields[i][1][a] for i in solid) for a in range(3)]
    high = [max(fields[i][2][a] for i in solid) for a in range(3)]
    detail = max(6, min(int(detail), MAX_CELLS))
    cell = max(h - lo for lo, h in zip(low, high)) / detail
    if cell <= 0:
        raise ShapeError("a blend is empty: check its sizes")
    pad = smooth * 0.25 + cell * 1.5
    low = [v - pad for v in low]
    dims = [math.ceil((h + pad - lo) / cell) + 2 for lo, h in zip(low, high)]

    def value(p):
        # polynomial smooth minimum (Quilez): only the items close to the surface mix
        total = 1e9
        for i in solid:
            d = fields[i][0](p)
            h = max(smooth - abs(total - d), 0.0) / smooth if smooth > 0 else 0.0
            total = min(total, d) - h * h * smooth * 0.25
        for i, item in enumerate(items):
            if item.get("cut"):
                total = max(total, -fields[i][0](p))
        return total
    nx, ny, nz = dims
    grid = [value((low[0] + x * cell, low[1] + y * cell, low[2] + z * cell))
            for x in range(nx) for y in range(ny) for z in range(nz)]

    def at(x, y, z):
        return grid[(x * ny + y) * nz + z]
    corners = list(itertools.product((0, 1), repeat=3))
    edges = [(a, b) for a, b in itertools.combinations(corners, 2)
             if sum(abs(i - j) for i, j in zip(a, b)) == 1]
    verts, where = [], {}
    for x, y, z in itertools.product(range(nx - 1), range(ny - 1), range(nz - 1)):
        values = {c: at(x + c[0], y + c[1], z + c[2]) for c in corners}
        inside = sum(v < 0 for v in values.values())
        if inside in (0, 8):
            continue
        hits = []
        for a, b in edges:
            va, vb = values[a], values[b]
            if (va < 0) != (vb < 0):
                hits.append(lerp(a, b, va / (va - vb)))
        mean = [sum(h[i] for h in hits) / len(hits) for i in range(3)]
        where[x, y, z] = len(verts)
        verts.append(tuple(low[i] + ((x, y, z)[i] + mean[i]) * cell for i in range(3)))
    faces = []
    for x, y, z in itertools.product(range(1, nx - 1), range(1, ny - 1), range(1, nz - 1)):
        here = at(x, y, z) < 0
        for axis, (dx, dy, dz) in enumerate(((1, 0, 0), (0, 1, 0), (0, 0, 1))):
            if here == (at(x + dx, y + dy, z + dz) < 0):
                continue
            u, v = [(0, 1, 0), (1, 0, 0), (1, 0, 0)][axis], [(0, 0, 1), (0, 0, 1), (0, 1, 0)][axis]
            ring = [where[x - a * u[0] - b * v[0], y - a * u[1] - b * v[1],
                          z - a * u[2] - b * v[2]] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if here == (axis == 1):  # the Y axis has the other handedness
                ring.reverse()
            faces += [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
    shape = clean(verts, faces)
    step = cell * 0.5
    shape.normals = [norm(tuple(
        value(add(p, tuple(step * (a == i) for i in range(3))))
        - value(sub(p, tuple(step * (a == i) for i in range(3)))) for a in range(3)))
        for p in shape.verts]
    reach = max(smooth, cell)
    owners = []
    shape.weights = []
    for p in shape.verts:
        near = sorted((fields[i][0](p), i) for i in solid)
        owners.append(near[0][1])
        shares: dict = {}
        for d, i in near:
            joint = items[i].get("joint")
            shares[joint] = max(shares.get(joint, 0.0), math.exp(-(d - near[0][0]) / reach * 2.5))
        best = sorted(shares.items(), key=lambda kv: -kv[1])[:2]
        shape.weights.append(best)
    colours = []
    for a, b, c in shape.faces:
        votes = [owners[a], owners[b], owners[c]]
        colours.append(max(votes, key=votes.count))
    return shape, colours


# ---------------------------------------------------------------- shading

def split(shape: Shape, owners, axis: int, level: float):
    """Cut the triangles that cross a plane, so a painted edge is straight, not stepped."""
    verts, weights = list(shape.verts), list(shape.weights) if shape.weights else None
    normals = list(shape.normals) if shape.normals else None
    local = list(shape.local) if shape.local else None
    faces, colours, made = [], [], {}

    def crossing(a, b):
        key = (min(a, b), max(a, b))
        if key not in made:
            a, b = key
            t = (level - verts[a][axis]) / (verts[b][axis] - verts[a][axis])
            made[key] = len(verts)
            verts.append(lerp(verts[a], verts[b], t))
            if weights:
                shares: dict = {}
                for row, part in ((weights[a], 1 - t), (weights[b], t)):
                    for joint, w in row:
                        shares[joint] = shares.get(joint, 0.0) + w * part
                weights.append(list(shares.items()))
            if normals:
                normals.append(norm(lerp(normals[a], normals[b], t)))
            if local:
                local.append(lerp(local[a], local[b], t))
        return made[key]
    for f, face in enumerate(shape.faces):
        sides = [verts[i][axis] - level for i in face]
        new = [face]
        if min(sides) < -WELD and max(sides) > WELD:
            loop = []
            for k in range(3):
                n = (k + 1) % 3
                loop.append((face[k], sides[k]))
                if (sides[k] < -WELD and sides[n] > WELD) or (sides[k] > WELD and sides[n] < -WELD):
                    loop.append((crossing(face[k], face[n]), 0.0))
            new = []
            for sign in (1, -1):
                part = [i for i, s in loop if s * sign >= -WELD]
                new += [(part[0], part[k], part[k + 1]) for k in range(1, len(part) - 1)]
        faces += new
        colours += [owners[f] if owners else None] * len(new)
    out = Shape(verts, faces, weights, normals)
    out.local = local
    return out, colours if owners else None


def smooth_normals(shape: Shape) -> list[tuple]:
    """Three normals per triangle: averaged over its neighbours, kept sharp at creases."""
    flat, around = [], [[] for _ in shape.verts]
    for f, (a, b, c) in enumerate(shape.faces):
        flat.append(cross(sub(shape.verts[b], shape.verts[a]), sub(shape.verts[c], shape.verts[a])))
        for i in (a, b, c):
            around[i].append(f)
    unit = [norm(n) for n in flat]
    out = []
    for f, corner in enumerate(shape.faces):
        normals = []
        for i in corner:
            total = (0.0, 0.0, 0.0)
            for other in around[i]:
                if dot(unit[f], unit[other]) >= CREASE_COS:
                    total = add(total, flat[other])
            normals.append(norm(total))
        out.append(tuple(normals))
    return out

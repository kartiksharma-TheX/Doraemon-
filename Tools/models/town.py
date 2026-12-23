"""Models the town: five house types (Homes.fbx) and one building per landmark in the town table (Landmarks.fbx).
Run: <python with bpy> Tools/models/town.py [--view FOLDER]
Every model has a full version (_L0) and a far one (_L1), stands on y = 0 with its front to +z, and has walls that go 0.9 m underground."""
import math, pathlib, random, re, sys
import bpy, bmesh
from mathutils import Vector
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kit

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "Assets/_Project/Resources/Town"
UP = Vector((0, 1, 0)); X = Vector((1, 0, 0)); Z = Vector((0, 0, 1)); V = Vector
kit.COLOURS.update({"Plaster": (.40, .37, .31, .95), "Slate": (.07, .08, .10, .8), "Brick": (.18, .08, .06, .9), "Stone": (.14, .13, .12, .9), "Timber": (.12, .07, .04, .7),
                    "Trim": (.42, .40, .35, .5), "Shutter": (.05, .10, .09, .6), "Glass": (.02, .03, .04, .08), "Window": (.9, .5, .15, .4), "Iron": (.02, .02, .02, .5), "Water": (.01, .02, .03, .05)})


class Model:
    """Collects flat faces in Unity's axes, one submesh per paint. Texture runs in metres, along each face."""

    def __init__(self, name): self.name = name; self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap"); self.paints = []; self.off = V()

    def slot(self, paint):
        if paint not in self.paints: self.paints.append(paint)
        return self.paints.index(paint)

    def poly(self, paint, pts, out, along=None, smooth=False):
        out = V(out); pts = [V(p) + self.off for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[1])
        if n.length < 1e-9: return
        n = n.normalized()
        if n.dot(out) < 0: n = -n; pts.reverse()
        f = self.bm.faces.new([self.bm.verts.new(kit.u(p)) for p in reversed(pts)])  # the axes swap hands, so the order does too
        f.material_index = self.slot(paint); f.smooth = smooth
        v = Z if abs(n.y) > .95 else (UP - n * n.y).normalized()
        if along is not None and abs(V(along).dot(v)) > .7: a = v; v = n.cross(a)
        else: a = v.cross(n)
        for l, p in zip(f.loops, reversed(pts)): l[self.uv].uv = (p.dot(a), p.dot(v))

    def box(self, paint, c, size, r=X, up=UP, skip=""):
        """size is along r, up and the third axis. skip: letters of the faces nobody sees (b = bottom, k = back)."""
        c = V(c); r = V(r).normalized(); up = V(up).normalized(); f = r.cross(up) * -1; f = f.normalized()
        h = [s / 2 for s in size]; ax = (r, up, f); along = ax[max(range(3), key=lambda i: size[i])] if paint == "Timber" else None
        for i in range(3):
            j, k = (i + 1) % 3, (i + 2) % 3
            for s in (-1, 1):
                if (i == 1 and s < 0 and "b" in skip) or (i == 2 and s < 0 and "k" in skip): continue
                m = c + ax[i] * h[i] * s; a, b = ax[j] * h[j], ax[k] * h[k]
                self.poly(paint, [m - a - b, m + a - b, m + a + b, m - a + b], ax[i] * s, along)

    def beam(self, paint, a, b, wide, deep=None):
        a, b = V(a), V(b); d = b - a; side = X if abs(d.normalized().x) < .9 else Z
        up = d.normalized(); r = (side - up * side.dot(up)).normalized()
        self.box(paint, (a + b) / 2, (wide, d.length, deep or wide), r, up)

    def lathe(self, paint, profile, at=(0, 0, 0), sides=12, smooth=True, square=0):
        at = V(at)
        def ring(r, y): return [at + V((math.cos(2 * math.pi * (i + square) / sides) * r, y, math.sin(2 * math.pi * (i + square) / sides) * r)) for i in range(sides)]
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            a, b = ring(r0, y0), ring(r1, y1)
            for i in range(sides):
                j = (i + 1) % sides; mid = (a[i] + a[j] + b[i] + b[j]) / 4 - at; mid.y = 0
                out = (mid.normalized() if mid.length > 1e-6 else V()) * (y1 - y0) + UP * (r0 - r1)
                pts = [a[i], a[j], b[j], b[i]] if r0 > 1e-4 and r1 > 1e-4 else [a[i], a[j], b[i]] if r0 > 1e-4 else [a[i], b[j], b[i]]
                self.poly(paint, pts, out, smooth=smooth)

    def done(self):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=1e-4)
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for p in self.paints: me.materials.append(kit.paint(p))
        o = bpy.data.objects.new(self.name, me); bpy.context.collection.objects.link(o)
        if any(p.use_smooth for p in me.polygons): me.set_sharp_from_angle(angle=math.radians(40))
        return o


class Side:
    """One outside wall: x runs to the right as seen from outside, y up, z out of the wall."""
    def __init__(self, m, centre, out, width):
        self.m = m; self.n = V(out).normalized(); self.r = UP.cross(self.n) * -1; self.r = self.r.normalized(); self.w = width; self.o = V(centre) - self.r * width / 2
    def p(self, x, y, z=0): return self.o + self.r * x + UP * y + self.n * z
    def box(self, paint, x, y, z, size, skip=""): self.m.box(paint, self.p(x, y, z), size, self.r, UP, skip)

    def wall(self, paint, y0, y1, holes=(), depth=.16):
        xs = sorted({0, self.w, *[v for h in holes for v in h[:2]]}); ys = sorted({y0, y1, *[v for h in holes for v in h[2:4]]})
        for a, b in zip(xs, xs[1:]):
            run = None  # join cells upwards, to save triangles
            for c, d in zip(ys, ys[1:]):
                cut = any(h[0] < (a + b) / 2 < h[1] and h[2] < (c + d) / 2 < h[3] for h in holes)
                if cut:
                    if run is not None: self.m.poly(paint, [self.p(a, run), self.p(b, run), self.p(b, c), self.p(a, c)], self.n); run = None
                elif run is None: run = c
            if run is not None: self.m.poly(paint, [self.p(a, run), self.p(b, run), self.p(b, y1), self.p(a, y1)], self.n)
        for a, b, c, d in [h[:4] for h in holes]:
            for q, out in (((a, c, a, d), self.r), ((b, c, b, d), -self.r), ((a, d, b, d), -UP), ((a, c, b, c), UP)):
                self.m.poly(paint, [self.p(q[0], q[1]), self.p(q[2], q[3]), self.p(q[2], q[3], -depth), self.p(q[0], q[1], -depth)], out)

    def window(self, h, lit, bars=(1, 1), frame="Trim", sill="Stone", shutters=False, head=None):
        a, b, c, d = h[:4]; w, t = b - a, d - c; x, y = (a + b) / 2, (c + d) / 2
        self.m.poly("Window" if lit else "Glass", [self.p(a, c, -.12), self.p(b, c, -.12), self.p(b, d, -.12), self.p(a, d, -.12)], self.n)
        for s in (-1, 1): self.box(frame, x + s * (w / 2 - .035), y, -.09, (.07, t, .09), "k"); self.box(frame, x, y + s * (t / 2 - .035), -.093, (w - .14, .07, .09), "k")
        for i in range(bars[0]): self.box(frame, a + w * (i + 1) / (bars[0] + 1), y, -.1, (.035, t, .05), "k")
        for i in range(bars[1]): self.box(frame, x, c + t * (i + 1) / (bars[1] + 1), -.1, (w, .05 if bars[1] == 1 else .035, .06), "k")
        if sill: self.box(sill, x, c - .045, .02, (w + .22, .09, .2)); 
        if head: self.box(head, x, d + .1, .015, (w + .3, .2, .05), "k")
        if shutters:
            for s in (-1, 1):
                sx = x + s * (w / 2 + w * .27); sw = w * .48
                self.box("Shutter", sx, y, .025, (sw, t, .035), "k")
                for e in (-1, 1): self.box("Shutter", sx, y + e * (t / 2 - .06), .05, (sw - .14, .1, .02), "k"); self.box("Shutter", sx + e * (sw / 2 - .035), y, .05, (.07, t, .02), "k")
                for i in range(7): self.box("Shutter", sx, c + t * (i + 1) / 8, .047, (sw - .12, .035, .014), "k")

    def door(self, h, paint="Timber", step=True, hood=False, double=False):
        a, b, c, d = h[:4]; w, t = b - a, d - c; x, y = (a + b) / 2, (c + d) / 2
        for s in (-1, 1): self.box("Trim", x + s * (w / 2 - .04), y, -.07, (.08, t, .12), "k")
        self.box("Trim", x, d - .04, -.073, (w - .16, .08, .12), "k")
        for i in range(2 if double else 1):
            lw = (w - .16) / (2 if double else 1); lx = a + .08 + lw * (i + .5)
            self.box(paint, lx, y - .02, -.12, (lw - .01, t - .06, .05), "k")
            for py, ph in ((c + t * .27, t * .34), (c + t * .7, t * .38)):
                for s in ((-1, 1) if lw > .7 else (0,)): self.box(paint, lx + s * lw * .23, py, -.09, (lw * (.36 if s else .7), ph, .025), "k")
            self.box("Iron", lx + (lw * .42 if not (double and i) else -lw * .42), c + t * .46, -.07, (.03, .14, .05), "k")
        if step: self.box("Stone", x, c - .09, .25, (w + .5, .18, .75)); self.box("Stone", x, c - .27, .45, (w + .9, .18, 1.15))
        if hood:
            self.box("Slate", x, d + .28, .4, (w + .5, .06, .85), "")
            for s in (-1, 1): self.m.beam("Timber", self.p(x + s * (w / 2 + .1), d - .35, 0), self.p(x + s * (w / 2 + .1), d + .24, .65), .07)

    def flat(self, h, paint): a, b, c, d = h[:4]; self.m.poly(paint, [self.p(a, c, .02), self.p(b, c, .02), self.p(b, d, .02), self.p(a, d, .02)], self.n)


def sides(m, w, d, at=(0, 0)):
    c = V((at[0], 0, at[1])); return [Side(m, c + Z * d / 2, Z, w), Side(m, c + X * w / 2, X, d), Side(m, c - Z * d / 2, -Z, w), Side(m, c - X * w / 2, -X, d)]


def gable(m, w, d, eave, rise, wall, near, over=.45, at=(0, 0), slab=.1):
    """Ridge along x."""
    ox, oz = at; half = d / 2; k = rise / half; e = half + over
    for s in (-1, 1): m.poly(wall, [(ox + s * w / 2, eave, oz - half), (ox + s * w / 2, eave, oz + half), (ox + s * w / 2, eave + rise, oz)], (s, 0, 0))
    lx = w / 2 + (.28 if near else .2); low = eave - over * k; lift = slab * math.sqrt(1 + k * k)
    for s in (-1, 1):
        n = V((0, 1, s * k)).normalized()
        a, b, c, q = V((ox - lx, low, oz + s * e)), V((ox + lx, low, oz + s * e)), V((ox + lx, eave + rise, oz)), V((ox - lx, eave + rise, oz)); up = UP * lift
        m.poly("Slate", [a + up, b + up, c + up, q + up], n)
        m.poly("Timber", [a, b, c, q], -n); m.poly("Slate", [a, b, b + up, a + up], (0, 0, s))
        for t in (-1, 1):
            p, r = (b, c) if t > 0 else (a, q); m.poly("Slate", [p, r, r + up, p + up], (t, 0, 0))
            if near:
                q0, q1 = p - UP * .1 - X * t * .03, r - UP * .1 - X * t * .03; dirn = (q1 - q0).normalized(); m.box("Timber", (q0 + q1) / 2, ((q1 - q0).length, .22, .045), dirn, n)
        if near:  # gutter and downpipe
            g = V((ox, low + .02, oz + s * (e + .06))); m.box("Iron", g, (lx * 2, .1, .12))
            for t in (-1, 1): x = ox + t * (w / 2 - .25); m.beam("Iron", (x, low, oz + s * (e + .04)), (x, eave - .55, oz + s * (half + .07)), .07); m.beam("Iron", (x, eave - .55, oz + s * (half + .07)), (x, .2, oz + s * (half + .07)), .07)
    if near:
        n = max(2, int(lx * 2 / .45))
        for i in range(n): m.box("Slate", (ox - lx + (i + .5) * lx * 2 / n, eave + rise + lift + .02, oz), (lx * 2 / n - .012, .1, .26), skip="b")


def hip(m, w, d, eave, rise, over=.5, at=(0, 0), near=True, paint="Slate"):
    ox, oz = at; a, b = w / 2 + over, d / 2 + over; r = max(0, abs(a - b)); y = eave + .12
    q = (V((ox - r, y + rise, oz)), V((ox + r, y + rise, oz))) if a >= b else (V((ox, y + rise, oz - r)), V((ox, y + rise, oz + r)))
    c = [V((ox - a, y, oz - b)), V((ox + a, y, oz - b)), V((ox + a, y, oz + b)), V((ox - a, y, oz + b))]
    if a >= b: faces = [([c[3], c[2], q[1], q[0]], (0, .5, 1)), ([c[0], c[1], q[1], q[0]], (0, .5, -1)), ([c[1], c[2], q[1]], (1, .5, 0)), ([c[0], c[3], q[0]], (-1, .5, 0))]
    else: faces = [([c[1], c[2], q[1], q[0]], (1, .5, 0)), ([c[0], c[3], q[1], q[0]], (-1, .5, 0)), ([c[2], c[3], q[1]], (0, .5, 1)), ([c[0], c[1], q[0]], (0, .5, -1))]
    for f, n in faces: m.poly(paint, f, n)
    m.box("Trim" if near else paint, (ox, eave + .06, oz), (a * 2, .12, b * 2))
    if near: m.box("Stone", (ox, eave - .12, oz), (w + .3, .24, d + .3))


def chimney(m, x, z, low, top, near, pots=2, size=(.95, .6)):
    m.box("Brick", (x, (low + top) / 2, z), (size[0], top - low, size[1]), skip="b")
    if not near: return
    m.box("Brick", (x, top - .3, z), (size[0] + .1, .12, size[1] + .1)); m.box("Stone", (x, top + .04, z), (size[0] + .16, .1, size[1] + .16))
    for i in range(pots): m.lathe("Brick", [(.13, 0), (.1, .3), (.13, .34), (.13, .42), (.09, .42), (.09, .1)], (x + (i - (pots - 1) / 2) * .4, top + .08, z), 10)


def quoins(m, w, d, y0, y1):
    n = int((y1 - y0) / .34)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for i in range(n):
                a, b = (.46, .28) if i % 2 else (.28, .46); m.box("Stone", (sx * (w / 2 - a / 2 + .025), y0 + (i + .5) * (y1 - y0) / n, sz * (d / 2 - b / 2 + .025)), (a, (y1 - y0) / n - .02, b), skip="")


def punch(near, side, wall, y0, y1, holes, lit, **look):
    """Walls with their windows and doors. holes: (x0, x1, y0, y1, "window" | "door")."""
    if near:
        side.wall(wall, y0, y1, holes)
        for h in holes:
            if h[4] == "door": side.door(h, **{k: v for k, v in look.items() if k in ("hood", "double")})
            else: side.window(h, lit(), **{k: v for k, v in look.items() if k in ("bars", "shutters", "head", "sill", "frame")})
    else:
        side.wall(wall, y0, y1)
        for h in holes: side.flat(h, "Timber" if h[4] == "door" else "Window" if lit() else "Glass")


# ---- houses ----

HOMES = [  # width, depth, eaves, roof rise, floors, bays, walls, shutters, corner stones, seed
    (9.0, 8.0, 5.6, 3.4, 2, 3, "Plaster", True, False, 1), (10.0, 8.2, 5.9, 3.6, 2, 3, "Plaster", False, True, 2), (11.0, 9.0, 5.7, 4.0, 2, 4, "Brick", False, False, 3),
    (9.0, 9.6, 3.5, 4.6, 1, 2, "Stone", True, False, 4), (11.4, 9.4, 8.3, 3.8, 3, 4, "Plaster", False, True, 5)]


def home(k, near):
    w, d, eave, rise, floors, bays, wall, shutters, stones, seed = HOMES[k]; m = Model(f"Home{k}_L{0 if near else 1}"); rng = random.Random(seed)
    lit = lambda r=random.Random(seed * 7): r.random() < .17
    storey = (eave - .45) / floors; way = rng.randrange(bays)
    m.box("Stone", (0, -.25, 0), (w + .1, 1.3, d + .1), skip="b") if near else None
    for i, s in enumerate(sides(m, w, d)):
        holes = []; front = i == 0
        n = bays if i in (0, 2) else 2
        for f in range(floors):
            for b in range(n):
                x = s.w * (b + .5) / n; y = .45 + f * storey
                if front and f == 0 and b == way: holes.append((x - .52, x + .52, .42, 2.55, "door")); continue
                if i == 2 and f == 0 and b == 0: holes.append((x - .48, x + .48, .42, 2.5, "door")); continue
                if i in (1, 3) and (b + f + i) % 3 == 0: continue
                ww = .5 if i in (0, 2) else .42; holes.append((x - ww, x + ww, y + .75, y + .75 + min(1.5, storey - 1.05), "window"))
        punch(near, s, wall, -.9 if not near else .3, eave, holes, lit, hood=front, shutters=shutters and front and n < 4, head="Stone" if wall == "Brick" else None, bars=(1, 1) if k % 2 else (1, 2))
    if near and rise > 3.5:  # attic light in each gable
        for s in (sides(m, w, d)[1], sides(m, w, d)[3]):
            h = (d / 2 - .32, d / 2 + .32, eave + .9, eave + 1.8, "window"); s.box("Trim", d / 2, eave + 1.35, .01, (.78, 1.04, .06), "k"); s.box("Glass", d / 2, eave + 1.35, .025, (.6, .86, .05), "k"); s.box("Trim", d / 2, eave + 1.35, .04, (.035, .86, .04), "k"); s.box("Trim", d / 2, eave + 1.35, .04, (.6, .035, .04), "k")
    if near and stones: quoins(m, w, d, .4, eave)
    gable(m, w, d, eave, rise, wall, near)
    for s in ((-1, 1) if k in (2, 4) else (1,)): chimney(m, s * (w / 2 - .7), 0 if k != 1 else -.8, eave, eave + rise + 1.1, near)
    if k == 3 or k == 1:  # dormers
        for x in (-w * .22, w * .22):
            y = eave + rise * .22; z = d / 2 - .55; dw = 1.3
            m.box("Trim", (x, y + .55, z - .6), (dw, 1.3, 1.4), skip="b"); q = Side(m, V((x, 0, z + .1)), Z, dw)
            q.box("Window" if lit() else "Glass", dw / 2, y + .58, .0, (dw - .36, .94, .04), "k")
            if near:
                for a, b, c, e in ((dw / 2, y + 1.08, dw - .22, .08), (dw / 2, y + .08, dw - .1, .08), (dw / 2, y + .58, dw - .36, .04), (dw / 2, y + .58, .04, .92), (.16, y + .58, .08, .92), (dw - .16, y + .58, .08, .92)): q.box("Trim", a, b, .02, (c, e, .06), "k")
            for s in (-1, 1): m.poly("Slate", [(x, y + 1.75, z + .3), (x + s * (dw / 2 + .15), y + 1.15, z + .3), (x + s * (dw / 2 + .15), y + 1.15, z - 1.5), (x, y + 1.75, z - 1.9)], (s, 1.6, 0))
            m.poly("Trim", [(x - dw / 2, y + 1.2, z + .1), (x + dw / 2, y + 1.2, z + .1), (x, y + 1.75, z + .1)], Z)
    return m.done()


# ---- landmarks ----

def rows(s, y0, tops, gap, ww, door=None, dw=1.2, dh=2.7):
    """Evenly spaced windows; tops is a list of (sill, head)."""
    n = max(1, round(s.w / gap)); holes = []
    for i in range(n):
        x = s.w * (i + .5) / n
        for k, (c, d) in enumerate(tops):
            if door is not None and i == door % n and k == 0: holes.append((x - dw, x + dw, y0, y0 + dh, "door")); 
            else: holes.append((x - ww / 2, x + ww / 2, c, d, "window"))
    if door is not None:  # nothing may start inside the doorway
        x = s.w * (door % n + .5) / n; holes = [h for h in holes if h[4] == "door" or h[1] < x - dw - .1 or h[0] > x + dw + .1 or h[2] > y0 + dh + .25]
    return holes


def hall(m, w, d, h, near, wall="Brick", roof="hip", floors=1, gap=4.2, ww=1.5, bars=(2, 3), lit=.12, seed=0, stacks=1, share=.72, bands=True, big_door=False):
    r = random.Random(seed); on = lambda: r.random() < lit; eave = h * share; rise = h - eave; st = (eave - .5) / floors
    if near: m.box("Stone", (0, -.25, 0), (w + .16, 1.3, d + .16), skip="b")
    tops = [(.45 + st * f + st * .27, .45 + st * f + st * .86) for f in range(floors)]
    for i, s in enumerate(sides(m, w, d)):
        n = max(1, round(s.w / gap)); door = n // 2 if i in (0, 2) else None
        holes = rows(s, .42, tops, gap, ww, door, 1.7 if big_door else .85, min(3.6 if big_door else 2.7, eave - .9))
        punch(near, s, wall, .3 if near else -.9, eave, holes, on, bars=bars, double=True, head="Stone")
        if near and bands:
            for f in range(1, floors): s.box("Stone", s.w / 2, .45 + st * f, .04, (s.w + .16, .2, .1), "k")
            for j in range(n + 1): s.box(wall, min(max(s.w * j / n, .3), s.w - .3), eave / 2 + .2, .06, (.55, eave - .5, .14), "k")
    if roof == "hip": hip(m, w, d, eave, rise, near=near)
    else: gable(m, w, d, eave, rise, wall, near, .5) if w >= d else turned(m, w, d, eave, rise, wall, near)
    for i in range(stacks): chimney(m, (i - (stacks - 1) / 2) * w / max(1, stacks) * .8 + (w * .3 if stacks == 1 else 0), 0, eave, h + 1.3, near, 3, (1.4, .7))


def turned(m, w, d, eave, rise, wall, near):
    """A gable roof with its ridge along z: built along x, then turned a quarter."""
    t = Model("t"); gable(t, d, w, eave, rise, wall, near, .5); t.bm.faces.ensure_lookup_table()
    for f in t.bm.faces:
        pts = []; 
        for l in f.loops: p = l.vert.co; q = V((-p.x, p.z, -p.y)); pts.append(V((q.z, q.y, -q.x)))
        n = V((-f.normal.x, f.normal.z, -f.normal.y)); m.poly(t.paints[f.material_index], pts, (n.z, n.y, -n.x))
    t.bm.free()


def tower(m, w, d, h, near, wall="Stone", clock=False, seed=0, roof=.2, open_top=False):
    eave = h * (1 - roof); r = random.Random(seed)
    if near: m.box("Stone", (0, -.1, 0), (w + .5, 1.6, d + .5), skip="b")
    for i, s in enumerate(sides(m, w, d)):
        n = max(1, int(eave / 6)); holes = [(s.w / 2 - .4, s.w / 2 + .4, eave * (k + .55) / n, eave * (k + .55) / n + 1.7, "window") for k in range(n if not (clock or open_top) else n - 1) if k or i]
        if i == 0: holes.append((s.w / 2 - .7, s.w / 2 + .7, .7, 3.2, "door"))
        if open_top: holes.append((s.w * .22, s.w * .78, eave - 4.6, eave - 1.1, "gap"))
        if near:
            s.wall(wall, .6, eave, holes, .5 if open_top else .16)
            for q in holes:
                if q[4] == "door": s.door(q)
                elif q[4] == "window": s.window(q, False, (1, 3), head="Stone")
                else: 
                    for k in range(7): s.box("Timber", s.w / 2, q[2] + .25 + k * .5, -.35, (s.w * .56, .05, .3))
            for y in [eave * k / 3 for k in (1, 2)]: s.box("Stone", s.w / 2, y, .06, (s.w + .24, .25, .16), "k")
        else:
            s.wall(wall, -.9, eave)
            for q in holes: s.flat(q, "Timber" if q[4] != "window" else "Glass")
        if clock:
            c = s.p(s.w / 2, eave - 2, .06); rad = s.w * .36; ring = [c + s.r * math.cos(a * math.pi / 12) * rad + UP * math.sin(a * math.pi / 12) * rad for a in range(24)]
            m.poly("Window", ring, s.n)
            if near:
                for a in range(24): p, q = ring[a], ring[(a + 1) % 24]; m.box("Iron", (p + q) / 2, ((q - p).length + .03, .1, .1), (q - p), ((p + q) / 2 - c))
                for a in range(12): t = a * math.pi / 6; o = s.r * math.sin(t) + UP * math.cos(t); m.box("Iron", c + o * rad * .84 + s.n * .02, (.05, .22, .03), s.n.cross(o), o)
                for ang, ln, wd in ((-50, .5, .08), (75, .75, .05)): t = math.radians(ang); o = s.r * math.sin(t) + UP * math.cos(t); m.box("Iron", c + o * rad * ln / 2 + s.n * .05, (wd, rad * ln, .03), s.n.cross(o), o)
    hip(m, w, d, eave, h - eave, .35, near=near)
    if near: m.beam("Iron", (0, h, 0), (0, h + 1.6, 0), .07)


def lattice(m, base, top, h, near, y0=0, brace=2.4, thick=.16, at=(0, 0)):
    n = max(2, int(h / brace)); c = lambda k, i: V((at[0] + (base + (top - base) * k / n) / 2 * (1, 1, -1, -1)[i], y0 + h * k / n, at[1] + (base + (top - base) * k / n) / 2 * (1, -1, -1, 1)[i]))
    for i in range(4):
        m.beam("Iron", c(0, i) - UP * .9, c(n, i), thick)
        for k in range(n):
            j = (i + 1) % 4; m.beam("Iron", c(k + 1, i), c(k + 1, j), thick * .55)
            if near: m.beam("Iron", c(k, i), c(k + 1, j), thick * .4); m.beam("Iron", c(k, j), c(k + 1, i), thick * .4)
            elif k % 2 == 0: m.beam("Iron", c(k, i), c(k + 1, j), thick * .5)


def terrace(m, w, d, h, near, seed):
    r = random.Random(seed); n = round(w / 6); u = w / n; eave = h * .66; on = lambda: r.random() < .13; st = (eave - .45) / 2
    if near: m.box("Stone", (0, -.25, 0), (w + .1, 1.3, d + .1), skip="b")
    for i, s in enumerate(sides(m, w, d)):
        holes = []
        if i in (0, 2):
            for k in range(n):
                x = k * u; f = k % 2 == 0; a = x + (1.35 if f else u - 1.35)
                holes += [(a - .48, a + .48, .42, 2.5, "door")] + [(p - .5, p + .5, y + .7, y + .7 + min(1.35, st - .95), "window") for p, y in ((x + (u - 1.7 if f else 1.7), .45), (x + 1.5, .45 + st), (x + u - 1.5, .45 + st))]
        punch(near, s, "Brick", .3 if near else -.9, eave, holes, on, head="Stone")
    gable(m, w, d, eave, h - eave, "Brick", near)
    for k in range(n + 1): chimney(m, min(max(-w / 2 + k * u, -w / 2 + .5), w / 2 - .5), 0, eave, h + 1, near and k % 2 == 0, 4, (.7, 1.3))


def posts(m, w, d, h, near, nx, nz, paint="Timber", roof="gable", back=False):
    eave = h * .68
    for i in range(nx):
        for k in range(nz):
            if 0 < i < nx - 1 and 0 < k < nz - 1: continue
            x, z = -w / 2 + .4 + (w - .8) * i / (nx - 1), -d / 2 + .4 + (d - .8) * k / (nz - 1); m.box(paint, (x, eave / 2 - .4, z), (.2, eave + .8, .2), skip="b")
            if near and k in (0, nz - 1):
                for s in (-1, 1):
                    if -w / 2 < x + s * .8 < w / 2: m.beam(paint, (x, eave - .8, z), (x + s * .75, eave - .08, z), .09)
    for z in (-1, 1): m.box(paint, (0, eave, z * (d / 2 - .4)), (w, .22, .16))
    for x in (-1, 1): m.box(paint, (x * (w / 2 - .4), eave, 0), (.16, .22, d))
    m.box("Stone", (0, -.4, 0), (w, .92, d), skip="b")
    if back: m.box("Timber", (0, eave / 2, -d / 2 + .3), (w - .4, eave, .08)); m.box("Timber", (0, .45, -d / 2 + .7), (w - 1.6, .07, .5)); [m.box("Timber", (x, .22, -d / 2 + .7), (.08, .45, .45)) for x in (-w * .35, 0, w * .35)]
    (gable(m, w, d, eave + .1, h - eave, "Timber", near, .35) if roof == "gable" else hip(m, w, d, eave + .1, h - eave, .4, near=False))


def glasshouse(m, w, d, h, near):
    m.box("Brick", (0, -.05, 0), (w, 1.7, d), skip="b"); r = w / 2 - .2; spring = h - r * .72; L = d - .4
    prof = [(-r, .8), (-r, spring)] + [(-r * math.cos(a * math.pi / 8), spring + math.sin(a * math.pi / 8) * r * .72) for a in range(1, 8)] + [(r, spring), (r, .8)]
    n = 22 if near else 6
    for (x0, y0), (x1, y1) in zip(prof, prof[1:]):
        out = V((y0 - y1, x1 - x0, 0)); m.poly("Glass", [(x0, y0, -L / 2), (x1, y1, -L / 2), (x1, y1, L / 2), (x0, y0, L / 2)], out)
        for k in range(n + 1): z = -L / 2 + L * k / n; m.beam("Trim", (x0, y0, z), (x1, y1, z), .12 if k % 4 == 0 else .06)
    for x, y in prof[1:-1]: m.box("Trim", (x, y, 0), (.1, .1, L))
    for s in (-1, 1):
        m.poly("Glass", [(x, y, s * L / 2) for x, y in prof], (0, 0, s))
        for k in range(1, 12 if near else 4): x = -r + 2 * r * k / (12 if near else 4); y = spring + math.sqrt(max(0, 1 - (x / r) ** 2)) * r * .72; m.beam("Trim", (x, .8, s * L / 2), (x, y, s * L / 2), .07)
        m.box("Trim", (0, spring, s * L / 2), (2 * r, .14, .12)); m.box("Timber", (0, 1.7, s * (L / 2 + .06)), (2.4, 3.4, .12)); m.box("Trim", (0, 3.45, s * (L / 2 + .07)), (2.7, .16, .2))


def landmark(i, w, d, h, near):
    """What each place in the table looks like. The table's order is the key, so renaming a place changes nothing here."""
    m = Model(f"{i}_L{0 if near else 1}"); s = sum(map(ord, i))
    S = {"D00_0": lambda: hall(m, w, d, h, near, "Stone", floors=2, gap=4.2, ww=1.7, lit=.1, seed=s, stacks=2, share=.74, big_door=True), "D00_1": lambda: tower(m, w, d, h, near, "Brick", True, s),
         "D00_2": lambda: hall(m, w, d, h, near, "Plaster", "gable", 2, 3.75, 1.5, (1, 2), seed=s, stacks=2), "D00_3": lambda: fountain(m, w, near),
         "D01_0": lambda: hall(m, w, d, h, near, "Stone", "gable", 2, 4.6, 1.6, seed=s, big_door=True), "D01_1": lambda: car(m, w, d, h, near), "D01_2": lambda: posts(m, w, d, h, near, 5, 2, back=True),
         "D02_0": lambda: terrace(m, w, d, h, near, 3), "D02_1": lambda: terrace(m, w, d, h, near, 4), "D02_2": lambda: terrace(m, w, d, h, near, 5), "D02_3": lambda: hall(m, w, d, h, near, "Brick", "gable", 1, 3.6, 1.1, (1, 1), seed=s),
         "D03_0": lambda: hall(m, w, d, h, near, "Timber", "gable", 1, 4, 1.1, (1, 1), seed=s, share=.6, bands=False), "D03_1": lambda: posts(m, w, d, h, near, 4, 4, "Trim", "hip"),
         "D04_0": lambda: (hall(m, w, d, h, near, "Stone", "gable", 3, 4.3, 1.2, (1, 2), seed=s, share=.7), wheel(m, w, near)), "D04_1": lambda: hall(m, w, d, h, near, "Plaster", "gable", 1, 4, 1.1, (1, 1), seed=s, share=.55, bands=False, lit=.4),
         "D05_0": lambda: glasshouse(m, w, d, h, near), "D05_1": lambda: hall(m, w, d, h, near, "Brick", "hip", 2, 4.5, 1.2, (1, 2), seed=s), "D05_2": lambda: hall(m, w, d, h, near, "Brick", "gable", 1, 5, 2, (3, 4), seed=s, big_door=True),
         "D06_0": lambda: hall(m, w, d, h, near, "Brick", "gable", 2, 6.4, 2.2, (3, 2), seed=s, stacks=3, lit=.05), "D06_1": lambda: hall(m, w, d, h, near, "Timber", "gable", 1, 6, 1.4, (1, 1), seed=s, bands=False, big_door=True, stacks=0), "D06_2": lambda: crane(m, w, h, near, 7),
         "D07_0": lambda: hall(m, w, d, h, near, "Brick", "hip", 2, 4.5, 1.8, (2, 3), seed=s, stacks=2, big_door=True), "D07_1": lambda: stack(m, w, h, near), "D07_2": lambda: hall(m, w, d, h, near, "Timber", "gable", 2, 4.4, 1.4, (1, 1), seed=s, bands=False),
         "D08_0": lambda: hall(m, w, d, h, near, "Timber", "gable", 1, 6, 1.2, (1, 1), seed=s, bands=False, big_door=True, stacks=0), "D08_1": lambda: racks(m, w, d, h, near), "D08_2": lambda: hall(m, w, d, h, near, "Brick", "hip", 1, 5, .8, (0, 0), seed=s, share=.55, lit=0),
         "D09_0": lambda: hall(m, w, d, h, near, "Stone", "gable", 1, 4.5, 1.3, (1, 5), seed=s, stacks=0, share=.55), "D09_1": lambda: tower(m, w, d, h, near, "Stone", False, s, .22, open_top=True), "D09_2": lambda: hall(m, w, d, h, near, "Plaster", "gable", 2, 4.2, 1, (1, 2), seed=s, share=.62, bands=False),
         "D10_0": lambda: hall(m, w, d, h, near, "Brick", "hip", 2, 4.5, 1.9, (2, 3), seed=s, big_door=True, lit=.2), "D10_1": lambda: mast(m, w, h, near), "D11_0": lambda: crane(m, w, h, near, 13), "D11_1": lambda: hall(m, w, d, h, near, "Stone", "gable", 1, 4.2, 1, (1, 2), seed=s, share=.62, bands=False),
         "D11_2": lambda: stair(m, w, d, h, near), "D12_0": lambda: hall(m, w, d, h, near, "Stone", "hip", 2, 4.8, 1.3, (1, 3), seed=s, big_door=True), "D12_1": lambda: tower(m, w, d, h, near, "Stone", False, s, .22)}
    S[i](); return m.done()


def fountain(m, w, near):
    n = 24 if near else 10; r = w / 2 - .1
    m.lathe("Stone", [(r, -.9), (r, .1), (r - .35, .1), (r - .35, -.2)], sides=n); m.lathe("Stone", [(r - .7, 0), (r - .7, .62), (r - .6, .7), (r - 1.05, .7), (r - 1.05, .1), (0, .1)], sides=n)
    m.lathe("Water", [(r - 1.05, .52), (0, .52)], sides=n); m.lathe("Stone", [(.55, .1), (.4, .5), (.28, 1.2), (.45, 1.35), (1.25, 1.6), (1.3, 1.7), (1.1, 1.66), (0, 1.5)], sides=n); m.lathe("Stone", [(.16, 1.5), (.12, 1.85), (.2, 1.95), (0, 2.1)], sides=n // 2)


def car(m, w, d, h, near):
    b = w * .42; L = d * .9; y = .7
    for s in sides(m, b * 2, L):
        n = max(2, round(s.w / 1.5)); holes = [(s.w * k / n + .16, s.w * (k + 1) / n - .16, y + 1.25, y + 2.35, "window") for k in range(n)]
        if near: s.wall("Shutter", y, y + 2.7, holes, .1); [s.window(q, False, (0, 0), sill=None) for q in holes]; s.box("Trim", s.w / 2, y + 1.08, .02, (s.w, .06, .04), "k"); [s.box("Timber", s.w * (k + .5) / n, y + .52, .015, (s.w / n - .3, .7, .03), "k") for k in range(n)]
        else: s.wall("Shutter", y, y + 2.7); [s.flat(q, "Glass") for q in holes]
    m.box("Trim", (0, y + 2.8, 0), (b * 2 + .3, .16, L + .3)); m.box("Iron", (0, y + 2.95, 0), (b * 1.5, .16, L * .92)); m.box("Iron", (0, y - .15, 0), (b * 1.7, .3, L))
    for z in (-.32, .32):
        for x in (-1, 1): p = V((x * .72, .38, z * L)); [m.box("Iron", p, (.1, .7, .7 / (1 if q == 0 else 1.6)), X, V((0, math.cos(q), math.sin(q)))) for q in ((0, .8) if near else (0,))]
    for x in (-.72, .72): m.box("Iron", (x, .02, 0), (.08, .1, d))
    for k in range(int(d / .7) if near else 0): m.box("Timber", (0, -.05, -d / 2 + .35 + k * .7), (2.2, .12, .24))


def wheel(m, w, near):
    n = 20 if near else 10; r = 3.6; x = w / 2 + .75; c = V((x, 2.6, 0))
    for k in range(n):
        a, b = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; p = lambda t, q, dx=0: c + V((dx, math.sin(t) * q, math.cos(t) * q))
        for dx in (-.5, .5): m.beam("Timber", p(a, r, dx), p(b, r, dx), .14); k % 4 == 0 and m.beam("Timber", p(a, 0, dx), p(a, r, dx), .16)
        m.beam("Timber", p(a, r - .35, -.5), p(a, r - .35, .5), .05, .6)
    m.beam("Iron", (w / 2 - .5, 2.6, 0), (x + .8, 2.6, 0), .22)


def stack(m, w, h, near):
    n = 16 if near else 8; r = w * .3; m.box("Brick", (0, 1.2, 0), (w * .8, 4.2, w * .8), skip="b"); m.box("Stone", (0, 3.4, 0), (w * .86, .3, w * .86))
    m.lathe("Brick", [(r, 3.4), (r * .72, h - 1.8), (r * .86, h - 1.4), (r * .86, h - .5), (r * .74, h), (r * .5, h), (r * .5, h - 2)], sides=n)
    for q in (.35, .55, .75) if near else (): m.lathe("Iron", [(r * (1.02 - .28 * q), h * q), (r * (1.02 - .28 * q), h * q + .12)], sides=n)


def mast(m, w, h, near):
    lattice(m, w * .8, .7, h, near, brace=2.8); [m.beam("Iron", (-2, h * q, 0), (2, h * q, 0), .12) for q in (.8, .88, .96)]


def crane(m, w, h, near, reach):
    lattice(m, w * .45, w * .32, h * .78, near); y = h * .78; m.box("Timber", (0, y + 1.1, 0), (2.4, 2.2, 2.6)); m.box("Slate", (0, y + 2.3, 0), (2.8, .15, 3))
    a, b = V((0, y + .6, 1)), V((0, h, reach))
    for x in (-.5, .5): m.beam("Iron", a + X * x, b + X * x * .4, .14); m.beam("Iron", a + X * x + UP * 1, b + X * x * .4 + UP * .2, .1)
    for k in range(8 if near else 0): t = k / 8; q = (k + 1) / 8; p = a.lerp(b, t); o = a.lerp(b, q) + UP * (1 - .8 * q); m.beam("Iron", p - X * .4, o + X * .4, .06); m.beam("Iron", p + X * .4, o - X * .4, .06)
    m.beam("Iron", b, (0, 4.2, reach), .035); m.box("Iron", (0, 4, reach), (.35, .6, .35)); m.box("Iron", (0, y + .8, -2.2), (1.8, 1.4, 1.6))


def stair(m, w, d, h, near):
    n = int(h / .3)
    for k in range(n): z = d / 2 - d * (k + .5) / n; y = h * (k + 1) / n; m.box("Stone", (0, y / 2 - .45, z), (w * .5, y + .9, d / n), skip="b")
    for s in (-1, 1):
        for k in range(5): z = d / 2 - d * (k + .5) / 5; y = h * (k + 1) / 5 + .9; m.box("Stone", (s * w * .36, y / 2 - .45, z), (w * .22, y + .9, d / 5 - .02), skip="b"); near and m.box("Stone", (s * w * .36, y + .08, z), (w * .23, .16, d / 5 + .06))


def racks(m, w, d, h, near):
    n = 7
    for i in range(n):
        x = -w / 2 + .5 + (w - 1) * i / (n - 1)
        for s in (-1, 1): m.beam("Timber", (x, -.6, s * d * .4), (x, h, 0), .12)
    for q in (.45, .75, 1): [m.beam("Timber", (-w / 2, h * q, s * d * .4 * (1 - q)), (w / 2, h * q, s * d * .4 * (1 - q)), .08) for s in ((-1, 1) if q < 1 else (1,))]
    for i in range(int(w / .5) if near else 0): x = -w / 2 + .6 + i * .5; r = math.sin(i * 1.7) * .12; m.beam("Trim", (x, h * .98, 0), (x + r, h * .35, d * .28), .012); m.beam("Trim", (x + .25, h * .98, 0), (x - r, h * .4, d * .26), .012)


def table():
    """Id, name, width, depth and height of each landmark, read from the same table as the game."""
    out = []; d = None; k = 0; text = (ROOT / "Assets/_Project/Resources/Data/Town.asset").read_text()
    for l in text[text.index("districts:"):text.index("roads:")].splitlines():
        if q := re.match(r"  - id: (\w+)", l): d = q[1]; k = 0
        elif q := re.match(r"    - name: (.*)", l): out.append({"id": f"{d}_{k}", "name": q[1].strip('"')}); k += 1
        elif (q := re.match(r"      (isTree|sizeX|sizeZ|height): ([\d.]+)", l)) and out: out[-1][q[1]] = float(q[2])
    return [o for o in out if not o["isTree"]]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); show = sys.argv[2] if "--view" in sys.argv else None; sun = [dict(type="SUN", power=3, dir=(-.5, -.8, -.6))]
    kit.reset()
    homes = [home(k, n) for k in range(len(HOMES)) for n in (True, False)]
    for o in homes: print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "triangles,", [round(v, 1) for v in o.dimensions])
    kit.export(OUT / "Homes.fbx")
    def line(objs, name, gap, **k):
        x = 0; keep = {}
        for o in bpy.data.objects:
            if o.type == "MESH": o.hide_render = o not in objs
        for o in objs: x += o.dimensions.x / 2; keep[o] = 1; o.location.x = -x; x += o.dimensions.x / 2 + gap
        kit.view(pathlib.Path(show) / name, samples=20, lights=sun, world=(.35, .4, .5), look=(x / 2, 4, 0), **k, size=(1500, 620))
        for o in objs: o.location.x = 0
    if show:
        line(homes[::2], "homes.jpg", 3, frm=(20, 5, 40), fov=33); line(homes[1::2], "homes_far.jpg", 3, frm=(20, 5, 40), fov=33)
        line(homes[:4:2], "homes_close.jpg", 3, frm=(6, 2.2, 14), fov=42); line(homes[::2], "homes_back.jpg", 3, frm=(20, 5, -40), fov=33)
    kit.reset(); marks = []
    for t in table():
        for n in (True, False): marks.append(landmark(t["id"], t["sizeX"], t["sizeZ"], t["height"], n)); o = marks[-1]
        print(t["id"], t["name"], "|", *[sum(len(p.vertices) - 2 for p in o.data.polygons) for o in marks[-2:]], "triangles")
    kit.export(OUT / "Landmarks.fbx")
    if show:
        full = marks[::2]
        for k in range(0, len(full), 6): g = full[k:k + 6]; L = sum(o.dimensions.x + 4 for o in g); line(g, f"marks{k // 6}.jpg", 4, frm=(L * .5, L * .16, L * .62), fov=38)

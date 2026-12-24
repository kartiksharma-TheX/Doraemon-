"""The Tallyman: body, bones and movements. Writes Assets/_Project/Resources/Characters/Tallyman.fbx.
Run with Blender's Python: python Tools/models/tallyman.py [--view <folder>]
Every movement is worked out from where the feet stand, so a planted foot keeps still when the game moves him at the clip's own speed.
The speeds are in CLIPS and in Scripts/Game/Tallyman.cs; --view checks the feet and draws the poses."""
import math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kit import *
from mathutils import Quaternion

ROOT = pathlib.Path(__file__).resolve().parents[2]
COLOURS.update({"Coat": (.012, .012, .016, .9), "Tablet": (.02, .024, .028, .6), "Slate": (.02, .024, .028, .6), "Chalk": (.75, .75, .72, .95), "Timber": (.09, .05, .03, .6), "Leather": (.05, .028, .018, .5), "Ash": (.26, .245, .23, .7), "Brass": (.35, .25, .1, .4)})
FPS = 30
reset()
rnd = random.Random(7)

# ---- bones: name, parent, head, tail
BONES = [("Hips", None, (0, 1.20, 0), (0, 1.36, 0)), ("Spine", "Hips", (0, 1.36, 0), (0, 1.60, -.01)), ("Chest", "Spine", (0, 1.60, -.01), (0, 1.99, -.02)),
         ("Neck", "Chest", (0, 1.99, -.02), (0, 2.12, .03)), ("Head", "Neck", (0, 2.12, .03), (0, 2.46, .04))]
for s, S in ((-1, "L"), (1, "R")):
    BONES += [("Arm" + S, "Chest", (s * .22, 1.93, -.02), (s * .285, 1.43, -.02)), ("Fore" + S, "Arm" + S, (s * .285, 1.43, -.02), (s * .305, .94, .02)),
              ("Hand" + S, "Fore" + S, (s * .305, .94, .02), (s * .305, .81, .03)), ("Fingers" + S, "Hand" + S, (s * .305, .81, .03), (s * .305, .69, .04)),
              ("Tips" + S, "Fingers" + S, (s * .305, .69, .04), (s * .305, .57, .035)), ("Thumb" + S, "Hand" + S, (s * .295, .90, .05), (s * .275, .78, .10)),
              ("Thigh" + S, "Hips", (s * .105, 1.20, 0), (s * .11, .64, .012)), ("Shin" + S, "Thigh" + S, (s * .11, .64, .012), (s * .11, .09, -.01)), ("Foot" + S, "Shin" + S, (s * .11, .09, -.01), (s * .115, .025, .17))]
    for n, x, z in (("Front", .10, .17), ("Side", .23, 0), ("Back", .10, -.17)):
        BONES.append((n + S, "Hips", (s * x * .8, 1.24, z * .8), (s * x * 1.35, .42, z * 1.45)))
rest = {n: (Vector(u(a)), Vector(u(b))) for n, _, a, b in BONES}
parent = {n: p for n, p, _, _ in BONES}

data = bpy.data.armatures.new("Tallyman"); rig = bpy.data.objects.new("Tallyman", data); bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
for n, p, a, b in BONES:
    e = data.edit_bones.new(n); e.head, e.tail = u(a), u(b)
    if p: e.parent = data.edit_bones[p]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- the body, in pieces, each bound to its own few bones
pieces = []


def piece(o, *bones, sharp=4):
    pieces.append(o)
    groups = {b: o.vertex_groups.new(name=b) for b in bones}
    for v in o.data.vertices:
        c = o.matrix_world @ v.co; w = []
        for b in bones:
            h, t = rest[b]; d = t - h; k = max(0, min(1, (c - h).dot(d) / d.dot(d))); w.append((1 / (.012 + (c - h - d * k).length) ** sharp, b))
        w = sorted(w, reverse=True)[:4]; total = sum(x for x, _ in w)
        for x, b in w: groups[b].add([v.index], x / total, "REPLACE")


def folds(name, rings, coat, sides, flutes, deep, ragged=0, seed=0):
    """A hanging cloth tube: flutes grow towards the hem, and the hem is uneven. rings: (y, half-width, half-depth, z) from the top down."""
    bm = bmesh.new(); loops = []
    for k, (y, w, d, z) in enumerate(rings):
        q = k / (len(rings) - 1); vs = []
        for i in range(sides):
            a = 2 * math.pi * i / sides; c, s = math.cos(a), math.sin(a)
            r = 1 + deep * q * (math.sin(a * flutes + seed) + .5 * math.sin(a * (flutes * 2 + 3) + seed * 2 + y * 2)) + .05 * noise.noise(Vector((c * 2 + seed, s * 2, y * 4)))
            drop = ragged * noise.noise(Vector((c * 5 + seed, s * 5, 1))) if k == len(rings) - 1 else 0
            vs.append(bm.verts.new(u((c * w * r, y + drop, z + s * d * r))))
        loops.append(vs)
    for a, b in zip(loops, loops[1:]):
        for i in range(sides): bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ext = bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.012); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, coat, smooth=75)


SKIRT = [n + S for S in "LR" for n in ("Front", "Side", "Back")]
torso = [(0, 1.12, 0, .185, .15), (0, 1.24, 0, .172, .135), (0, 1.36, -.005, .16, .122), (0, 1.5, -.01, .172, .128), (0, 1.66, -.02, .2, .14), (0, 1.8, -.03, .222, .145), (0, 1.9, -.03, .215, .13), (0, 1.97, -.025, .15, .1), (0, 2.02, -.015, .085, .078)]
piece(loft("Torso", torso, "Coat", sides=36, wobble=.06, seed=3, power=2.3), "Hips", "Spine", "Chest", sharp=3)
piece(folds("Skirt", [(1.3, .168, .13, 0), (1.18, .19, .15, 0), (1.02, .215, .172, 0), (.86, .235, .19, 0), (.68, .255, .21, -.002), (.52, .272, .225, -.004), (.38, .285, .24, -.006)], "Coat", 72, 9, .07, .09, 2), "Hips", *SKIRT, sharp=3)
piece(folds("Cape", [(2.0, .1, .1, -.015), (1.965, .175, .13, -.025), (1.9, .262, .165, -.03), (1.78, .305, .19, -.03), (1.64, .322, .205, -.03), (1.5, .335, .215, -.03)], "Coat", 64, 7, .05, .05, 5), "Chest", "ArmL", "ArmR", "Spine", sharp=2)
piece(loft("Belt", [(0, 1.27, 0, .176, .14), (0, 1.275, 0, .183, .147), (0, 1.315, 0, .18, .143), (0, 1.32, 0, .172, .135)], "Leather", sides=36, power=2.3), "Hips", "Spine")
piece(loft("Collar", [(0, 1.95, -.02, .115, .1), (0, 2.02, -.012, .108, .1), (0, 2.1, .0, .118, .115), (0, 2.13, .002, .122, .118), (0, 2.125, .002, .112, .108), (0, 2.02, -.01, .09, .085)], "Coat", sides=28, wobble=.05, seed=9), "Chest", "Neck")
piece(loft("Skull", [(0, 1.98, -.01, .062, .06), (0, 2.08, .01, .066, .066), (0, 2.15, .03, .088, .1), (0, 2.24, .03, .102, .118), (0, 2.34, .03, .1, .118), (0, 2.4, .025, .07, .09)], "Coat", sides=24, wobble=.05, seed=4), "Neck", "Head")
for y in (1.44, 1.56, 1.68): piece(lathe(f"Button{y}", [(.013, 0), (.013, .006), (.004, .009), (0, .009)], "Brass", (.03, y, .118 + (y - 1.36) * .03), sides=10, axis="z"), "Spine", "Chest")
# the hat: a low crown and a wide brim that droops at the sides
bm = bmesh.new(); loops = []; N = 40
for r, h in ((.0, .13), (.06, .132), (.105, .118), (.118, .09), (.122, .01), (.135, .002), (.2, -.002), (.262, .0), (.33, .006), (.334, .0), (.262, -.009), (.135, -.01), (.11, -.012)):
    ring = []
    for i in range(N):
        a = 2 * math.pi * i / N; c, s = math.cos(a), math.sin(a); sag = -max(0, r - .13) * (.42 * c * c - .1 * s * s) + .012 * noise.noise(Vector((c * 2, s * 2, 3))) * (r > .13)
        ring.append(bm.verts.new(u((c * r, 2.385 + h + sag, .025 + s * r * 1.04))))
    loops.append(ring)
for a, b in zip(loops, loops[1:]):
    for i in range(N): bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
piece(finish("Hat", bm, "Coat", smooth=50), "Head")
piece(lathe("Band", [(.119, .0), (.1245, .004), (.122, .034), (.117, .038)], "Leather", (0, 2.392, .025), sides=32), "Head")

# the slate he has instead of a face, hung a little crooked
SY, SZ, SW, SH = 2.195, .176, .26, .35
head = [box("Board", (0, SY, SZ), (SW, SH, .012), "Tablet", bevel=.002)]
for n, c, z in (("t", (0, SY + SH / 2 + .009, SZ + .002), (SW + .05, .026, .024)), ("b", (0, SY - SH / 2 - .009, SZ + .002), (SW + .05, .026, .024)),
                ("l", (-SW / 2 - .011, SY, SZ + .002), (.026, SH - .006, .022)), ("r", (SW / 2 + .011, SY, SZ + .002), (.026, SH - .006, .022))): head.append(box("Frame" + n, c, z, "Timber", bevel=.004))


def stroke(x0, y0, x1, y1, wide):
    """One pull of the chalk: uneven, and thinner where it ends."""
    n = 7; bm = bmesh.new(); L = Vector((x1 - x0, y1 - y0)).length; nx, ny = -(y1 - y0) / L, (x1 - x0) / L; a = []; seed = rnd.random() * 90
    for i in range(n + 1):
        k = i / n; w = wide * (.65 + .5 * noise.noise(Vector((seed, k * 6, 0)))) * (1 if 0 < i < n else .35); wob = .003 * noise.noise(Vector((k * 3, seed, 1)))
        x, y = x0 + (x1 - x0) * k + nx * wob, y0 + (y1 - y0) * k + ny * wob
        a.append([bm.verts.new(u((x + nx * w * q, y + ny * w * q, SZ + .0072))) for q in (-1, 1)])
    for p, q in zip(a, a[1:]): bm.faces.new((p[0], q[0], q[1], p[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y for f in bm.faces) > 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return finish("Stroke", bm, "Chalk")


# Tallies in fives. Two of the groups sit where eyes would be, and the last count is not finished.
for gx, gy, h, n in ((-.066, .068, .088, 5), (.064, .072, .08, 5), (-.08, -.045, .058, 5), (.002, -.05, .052, 5), (.084, -.043, .055, 5), (-.074, -.124, .042, 5), (.006, -.127, .04, 3)):
    for i in range(min(4, n)):
        x = gx - .027 + i * .018 + rnd.uniform(-.003, .003); head.append(stroke(x, SY + gy + h / 2 + rnd.uniform(-.005, .005), x + rnd.uniform(-.006, .006), SY + gy - h / 2 + rnd.uniform(-.006, .006), .0034))
    if n == 5: head.append(stroke(gx - .042, SY + gy - h * .32, gx + .04, SY + gy + h * .33, .0036))
tilt = Matrix.Translation(u((0, SY, SZ))) @ Matrix.Rotation(math.radians(4), 4, "Y") @ Matrix.Rotation(math.radians(5), 4, "X") @ Matrix.Translation(-u((0, SY, SZ)))
for o in head:
    o.data.transform(o.matrix_world.inverted() @ tilt @ o.matrix_world); piece(o, "Head")
for y, dy in ((2.33, .0), (2.12, .03)):
    pts = [(math.sin(a) * (.112 + .035 * max(0, math.cos(a))), y + dy * math.cos(a), .03 + math.cos(a) * .128) for a in [math.radians(d) for d in range(48, 313, 22)]]
    piece(tube("Strap", pts, .007, "Leather", sides=6), "Head")

for s, S in ((-1, "L"), (1, "R")):
    A, F, H, G, T = (rest[n + S][0] for n in ("Arm", "Fore", "Hand", "Fingers", "Tips"))
    piece(tube("Sleeve" + S, [(s * .17, 1.915, -.02), (s * .215, 1.9, -.02), (s * .243, 1.8, -.02), (s * .268, 1.6, -.02), (s * .285, 1.43, -.02), (s * .293, 1.25, -.008), (s * .3, 1.08, .006), (s * .305, .945, .018), (s * .305, .935, .018)],
               [.05, .062, .064, .057, .051, .05, .053, .059, .05], "Coat", sides=16), "Arm" + S, "Fore" + S, "Chest", sharp=5)
    piece(loft("Palm" + S, [(s * .306, .805, .032, .017, .043), (s * .306, .83, .03, .021, .047), (s * .306, .875, .027, .021, .041), (s * .305, .94, .02, .021, .027), (s * .305, 1.0, .014, .02, .024)], "Ash", sides=14), "Hand" + S, "Fore" + S)
    for i, (z, L) in enumerate(((.068, .215), (.043, .25), (.018, .24), (-.006, .195))):
        x = s * .306; k = [0, .1, .42, .5, .58, .8, .97, 1]; r = [.0095, .0105, .0085, .0108, .0085, .0075, .0062, .002]
        piece(tube(f"Finger{i}{S}", [(x - s * .012 * q * q * 3, .815 - L * q, z + .012 * math.sin(q * 3) + (z - .03) * q * .35) for q in k], r, "Ash", sides=8), "Hand" + S, "Fingers" + S, "Tips" + S, sharp=6)
    piece(tube("Thumb" + S, [(s * .3, .9, .045), (s * .292, .86, .072), (s * .283, .81, .092), (s * .274, .755, .104)], [.012, .012, .01, .004], "Ash", sides=8), "Hand" + S, "Thumb" + S, sharp=6)
    if S == "R": piece(tube("Stub", [(s * .27, .745, .118), (s * .285, .665, .075)], [.0065, .0075], "Chalk", sides=8), "FingersR")
    piece(tube("Leg" + S, [(s * .1, 1.2, 0), (s * .105, 1.0, .002), (s * .11, .8, .008), (s * .11, .64, .012), (s * .11, .5, .004), (s * .11, .3, -.004), (s * .11, .12, -.01)], [.088, .08, .067, .058, .056, .05, .047], "Coat", sides=14), "Hips", "Thigh" + S, "Shin" + S, sharp=5)
    piece(loft("Boot" + S, [(s * .112, .0, .055, .046, .135), (s * .112, .025, .055, .05, .14), (s * .112, .05, .05, .047, .125), (s * .112, .085, .015, .044, .075), (s * .11, .13, -.008, .046, .052), (s * .11, .26, -.008, .05, .056), (s * .11, .265, -.008, .042, .048)], "Leather", sides=18), "Foot" + S, "Shin" + S, sharp=8)

body = join("Body", pieces)
body.parent = rig; m = body.modifiers.new("Bones", "ARMATURE"); m.object = rig

# ---- movement
order = [b[0] for b in BONES]
M = {n: data.bones[n].matrix_local.to_3x3() for n in order}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
R = lambda axis, deg: Matrix.Rotation(math.radians(deg), 3, axis)
swing = lambda d: R(X, -d)   # a hanging limb goes forward
lean = lambda d: R(X, d)     # an upright part tips forward
turn = lambda d: R(Z, -d)    # to his right... from above, clockwise
roll = lambda d: R(Y, -d)    # an upright part tips to +x of Unity
wave = lambda q, at=0: math.sin(2 * math.pi * (q - at))
ease = lambda k: 0 if k <= 0 else 1 if k >= 1 else k * k * (3 - 2 * k)
ANKLE = rest["FootL"][0]; BALL, HEEL = Vector(u((0, 0, .185))), Vector(u((0, 0, -.075)))


def foot(side, z, pitch, x=None, lift=0):
    """Where an ankle must be for the boot to stand at z with the heel up (pitch above 0) or the toe up (below 0)."""
    pivot = BALL if pitch > 0 else HEEL; g = lean(pitch); a = Vector((0, ANKLE.y, ANKLE.z))
    p = pivot + g @ (a - pivot); s = -1 if side == "L" else 1
    return Vector((-s * (x if x is not None else .105), p.y - z, p.z + lift)), g


def solve(rot, hips=(0, 0, 0), feet=None):
    """rot: each bone's turn against its parent. feet: ankle targets, which the legs are bent to reach. Returns each bone's turn and place."""
    G, P = {}, {}
    for n in order:
        p = parent[n]
        if p is None: P[n] = rest[n][0] + u(hips); G[n] = rot.get(n, Matrix.Identity(3)); continue
        P[n] = P[p] + G[p] @ (rest[n][0] - rest[p][0])
        S = n[-1]
        if feet and n.startswith("Thigh"):
            want, _ = feet[S]; a = (rest["Shin" + S][0] - rest[n][0]).length; b = (rest["Foot" + S][0] - rest["Shin" + S][0]).length
            d = want - P[n]; L = min(d.length, (a + b) * .9995); d.normalize(); side = G[p] @ X; fwd = side.cross(d).normalized()  # the knee points ahead
            if fwd.y > 0: fwd = -fwd
            c = (a * a + L * L - b * b) / (2 * a * L); knee = P[n] + (d * c + fwd * math.sqrt(max(0, 1 - c * c))) * a
            G[n] = aim(rest["Shin" + S][0] - rest[n][0], knee - P[n], side); foot_at = P[n] + d * L
            G["Shin" + S] = aim(rest["Foot" + S][0] - rest["Shin" + S][0], foot_at - knee, side)
        elif feet and n.startswith("Shin"): pass
        elif feet and n.startswith("Foot"): G[n] = feet[S][1]
        elif n[:-1] in ("Front", "Side", "Back") and n not in rot:
            # the coat gives way to the leg beneath it
            t = G["Thigh" + S] @ (rest["Shin" + S][0] - rest["Thigh" + S][0]); a = math.degrees(math.atan2(-t.y, -t.z)); k = {"Front": max(0, a) * .95 + min(0, a) * .25, "Back": min(0, a) * .95 + max(0, a) * .25, "Side": a * .35}[n[:-1]]
            G[n] = swing(k + rot.get("blow", 0)) @ (G[p] if "blow" not in rot else Matrix.Identity(3))
        else: G[n] = G[p] @ rot.get(n, Matrix.Identity(3))
    return G, P


def aim(a, b, side):
    """The turn that takes direction a to b and keeps the hinge along side."""
    def frame(d):
        d = d.normalized(); s = (side0 - d * d.dot(side0)).normalized(); return Matrix((s, d, s.cross(d))).transposed()
    side0 = X; fa = frame(a); side0 = side; return frame(b) @ fa.inverted()


order = [n for n in order if n[:-1] not in ("Front", "Side", "Back")] + SKIRT  # the coat after the legs


def gait(q, v, T, stance, lift, heel=38, toe=14, side=0, x=.1):
    """One foot at q of its cycle, on a treadmill going v m/s."""
    q %= 1; reach = v * T * stance / 2
    up = lambda k: heel * ease((k - .62) / .38) - toe * (1 - ease(k / .16))
    if q < stance: k = q / stance; return foot(side, reach - 2 * reach * k, up(k), x)
    k = (q - stance) / (1 - stance)
    a, ga = foot(side, -reach, heel, x); b, gb = foot(side, reach, -toe, x); e = ease(k)
    p = a.lerp(b, e); p.z += lift * math.sin(math.pi * k) ** 1.2
    return p, lean(heel + (-toe - heel) * e + 14 * math.sin(math.pi * k) * (1 - k))


def hang(out=4, bend=10, curl=14):
    r = {}
    for s, S in ((-1, "L"), (1, "R")): r.update({"Arm" + S: roll(-s * out), "Fore" + S: swing(bend), "Fingers" + S: swing(curl), "Tips" + S: swing(curl * 1.3), "Thumb" + S: swing(6)})
    return r


def still(q, down=.03):
    b = wave(q); r = hang(4, 11 + b, 16 + 2 * b)
    r.update({"Hips": roll(.8 * wave(q, .1)), "Spine": lean(3 + .5 * b), "Chest": lean(6 + 1.0 * b), "Neck": lean(4), "Head": lean(1 - .8 * b)})
    return r, (.012 * wave(q, .1), -down, 0), {"L": foot("L", .06, 0, .12), "R": foot("R", -.05, 0, .12)}


def stand(q): return still(q)


def count(q):
    """He draws on his own face: four strokes down, then the one across."""
    r, h, f = still(q); up = ease(q / .12) * (1 - ease((q - .88) / .12)); k = (q - .16) / .7 * 5; n = max(0, min(4, int(k))); g = max(0, min(1, k - n))
    x = (-5 + n * 3) if n < 4 else (-8 + 16 * ease(g)); y = (-7 * ease(min(1, g * 1.6)) + 7 * ease((g - .75) * 4)) if n < 4 else -5 + 6 * ease(g)
    r["ArmR"] = (swing(up * (52 + y)) @ roll(-4 + up * -10)) ; r["ForeR"] = swing(11 + up * (98 - y * .5)) @ turn(up * (-28 + x)); r["HandR"] = swing(up * 26); r["FingersR"] = swing(16 + up * 22); r["TipsR"] = swing(20 + up * 10)
    r["Head"] = lean(1 + 6 * up) @ roll(2 * up); return r, h, f


def listen(q):
    """Dead still but for the head, which goes over in two jerks, as a bird's does."""
    r, h, f = still(0); a = 14 * ease((q - .05) / .03) + 16 * ease((q - .34) / .03) - 30 * ease((q - .9) / .1); t = 12 * ease((q - .34) / .03) - 12 * ease((q - .9) / .1)
    r["Head"] = roll(a) @ turn(t) @ lean(2); r["Neck"] = lean(4) @ roll(a * .25); r["Chest"] = lean(6 + .6 * wave(q)); return r, h, f


WALK, SEARCH, RUN = (1.4, 1.04, .6), (2.6, .72, .58), (6.0, .58, .30)


def walk(q):
    v, T, st = WALK; r = hang(4, 9); a = 7 * wave(q, .25)
    r.update({"Hips": turn(-4 * wave(q, .25)) @ roll(1.6 * wave(q, .1)), "Spine": turn(2.5 * wave(q, .25)) @ lean(4), "Chest": turn(4 * wave(q, .25)) @ lean(6), "Neck": lean(4), "Head": turn(-2.5 * wave(q, .25)) @ roll(-1.6 * wave(q, .1)) @ lean(-1)})
    r["ArmL"] = swing(a) @ r["ArmL"]; r["ArmR"] = swing(-a * .5) @ r["ArmR"]
    return r, (.016 * wave(q, .06), -.105 - .008 * wave(2 * q, .1), 0), {"L": gait(q, v, T, st, .07), "R": gait(q + .5, v, T, st, .07)}


def search(q):
    """Stooped, quick, the head going from side to side once for every two paces."""
    v, T, st = SEARCH; r = hang(9, 34, 26); a = 13 * wave(q, .25)
    r.update({"Hips": turn(-6 * wave(q, .25)) @ lean(9), "Spine": turn(3 * wave(q, .25)) @ lean(14), "Chest": turn(5 * wave(q, .25)) @ lean(16), "Neck": lean(-8), "Head": turn(20 * wave(q, .1)) @ lean(-19)})
    r["ArmL"] = swing(20 + a) @ r["ArmL"]; r["ArmR"] = swing(26 - a) @ r["ArmR"]
    return r, (.012 * wave(q, .06), -.17 - .012 * wave(2 * q, .1), -.03), {"L": gait(q, v, T, st, .1), "R": gait(q + .5, v, T, st, .1)}


def run(q):
    """Long bounds with both arms already out for the player, and the slate held level the whole way."""
    v, T, st = RUN; r = hang(6, 24, 20); a = 12 * wave(q, .25); hop = .03 * wave(2 * q, .29)
    r.update({"Hips": turn(-8 * wave(q, .25)) @ lean(11), "Spine": turn(4 * wave(q, .25)) @ lean(12), "Chest": turn(8 * wave(q, .25)) @ lean(12), "Neck": lean(-12), "Head": turn(-4 * wave(q, .25)) @ lean(-20)})
    for s, S, b in ((-1, "L", a), (1, "R", -a)):
        r["Arm" + S] = swing(96 + b) @ roll(-s * 13); r["Fore" + S] = swing(20 + b * .7); r["Hand" + S] = swing(-28); r["Fingers" + S] = swing(4 + 10 * wave(2 * q)); r["Tips" + S] = swing(20 + 10 * wave(2 * q))
    r["blow"] = -14
    return r, (0, -.15 + hop, -.02), {"L": gait(q, v, T, st, .24, 48, 4, x=.08), "R": gait(q + .5, v, T, st, .24, 48, 4, x=.08)}


def reach(q):
    """The catch: he bends down until the slate is level with the player's eyes, and the hands come round both sides of the picture."""
    k = ease(q / .3); shake = (noise.noise(Vector((q * 40, 0, 0))) * 3) * k; r = hang(4, 11)
    r.update({"Hips": lean(12 * k), "Spine": lean(3 + 17 * k), "Chest": lean(6 + 22 * k), "Neck": lean(4 - 16 * k), "Head": lean(1 - 30 * k) @ roll(8 * ease((q - .3) / .25) + shake)})
    for s, S in ((-1, "L"), (1, "R")):
        r["Arm" + S] = swing(74 * k) @ roll(-s * (4 + 24 * k)); r["Fore" + S] = swing(11 + 30 * k) @ turn(-s * 34 * k); r["Hand" + S] = swing(-34 * k); r["Fingers" + S] = swing(16 - 6 * k + 26 * ease((q - .45) / .4)); r["Tips" + S] = swing(20 + 30 * ease((q - .45) / .4))
    return r, (0, -.03 - .10 * k, -.10 * k), {"L": foot("L", .16, 0, .13), "R": foot("R", -.14, 0, .13)}


CLIPS = [("Stand", stand, 4.0), ("Count", count, 6.0), ("Listen", listen, 3.6), ("Walk", walk, WALK[1]), ("Search", search, SEARCH[1]), ("Run", run, RUN[1]), ("Reach", reach, 1.4)]
SPEED = {"Walk": WALK[0], "Search": SEARCH[0], "Run": RUN[0]}
rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = "QUATERNION"
bpy.context.scene.render.fps = FPS
for name, how, seconds in CLIPS:
    act = bpy.data.actions.new(name); act.use_fake_user = True; rig.animation_data.action = act
    frames = round(seconds * FPS); last = {}
    for f in range(frames + 1):
        rot, hips, feet = how(f / frames); G, P = solve(rot, hips, feet)
        for n in order:
            p = parent[n]; b = M[n].inverted() @ (G[p].inverted() if p else Matrix.Identity(3)) @ G[n] @ M[n]; pb = rig.pose.bones[n]; quat = b.to_quaternion()
            if n in last and last[n].dot(quat) < 0: quat.negate()
            last[n] = quat; pb.rotation_quaternion = quat; pb.keyframe_insert("rotation_quaternion", frame=f)
        rig.pose.bones["Hips"].location = M["Hips"].inverted() @ (P["Hips"] - rest["Hips"][0]); rig.pose.bones["Hips"].keyframe_insert("location", frame=f)
    act.frame_range = (0, frames)

if "--view" not in sys.argv:
    out = ROOT / "Assets/_Project/Resources/Characters/Tallyman.fbx"; out.parent.mkdir(parents=True, exist_ok=True)
    rig.animation_data.action = bpy.data.actions["Stand"]
    bpy.ops.export_scene.fbx(filepath=str(out), axis_forward="-Z", axis_up="Y", apply_scale_options="FBX_SCALE_ALL", object_types={"ARMATURE", "MESH"}, mesh_smooth_type="FACE", use_tspace=False,
                             add_leaf_bones=False, use_armature_deform_only=True, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=.3)
    print(f"Tallyman.fbx: {len(body.data.vertices)} vertices, {sum(len(p.vertices) - 2 for p in body.data.polygons)} triangles, {len(BONES)} bones, {out.stat().st_size / 1024:.0f} KB")
    sys.exit()

# ---- checks and pictures
folder = pathlib.Path(sys.argv[sys.argv.index("--view") + 1]); folder.mkdir(parents=True, exist_ok=True); bad = []; scene = bpy.context.scene
names = {g.index: g.name for g in body.vertex_groups}
soles = {S: [v.index for v in body.data.vertices if v.co.z < .06 and any(names[g.group] == "Foot" + S and g.weight > .9 for g in v.groups)] for S in "LR"}
for name, how, seconds in CLIPS:
    rig.animation_data.action = bpy.data.actions[name]; frames = round(seconds * FPS); low, slip, top = 9, 0, 0; was = {}
    for f in range(frames + 1):
        scene.frame_set(f); me = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        z = [v.co.z for v in me.vertices]; low = min(low, min(z)); top = max(top, max(z))
        for S in "LR":
            i = min(soles[S], key=lambda i: z[i]); c = me.vertices[i].co.copy()
            if S in was and was[S][0] == i and z[i] < .004 and was[S][1].z < .004: d = abs((c.y - was[S][1].y) - SPEED.get(name, 0) * seconds / frames); slip = max(slip, d); d > .02 and '--why' in sys.argv and print(name, f, S, d, z[i])
            was[S] = (i, c)
    print(f"{name}: lowest {low * 100:.1f} cm, top {top:.2f} m, a planted foot slips {slip * 1000:.1f} mm a frame")
    if low < -.025 or low > .02: bad.append(name + " does not stand on the ground")
    if slip > .02: bad.append(name + " slides")
SUN = [dict(type="SUN", power=1.6, dir=(-.5, -.8, -.7), colour=(.75, .85, 1)), dict(type="SUN", power=.7, dir=(.8, -.2, .5), colour=(1, .75, .5))]
box("Ground", (0, -.05, 0), (30, .1, 30), "Slate", bevel=0)
shots = [("front", "Stand", 0, (0, 1.6, 4.6), (0, 1.27, 0)), ("side", "Stand", 0, (4.6, 1.6, .6), (0, 1.27, 0)), ("back", "Stand", 0, (-1.6, 1.6, -4.4), (0, 1.27, 0)), ("face", "Stand", 0, (.25, 2.05, 1.25), (0, 2.2, 0)), ("count", "Count", .3, (1.6, 1.9, 2.2), (0, 1.9, 0)), ("listen", "Listen", .6, (.4, 1.7, 3.2), (0, 1.8, 0)),
         ("walk0", "Walk", 0, (4.4, 1.4, 1), (0, 1.25, 0)), ("walk3", "Walk", .3, (4.4, 1.4, 1), (0, 1.25, 0)), ("search", "Search", .1, (3.4, 1.4, 2.6), (0, 1.2, 0)), ("run0", "Run", .05, (4.4, 1.4, 1.4), (0, 1.2, .2)), ("run4", "Run", .4, (4.4, 1.4, 1.4), (0, 1.2, .2)), ("runfront", "Run", .2, (.3, 1.6, 4.4), (0, 1.3, 0)), ("reach", "Reach", .7, (0, 1.62, 1.15), (0, 1.75, 0))]
only = sys.argv[sys.argv.index("--view") + 2:]
for n, clip, q, eye, look in shots:
    if only and n not in only: continue
    rig.animation_data.action = bpy.data.actions[clip]; scene.frame_set(round(q * dict((c[0], c[2]) for c in CLIPS)[clip] * FPS))
    view(folder / (n + ".jpg"), eye, look, 60 if n in ("reach",) else 36, (420, 560), samples=24, lights=SUN, world=(.06, .07, .1), exposure=1.2)
for b in bad: print("BAD", b)
sys.exit(1 if bad else 0)

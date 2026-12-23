"""The carrier's room for CS-00. Writes Assets/_Project/Resources/Cutscenes/CS00_Room.fbx, and with --panels the storyboard pictures.
Run with Blender's Python: python Tools/models/room.py [--panels]
With numbers, it draws those seconds of the scene into /tmp instead, to check a movement."""
import json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kit import *

ROOT = pathlib.Path(__file__).resolve().parents[2]
COLOURS.update({"Boards": (.10, .06, .035, .55), "Wallpaper": (.30, .33, .30, .9), "Timber": (.12, .07, .04, .5), "Plaster": (.45, .43, .40, .95), "Linen": (.62, .60, .55, .95),
                "Wool": (.13, .15, .19, 1), "Paper": (.72, .66, .52, .85), "Ink": (.03, .03, .05, .6), "Leather": (.16, .075, .035, .45), "Brass": (.55, .38, .13, .3), "Iron": (.03, .03, .032, .4),
                "Bakelite": (.012, .011, .012, .22), "Coat": (.022, .024, .035, .95), "Skin": (.45, .27, .19, .6), "Graphite": (.05, .05, .05, .3), "Glass": (.6, .7, .8, .05), "Wax": (.35, .03, .03, .4)})
W, D, H = 4.2, 3.6, 2.45
reset()
room = empty("Room")

# ---- shell: 0.2 m walls, so no moonlight leaks through a corner
box("Ceiling", (0, H + .1, 0), (W + .4, .2, D + .4), "Plaster", room, 0)
for i in range(21): box(f"Board{i}", (-W / 2 + .1 + i * .2, -.02, 0), (.193, .04, D), "Boards", room, .003, uv=1)
box("Under", (0, -.14, 0), (W + .4, .2, D + .4), "Boards", room, 0)
box("WallL", (-W / 2 - .1, H / 2, 0), (.2, H, D), "Wallpaper", room, 0); box("WallR", (W / 2 + .1, H / 2, 0), (.2, H, D), "Wallpaper", room, 0)
wx, wy, ww, wh = .5, 1.5, 1.25, 1.3  # window
z = D / 2 + .1
for n, c, s in (("a", (-W / 4 + (wx - ww / 2) / 2 - .05, H / 2, z), ((wx - ww / 2) + W / 2 + .2, H, .2)), ("b", ((wx + ww / 2 + W / 2) / 2 + .1, H / 2, z), (W / 2 - wx - ww / 2 + .2, H, .2)),
                ("c", (wx, (wy - wh / 2) / 2, z), (ww, wy - wh / 2, .2)), ("d", (wx, (H + wy + wh / 2) / 2, z), (ww, H - wy - wh / 2, .2))):
    if n == "a": c = ((-W / 2 - .2 + wx - ww / 2) / 2, H / 2, z)
    if n == "b": c = ((wx + ww / 2 + W / 2 + .2) / 2, H / 2, z)
    box("WallF" + n, c, s, "Wallpaper", room, 0)
dx = 1.25  # door in the back wall
zb = -D / 2 - .1
box("WallBa", ((-W / 2 - .2 + dx - .42) / 2, H / 2, zb), (dx - .42 + W / 2 + .2, H, .2), "Wallpaper", room, 0); box("WallBb", ((dx + .42 + W / 2 + .2) / 2, H / 2, zb), (W / 2 + .2 - dx - .42, H, .2), "Wallpaper", room, 0)
box("WallBc", (dx, (2.02 + H) / 2, zb), (.84, H - 2.02, .2), "Wallpaper", room, 0)
for x in (-1, 1): box("Skirt", (x * (W / 2 - .012), .07, 0), (.024, .14, D), "Timber", room)
box("Skirt", (0, .07, D / 2 - .012), (W, .14, .024), "Timber", room); box("Rail", (-W / 2 + .012, 1.75, 0), (.02, .05, D), "Timber", room)
# window: frame, sash bars, sill, curtains
f = D / 2 + .06
for x in (-1, 1): box("Jamb", (wx + x * (ww / 2 - .03), wy, f), (.06, wh, .08), "Timber", room)
for y in (-1, 1): box("Head" if False else "Sash", (wx, wy + y * (wh / 2 - .03), f), (ww, .06, .08), "Timber", room)
box("Bar", (wx, wy, f), (.03, wh, .035), "Timber", room, .003); box("Bar", (wx, wy + .1, f), (ww, .045, .05), "Timber", room, .003); box("Bar", (wx, wy - .3, f), (ww, .022, .03), "Timber", room, .003)
box("Sill", (wx, wy - wh / 2 - .015, D / 2 - .05), (ww + .18, .035, .2), "Timber", room)
for s in (-1, 1):
    bm = bmesh.new(); n = 46; top = []
    for j in range(15):
        y = 2.28 - j / 14 * 1.5; top.append([bm.verts.new(u((wx + s * (ww / 2 + .16) + (i / n - .5) * (.3 + .06 * j / 14), y, D / 2 - .07 + .028 * math.sin(i * 1.05 + s) * (.6 + .4 * j / 14) + .01 * noise.noise(Vector((i * .3, j * .5, s)))))) for i in range(n + 1)])
    for a, b in zip(top, top[1:]):
        for i in range(n): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0, .006, 0), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish("Curtain", bm, "Wool", (0, 0, 0), room, smooth=80)
tube("Pole", [(wx - ww / 2 - .4, 2.3, D / 2 - .07), (wx + ww / 2 + .4, 2.3, D / 2 - .07)], .014, "Brass", parent=room)
# door, panelled, closed
box("Leaf", (dx, 1, zb + .06), (.82, 2, .045), "Timber", room)
for y, h in ((.5, .7), (1.45, .9)):
    for x in (-.19, .19): box("Panel", (dx + x, y, zb + .088), (.27, h, .016), "Timber", room, .007)
lathe("Knob", [(0, .055), (.022, .05), (.03, .035), (.022, .02), (.01, .012), (.01, 0), (.03, 0)], "Brass", (dx - .34, 1, zb + .085), room, axis="z")

# ---- bed along the left wall, turned down and not slept in
bx, bz = -W / 2 + .5, .35
for zz in (bz - 1, bz + 1):
    hh = .95 if zz > bz else .7
    for x in (-.43, .43): lathe("Post_", [(.018, 0), (.018, hh), (.03, hh + .01), (.034, hh + .035), (.02, hh + .06), (0, hh + .065)], "Iron", (bx + x, 0, zz), room, 12)
    for y in (.45, hh - .04): tube("Rod", [(bx - .43, y, zz), (bx + .43, y, zz)], .01, "Iron", parent=room)
    for k in range(5): tube("Rod", [(bx - .3 + k * .15, .45, zz), (bx - .3 + k * .15, hh - .04, zz)], .006, "Iron", parent=room, sides=6)
box("Mattress", (bx, .42, bz), (.86, .2, 1.94), "Linen", room, .05, smooth=50)
quilt = lambda x, zz: .02 * noise.noise(Vector((x * 3, zz * 2.2, 0))) + .008 * noise.noise(Vector((x * 11, zz * 9, 3))) - max(0, abs(x) - .4) ** 1.0 * 1.9
cloth("Blanket", (1.02, 1.45), "Wool", (bx, .555, bz - .22), room, quilt, 44)
cloth("Turndown", (1.0, .3), "Linen", (bx, .585, bz + .47), room, lambda x, zz: quilt(x, zz) + .012 * math.cos(zz * 9), 40)
loft("Pillow", [(0, 0, 0, .27, .14), (0, .03, 0, .33, .19), (0, .07, 0, .33, .19), (0, .105, 0, .26, .13), (0, .115, 0, .12, .06)], "Linen", (bx, .53, bz + .74), room, 28, wobble=.06, power=3.2)

# ---- table under the window
tx, tz, th = .18, 1.16, .76
box("Top", (tx, th - .015, tz), (1.3, .03, .66), "Timber", room, .006)
box("Apron", (tx, th - .09, tz), (1.16, .11, .52), "Timber", room)
box("Drawer", (tx, th - .09, tz - .265), (.42, .085, .012), "Timber", room, .003); lathe("Pull", [(0, -.022), (.014, -.018), (.014, -.01), (.006, 0)], "Brass", (tx, th - .09, tz - .272), room, 12, axis="z")
for x in (-1, 1):
    for q in (-1, 1): loft("Leg", [(0, 0, 0, .017, .017), (0, th - .03, 0, .027, .027)], "Timber", (tx + x * .56, 0, tz + q * .24), room, 4, smooth=20)
# four letters, square in the light; one node, because the carrier packs them
pack = empty("Letters", (tx, th, tz), room)
for i, (x, zz, r) in enumerate(((-.17, -.01, -7), (-.05, .02, 3), (.08, -.015, -2), (.2, .015, 6))):
    e = empty(f"Letter{i + 1}", (tx + x, th + .002 + i * .0028, tz + zz - .03), pack)
    box("Env", (tx + x, th + .003 + i * .0028, tz + zz - .03), (.114, .0026, .162), "Paper", e, 0, turn=r + 90)
    box("Stamp", (tx + x + .056 * math.cos(math.radians(r)), th + .0048 + i * .0028, tz + zz - .03 + .036), (.02, .0006, .024), "Wax", e, 0, turn=r)
    for k in range(3): box("Hand", (tx + x - .01 + .006 * k, th + .0046 + i * .0028, tz + zz - .035 - k * .014), (.07 - .014 * k, .0004, .0022), "Ink", e, 0, turn=r + 1.5)
# the broken pencil, in two pieces, with splinters
def pencil(name, at, turn, long, tip):
    e = empty(name, at, room); d = Vector((math.cos(math.radians(turn)), 0, -math.sin(math.radians(turn))))
    q = lambda t: (d.x * t, 0, d.z * t)
    tube("Wood", [q(0), q(long)], .0036, "Wax", at, e, 6, smooth=20)
    if tip: tube("Cone", [q(0), q(-.014)], [.0036, .0011], "Paper", at, e, 6, smooth=20); tube("Lead", [q(-.013), q(-.019)], [.0011, .0002], "Graphite", at, e, 6)
    else: tube("Butt", [q(long), q(long + .011)], .0038, "Brass", at, e, 8)
    for k in range(4): tube("Splinter", [q(long if tip else 0), tuple(a + b for a, b in zip(q((long + .006 + k * .002) if tip else -.006 - k * .002), (0, .0025 * math.sin(k * 2), .0022 * math.cos(k * 2))))], [.0012, .0001], "Paper", at, e, 4)
pencil("PencilA", (tx - .02, th + .004, tz - .2), 24, .075, True); pencil("PencilB", (tx + .075, th + .004, tz - .225), -10, .07, False)
# a sheet with a line that stops
box("Sheet", (tx - .33, th + .0015, tz - .06), (.2, .001, .27), "Paper", room, 0, turn=-14)
for k in range(5): box("Line", (tx - .34 + .012 * k, th + .0024, tz + .02 - k * .017), (.13 if k < 4 else .045, .0004, .0016), "Ink", room, 0, turn=-14)
# a carbide lamp, not lit
lathe("Lamp", [(.045, 0), (.047, .008), (.045, .05), (.034, .056), (.036, .06), (.036, .1), (.022, .112), (.012, .118), (.012, .13)], "Brass", (tx + .5, th, tz + .16), room)
lathe("Reflector", [(.006, .0), (.03, -.008), (.052, -.024), (.055, -.026), (.05, -.022), (.02, -.004)], "Brass", (tx + .5, th + .085, tz + .122), room, axis="z")

# ---- chair with the satchel on it
ch = empty("Chair", (-.12, 0, .42), room); sy = .45; cx, cz = -.12, .42
seat = box("Seat", (cx, sy, cz), (.42, .035, .4), "Timber", ch, .012)
# its back is to the table: pulled out and turned round, to be packed from
for x in (-.18, .18):
    tube("LegF", [(cx + x, 0, cz - .19), (cx + x * .95, sy, cz - .16)], [.013, .018], "Timber", parent=ch)
    tube("LegB", [(cx + x, 0, cz + .2), (cx + x * .97, sy, cz + .17), (cx + x, .95, cz + .25)], [.014, .018, .013], "Timber", parent=ch)
for y in (.62, .76, .89): box("Slat", (cx, y, cz + .19 + (y - .45) * .11), (.35, .055, .014), "Timber", ch, .004)
for x in (-.18, .18): tube("Stretch", [(cx + x, .2, cz - .17), (cx + x, .2, cz + .19)], .008, "Timber", parent=ch)
sx, sz, s0 = cx, cz - .02, sy + .018
bag = empty("Satchel", (sx, s0, sz), room)
wall = lambda y, g=0: [(0, y, 0, .165 - g, .062 - g)]
loft("Bag", [(0, 0, 0, .155, .05), (0, .02, 0, .165, .062), (0, .16, 0, .162, .06), (0, .225, 0, .16, .055), (0, .222, 0, .153, .048), (0, .03, 0, .15, .045)], "Leather", (sx, s0, sz), bag, 32, caps=True, wobble=.03, power=5)
post = empty("Post", (sx, s0, sz), room)
for i in range(4): box("Env2", (sx + (i - 1.5) * .006, s0 + .15 + i * .006, sz - .025 + i * .016), (.15, .11, .003), "Paper", post, 0, tilt=((i - 1.5) * 3, (i - 1.5) * 2.5)); 
flap = empty("Flap", (sx, s0 + .228, sz + .052), room)  # hinged along the back edge
bm = bmesh.new(); pts = [(0, 0), (.004, -.03), (.006, -.07), (.002, -.112), (-.03, -.122), (-.08, -.126), (-.13, -.126)]; rows = []
for h, zz in pts: rows.append([bm.verts.new(u(((i / 14 - .5) * (.335 - (.02 if h < -.1 else 0) * abs(i / 7 - 1) ** 6), h, zz + (.022 * (abs(i / 7 - 1) ** 5) if h < -.1 else 0)))) for i in range(15)])
for a, b in zip(rows, rows[1:]):
    for i in range(14): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0, 0, .004), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
finish("FlapSkin", bm, "Leather", (sx, s0 + .228, sz + .052), flap, smooth=70)
for x in (-.09, .09):
    box("Strap", (sx + x, s0 + .12, sz - .077), (.022, .1, .005), "Leather", flap, .001); box("Buckle", (sx + x, s0 + .105, sz - .081), (.032, .026, .004), "Brass", flap, .002)
box("Badge", (sx, s0 + .17, sz - .08), (.05, .034, .003), "Brass", flap, .008)
tube("Sling", [(sx - .16, s0 + .2, sz), (sx - .22, s0 + .14, sz + .01), (sx - .215, s0 - .1, sz + .05), (sx - .19, s0 - .3, sz + .07), (sx - .1, s0 - .38, sz + .1), (sx + .1, s0 - .36, sz + .12), (sx + .2, s0 - .2, sz + .1), (sx + .215, s0 + .1, sz + .03), (sx + .16, s0 + .2, sz)], .008, "Leather", parent=room)

# ---- the telephone on the right wall, with the receiver off its hook
px, py, pz = W / 2, 1.42, .62
tel = empty("Telephone", (px, py, pz), room)
box("Back", (px - .012, py, pz), (.024, .36, .24), "Timber", tel, .006)
box("Case", (px - .07, py - .02, pz), (.1, .22, .18), "Bakelite", tel, .014, smooth=40)
lathe("Dial", [(.05, 0), (.052, -.006), (.045, -.012), (.02, -.014), (.018, -.02), (0, -.021)], "Brass", (px - .12, py - .03, pz), tel, axis="x")
for k in range(10):
    a = math.radians(40 + k * 28); lathe("Hole", [(.0062, 0), (.0062, -.0022), (0, -.0022)], "Ink", (px - .1318, py - .03 + .034 * math.cos(a), pz + .034 * math.sin(a)), tel, 10, axis="x")
for q in (-1, 1): lathe("Bell", [(.004, .02), (.02, .018), (.034, .006), (.037, -.004), (.034, -.004)], "Brass", (px - .07, py + .125, pz + q * .042), tel)
tube("Hammer", [(px - .07, py + .09, pz), (px - .07, py + .135, pz)], [.002, .003], "Iron", parent=tel)
tube("Hook", [(px - .07, py + .02, pz + .09), (px - .07, py + .02, pz + .13), (px - .07, py + .045, pz + .15)], .006, "Brass", parent=tel)
rec = empty("Receiver", (px - .07, py - .1, pz + .02), room)  # swings from here
cy = .46; top = (px - .07, py - .1, pz + .02)
coil = [(.012 * math.cos(t * .9), -t / 260 * cy, .012 * math.sin(t * .9)) for t in range(0, 261)]
tube("Cord", coil, .0028, "Ink", top, rec, 5)
y0 = -cy
tube("Grip", [(0, y0 - .02, 0), (.012, y0 - .06, 0), (.016, y0 - .11, 0), (.012, y0 - .16, 0), (0, y0 - .2, 0)], [.014, .013, .0125, .013, .014], "Bakelite", top, rec, 14)
lathe("Ear", [(0, .012), (.02, .014), (.03, .006), (.032, -.012), (.027, -.026), (0, -.022)], "Bakelite", (top[0] - .008, top[1] + y0 - .205, top[2]), rec, axis="x")
lathe("Mouth", [(0, .012), (.018, .014), (.028, .006), (.03, -.014), (.022, -.034), (.018, -.032), (0, -.02)], "Bakelite", (top[0] - .008, top[1] + y0 - .014, top[2]), rec, axis="x")
for k in range(7):
    a = k * math.pi / 3; r = 0 if k == 6 else .012; lathe("Hole", [(.0026, 0), (.0026, -.001), (0, -.001)], "Iron", (top[0] - .033, top[1] + y0 - .205 + r * math.cos(a), top[2] + r * math.sin(a)), rec, 8, axis="x")

# ---- the carrier, from behind: a shape in a cap and a long coat
ax, az = -.62, 1.18
man = empty("Carrier", (ax, 0, az), room)
coat = [(0, .28, 0, .235, .175), (0, .5, 0, .225, .165), (0, .8, 0, .2, .145), (0, 1.02, 0, .178, .128), (0, 1.14, 0, .186, .132), (0, 1.3, 0, .21, .135), (0, 1.4, -.005, .215, .125), (0, 1.455, -.01, .165, .1), (0, 1.49, -.005, .085, .072), (0, 1.5, 0, .07, .062)]
loft("CoatBody", coat, "Coat", (ax, 0, az), man, 40, wobble=.09, seed=4, power=2.4)
loft("Collar", [(0, 1.45, 0, .1, .085), (0, 1.5, .005, .088, .08), (0, 1.55, -.004, .092, .086), (0, 1.555, -.004, .082, .076), (0, 1.47, 0, .07, .06)], "Coat", (ax, 0, az), man, 28, wobble=.05)
for s in (-1, 1):
    tube("Arm", [(s * .12, 1.405, -.005), (s * .175, 1.388, -.003), (s * .212, 1.33, 0), (s * .232, 1.2, .0), (s * .25, 1.06, .01), (s * .252, .92, .05), (s * .243, .8, .1)], [.045, .056, .06, .056, .052, .05, .049], "Coat", (ax, 0, az), man, 16)
    loft("Hand_", [(s * .243, .8, .11, .026, .036), (s * .24, .74, .125, .03, .042), (s * .232, .68, .135, .024, .036), (s * .222, .63, .135, .014, .024)], "Skin", (ax, 0, az), man, 12)
    loft("Leg_", [(s * .09, .07, 0, .052, .058), (s * .09, .3, 0, .066, .072), (s * .085, .6, 0, .075, .08)], "Wool", (ax, 0, az), man, 16, wobble=.05, seed=s)
    loft("Boot", [(s * .095, 0, .035, .046, .13), (s * .095, .035, .035, .048, .13), (s * .095, .075, .01, .045, .09), (s * .092, .14, -.02, .047, .055)], "Leather", (ax, 0, az), man, 16, power=2.6)
box("Belt", (ax, 1.03, az), (.36, .03, .25), "Leather", man, .014)
head = empty("Head", (ax, 1.55, az), man)
loft("Skull", [(0, -.06, -.005, .056, .06), (0, 0, -.005, .058, .064), (0, .05, .012, .066, .084), (0, .1, .012, .076, .096), (0, .16, .002, .078, .098), (0, .21, -.004, .062, .08), (0, .235, -.004, .03, .04)], "Skin", (ax, 1.55, az), head, 24)
loft("Hair", [(0, .045, -.022, .062, .068), (0, .1, -.014, .08, .088), (0, .15, -.008, .082, .094), (0, .17, -.006, .08, .094)], "Ink", (ax, 1.55, az), head, 24, wobble=.06)
for s in (-1, 1): loft("Ear_", [(s * .078, .07, -.004, .006, .012), (s * .084, .1, -.008, .008, .019), (s * .083, .13, -.008, .006, .016)], "Skin", (ax, 1.55, az), head, 10)
loft("Cap", [(0, .15, 0, .088, .104), (0, .185, 0, .09, .106), (0, .19, .0, .092, .108), (0, .215, .004, .122, .136), (0, .235, .0, .124, .138), (0, .252, -.006, .1, .11), (0, .258, -.008, .04, .05)], "Coat", (ax, 1.55, az), head, 32, wobble=.02)
loft("Peak", [(0, .158, .09, .075, .052), (0, .166, .088, .076, .053)], "Bakelite", (ax, 1.55, az), head, 24)

out = ROOT / "Assets/_Project/Resources/Cutscenes/CS00_Room.fbx"; out.parent.mkdir(parents=True, exist_ok=True)
# static parts become one mesh; anything the timeline moves stays its own object
MOVING = ("Receiver", "Head", "Post", "Flap", "Letters")
def merge(name, objs, at):
    """No parents in the file: Blender's exporter turns nested parts 90 degrees when it changes axes."""
    for o in objs: m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    return join(name, [finish(name + "_", bmesh.new(), "Timber", at, None, uv=0)] + objs)
parts = {n: [o for o in bpy.data.objects[n].children_recursive if o.type == "MESH"] for n in MOVING}
taken = {o.name for l in parts.values() for o in l}
parts["Carrier"] = [o for o in man.children_recursive if o.type == "MESH" and o.name not in taken]; taken |= {o.name for o in parts["Carrier"]}
parts["Shell"] = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in taken]
at = {n: (0, 0, 0) for n in parts}
for n in MOVING + ("Carrier",): t = bpy.data.objects[n].matrix_world.translation; at[n] = (-t.x, t.z, -t.y)
for n in at:
    if n in bpy.data.objects: bpy.data.objects[n].name = n + "_pivot"
for n, objs in parts.items(): merge(n, objs, at[n])
for o in list(bpy.data.objects):
    if o.type == "EMPTY": bpy.data.objects.remove(o)
export(out)

times = [float(a) for a in sys.argv[1:] if a[0].isdigit()]
if "--panels" in sys.argv or "--test" in sys.argv or times:
    cut = json.loads((ROOT / "Assets/_Project/Resources/Cutscenes/cs00.json").read_text()); test = "--test" in sys.argv
    moon = [math.sin(math.radians(25)) * math.cos(math.radians(38)), math.sin(math.radians(38)), math.cos(math.radians(25)) * math.cos(math.radians(38))]
    at = lambda keys, t: next((a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]) for a, b in zip(keys, keys[1:]) if a[0] <= t <= b[0]), keys[0][1] if t < keys[0][0] else keys[-1][1])
    rest = {m["node"]: bpy.data.objects[m["node"]].location.copy() for m in cut["moves"]}
    for s, t in [(s, s["start"] + .72 * (s["end"] - s["start"])) for s in cut["shots"]] if not times else [(next(s for s in cut["shots"] if t < s["end"]), t) for t in times]:
        k = (t - s["start"]) / (s["end"] - s["start"])
        for m in cut["moves"]:
            o, v = bpy.data.objects[m["node"]], at(list(zip(m["times"], m["values"])), t)
            if m["what"] == "up": o.location = rest[m["node"]] + Vector((0, 0, v))
            elif m["what"] == "yaw": o.rotation_euler = (0, 0, math.radians(-v))
            elif m["what"] == "pitch": o.rotation_euler = (math.radians(v), 0, 0)   # Unity's +x turn, seen from Blender's flipped x
            elif m["what"] == "roll": o.rotation_euler = (0, math.radians(v), 0)
        mix = lambda a, b: [x + (y - x) * k for x, y in zip(a, b)]
        view(pathlib.Path(f"/tmp/cs00_at_{t:.1f}.jpg") if times else ROOT / f"cinematics/panels/cs00_{s['shot']}.jpg", mix(s["from"], s["to"]), mix(s["lookFrom"], s["lookTo"]), s["fovFrom"] + (s["fovTo"] - s["fovFrom"]) * k, (640, 268) if False else (640, 360),
             s["dutchFrom"] + (s["dutchTo"] - s["dutchFrom"]) * k, 24 if test or times else 160, [dict(type="SUN", dir=[-c for c in moon], power=3.2, colour=(.62, .74, 1))]
             + [dict(type="POINT", at=l["at"], power=l["power"] if s["shot"] in l["shots"] else 0, colour=l["colour"], size=l["size"]) for l in cut["lights"]], (.03, .045, .10), .6)

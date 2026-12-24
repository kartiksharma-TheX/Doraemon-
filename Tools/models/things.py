"""Things that turn up in more than one scene."""
from kit import *


def satchel(sx, s0, sz, parent=None):
    """The carrier's bag with four letters in it, standing on s0. Moving parts: Post (the letters) and Flap."""
    bag = empty("Satchel", (sx, s0, sz), parent)
    wall = lambda y, g=0: [(0, y, 0, .165 - g, .062 - g)]
    loft("Bag", [(0, 0, 0, .155, .05), (0, .02, 0, .165, .062), (0, .16, 0, .162, .06), (0, .225, 0, .16, .055), (0, .222, 0, .153, .048), (0, .03, 0, .15, .045)], "Leather", (sx, s0, sz), bag, 32, caps=True, wobble=.03, power=5)
    post = empty("Post", (sx, s0, sz), parent)
    for i in range(4): box("Env2", (sx + (i - 1.5) * .006, s0 + .15 + i * .006, sz - .025 + i * .016), (.15, .11, .003), "Paper", post, 0, tilt=((i - 1.5) * 3, (i - 1.5) * 2.5)); 
    flap = empty("Flap", (sx, s0 + .228, sz + .052), parent)  # hinged along the back edge
    bm = bmesh.new(); pts = [(0, 0), (.004, -.03), (.006, -.07), (.002, -.112), (-.03, -.122), (-.08, -.126), (-.13, -.126)]; rows = []
    for h, zz in pts: rows.append([bm.verts.new(u(((i / 14 - .5) * (.335 - (.02 if h < -.1 else 0) * abs(i / 7 - 1) ** 6), h, zz + (.022 * (abs(i / 7 - 1) ** 5) if h < -.1 else 0)))) for i in range(15)])
    for a, b in zip(rows, rows[1:]):
        for i in range(14): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0, 0, .004), verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish("FlapSkin", bm, "Leather", (sx, s0 + .228, sz + .052), flap, smooth=70)
    for x in (-.09, .09):
        box("Strap", (sx + x, s0 + .12, sz - .077), (.022, .1, .005), "Leather", flap, .001); box("Buckle", (sx + x, s0 + .105, sz - .081), (.032, .026, .004), "Brass", flap, .002)
    box("Badge", (sx, s0 + .17, sz - .08), (.05, .034, .003), "Brass", flap, .008)
    tube("Sling", [(sx - .16, s0 + .2, sz), (sx - .22, s0 + .14, sz + .01), (sx - .215, s0 - .1, sz + .05), (sx - .19, s0 - .3, sz + .07), (sx - .1, s0 - .38, sz + .1), (sx + .1, s0 - .36, sz + .12), (sx + .2, s0 - .2, sz + .1), (sx + .215, s0 + .1, sz + .03), (sx + .16, s0 + .2, sz)], .008, "Leather", parent=parent)


def telephone(px, py, pz, parent=None):
    """A wall telephone on a wall to the right, at x = px, with its receiver hanging off the hook. Moving part: Receiver."""
    tel = empty("Telephone", (px, py, pz), parent)
    box("Back", (px - .012, py, pz), (.024, .36, .24), "Timber", tel, .006)
    box("Case", (px - .07, py - .02, pz), (.1, .22, .18), "Bakelite", tel, .014, smooth=40)
    lathe("Dial", [(.05, 0), (.052, -.006), (.045, -.012), (.02, -.014), (.018, -.02), (0, -.021)], "Brass", (px - .12, py - .03, pz), tel, axis="x")
    for k in range(10):
        a = math.radians(40 + k * 28); lathe("Hole", [(.0062, 0), (.0062, -.0022), (0, -.0022)], "Ink", (px - .1318, py - .03 + .034 * math.cos(a), pz + .034 * math.sin(a)), tel, 10, axis="x")
    for q in (-1, 1): lathe("Bell", [(.004, .02), (.02, .018), (.034, .006), (.037, -.004), (.034, -.004)], "Brass", (px - .07, py + .125, pz + q * .042), tel)
    tube("Hammer", [(px - .07, py + .09, pz), (px - .07, py + .135, pz)], [.002, .003], "Iron", parent=tel)
    tube("Hook", [(px - .07, py + .02, pz + .09), (px - .07, py + .02, pz + .13), (px - .07, py + .045, pz + .15)], .006, "Brass", parent=tel)
    rec = empty("Receiver", (px - .07, py - .1, pz + .02), parent)  # swings from here
    cy = .46; top = (px - .07, py - .1, pz + .02)
    coil = [(.012 * math.cos(t * .9), -t / 260 * cy, .012 * math.sin(t * .9)) for t in range(0, 261)]
    tube("Cord", coil, .0028, "Ink", top, rec, 5)
    y0 = -cy
    tube("Grip", [(0, y0 - .02, 0), (.012, y0 - .06, 0), (.016, y0 - .11, 0), (.012, y0 - .16, 0), (0, y0 - .2, 0)], [.014, .013, .0125, .013, .014], "Bakelite", top, rec, 14)
    lathe("Ear", [(0, .012), (.02, .014), (.03, .006), (.032, -.012), (.027, -.026), (0, -.022)], "Bakelite", (top[0] - .008, top[1] + y0 - .205, top[2]), rec, axis="x")
    lathe("Mouth", [(0, .012), (.018, .014), (.028, .006), (.03, -.014), (.022, -.034), (.018, -.032), (0, -.02)], "Bakelite", (top[0] - .008, top[1] + y0 - .014, top[2]), rec, axis="x")
    for k in range(7):
        a = k * math.pi / 3; r = 0 if k == 6 else .012; lathe("Hole", [(.0026, 0), (.0026, -.001), (0, -.001)], "Iron", (top[0] - .033, top[1] + y0 - .205 + r * math.cos(a), top[2] + r * math.sin(a)), rec, 8, axis="x")

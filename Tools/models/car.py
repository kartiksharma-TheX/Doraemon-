"""The funicular car for CS-01, the tunnel it leaves, and the town that arrives in the wrong order: lights, then ground, then houses.
Writes Assets/_Project/Resources/Cutscenes/CS01_Car.fbx. Run with Blender's Python: python Tools/models/car.py [--panels | seconds ...]
The car runs towards +z and downhill. It stands still; the world goes by."""
import math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kit import *
from things import *
from scene import build, storyboard

COLOURS.update({"Boards": (.10, .06, .035, .55), "Timber": (.12, .07, .04, .5), "Trim": (.42, .40, .35, .5), "Leather": (.16, .075, .035, .45), "Brass": (.55, .38, .13, .3), "Iron": (.03, .03, .032, .4),
                "Bakelite": (.012, .011, .012, .22), "Ink": (.03, .03, .05, .6), "Paper": (.72, .66, .52, .85), "Chalk": (.8, .8, .76, .9), "Petal": (.85, .45, .55, .6), "Brick": (.18, .08, .06, .9),
                "Stone": (.14, .13, .12, .9), "Slate": (.07, .08, .10, .8), "Graphite": (.04, .04, .045, .95), "Ash": (.2, .19, .17, .9), "Tablet": (.03, .03, .035, .6), "Plaster": (.40, .37, .31, .95), "Water": (.01, .02, .03, .05), "Window": (.9, .5, .15, .4), "Lamplight": (1, .7, .35, .4), "Coat": (.022, .024, .035, .95)})
W, L, H = 2.2, 5.0, 2.25
rng = random.Random(1961)
reset()
car = empty("Car")

# ---- floor, roof
for i in range(11): box(f"Board{i}", (-W / 2 + .1 + i * .2, -.02, 0), (.193, .04, L), "Boards", car, .003)
box("Under", (0, -.14, 0), (W + .1, .2, L + .1), "Iron", car, 0)
box("Roof", (0, H + .06, 0), (W + .2, .1, L + .3), "Timber", car, 0)
for i in range(16): box("RoofSlat", (0, H - .005, -L / 2 + .17 + i * .31), (W, .02, .29), "Trim", car, .004)
for x in (-1, 1): box("Cornice", (x * (W / 2 - .05), H - .05, 0), (.07, .08, L), "Timber", car, .012)

# ---- sides: panelling below, open windows between posts above; a solid corner by the telephone
T = .07
for s in (-1, 1):
    x = s * (W / 2 + T / 2)
    box("Side", (x, .43, 0), (T, .86, L + T * 2), "Timber", car, 0); box("SideTop", (x, 2.03, 0), (T, .46, L + T * 2), "Timber", car, 0)
    box("Sill", (s * (W / 2 - .01), .87, 0), (.12, .035, L), "Timber", car, .008); box("Lintel", (s * (W / 2 - .005), 1.79, 0), (.05, .035, L), "Timber", car, .006)
    for z in (-2.44, -1.23, 0, 1.23, 2.44): box("Post_", (x, 1.33, z), (T + .02, .96, .13), "Timber", car, .008)
    for i in range(24): box("Reed", (s * (W / 2 - .008), .43, -L / 2 + .1 + i * .209), (.016, .8, .198), "Timber", car, .005)
box("Corner", (W / 2 + T / 2, 1.33, 1.84), (T, .96, 1.2), "Timber", car, 0)

# ---- ends. The front has the window the player looks out of, with the stop's name on a roller above it
def end(z, sill, top, half, inner):
    box("EndLow", (0, sill / 2, z), (W + .1, sill, T), "Timber", car, 0)
    for s in (-1, 1): box("EndSide", (s * (half + (W / 2 + .05 - half) / 2), (sill + top) / 2, z), (W / 2 + .05 - half, top - sill, T), "Timber", car, 0)
    f = z + inner * .045
    box("FrameLow", (0, sill + .012, f), (half * 2 + .14, .05, .05), "Timber", car, .01); box("FrameTop", (0, top - .012, f), (half * 2 + .14, .05, .05), "Timber", car, .01)
    for s in (-1, 1): box("FrameSide", (s * (half - .012), (sill + top) / 2, f), (.05, top - sill, .05), "Timber", car, .01)
zf, zb = L / 2 + T / 2, -L / 2 - T / 2
end(zf, .85, 1.66, .76, -1); end(zb, .72, 1.93, .56, 1)
box("EndTop", (0, (1.93 + H) / 2, zb), (W + .1, H - 1.93, T), "Timber", car, 0)
box("Mid", (0, 1.255, zf), (.028, .81, .04), "Timber", car, .006)
yo, ho, wo = 1.96, .11, .74  # the opening for the roller
box("Head1", (0, (1.66 + yo - ho / 2) / 2, zf), (W + .1, yo - ho / 2 - 1.66, T), "Timber", car, 0); box("Head2", (0, (yo + ho / 2 + H) / 2, zf), (W + .1, H - yo - ho / 2, T), "Timber", car, 0)
for s in (-1, 1): box("Head3", (s * (wo / 2 + (W / 2 + .05 - wo / 2) / 2), yo, zf), (W / 2 + .05 - wo / 2, ho, T), "Timber", car, 0)
g = L / 2 - .012
for y in (-1, 1): box("Rim", (0, yo + y * (ho / 2 + .009), g), (wo + .05, .02, .026), "Brass", car, .004)
for s in (-1, 1): box("Rim", (s * (wo / 2 + .012), yo, g), (.02, ho + .03, .026), "Brass", car, .004)
for s in (-1, 1):
    for y in (-1, 1): lathe("Screw", [(.006, 0), (.006, -.003), (0, -.004)], "Iron", (s * (wo / 2 + .012), yo + y * (ho / 2 + .009), g - .013), car, 8, axis="z")
# the roller: two stops whose names have worn away, then an empty one
blind = empty("Blind", (0, yo, zf - .012), car)
box("Cloth", (0, yo - ho, zf - .012), (wo + .06, ho * 3.1, .004), "Bakelite", blind, 0)
for row, letters in ((0, 9), (1, 7)):
    x = -letters * .031
    for k in range(letters):
        w = rng.uniform(.018, .034)
        for _ in range(3):  # what is left of each letter
            a = rng.choice((0, 0, 90, 90, 90, 62)); box("Worn", (x + w / 2 + rng.uniform(-.008, .008), yo - row * ho + rng.uniform(-.014, .016), zf - .0148), (rng.uniform(.014, .04) if a == 90 else w * rng.uniform(.5, 1), .0045, .001), "Trim", blind, 0, tilt=(0, a))
        x += .062
for i in range(5):  # four strokes, then the one that crosses them
    e = empty(f"Stroke{i + 1}", (0, yo, zf - .0155), car)
    if i < 4: box("Chalk_", (-.066 + i * .044 + rng.uniform(-.004, .004), yo + rng.uniform(-.003, .003), zf - .0155), (.0085, .078, .002), "Chalk", e, 0, tilt=(0, rng.uniform(-5, 5)))
    else: box("Chalk_", (0, yo, zf - .0157), (.0085, .205, .002), "Chalk", e, 0, tilt=(0, 66))

# ---- benches, rails, straps, lamp, the brakeman's wheel
def bench(s, z0, z1):
    long, mid = z1 - z0, (z0 + z1) / 2
    for k in range(4): box("Slat", (s * (W / 2 - .12 - k * .1), .455 - .004 * k, mid), (.088, .026, long), "Boards", car, .006)
    for k in range(3): box("Slat", (s * (W / 2 - .05 + .012 * k), .56 + k * .1, mid), (.02, .088, long), "Boards", car, .006)
    for i in range(max(2, round(long / 1.1)) + 1):
        z = z0 + .08 + i * (long - .16) / max(2, round(long / 1.1)); box("Leg_", (s * (W / 2 - .26), .22, z), (.4, .44, .045), "Iron", car, .006)
bench(-1, -2.2, 1.9); bench(1, -2.2, 1.05)
for s in (-1, 1):
    tube("Rail", [(s * .5, 2.06, -2.4), (s * .5, 2.06, 2.4)], .014, "Brass", parent=car, sides=12)
    for z in (-2.1, -.7, .7, 2.1): tube("Hanger", [(s * .5, 2.06, z), (s * .5, H - .01, z)], .009, "Brass", parent=car)
    tube("Pole", [(s * .5, 0, 1.12), (s * .5, 2.06, 1.12)], .016, "Brass", parent=car, sides=12)
straps = empty("Straps", (0, 2.06, 0), car)
for s in (-1, 1):
    for z in (-1.7, -1.2, -.3, .25, 1.6):
        x = s * .5; box("Strap", (x, 1.95, z), (.004, .22, .03), "Leather", straps, 0)
        tube("Grip", [(x, 1.77 + .075 * math.cos(a) + .02, z + .065 * math.sin(a)) for a in [i * math.pi / 8 for i in range(17)]], .0085, "Leather", parent=straps, caps=False)
lathe("Dome", [(.03, 0), (.075, -.02), (.12, -.06), (.125, -.07), (.115, -.065), (.05, -.03)], "Brass", (0, H - .015, -.1), car)
glow = empty("Glow", (0, H - .06, -.1), car)
lathe("Bulb", [(0, -.085), (.03, -.08), (.045, -.05), (.035, -.015), (.02, 0)], "Lamplight", (0, H - .06, -.1), glow, 16)
tube("Column", [(-.78, 0, 2.2), (-.78, .95, 2.2)], .03, "Iron", parent=car, sides=12)
wheel = [(-.78 + .17 * math.cos(a), .97, 2.2 + .17 * math.sin(a)) for a in [i * math.pi / 12 for i in range(25)]]
tube("Wheel", wheel, .014, "Brass", parent=car, caps=False)
for k in range(4): a = k * math.pi / 2 + .4; tube("Spoke", [(-.78, .96, 2.2), (-.78 + .165 * math.cos(a), .97, 2.2 + .165 * math.sin(a))], .008, "Brass", parent=car)

satchel(.8, .47, .3, car)
telephone(W / 2, 1.42, 1.86, car)

# ---- petals, in two clouds that fall straight through the roof
for c in range(2):
    e = empty(f"Petals{c + 1}", (0, 0, 0), car); bm = bmesh.new()
    for i in range(70):
        p = Vector((rng.uniform(-.98, .98), rng.uniform(0, 3), rng.uniform(-2.2, 2.35))); r = Matrix.Rotation(rng.uniform(0, 6.3), 3, "Y") @ Matrix.Rotation(rng.uniform(-1.2, 1.2), 3, "X") @ Matrix.Rotation(rng.uniform(0, 6.3), 3, "Z"); k = rng.uniform(.008, .013)
        out = [(0, -1, 0), (.75, -.1, .12), (.5, .9, .3), (0, .65, .22), (-.5, .9, .3), (-.75, -.1, .12)]
        for flip in (1, -1): bm.faces.new([bm.verts.new(u(p + r @ (Vector(q) * k) + r @ Vector((0, 0, flip * .0002)))) for q in out[::flip]])
    finish("Petal_", bm, "Petal", (0, 0, 0), e)

# ---- the tunnel. Tunnel and Ribs are what goes by for as long as it lasts; LastBore is its last stretch
def arch(z, r, floor=-1.3, n=14): return [(-r, floor, z)] + [(-math.cos(i * math.pi / n) * r, .9 + math.sin(i * math.pi / n) * r, z) for i in range(n + 1)] + [(r, floor, z)]
def bore(name, z0, z1, parent):
    bm = bmesh.new(); steps = round((z1 - z0) / 1.5); rings = [[bm.verts.new(u(p)) for p in arch(z0 + (z1 - z0) * i / steps, 2.0 + .05 * noise.noise(Vector((i * 1.7, 3, 1))))] for i in range(steps + 1)]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)): bm.faces.new((a[i], a[(i + 1) % len(a)], b[(i + 1) % len(a)], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.reverse_faces(bm, faces=bm.faces)  # seen from inside
    finish(name, bm, "Stone", (0, 0, 0), parent, uv=2)
def ribs(z0, count, parent):
    for i in range(count):
        z = z0 + i * 3; pts = arch(z, 1.93); tube("Rib", pts, .11, "Brick", parent=parent, sides=6)
        if i % 2 == 0: box("Lamp_", (-1.74, 1.35, z + 1.4), (.07, .16, .1), "Lamplight", parent, 0); box("Cage", (-1.8, 1.35, z + 1.4), (.1, .22, .16), "Iron", parent, 0)
bore("Bore", -18, 30, empty("Tunnel", (0, 0, 0))); ribs(-24, 20, empty("Ribs", (0, 0, 0)))
plug = [bpy.data.objects["Tunnel"]]; box("Plug", (0, .8, 29.8), (5, 5, .1), "Ink", plug[0], 0); box("Plug", (0, .8, -17.8), (5, 5, .1), "Ink", plug[0], 0)
mouth = empty("LastBore", (0, 0, 0)); bore("Bore", -18, 26, mouth); ribs(-15, 14, mouth); box("Plug", (0, .8, -17.8), (5, 5, .1), "Ink", mouth, 0)

# ---- outside: a viaduct down into a valley
slope = math.tan(math.radians(20))
rail = lambda z: -.95 - slope * (max(z, 2.6) - 2.6) if z > -4 else -.95 + slope * (-4 - z)
FLOOR = -.95 - slope * 60
def land(x, z):
    n = noise.noise(Vector((x / 46, z / 46, 0))) * 3 + noise.noise(Vector((x / 14, z / 14, 5))) * .6
    down = rail(z) - 4 if z < 62 else FLOOR - 3
    side = max(0, abs(x) - 105) * .42 + max(0, z - 330) * .3
    banks = max(0, abs(x) - 7) * (.32 if z < 50 else max(0, .32 - (z - 50) * .02)) * (1 if z < 66 else 0)
    river = 4 * math.exp(-((z - 88 - 9 * math.sin(x / 40)) / 7) ** 2)
    return down + n * min(1, abs(x) / 12 + max(0, z - 60) / 60) * .7 + side + banks - river
ground = empty("Ground", (0, 0, 0)); bm = bmesh.new(); N = 84; g = []
for j in range(N + 1):
    z = -60 + 480 * (j / N) ** 1.35; g.append([bm.verts.new(u(((x := (i / N * 2 - 1) * 210), land(x, z), z))) for i in range(N + 1)])
for j in range(N):
    for i in range(N): bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
if sum(f.normal.z for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
finish("Land", bm, "Graphite", (0, 0, 0), ground, smooth=180, uv=6)
box("River", (0, FLOOR - 5.2, 88), (420, .1, 40), "Water", ground, 0, uv=6)

track = empty("Track", (0, 0, 0))
stops = [-40, -4, 2.6, 62, 110]
for s in (-1, 1): tube("Rail_", [(s * .55, rail(min(z, 62)), z) for z in stops], .05, "Iron", parent=track, sides=6)
for i in range(60): z = -28 + i * 1.5; box("Sleeper", (0, rail(min(z, 62)) - .1, z), (1.9, .12, .26), "Timber", track, 0)
for z in range(10, 60, 10):
    for s in (-1, 1): box("Pier", (s * .9, rail(z) - 3.6, z), (.35, 7, .35), "Timber", track, 0, tilt=(0, s * 6))
    box("Cross", (0, rail(z) - 2, z), (2.4, .2, .2), "Timber", track, 0)

homes, lights = empty("Houses", (0, 0, 0)), empty("Windows", (0, 0, 0)); done = []
def house(x, z, w, d, h, roof, turn=0):
    y = min(land(x + a * w / 2, z + b * d / 2) for a in (-1, 1) for b in (-1, 1)) - .3
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); at = lambda px, py, pz: (x + px * c + pz * s, y + py, z - px * s + pz * c)
    box("Walls", (x, y + h / 2, z), (w, h, d), "Plaster", homes, 0, turn=turn)
    bm = bmesh.new(); e = .5; q = [bm.verts.new(u(at(*p))) for p in ((-w / 2 - e, h - .2, -d / 2 - e), (w / 2 + e, h - .2, -d / 2 - e), (w / 2 + e, h - .2, d / 2 + e), (-w / 2 - e, h - .2, d / 2 + e), (-w / 2 - e, h + roof, 0), (w / 2 + e, h + roof, 0))]
    for f in ((0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)): bm.faces.new([q[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); finish("Roof_", bm, "Slate", (0, 0, 0), homes)
    for side in (-1, 1):  # the sides the car can see
        for px in (-w * .28, 0, w * .28):
            for py in ((1.6, 4.3) if h > 5 else (1.6,)):
                if rng.random() < .62: box("Pane", at(px, py, side * (d / 2 + .03)), (.95, 1.25, .06), "Window", lights, 0, turn=turn)
for row in range(6):
    z = 108 + row * 27
    for i in range(-5, 6):
        x = i * 18 + rng.uniform(-3, 3) + (9 if row % 2 else 0)
        if abs(x) > 98 or rng.random() < .14 or (row == 2 and abs(x) < 20): continue
        house(x, z + rng.uniform(-3, 3), rng.uniform(8.5, 11.5), rng.uniform(7.5, 9), rng.uniform(4.6, 7.6), rng.uniform(2.6, 3.8), rng.choice((0, 0, 90)) + rng.uniform(-6, 6))
    for i in range(-6, 7): x = i * 16; lathe("Street", [(0, -.3), (.26, 0), (0, .3)], "Lamplight", (x, land(x, z + 11) + 4.4, z + 11), lights, 6)
box("Tower", (0, land(0, 166) + 9, 166), (6.5, 20, 6.5), "Stone", homes, 0); loft("Spire", [(0, 19, 0, 4, 4), (0, 26, 0, .1, .1)], "Slate", (0, land(0, 166), 166), homes, 4, smooth=None)
lathe("Clock", [(1.5, 0), (1.5, -.1), (0, -.1)], "Window", (0, land(0, 166) + 15.5, 162.7), lights, 20, axis="z")

build("CS01_Car", ("Receiver", "Post", "Flap", "Straps", "Glow", "Blind", "Stroke1", "Stroke2", "Stroke3", "Stroke4", "Stroke5", "Petals1", "Petals2", "Tunnel", "Ribs", "LastBore", "Track", "Ground", "Houses", "Windows"))
storyboard("cs01", sys.argv[1:])

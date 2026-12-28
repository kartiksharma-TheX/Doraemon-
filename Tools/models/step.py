"""CS-01 The Step: the locked handheld-Door / wrong-order-house scene.
Run with Blender's Python: python Tools/models/step.py [--panels]
The scene uses the canonical handheld-Door and impossible-house set.
"""
import math, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kit import *
from scene import build, storyboard

ROOT = pathlib.Path(__file__).resolve().parents[2]
COLOURS.update({
    "Boards": (.10, .06, .035, .55), "Wallpaper": (.30, .33, .30, .9),
    "Timber": (.12, .07, .04, .5), "Plaster": (.45, .43, .40, .95),
    "Linen": (.62, .60, .55, .95), "Wool": (.13, .15, .19, 1),
    "Paper": (.72, .66, .52, .85), "Ink": (.03, .03, .05, .6),
    "Leather": (.16, .075, .035, .45), "Brass": (.55, .38, .13, .3),
    "Iron": (.03, .03, .032, .4), "Bakelite": (.012, .011, .012, .22),
    "Coat": (.022, .024, .035, .95), "Skin": (.45, .27, .19, .6),
    "Graphite": (.05, .05, .05, .3), "Glass": (.6, .7, .8, .05),
    "Chalk": (.8, .8, .76, .9), "Petal": (.85, .45, .55, .6),
    "Window": (.35, .48, .75, .3), "Lamplight": (1, .7, .35, .4),
})
reset()
rng = random.Random(4733)
W, D, H = 5.4, 4.4, 2.7

# The same domestic shell is used for the room, the impossible house and the hall.
box("Floor", (0, -.08, 0), (W, .16, D), "Boards")
box("Ceiling", (0, H+.08, 0), (W+.2, .16, D+.2), "Plaster")
for name, c, s in [
    ("WallL", (-W/2-.1, H/2, 0), (.2, H, D)),
    ("WallR", (W/2+.1, H/2, 0), (.2, H, D)),
    ("WallF_L", (-1.65, H/2, D/2+.1), (2.1, H, .2)),
    ("WallF_R", (1.65, H/2, D/2+.1), (2.1, H, .2)),
    ("WallF_Low", (0, .55, D/2+.1), (1.2, 1.1, .2)),
    ("WallF_High", (0, 2.3, D/2+.1), (1.2, .8, .2)),
    ("WallB_L", (-1.35, H/2, -D/2-.1), (2.7, H, .2)),
    ("WallB_R", (2.15, H/2, -D/2-.1), (1.7, H, .2)),
    ("WallB_High", (1.5, 2.35, -D/2-.1), (1.2, .7, .2)),
]: box(name, c, s, "Wallpaper")
box("WindowGlass", (0, 1.55, D/2-.01), (1.15, 1.2, .025), "Glass")
for x in (-.62, .62): box("WindowJamb", (x, 1.55, D/2+.02), (.07, 1.35, .09), "Timber")
for y in (.9, 2.2): box("WindowSash", (0, y, D/2+.02), (1.3, .07, .09), "Timber")
box("WindowBar", (0, 1.55, D/2+.02), (.045, 1.25, .06), "Timber")
# Paper-thin interior partitions and a dark hall behind the doorway.  Keep the
# hall out of Shell so the impossible-house reveal can hide the domestic room
# without also hiding the later hallway shots.
hall = empty("Hall", (0, 0, 0))
box("ThinWallA", (-.85, 1.25, -1.15), (.035, 2.5, 2.0), "Wallpaper", hall)
box("ThinWallB", (.85, 1.25, -1.15), (.035, 2.5, 2.0), "Wallpaper", hall)
box("HallFloor", (0, -.03, -1.65), (1.55, .06, 1.2), "Boards", hall)
box("HallCeiling", (0, 2.45, -1.65), (1.55, .08, 1.2), "Plaster", hall)
# Table and the hand-held Door keyboard.
box("TableTop", (.25, .76, .75), (1.5, .08, .85), "Timber", bevel=.008)
for x in (-.35, .85):
    for z in (.4, 1.1): box("TableLeg", (x, .38, z), (.07, .76, .07), "Timber")
keyboard = empty("Keyboard", (.25, .82, .75))
box("KeyboardBase", (.25, .82, .75), (.72, .055, .32), "Bakelite", keyboard, .008)
for row in range(3):
    for col in range(8):
        key = "Chalk" if (row, col) in {(0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7)} else "Trim"
        box("Key", (-.03+col*.08, .855, .67+row*.085), (.058, .018, .055), key, keyboard, .003)
# The handheld Door itself, with a pixel-bleed screen made from small emissive squares.
door = empty("Door", (1.5, 0, -2.0))
box("DoorLeaf", (1.5, 1.05, -2.0), (1.0, 2.1, .09), "Timber", door, .008)
box("DoorInset", (1.5, 1.1, -1.94), (.72, 1.55, .025), "Bakelite", door, .008)
box("DoorScreen", (1.5, 1.2, -1.91), (.48, .72, .012), "Window", door, .004)
for i in range(18):
    x = 1.28 + (i % 6) * .075; y = .95 + (i // 6) * .17
    box("Pixel", (x, y, -1.89), (.045, .055, .008), "Chalk" if i % 3 else "Petal", door, .001)
# Wrong-order world layers. Their offsets are animated by cs01.json.
sky = empty("Sky", (0, 0, 0))
box("SkyPlane", (0, 2.55, 0), (5.0, .03, 4.0), "Window", sky, 0)
ground = empty("Ground", (0, 0, 0))
box("GroundPlane", (0, -.02, 0), (12, .04, 12), "Boards", ground, 0)
house = empty("House", (0, 0, 0))
for x in (-2.6, 2.6): box("HouseWall", (x, 1.35, 0), (.08, 2.7, 4.4), "Plaster", house, 0)
box("HouseBack", (0, 1.35, -2.2), (5.2, 2.7, .08), "Plaster", house, 0)
# Petals fall through the closed ceiling.
petals = empty("Petals", (0, 0, 0))
bm = bmesh.new()
for i in range(90):
    p = Vector((rng.uniform(-2.2, 2.2), rng.uniform(.2, 2.6), rng.uniform(-1.8, 1.8)))
    r = Matrix.Rotation(rng.uniform(0, 6.3), 3, "Y") @ Matrix.Rotation(rng.uniform(-1.2, 1.2), 3, "X")
    k = rng.uniform(.012, .025)
    shape = [(0, -1, 0), (.75, -.1, .12), (.5, .9, .3), (0, .65, .22), (-.5, .9, .3), (-.75, -.1, .12)]
    for flip in (1, -1): bm.faces.new([bm.verts.new(u(p + r @ (Vector(q)*k) + r @ Vector((0, 0, flip*.0002)))) for q in shape[::flip]])
finish("Petal_", bm, "Petal", (0, 0, 0), petals)

# Original human figures, with no franchise character design.
def human(name, at, coat="Coat", skin="Skin", scale=1.0):
    root = empty(name, at)
    x, y, z = at
    loft(name+"_Body", [(0, .18*scale, 0, .16*scale, .11*scale), (0, .55*scale, 0, .19*scale, .13*scale), (0, 1.0*scale, 0, .17*scale, .12*scale), (0, 1.28*scale, 0, .20*scale, .13*scale)], coat, at, root, 24, wobble=.025)
    # tube points are relative to `at`; passing world coordinates here doubles the root offset.
    tube(name+"_Neck", [(0, 1.18*scale, 0), (0, 1.46*scale, 0)], .055*scale, skin, at, root, 12)
    for side in (-1, 1):
        tube(name+"_Arm", [(side*.17*scale, 1.2*scale, 0), (side*.23*scale, .85*scale, .03*scale), (side*.20*scale, .55*scale, .08*scale)], .045*scale, coat, at, root, 12)
        loft(name+"_Leg", [(0, 0, 0, .065*scale, .07*scale), (0, .42*scale, 0, .075*scale, .08*scale), (0, .75*scale, 0, .07*scale, .075*scale)], "Wool", (x+side*.09*scale, y, z), root, 16)
    head = empty(name+"Head", (x, y+1.48*scale, z))
    loft(name+"_Skull", [(0, -.09*scale, 0, .09*scale, .085*scale), (0, 0, 0, .12*scale, .11*scale), (0, .13*scale, 0, .13*scale, .12*scale), (0, .22*scale, 0, .08*scale, .08*scale)], skin, (x, y+1.48*scale, z), head, 24)
    loft(name+"_Hair", [(0, .12*scale, -.01*scale, .13*scale, .12*scale), (0, .20*scale, -.01*scale, .12*scale, .11*scale), (0, .24*scale, -.01*scale, .07*scale, .07*scale)], "Ink", (x, y+1.48*scale, z), head, 24, wobble=.04)
    for side in (-1, 1): box(name+"_Eye", (x+side*.045*scale, y+1.52*scale, z+.105*scale), (.024*scale, .016*scale, .012*scale), "Ink", head, .002)
    return root, head
hero, hero_head = human("Hero", (-.25, 0, .4), scale=.92)
comp, comp_head = human("Companion", (.65, 0, .9), coat="Wool", scale=.88)
# A cracked bell, including the older hairline cracks required by T2.
bell = empty("Bell", (.65, .9, 1.05))
lathe("BellBody", [(0, 0), (.07, .01), (.09, .06), (.065, .13), (.025, .16), (0, .16)], "Brass", (.65, .9, 1.05), bell)
for i, (x, y, z, turn) in enumerate([(.65, 1.02, 1.14, 12), (.67, 1.04, 1.13, -18), (.63, 1.00, 1.15, 35)]):
    box("OldCrack" if i < 2 else "NewCrack", (x, y, z), (.008, .11, .006), "Ink", bell, .001, turn=turn)
# A separate bell in the dark hall makes the backwards-ring beat visible.
hall_bell = empty("HallBell", (0, 1.2, -1.6))
lathe("HallBellBody", [(0, 0), (.07, .01), (.09, .06), (.065, .13), (.025, .16), (0, .16)], "Brass", (0, 1.2, -1.6), hall_bell)

# The Shadow is a tall black figure with a black bell and white, pupil-less eyes.
shadow, shadow_head = human("Shadow", (0, 0, -1.55), coat="Ink", skin="Ink", scale=1.18)
for side in (-1, 1):
    box("WhiteEye", (side*.055, 1.78, -1.43), (.044, .024, .012), "Chalk", shadow_head, .002)
lathe("ShadowBell", [(0, 0), (.08, .01), (.11, .07), (.07, .16), (.02, .19), (0, .19)], "Bakelite", (.28, .85, -1.45), shadow, 20)
# A wrong smile: a dark curved line, never a jumpscare pose.
# Points are relative to the head pivot; this is a wrong smile, not a jumpscare.
tube("WrongSmile", [(-.07*1.18, -.07*1.18, .11*1.18), (0, -.10*1.18, .12*1.18), (.07*1.18, -.07*1.18, .11*1.18)], .008, "Chalk", (0, 1.48*1.18, -1.55), shadow_head, 8)

moving = ["Door", "Sky", "Ground", "House", "Petals", "Hero", "HeroHead", "Companion", "CompanionHead", "Bell", "HallBell", "Shadow", "ShadowHead"]
build("CS01_Step", moving, {"Keyboard": keyboard, "Hall": hall})
storyboard("cs01", sys.argv[1:])

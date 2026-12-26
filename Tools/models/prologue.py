"""CS-00 Prologue: the locked 22:12 bedroom scene, not the old letter-carrier room.
Run with Blender's Python: python Tools/models/prologue.py [--panels]
The model is deliberately original: a human hero, a human companion and a domestic
Wish Door. No existing-franchise character design, name, likeness or logo is used.
"""
import math, pathlib, sys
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
})
reset()
W, D, H = 5.0, 4.0, 2.6

# A domestic room with a real door opening and a rain window. The old telephone,
# letters and satchel are intentionally absent.
box("Floor", (0, -.08, 0), (W, .16, D), "Boards")
box("Ceiling", (0, H + .08, 0), (W + .2, .16, D + .2), "Plaster")
box("WallL", (-W/2-.1, H/2, 0), (.2, H, D), "Wallpaper")
box("WallR", (W/2+.1, H/2, 0), (.2, H, D), "Wallpaper")
# Front wall with a window opening.
for name, c, s in [
    ("WallF_L", (-1.55, H/2, D/2+.1), (1.9, H, .2)),
    ("WallF_R", (1.55, H/2, D/2+.1), (1.9, H, .2)),
    ("WallF_Low", (0, .55, D/2+.1), (1.2, 1.1, .2)),
    ("WallF_High", (0, 2.25, D/2+.1), (1.2, .7, .2)),
]: box(name, c, s, "Wallpaper")
# Back wall, split around the door.
for name, c, s in [
    ("WallB_L", (-1.25, H/2, -D/2-.1), (2.5, H, .2)),
    ("WallB_R", (2.05, H/2, -D/2-.1), (1.9, H, .2)),
    ("WallB_High", (1.5, 2.35, -D/2-.1), (1.1, .5, .2)),
]: box(name, c, s, "Wallpaper")
# Window frame and rain-dark glass.
box("WindowGlass", (0, 1.55, D/2-.01), (1.15, 1.2, .025), "Glass")
for x in (-.62, .62): box("WindowJamb", (x, 1.55, D/2+.02), (.07, 1.35, .09), "Timber")
for y in (.9, 2.2): box("WindowSash", (0, y, D/2+.02), (1.3, .07, .09), "Timber")
box("WindowBar", (0, 1.55, D/2+.02), (.045, 1.25, .06), "Timber")
# Bed, table and a small domestic bell.
box("BedFrame", (-1.55, .35, .35), (1.25, .22, 2.0), "Timber")
box("Mattress", (-1.55, .52, .35), (1.18, .18, 1.9), "Linen", bevel=.05)
box("Blanket", (-1.55, .64, .05), (1.16, .05, 1.25), "Wool", bevel=.025)
box("Pillow", (-1.55, .68, 1.05), (.75, .14, .42), "Linen", bevel=.06)
box("TableTop", (.35, .76, .75), (1.55, .08, .85), "Timber", bevel=.008)
for x in (-.25, .95):
    for z in (.4, 1.1): box("TableLeg", (x, .38, z), (.07, .76, .07), "Timber")
# The broken pencil is an insert detail, not a letter-writing scene.
box("PencilA", (.05, .825, .67), (.19, .018, .018), "Wax", turn=24)
box("PencilB", (.27, .825, .64), (.13, .018, .018), "Wax", turn=-12)
for i in range(4): box("Splinter", (.17+i*.018, .83, .69-i*.012), (.025, .006, .006), "Paper", turn=i*17)
# A hand-held Door panel by the back opening, with worn T/O/G/E/H/R keys.
door = empty("Door", (1.5, 0, -1.9))
box("DoorLeaf", (1.5, 1.05, -1.9), (1.0, 2.1, .09), "Timber", door, .008)
box("DoorInset", (1.5, 1.1, -1.84), (.72, 1.55, .025), "Bakelite", door, .008)
box("DoorGlow", (1.5, 1.15, -1.81), (.48, .75, .012), "Window", door, .004)
keyboard = empty("Keyboard", (1.5, .82, -1.48))
box("KeyboardBase", (1.5, .82, -1.48), (.72, .055, .32), "Bakelite", keyboard, .008)
for row in range(3):
    for col in range(8):
        key = "Chalk" if (row, col) in {(0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7)} else "Trim"
        box("Key", (1.22+col*.08, .855, -1.56+row*.085), (.058, .018, .055), key, keyboard, .003)
# A dim bell on the table.
bell = empty("Bell", (-1.85, .82, 1.15))
lathe("BellBody", [(0, 0), (.07, .01), (.09, .06), (.065, .13), (.025, .16), (0, .16)], "Brass", (-1.85, .82, 1.15), bell)
lathe("BellRim", [(.09, .0), (.095, .012), (.085, .025)], "Brass", (-1.85, .82, 1.15), bell)
# Original human figures. They are not cat-like or based on an existing franchise.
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
hero, hero_head = human("Hero", (-.25, 0, .25), scale=.92)
# Keep the hero's head in the same exported group as his body.
mw = hero_head.matrix_world.copy(); hero_head.parent = hero; hero_head.matrix_world = mw
comp, comp_head = human("Companion", (-1.45, .65, .35), coat="Wool", scale=.88)
# The companion is asleep: a lowered head and closed eyes are a pose, not a jump scare.
comp_head.rotation_euler = (math.radians(18), 0, math.radians(-12))
# Lay the companion across the mattress. The head is a child of the same pose root,
# so the whole figure sleeps instead of standing beside the bed.
mw = comp_head.matrix_world.copy(); comp_head.parent = comp; comp_head.matrix_world = mw
comp.rotation_euler = (0, math.radians(-90), 0)
# Keep the hero and companion as static groups; only the door, bell and sleeping head move.
build("CS00_Prologue", ["Door", "Bell"], {
    "Hero": hero, "Companion": comp, "Keyboard": keyboard,
})
storyboard("cs00", sys.argv[1:])

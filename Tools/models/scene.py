"""Turns a set into one FBX for the game, and draws a cutscene's storyboard from the same json the game plays."""
import json, math, pathlib
from kit import *

ROOT = pathlib.Path(__file__).resolve().parents[2]
CUTS = ROOT / "Assets/_Project/Resources/Cutscenes"


def merge(name, objs, at):
    """No parents in the file: Blender's exporter turns nested parts 90 degrees when it changes axes."""
    for o in objs: m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    return join(name, [finish(name + "_", bmesh.new(), "Timber", at, None, uv=0)] + objs)


def build(file, moving, groups=None):
    """Static parts become one mesh, Shell; anything the timeline moves stays its own object, with its empty's place as its pivot. groups: {name: empty}."""
    for n in moving: assert bpy.data.objects[n].type == "EMPTY", f"{n} is also the name of a part"
    parts = {n: [o for o in bpy.data.objects[n].children_recursive if o.type == "MESH"] for n in moving}
    taken = {o.name for l in parts.values() for o in l}
    for n, e in (groups or {}).items():
        parts[n] = [o for o in e.children_recursive if o.type == "MESH" and o.name not in taken]; taken |= {o.name for o in parts[n]}
    parts["Shell"] = [o for o in bpy.data.objects if o.type == "MESH" and o.name not in taken]
    at = {n: (0, 0, 0) for n in parts}
    for n in list(moving) + list(groups or {}): t = bpy.data.objects[n].matrix_world.translation; at[n] = (-t.x, t.z, -t.y)
    for n in at:
        if n in bpy.data.objects: bpy.data.objects[n].name = n + "_pivot"
    for n, objs in parts.items(): merge(n, objs, at[n])
    for o in list(bpy.data.objects):
        if o.type == "EMPTY": bpy.data.objects.remove(o)
    export(CUTS / (file + ".fbx"))


def at(keys, t, every=0):
    if every and t > keys[0][0]: t = keys[0][0] + (t - keys[0][0]) % every
    return next((a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0]) for a, b in zip(keys, keys[1:]) if a[0] <= t <= b[0]), keys[0][1] if t < keys[0][0] else keys[-1][1])


def storyboard(id, args, back=0):
    """--panels draws every shot into cinematics/panels. Numbers draw those seconds into /tmp instead; "49.5b" looks back."""
    times = [(float(a.rstrip("b")), a.endswith("b")) for a in args if a[0].isdigit()]
    if "--panels" not in args and not times: return
    cut = json.loads((CUTS / (id + ".json")).read_text())
    moon = [math.sin(math.radians(25)) * math.cos(math.radians(38)), math.sin(math.radians(38)), math.cos(math.radians(25)) * math.cos(math.radians(38))]
    rest = {m["node"]: bpy.data.objects[m["node"]].location.copy() for m in cut["moves"]}
    rest_turn = {m["node"]: bpy.data.objects[m["node"]].rotation_euler.copy() for m in cut["moves"]}
    people = []
    for f in cut.get("figures", []):
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(ROOT / f"Assets/_Project/Resources/Characters/{f['model']}.fbx")); new = [o for o in bpy.data.objects if o not in before]
        hold = empty(f["model"] + " stands here", f["at"]); hold.rotation_euler = (0, 0, math.radians(-f["yaw"]))  # his own movements would put him back at zero
        for o in new:
            if o.parent is None: o.parent = hold
        people.append((f, new))
    for t, behind in times or [(s["start"] + .72 * (s["end"] - s["start"]), False) for s in cut["shots"]]:
        s = next(s for s in cut["shots"] if t < s["end"]); k = (t - s["start"]) / (s["end"] - s["start"])
        for n in rest:
            bpy.data.objects[n].location = rest[n]
            bpy.data.objects[n].rotation_euler = rest_turn[n]
        for m in cut["moves"]:
            o, v = bpy.data.objects[m["node"]], at(list(zip(m["times"], m["values"])), t, m.get("every", 0))
            if m["what"] == "up": o.location += Vector((0, 0, v))
            elif m["what"] == "along": o.location += Vector((0, -v, 0))
            elif m["what"] == "across": o.location += Vector((-v, 0, 0))
            elif m["what"] == "yaw": o.rotation_euler = (0, 0, math.radians(-v))
            elif m["what"] == "pitch": o.rotation_euler = (math.radians(v), 0, 0)   # Unity's +x turn, seen from Blender's flipped x
            elif m["what"] == "roll": o.rotation_euler = (0, math.radians(v), 0)
        for f, objs in people:
            clip, into = (f["turnClip"], min(t - f["turnAt"], f.get("turnHold") or 1e6)) if t >= f["turnAt"] else (f["clip"], t - f["from"])
            for o in objs:
                o.hide_render = not f["from"] <= t < f["until"]
                if o.type == "ARMATURE": o.animation_data.action = next(a for a in bpy.data.actions if a.name.endswith("|" + clip))
            bpy.context.scene.frame_set(max(0, round(into * bpy.context.scene.render.fps)))
        mix = lambda a, b: [x + (y - x) * k for x, y in zip(a, b)]
        eye, look = mix(s["from"], s["to"]), mix(s["lookFrom"], s["lookTo"])
        if behind: look = [2 * eye[0] - look[0], look[1], 2 * eye[2] - look[2]]
        view(pathlib.Path(f"/tmp/{id}_at_{t:.1f}{'b' if behind else ''}.jpg") if times else ROOT / f"cinematics/panels/{id}_{s['shot']}.jpg", eye, look, s["fovFrom"] + (s["fovTo"] - s["fovFrom"]) * k, (640, 360),
             s["dutchFrom"] + (s["dutchTo"] - s["dutchFrom"]) * k, 24 if times else 48, [dict(type="SUN", dir=[-c for c in moon], power=3.2, colour=(.62, .74, 1))]
             + [dict(type="POINT", at=l["at"], power=l["power"] if s["shot"] in l["shots"] else 0, colour=l["colour"], size=l["size"]) for l in cut["lights"]], (.03, .045, .10), .6)

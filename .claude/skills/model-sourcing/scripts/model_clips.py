"""Animation clips for make_model.py and model_kit.py, chosen by the joints a rig has.

A clip is {"length": seconds, "loop": bool, "rot": {joint: track}, "move": {joint: track},
"scale": {joint: track}, "lift": track of one value, "ground": true, false or "all"}.
A track is a function of time 0-1 or a list of keys [t, x, y, z]: degrees for rot, shares of the
model's height for move and lift, factors for scale. "ground" keeps the lowest vertex on the
floor in every key, so feet neither float nor sink ("all" counts every vertex, true only the legs
when the rig has them, so a long weapon does not lift the body). Clips stay in place: the game
moves a jump; "lift" is added on top (a hop, the flight of a run).
Not a command.
"""

from __future__ import annotations

import itertools
import math
import re

import make_model as base
from make_model import add, mul, sub

RIGS = ("biped", "quadruped", "spider", "flyer", "chain", "swimmer", "blob", "float", "vehicle",
        "none")
KEYS = 17  # poses baked per clip; linear between them
TAU = 2 * math.pi
FEET_RE = re.compile(r"^(foot|shin|leg|.*_paw|.*_lower)")  # what stands on the floor
LIMB_RE = re.compile(r"leg(\d+)_upper_([LR])$")


# ---------------------------------------------------------------- quaternions and posing

def quat(degrees) -> tuple[float, float, float, float]:
    """x, y, z rotations in degrees, applied X first, then Y, then Z."""
    (sx, cx), (sy, cy), (sz, cz) = ((math.sin(math.radians(a) / 2), math.cos(math.radians(a) / 2))
                                    for a in degrees)
    return (sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz,
            cx * cy * sz - sx * sy * cz, cx * cy * cz + sx * sy * sz)


def turn(q, p):
    """The point p rotated by the unit quaternion q."""
    u, w = q[:3], q[3]
    t = mul(base.cross(u, p), 2)
    return add(add(p, mul(t, w)), base.cross(u, t))


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def sample(track, t: float, width: int = 3) -> tuple:
    if callable(track):
        value = track(t)
        return value if isinstance(value, tuple) else (value,) * width
    if t <= track[0][0]:
        return tuple(track[0][1:])
    for left, right in itertools.pairwise(track):
        if t <= right[0]:
            s = (t - left[0]) / ((right[0] - left[0]) or 1.0)
            s = s * s * (3 - 2 * s)  # ease in and out of every key
            return tuple(a + (b - a) * s for a, b in zip(left[1:], right[1:]))
    return tuple(track[-1][1:])


def lowest(points, rig, key) -> float:
    """The lowest world height of the skinned points in one baked key."""
    pose: list[tuple] = []
    for j, at in enumerate(rig.world):
        parent = rig.parents[j]
        q, s = key["rot"].get(j, (0, 0, 0, 1)), key["scale"].get(j, (1, 1, 1))
        shift = key["move"].get(j, (0, 0, 0))
        if parent < 0:
            pose.append((q, add(at, shift), s))
            continue
        pq, pt, ps = pose[parent]
        local = add(sub(at, rig.world[parent]), shift)
        pose.append((qmul(pq, q), add(pt, turn(pq, tuple(a * b for a, b in zip(local, ps)))),
                     tuple(a * b for a, b in zip(ps, s))))
    best = float("inf")
    for point, weights in points:
        y = 0.0
        for joint, w in weights:
            if w > 0:
                q, t, s = pose[joint]
                y += w * (t[1] + turn(q, tuple(
                    a * b for a, b in zip(sub(point, rig.world[joint]), s)))[1])
        best = min(best, y)
    return best


def bake(clips: dict, rig, mesh, height: float) -> dict:
    """Clips as joint-index tracks of quaternions, offsets in metres and scales."""
    seen, points = set(), []
    for tri in mesh.tris:
        for point, weights in zip(tri[:3], tri[4]):
            key = (tuple(round(c, 4) for c in point), weights)
            if key not in seen:
                seen.add(key)
                points.append((point, weights))
    root = rig.parents.index(-1)
    legs = {j for j, n in enumerate(rig.names) if FEET_RE.match(n)}
    feet = [p for p in points if any(j in legs and w > 0.5 for j, w in p[1])] or points
    out = {}
    for name, clip in clips.items():
        floor = points if clip.get("ground") == "all" else feet
        for part in ("rot", "move", "scale"):
            for joint in clip.get(part, {}):
                if joint not in rig.names:
                    raise base.InputError(f"clip {name}: no joint {joint!r} in the rig")
        baked = {"length": float(clip["length"]), "keys": KEYS, "rot": {}, "move": {}, "scale": {}}
        for k in range(KEYS):
            t = k / (KEYS - 1)
            key = {"rot": {rig[j]: quat(sample(v, t)) for j, v in clip.get("rot", {}).items()},
                   "move": {rig[j]: mul(sample(v, t), height)
                            for j, v in clip.get("move", {}).items()},
                   "scale": {rig[j]: sample(v, t) for j, v in clip.get("scale", {}).items()}}
            shift = key["move"].get(root, (0.0, 0.0, 0.0))
            if clip.get("ground"):
                shift = (shift[0], 0.0, shift[2])
                key["move"][root] = shift
                shift = add(shift, (0.0, -lowest(floor, rig, key), 0.0))
            lift = sample(clip["lift"], t, 1)[0] * height if "lift" in clip else 0.0
            if clip.get("ground") or "lift" in clip:
                key["move"][root] = add(shift, (0.0, lift, 0.0))
            for part in ("rot", "move", "scale"):
                for joint, value in key[part].items():
                    baked[part].setdefault(joint, []).append(value)
        out[name] = baked
    return out


# ---------------------------------------------------------------- clip presets

def clip(length, loop, rot=None, move=None, scale=None, lift=None, ground=True) -> dict:
    out = {"length": length, "loop": loop, "ground": ground, "rot": rot or {}, "move": move or {},
           "scale": scale or {}}
    if lift is not None:
        out["lift"] = lift
    return out


def wave(amount, phase=0.0, cycles=1, offset=0.0, axis=0):
    """A sine track on one axis; whole cycles, so the loop has no jump."""
    def track(t):
        value = offset + amount * math.sin(TAU * cycles * t + phase)
        return tuple(value if a == axis else 0.0 for a in range(3))
    return track


def leg(phase, swing, bend, knee=1):
    """(upper, lower, foot) tracks of a walking leg: planted while it moves back, bent forward."""
    def upper(t):
        return (-swing * math.cos(TAU * t + phase), 0.0, 0.0)

    def lower(t):
        return (knee * (4 + bend * max(0.0, -math.sin(TAU * t + phase + 0.35))), 0.0, 0.0)

    def foot(t):
        roll = max(0.0, math.sin(TAU * t + phase - 1.3)) * swing * 0.5
        return (-(upper(t)[0] + lower(t)[0]) * 0.75 + roll, 0.0, 0.0)
    return upper, lower, foot


def biped() -> dict:
    def stride(length, swing, bend, arms, elbow, lean, twist, lift):
        rot = {"hips": lambda t: (0, -twist * math.cos(TAU * t), 0),
               "chest": lambda t: (lean, 1.8 * twist * math.cos(TAU * t), 0),
               "head": lambda t: (-lean * 0.7, -0.8 * twist * math.cos(TAU * t), 0)}
        for tag, phase, out in (("L", 0.0, 1), ("R", math.pi, -1)):
            rot[f"thigh_{tag}"], rot[f"shin_{tag}"], rot[f"foot_{tag}"] = leg(phase, swing, bend)
            rot[f"upperarm_{tag}"] = (lambda t, p=phase, o=out:
                                      (arms * math.cos(TAU * t + p), 0, o * 6))
            rot[f"forearm_{tag}"] = (lambda t, p=phase:
                                     (-elbow + 0.3 * arms * math.cos(TAU * t + p), 0, 0))
        return clip(length, True, rot, lift=lambda t: lift * abs(math.sin(TAU * t)) ** 1.5)
    arms = {"upperarm_L": lambda t: (2 * math.sin(TAU * t), 0, 6 + 1.5 * math.sin(TAU * t)),
            "upperarm_R": lambda t: (2 * math.sin(TAU * t), 0, -6 - 1.5 * math.sin(TAU * t)),
            "forearm_L": wave(2, offset=-14), "forearm_R": wave(2, offset=-14)}
    return {
        "idle": clip(2.4, True, {"spine": wave(1.2), "chest": wave(1.8, 0.4),
                                 "head": wave(-2, 0.9), **arms}),
        "walk": stride(1.0, 26, 48, 20, 16, 3, 6, 0.0),
        "run": stride(0.64, 42, 95, 42, 78, 12, 9, 0.035),
        "jump": clip(0.9, False, {
            "chest": [[0, 0, 0, 0], [.2, 24, 0, 0], [.4, -6, 0, 0], [.8, 6, 0, 0], [.9, 20, 0, 0],
                      [1, 0, 0, 0]],
            **{f"thigh_{s}": [[0, 0, 0, 0], [.2, -58, 0, 0], [.35, 8, 0, 0], [.6, -48, 0, 0],
                              [.8, -14, 0, 0], [.9, -46, 0, 0], [1, 0, 0, 0]] for s in "LR"},
            **{f"shin_{s}": [[0, 0, 0, 0], [.2, 92, 0, 0], [.35, 6, 0, 0], [.6, 70, 0, 0],
                             [.8, 14, 0, 0], [.9, 74, 0, 0], [1, 0, 0, 0]] for s in "LR"},
            **{f"foot_{s}": [[0, 0, 0, 0], [.2, -34, 0, 0], [.35, 40, 0, 0], [.6, 15, 0, 0],
                             [.8, 0, 0, 0], [.9, -28, 0, 0], [1, 0, 0, 0]] for s in "LR"},
            **{f"upperarm_{s}": [[0, 0, 0, z], [.2, 48, 0, z], [.4, -150, 0, 2 * z],
                                 [.8, -60, 0, 3 * z], [1, 0, 0, z]]
               for s, z in (("L", 6), ("R", -6))}}),
        "attack": clip(0.6, False, {
            "hips": [[0, 0, 0, 0], [.35, 0, -16, 0], [.52, 0, 16, 0], [1, 0, 0, 0]],
            "chest": [[0, 0, 0, 0], [.35, -8, -34, 0], [.52, 18, 34, 0], [.7, 20, 38, 0],
                      [1, 0, 0, 0]],
            "head": [[0, 0, 0, 0], [.35, 4, 36, 0], [.52, -8, -30, 0], [1, 0, 0, 0]],
            "upperarm_R": [[0, 0, 0, -6], [.35, -165, 0, -22], [.52, -58, 0, 8], [.7, -34, 0, 16],
                           [1, 0, 0, -6]],
            "forearm_R": [[0, -14, 0, 0], [.35, -72, 0, 0], [.52, -8, 0, 0], [1, -14, 0, 0]],
            "upperarm_L": [[0, 0, 0, 6], [.35, -42, 0, 18], [.52, 34, 0, 26], [1, 0, 0, 6]],
            "forearm_L": [[0, -14, 0, 0], [.35, -50, 0, 0], [1, -14, 0, 0]],
            "thigh_L": [[0, 0, 0, 0], [.35, -10, 0, 0], [.52, -34, 0, 0], [1, 0, 0, 0]],
            "shin_L": [[0, 0, 0, 0], [.35, 12, 0, 0], [.52, 34, 0, 0], [1, 0, 0, 0]],
            "thigh_R": [[0, 0, 0, 0], [.52, 24, 0, 0], [1, 0, 0, 0]],
            "shin_R": [[0, 0, 0, 0], [.52, 14, 0, 0], [1, 0, 0, 0]],
            "foot_R": [[0, 0, 0, 0], [.52, -32, 0, 0], [1, 0, 0, 0]]}),
        "hit": clip(0.4, False, {
            "chest": [[0, 0, 0, 0], [.25, -24, 14, 0], [1, 0, 0, 0]],
            "head": [[0, 0, 0, 0], [.35, -20, 0, 8], [1, 0, 0, 0]],
            "upperarm_L": [[0, 0, 0, 6], [.3, -28, 0, 38], [1, 0, 0, 6]],
            "upperarm_R": [[0, 0, 0, -6], [.3, -28, 0, -38], [1, 0, 0, -6]],
            "forearm_L": [[0, -14, 0, 0], [.3, -55, 0, 0], [1, -14, 0, 0]],
            "forearm_R": [[0, -14, 0, 0], [.3, -55, 0, 0], [1, -14, 0, 0]],
            "thigh_R": [[0, 0, 0, 0], [.3, 16, 0, 0], [1, 0, 0, 0]],
            "shin_R": [[0, 0, 0, 0], [.3, 12, 0, 0], [1, 0, 0, 0]]}),
        "death": clip(1.3, False, {
            "hips": [[0, 0, 0, 0], [.25, 8, 0, 0], [.7, -84, 0, 0], [.8, -80, 0, 0],
                     [.9, -88, 0, 0], [1, -88, 0, 0]],
            "chest": [[0, 0, 0, 0], [.25, 18, 0, 0], [.7, -4, 0, 0], [1, 0, 0, 0]],
            "head": [[0, 0, 0, 0], [.25, 24, 0, 0], [.7, 18, 0, 0], [.85, -4, 12, 0],
                     [1, 0, 16, 0]],
            **{f"thigh_{s}": [[0, 0, 0, 0], [.25, -44, 0, 0], [.7, -26, 0, z], [1, 0, 0, z]]
               for s, z in (("L", 9), ("R", -6))},
            **{f"shin_{s}": [[0, 0, 0, 0], [.25, 70, 0, 0], [.7, 40, 0, 0], [1, 6, 0, 0]]
               for s in "LR"},
            **{f"upperarm_{s}": [[0, 0, 0, z], [.25, -18, 0, 3 * z], [.7, -30, 0, 9 * z],
                                 [1, 0, 0, 9 * z]] for s, z in (("L", 6), ("R", -6))}}),
    }


def quadruped(rig) -> dict:
    def stride(length, swing, bend, order, flex, lift):
        rot = {"spine": wave(flex, 0.6), "chest": wave(-flex, 0.6), "neck": wave(4, 0, 2),
               "head": wave(-4, 0, 2), "tail1": lambda t: (0, 10 * math.sin(TAU * t), 0),
               "tail2": lambda t: (0, 14 * math.sin(TAU * t - 0.8), 0)}
        for (end, side), start in order.items():
            knee = 1 if end == "front" else -1
            tracks = leg(-TAU * start, swing, bend, knee)
            for part, track in zip(("upper", "lower", "paw"), tracks):
                rot[f"{end}_{part}_{side}"] = track
        return clip(length, True, rot, lift=lambda t: lift * max(0.0, math.sin(TAU * t)))
    walk = {("hind", "L"): 0, ("front", "L"): .25, ("hind", "R"): .5, ("front", "R"): .75}
    gallop = {("hind", "L"): 0, ("hind", "R"): .1, ("front", "L"): .5, ("front", "R"): .6}
    fronts = [f"front_upper_{s}" for s in "LR"]
    hinds = [f"hind_upper_{s}" for s in "LR"]
    lying = {f"{e}_{p}_{s}": [[0, 0, 0, 0], [1, a, 0, 0]] for e in ("front", "hind")
             for p, a in (("upper", 22 if e == "hind" else -22), ("lower", 14)) for s in "LR"}
    clips = {
        "idle": clip(2.6, True, {"chest": wave(1.2), "neck": wave(2.5, 0.5), "head": wave(-3, 1),
                                 "tail1": wave(9, axis=1), "tail2": wave(14, -0.8, axis=1)}),
        "walk": stride(1.0, 24, 40, walk, 1.5, 0.0),
        "run": stride(0.52, 44, 62, gallop, 9, 0.09),
        "jump": clip(0.9, False, {
            "hips": [[0, 0, 0, 0], [.2, 8, 0, 0], [.4, -24, 0, 0], [.75, 16, 0, 0], [1, 0, 0, 0]],
            **{j: [[0, 0, 0, 0], [.2, 14, 0, 0], [.45, -55, 0, 0], [.8, -18, 0, 0], [1, 0, 0, 0]]
               for j in fronts},
            **{j: [[0, 0, 0, 0], [.2, -30, 0, 0], [.45, 52, 0, 0], [.8, 6, 0, 0], [1, 0, 0, 0]]
               for j in hinds}}),
        "attack": clip(0.6, False, {
            "hips": [[0, 0, 0, 0], [.35, 6, 0, 0], [.55, -10, 0, 0], [1, 0, 0, 0]],
            "neck": [[0, 0, 0, 0], [.35, -28, 0, 0], [.55, 34, 0, 0], [1, 0, 0, 0]],
            "head": [[0, 0, 0, 0], [.35, -14, 0, 0], [.55, 8, 14, 0], [.7, 8, -14, 0],
                     [1, 0, 0, 0]],
            **{j: [[0, 0, 0, 0], [.35, 16, 0, 0], [.55, -38, 0, 0], [1, 0, 0, 0]]
               for j in fronts}},
            {"hips": [[0, 0, 0, 0], [.35, 0, 0, -.12], [.55, 0, 0, .3], [1, 0, 0, 0]]}),
        "hit": clip(0.4, False, {
            "hips": [[0, 0, 0, 0], [.3, -5, 0, 7], [1, 0, 0, 0]],
            "neck": [[0, 0, 0, 0], [.3, -24, 18, 0], [1, 0, 0, 0]]},
            {"hips": [[0, 0, 0, 0], [.3, 0, 0, -.12], [1, 0, 0, 0]]}),
        "death": clip(1.2, False, {
            "hips": [[0, 0, 0, 0], [.3, 0, 0, 8], [.75, 0, 0, 94], [1, 0, 0, 90]],
            "neck": [[0, 0, 0, 0], [.3, -18, 0, 0], [1, 18, 0, 0]], **lying}),
    }
    if "wing_L" in rig.names and "wing_R" in rig.names:
        for side, z in (("L", 1), ("R", -1)):
            wing = f"wing_{side}"
            for name, amount, cycles in (("idle", 5, 1), ("walk", 6, 2), ("run", 26, 1)):
                clips[name]["rot"][wing] = wave(z * amount, cycles=cycles, axis=2)
            clips["jump"]["rot"][wing] = [[0, 0, 0, 0], [.25, 0, 0, z * 34], [.5, 0, 0, z * -42],
                                          [.75, 0, 0, z * 20], [1, 0, 0, 0]]
            clips["death"]["rot"][wing] = [[0, 0, 0, 0], [.4, 0, 0, z * 20], [1, 0, 0, z * 48]]
    return clips


def spider(rig) -> dict:
    legs = sorted((int(m[1]), m[2]) for m in map(LIMB_RE.match, rig.names) if m)

    def stride(length, reach, raise_by):
        rot = {}
        for number, side in legs:
            phase = math.pi * ((number + (side == "R")) % 2)
            sign = 1 if side == "L" else -1
            rot[f"leg{number}_upper_{side}"] = (
                lambda t, p=phase, s=sign: (0, -s * reach * math.cos(TAU * t + p),
                                            s * raise_by * max(0.0, -math.sin(TAU * t + p))))
        return clip(length, True, rot)
    curl = {f"leg{n}_{part}_{s}": [[0, 0, 0, 0], [.4, 0, 0, (1 if s == "L" else -1) * 12],
                                   [1, 0, 0, (-1 if s == "L" else 1) * angle]]
            for n, s in legs for part, angle in (("upper", 58), ("lower", 66))
            if f"leg{n}_{part}_{s}" in rig.names}
    root, front = rig.names[rig.parents.index(-1)], min(n for n, _ in legs)
    return {
        "idle": clip(2.0, True, {f"leg{n}_upper_{s}": wave(1.5, n + (s == "L"), axis=2)
                                 for n, s in legs}),
        "walk": stride(0.7, 16, 20), "run": stride(0.36, 24, 26),
        "attack": clip(0.55, False, {
            root: [[0, 0, 0, 0], [.4, -24, 0, 0], [.6, 12, 0, 0], [1, 0, 0, 0]],
            **{f"leg{front}_upper_{s}": [[0, 0, 0, 0], [.4, 0, 0, z * 48], [.6, 0, -z * 34, -z * 6],
                                         [1, 0, 0, 0]] for s, z in (("L", 1), ("R", -1))}},
            {root: [[0, 0, 0, 0], [.4, 0, 0, -.2], [.6, 0, 0, .45], [1, 0, 0, 0]]}),
        "hit": clip(0.35, False, {root: [[0, 0, 0, 0], [.3, -10, 0, 9], [1, 0, 0, 0]]},
                    {root: [[0, 0, 0, 0], [.3, 0, 0, -.25], [1, 0, 0, 0]]}),
        "death": clip(1.0, False, {root: [[0, 0, 0, 0], [.6, 0, 0, 170], [1, 0, 0, 180]], **curl},
                      lift=[[0, 0], [.35, .5], [.7, 0], [1, 0]]),
    }


def flyer(rig) -> dict:
    root = rig.names[rig.parents.index(-1)]

    def flap(length, amount, bob, pitch=0.0):
        rot = {root: lambda t: (pitch, 0, 0)}
        for s, z in (("L", 1), ("R", -1)):
            rot[f"wing_{s}"] = lambda t, z=z: (0, 0, z * (6 + amount * math.cos(TAU * t)))
            if f"wingtip_{s}" in rig.names:
                rot[f"wingtip_{s}"] = lambda t, z=z: (0, 0, z * amount * 0.7
                                                      * math.cos(TAU * t - 1.1))
        return clip(length, True, rot, {root: lambda t: (0, -bob * math.cos(TAU * t - 0.6), 0)},
                    ground=False)
    fold = {f"wing_{s}": [[0, 0, 0, 0], [.5, 0, 0, z * 65], [1, 0, 0, z * 20]]
            for s, z in (("L", 1), ("R", -1))}
    return {
        "idle": flap(0.9, 28, .05), "fly": flap(0.5, 46, .09, 12),
        "attack": clip(0.7, False, {
            root: [[0, 0, 0, 0], [.35, -30, 0, 0], [.6, 42, 0, 0], [1, 0, 0, 0]],
            **{f"wing_{s}": [[0, 0, 0, 0], [.35, 0, 0, z * 55], [.6, 0, z * 38, -z * 12],
                             [1, 0, 0, 0]] for s, z in (("L", 1), ("R", -1))}},
            {root: [[0, 0, 0, 0], [.35, 0, .25, -.2], [.6, 0, -.25, .5], [1, 0, 0, 0]]},
            ground=False),
        "hit": clip(0.35, False, {root: [[0, 0, 0, 0], [.3, -26, 0, 16], [1, 0, 0, 0]]},
                    {root: [[0, 0, 0, 0], [.3, 0, -.06, -.2], [1, 0, 0, 0]]}, ground=False),
        "death": clip(1.0, False, {root: [[0, 0, 0, 0], [.5, 60, 50, 60], [1, 0, 90, 170]],
                                   **fold}, lift=[[0, .9], [.7, 0], [1, 0]]),
    }


def segments(rig) -> list[str]:
    """The seg0, seg1... joints in order (snake, worm, fish, tail)."""
    found = [n for n in rig.names if re.fullmatch(r"seg\d+", n)]
    return sorted(found, key=lambda n: int(n[3:]))


def chain(rig, swims=False) -> dict:
    parts = segments(rig)
    root = rig.names[rig.parents.index(-1)]
    count = len(parts)

    def ripple(length, amount):
        rot = {name: wave(amount * (0.35 + 0.65 * i / max(1, count - 1)) if swims else amount,
                          -TAU * i / max(3, count) * (0.6 if swims else 1.0), axis=1)
               for i, name in enumerate(parts)}
        if "head" in rig.names and not swims:  # the head looks ahead while the body winds
            rot["head"] = wave(-amount, axis=1)
        return clip(length, True, rot, ground=not swims)
    move = "swim" if swims else "walk"
    lunge = {root: [[0, 0, 0, 0], [.4, 0, 0, -.25], [.6, 0, 0, .7], [1, 0, 0, 0]]}
    head = {"head": [[0, 0, 0, 0], [.4, -30, 0, 0], [.6, 12, 0, 0], [1, 0, 0, 0]]} \
        if "head" in rig.names else {}
    death = ({root: [[0, 0, 0, 0], [.6, 0, 0, 160], [1, 0, 0, 180]]} if swims else
             {name: [[0, 0, 0, 0], [1, 0, 34 * (-1) ** i, 0]] for i, name in enumerate(parts[1:])})
    if not swims:
        death[root] = [[0, 0, 0, 0], [.5, 0, 0, 100], [1, 0, 0, 88]]
    return {"idle": ripple(2.6, 24 / count), move: ripple(1.0, (105 if not swims else 64) / count),
            "attack": clip(0.55, False, head, lunge, ground=not swims),
            "hit": clip(0.35, False, {n: [[0, 0, 0, 0], [.3, 0, 16 * (-1) ** i, 0], [1, 0, 0, 0]]
                                      for i, n in enumerate(parts)}, ground=not swims),
            "death": clip(1.1, False, death, ground=not swims)}


def squash(*keys):
    """Scale keys that keep the volume: [t, height factor]."""
    return [[t, s ** -0.5, s, s ** -0.5] for t, s in keys]


def blob(rig) -> dict:
    root = rig.names[rig.parents.index(-1)]
    hop = [[0, 0], [.25, 0], [.55, .45], [.8, 0], [1, 0]]
    return {
        "idle": clip(1.6, True, scale={root: lambda t: _volume(1 + 0.06 * math.sin(TAU * t))}),
        "walk": clip(0.8, True, scale={root: squash((0, 1), (.2, .68), (.38, 1.22), (.6, 1.05),
                                                    (.82, .72), (1, 1))}, lift=hop),
        "attack": clip(0.6, False, {root: [[0, 0, 0, 0], [.35, -14, 0, 0], [.55, 22, 0, 0],
                                           [1, 0, 0, 0]]},
                       {root: [[0, 0, 0, 0], [.35, 0, 0, -.15], [.55, 0, 0, .6], [1, 0, 0, 0]]},
                       {root: squash((0, 1), (.35, .62), (.55, 1.25), (.75, .85), (1, 1))}),
        "hit": clip(0.35, False, scale={root: squash((0, 1), (.3, .6), (.65, 1.15), (1, 1))}),
        "death": clip(0.9, False, scale={root: [[0, 1, 1, 1], [.25, .85, 1.35, .85],
                                                [.7, 1.6, .15, 1.6], [1, 1.7, .1, 1.7]]}),
    }


def _volume(s: float) -> tuple[float, float, float]:
    return (s ** -0.5, s, s ** -0.5)


def floating(rig) -> dict:
    root = rig.names[rig.parents.index(-1)]
    return {
        "idle": clip(2.4, True, {root: wave(2, axis=2)}, {root: wave(.035, axis=1)}, ground=False),
        "fly": clip(1.2, True, {root: wave(2, offset=14)}, {root: wave(.03, axis=1)}, ground=False),
        "attack": clip(0.6, False, {root: [[0, 0, 0, 0], [.4, -20, 0, 0], [.6, 24, 0, 0],
                                           [1, 0, 0, 0]]},
                       {root: [[0, 0, 0, 0], [.4, 0, .06, -.2], [.6, 0, 0, .5], [1, 0, 0, 0]]},
                       ground=False),
        "hit": clip(0.35, False, {root: [[0, 0, 0, 0], [.3, -18, 12, 0], [1, 0, 0, 0]]},
                    {root: [[0, 0, 0, 0], [.3, 0, 0, -.18], [1, 0, 0, 0]]}, ground=False),
        "death": clip(1.0, False, {root: [[0, 0, 0, 0], [1, 0, 220, 0]]},
                      scale={root: [[0, 1, 1, 1], [.3, 1.12, 1.12, 1.12], [1, .02, .02, .02]]},
                      ground=False),
    }


def vehicle(rig) -> dict:
    root = rig.names[rig.parents.index(-1)]
    wheels = [n for n in rig.names if n.startswith("wheel")]
    spin = {n: (lambda t: (360 * t, 0, 0)) for n in wheels}
    shake = {root: wave(.004, cycles=3, axis=1)}
    return {"idle": clip(0.8, True, move=shake, ground=False),
            "drive": clip(0.8, True, spin, shake, ground=False)}


NEEDS = {"biped": ("hips", "spine", "chest", "head", "thigh_L", "thigh_R", "shin_L", "shin_R",
                   "foot_L", "foot_R", "upperarm_L", "upperarm_R", "forearm_L", "forearm_R"),
         "quadruped": ("hips", "spine", "chest", "neck", "head", "tail1", "tail2",
                       "front_upper_L", "front_upper_R", "hind_upper_L", "hind_upper_R",
                       "front_lower_L", "front_lower_R", "hind_lower_L", "hind_lower_R",
                       "front_paw_L", "front_paw_R", "hind_paw_L", "hind_paw_R"),
         "spider": ("leg1_upper_L", "leg1_upper_R"), "flyer": ("wing_L", "wing_R"),
         "chain": ("seg0", "seg1", "seg2"), "swimmer": ("seg0", "seg1", "seg2")}


def presets(kind: str, rig) -> dict:
    """Every ready clip for a rig kind; the rig must have the joints the clips move."""
    if kind not in RIGS:
        raise base.InputError(f"rig must be one of {', '.join(RIGS)}")
    missing = [n for n in NEEDS.get(kind, ()) if n not in rig.names]
    if missing:
        raise base.InputError(f"a {kind} rig needs the joints {', '.join(missing)}")
    makers = {"biped": lambda _: biped(), "quadruped": quadruped, "spider": spider,
              "flyer": flyer, "chain": chain, "swimmer": lambda r: chain(r, True), "blob": blob,
              "float": floating, "vehicle": vehicle, "none": lambda _: {}}
    clips = makers[kind](rig)
    if clips.get("death", {}).get("ground"):
        clips["death"]["ground"] = "all"  # a fallen body lies on whatever is lowest
    return clips

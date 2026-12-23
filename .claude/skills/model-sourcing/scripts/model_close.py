"""The close finish of human_model.py: skin, clothes and hair that hold up near the camera.

Every garment and the head get their own baked pictures, painted on the character's real shape:
- skin: pores and wrinkles as relief, oily and dry zones, tired eyes, veins, grime, wounds;
- clothes: the photographed fabric in the wanted colour, folds at the joints, dark seams, worn
  edges, dirt from the ground up, torn hems;
- hair: cards of strands that grow from the scalp over a photographed base;
- shade: how much sky every point sees, stored in the vertex colours, so it costs no texture.
Needs Pillow and numpy. Not a command.
"""

from __future__ import annotations

import io
import math

from make_model import InputError
from model_skin import Surface

try:
    import numpy as np
    from PIL import Image, ImageFilter
except ImportError:  # human_model.py says what to do before it calls anything here
    np = Image = ImageFilter = None

HINT = (
    "the close finish needs Pillow and numpy: run the command with "
    "`uv run --with pillow --with numpy python ...`, or pass --finish plain for a model that "
    "is only right far from the camera"
)
HEAD = (0.63, 0.17, 1.0, 0.86)  # where the head lies in MakeHuman's skin pictures (u, v)
MARKS = ("sockets", "veins", "grime", "blood", "pallor")
CLOTH = {"folds": 1.0, "wear": 0.35, "dirt": 0.25, "torn": 0.0, "stains": 0.0, "loose": 0.0}


def ready() -> None:
    if np is None:
        raise InputError(HINT)


# ---------------------------------------------------------------- small image maths


def srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 1e-6, None) ** (1 / 2.4) - 0.055)


def linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def bright(x):
    return x @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def blur(x, radius: float):
    """A gaussian blur of a 2D array of floats."""
    img = Image.fromarray(np.asarray(x, np.float32))
    small = max(1, int(radius // 4))
    if small > 1:
        size = (max(1, img.width // small), max(1, img.height // small))
        img = img.resize(size, Image.Resampling.BOX)
    steps = max(1, round(radius / small))
    a = np.asarray(img, np.float32)
    kernel = np.exp(-0.5 * (np.arange(-2 * steps, 2 * steps + 1) / steps) ** 2)
    kernel = (kernel / kernel.sum()).astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (2 * steps, 2 * steps)
        wide = np.pad(a, pad, mode="edge")
        a = sum(k * np.take(wide, range(i, i + a.shape[axis]), axis) for i, k in enumerate(kernel))
    if small > 1:
        a = np.asarray(
            Image.fromarray(a).resize((x.shape[1], x.shape[0]), Image.Resampling.BICUBIC),
            np.float32,
        )
    return a


def noise(p, seed: int = 0):
    """Smooth noise from -1 to 1 at points (..., 3)."""
    table = np.random.default_rng(seed).random(4096, np.float32) * 2 - 1
    cell = np.floor(p).astype(np.int32)
    f = (p - cell).astype(np.float32)
    f = f * f * (3 - 2 * f)
    out = 0
    for corner in range(8):
        d = (corner & 1, corner >> 1 & 1, corner >> 2)
        x, y, z = (cell[..., axis] + d[axis] for axis in range(3))
        spot = x * 73 + y * 1543 + z * 3001
        share = 1
        for axis in range(3):
            share = share * (f[..., axis] if d[axis] else 1 - f[..., axis])
        out = out + share * table[(spot ^ spot >> 7) & 4095]
    return out


def cloudy(p, seed: int = 0, octaves: int = 3):
    return sum(noise(p * 2**k, seed + k) / 2**k for k in range(octaves)) / 1.6


def step(low: float, high: float, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def picture(rgb, quality: int = 90, alpha=None) -> bytes:
    """rgb (and alpha) from 0 to 1 as a JPEG, or a PNG with alpha."""
    data = np.clip(np.asarray(rgb) * 255 + 0.5, 0, 255).astype(np.uint8)
    out = io.BytesIO()
    if alpha is None:
        Image.fromarray(data).save(out, "JPEG", quality=quality, subsampling=0)
    else:
        alpha = np.clip(np.asarray(alpha) * 255 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(np.dstack([data, alpha])).save(out, "PNG")
    return out.getvalue()


def load(path, size, box=None, alpha=False):
    """A picture file as floats from 0 to 1, cut to box (shares of it) and resized to (w, h)."""
    with Image.open(path) as img:
        img = img.convert("RGBA" if alpha else "RGB")
        if box:
            img = img.crop(
                (
                    round(box[0] * img.width),
                    round(box[1] * img.height),
                    round(box[2] * img.width),
                    round(box[3] * img.height),
                )
            )
        if img.size != tuple(size):
            img = img.resize(size, Image.Resampling.LANCZOS)
        return np.asarray(img, np.float32) / 255


# ---------------------------------------------------------------- painting on the real shape


class Canvas:
    """For every pixel of a texture, the place on the body it covers."""

    def __init__(self, surface: Surface, size: tuple, extra=None) -> None:
        w, h = size
        points = np.asarray(surface.points, np.float32)
        normals = np.asarray(surface.normals(), np.float32)
        rows = [points, normals]
        if extra is not None:
            rows.append(np.asarray(extra, np.float32).reshape(len(points), -1))
        values = np.concatenate(rows, 1)
        self.size, self.cover = size, np.zeros((h, w), bool)
        self.data = np.zeros((h, w, values.shape[1]), np.float32)
        uvs = np.asarray(surface.uvs, np.float32) * (w, h) - 0.5
        for tri in surface.triangles():
            self.triangle(uvs[[t for _, t in tri]], values[[p for p, _ in tri]])
        self.spread()
        self.place, self.normal = self.data[..., :3], self.data[..., 3:6]
        self.extra = self.data[..., 6:]
        # metres covered by one pixel, across and down
        self.across = self.metres(1)
        self.down = self.metres(0)

    def triangle(self, uv, values) -> None:
        w, h = self.size
        low, high = np.floor(uv.min(0)).astype(int), np.ceil(uv.max(0)).astype(int)
        x0, y0, x1, y1 = max(low[0], 0), max(low[1], 0), min(high[0], w - 1), min(high[1], h - 1)
        if x1 < x0 or y1 < y0:
            return
        (ax, ay), (bx, by), (cx, cy) = uv
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-9:
            return
        x, y = np.arange(x0, x1 + 1)[None, :], np.arange(y0, y1 + 1)[:, None]
        b = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / area
        c = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / area
        a = 1 - b - c
        inside = (a > -0.02) & (b > -0.02) & (c > -0.02)
        if inside.any():
            mixed = a[..., None] * values[0] + b[..., None] * values[1] + c[..., None] * values[2]
            self.data[y0 : y1 + 1, x0 : x1 + 1][inside] = mixed[inside]
            self.cover[y0 : y1 + 1, x0 : x1 + 1] |= inside

    def spread(self, rounds: int = 6) -> None:
        """Carry the edge of every island outwards, so that filtering never reads a gap."""
        known = self.cover.copy()
        for _ in range(rounds):
            for way in ((0, 1), (0, -1), (1, 1), (1, -1)):
                near = np.roll(known, way[1], way[0]) & ~known
                self.data[near] = np.roll(self.data, way[1], way[0])[near]
                known |= near
        self.known = known

    def metres(self, axis: int):
        d = np.linalg.norm(np.roll(self.place, -1, axis) - self.place, axis=-1)
        good = self.cover & np.roll(self.cover, -1, axis) & (d < 0.02)
        usual = float(np.median(d[good])) if good.any() else 0.001
        return np.clip(np.where(good, d, usual), usual * 0.3, usual * 4)

    def slopes(self, height):
        """The slope of a relief given in metres, across and down the texture."""
        sx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / (2 * self.across)
        sy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / (2 * self.down)
        inner = (
            self.known
            & np.roll(self.known, 1, 0)
            & np.roll(self.known, -1, 0)
            & np.roll(self.known, 1, 1)
            & np.roll(self.known, -1, 1)
        )
        return sx * inner, sy * inner


def bend(sx, sy):
    """A normal map from slopes: X along U, Y up the picture, as glTF wants it."""
    n = np.dstack([-sx, sy, np.ones_like(sx)])
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def unbend(normal):
    n = normal * 2 - 1
    z = np.clip(n[..., 2], 0.2, 1)
    return -n[..., 0] / z, n[..., 1] / z


def halve(x):
    return (
        x[: x.shape[0] // 2 * 2, : x.shape[1] // 2 * 2]
        .reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1)
        .mean((1, 3))
    )


# ---------------------------------------------------------------- skin


def skin_maps(canvas: Canvas, photo, person, marks: dict, rough: float, head: bool) -> dict:
    """The colour, relief and roughness of the skin. photo is sRGB from 0 to 1."""
    p, tone = canvas.place, linear(photo)
    lum = bright(photo)
    fine, wide = lum - blur(lum, 2.5), blur(lum, 2.5) - blur(lum, 14)
    texel = float(np.median(canvas.across))
    pores = (
        noise(p / max(0.0011, texel * 2.2), 3) * 0.6 + noise(p / max(0.0021, texel * 4), 5) * 0.5
    )
    # a dark line in the photograph is a crease in the skin; stubble is dark too, so it is capped
    relief = (
        np.clip(fine, -0.06, 0.04) * 0.0035
        + np.clip(wide, -0.1, 0.06) * 0.007
        + pores * 0.00005 * (1 if head else 1.6)
    )
    sx, sy = canvas.slopes(relief)
    rig = person.rig
    eyes = [np.asarray(rig.world[rig[f"eye_{s}"]], np.float32) for s in "LR"]
    size = person.height / 1.75
    dry = rough + 0.05 * cloudy(p * 60, 9)
    if head:
        box = person.head_box()
        zero, one = np.asarray(box((0, 0, 0))), np.asarray(box((1, 1, 1)))
        q = p * (one - zero) + zero
        oily = (
            np.exp(-((q[..., 0] / 0.28) ** 2))
            * step(0.25, 0.6, q[..., 1])
            * step(0.3, 0.8, q[..., 2])
        )
        dry = dry - 0.12 * oily
        red = tone[..., 0] / np.clip(tone[..., 1], 0.01, None)
        lips = step(1.9, 2.6, red) * step(0.12, 0.2, q[..., 1]) * step(0.42, 0.34, q[..., 1])
        dry = dry - 0.14 * lips
    dry = dry - 0.6 * np.clip(pores, -1, 0) * 0.06
    if marks.get("pallor"):
        grey = bright(tone)[..., None] * np.array([0.98, 1.0, 1.03])
        tone = tone + (grey - tone) * marks["pallor"] * 0.8
    if marks.get("veins"):
        lines = 1 - np.abs(noise(p * 34 + 0.5 * noise(p * 60, 4)[..., None], 21)) * 7
        lines = np.maximum(lines, 0.7 - np.abs(noise(p * 75, 23)) * 7)
        where = step(-0.1, 0.5, cloudy(p * 14, 25)) * np.clip(blur(np.clip(lines, 0, 1), 1.2), 0, 1)
        tone = tone * (1 - where[..., None] * marks["veins"] * np.array([0.62, 0.45, 0.3]))
    if marks.get("sockets") and head:
        far = (
            np.minimum(
                *(np.linalg.norm((p - e) * np.array([0.85, 1.1, 0.6]), axis=-1) for e in eyes)
            )
            / size
        )
        hollow = step(0.036, 0.014, far) * (0.8 + 0.3 * cloudy(p * 120, 31)) * marks["sockets"]
        tone = tone * (1 - np.clip(hollow, 0, 1)[..., None] * np.array([0.68, 0.84, 0.8]))
        dry = dry - 0.1 * hollow
    if marks.get("grime"):
        ends = [
            np.asarray(rig.world[rig[j]], np.float32)
            for j in ("middle2_L", "middle2_R", "foot_L", "foot_R", "shin_L", "shin_R")
        ]
        near = np.maximum.reduce(
            [np.exp(-((np.linalg.norm(p - e, axis=-1) / (0.13 * size)) ** 2)) for e in ends]
        )
        spots = cloudy(p * 18, 41, 4) + cloudy(p * 70, 43) * 0.5
        dirt = np.clip(step(0.25, 0.9, spots) * 0.75 + near * step(-0.5, 0.6, spots), 0, 1)
        dirt = dirt * marks["grime"]
        tone = tone + (np.array([0.035, 0.026, 0.017]) - tone) * (dirt * 0.85)[..., None]
        dry = dry + 0.2 * dirt
    if marks.get("blood") and head:
        jaw = np.asarray(rig.world[rig["jaw"]], np.float32)
        front = np.array([0, eyes[0][1] - 0.068 * size, jaw[2] + 0.09 * size], np.float32)
        d = np.linalg.norm((p - front) * np.array([1, 0.55, 0.6]), axis=-1) / size
        runs = noise(p * np.array([210, 14, 90]), 51) * 0.5 + cloudy(p * 45, 53)
        wet = step(0.0, 0.14, runs * 0.75 + (0.030 - d) * 18) * step(
            0.03, 0.012, p[..., 1] - front[1]
        )
        wet = wet * marks["blood"]
        tone = tone + (np.array([0.045, 0.004, 0.003]) - tone) * (wet * 0.96)[..., None]
        dry = dry - 0.25 * wet
    dry = np.clip(dry, 0.2, 0.95)
    return {
        "base": srgb(np.clip(tone, 0, 1)),
        "normal": bend(sx, sy),
        "orm": np.dstack([np.ones_like(dry), dry, np.zeros_like(dry)]),
    }


# ---------------------------------------------------------------- clothes


def limbs(rig) -> list[tuple]:
    out = []
    for s in "LR":
        out += [
            (f"upperarm_{s}", f"forearm_{s}"),
            (f"forearm_{s}", f"hand_{s}"),
            (f"thigh_{s}", f"shin_{s}"),
            (f"shin_{s}", f"foot_{s}"),
        ]
    return [tuple(np.asarray(rig.world[rig[j]], np.float32) for j in pair) for pair in out]


def folds(p, person, dress: bool):
    """The relief of cloth in metres: pressed together at the joints, long where it hangs."""
    rig, size = person.rig, person.height / 1.75
    p = p / size
    level = {j: rig.world[rig[j]][1] / size for j in ("hips", "chest", "neck", "shin_L")}
    out = np.zeros(p.shape[:-1], np.float32)
    share = np.zeros_like(out)
    warp = np.stack([noise(p * 7, 60 + k) for k in range(3)], -1) * 0.02
    q = p + warp
    pairs = limbs(rig)
    for k, (a, b) in enumerate(pairs):
        if dress and k % 4 > 1:
            continue
        a, b = a / size, b / size
        way = b - a
        length = float(np.linalg.norm(way))
        way = way / length
        along = (q - a) @ way
        off = q - a - along[..., None] * way
        near = (
            np.exp(-((np.linalg.norm(off, axis=-1) / 0.11) ** 4))
            * step(-0.05, 0.03, along)
            * step(length + 0.05, length - 0.03, along)
        )
        side = off + 0.45 * along[..., None] * np.array([0, 0, 1])  # folds run slightly askew
        spot = np.stack([along * 27, side[..., 2] * 9, side[..., 0] * 9], -1)
        ridge = 1 - np.abs(noise(spot, 70 + k)) * 2
        joint = length if k % 2 == 0 else 0.0  # the elbow or the knee
        press = np.exp(-(((along - joint) / 0.085) ** 2))
        press = press + 0.6 * np.exp(-(((along - (0 if k % 2 == 0 else length)) / 0.07) ** 2))
        out += near * ridge * (0.0009 + 0.0040 * press)
        share += near
    trunk = np.clip(1 - share, 0, 1)
    around = np.arctan2(p[..., 0], p[..., 2]) * 0.14
    waist = np.exp(-(((p[..., 1] - level["hips"] - 0.1) / 0.09) ** 2))
    flat = np.stack([around * 9, p[..., 1] * 21 + around * 7, p[..., 2] * 3], -1)
    out += trunk * (1 - np.abs(noise(flat, 81)) * 2) * (0.0012 + 0.0030 * waist)
    if dress:
        hang = step(level["chest"], level["hips"] - 0.15, p[..., 1])
        drape = np.stack([around * 34, p[..., 1] * 1.6, np.zeros_like(around)], -1)
        out += trunk * hang * noise(drape, 83) * 0.011
        out += trunk * noise(np.stack([around * 60, p[..., 1] * 5, around * 0], -1), 85) * 0.0022
    return out * size


def parts(surface: Surface) -> np.ndarray:
    """For every point, the height of the middle of the piece of cloth it belongs to."""
    group = list(range(len(surface.points)))

    def top(i):
        while group[i] != i:
            group[i] = group[group[i]]
            i = group[i]
        return i

    for face in surface.faces:
        first = top(face[0])
        for i in face[1:]:
            group[top(i)] = first
    group = np.array([top(i) for i in range(len(group))])
    y = np.asarray(surface.points)[:, 1]
    total = np.zeros(len(y))
    count = np.bincount(group, minlength=len(y))
    np.add.at(total, group, y)
    return (total / np.maximum(count, 1))[group]


def cloth_maps(
    canvas: Canvas,
    photo,
    normal,
    person,
    colours: dict,
    look: dict,
    rough: float,
    dress: bool,
    shoes: bool = False,
) -> dict:
    """The colour, relief, roughness and holes of a garment.

    colours: linear colours for "top" and "bottom"; None keeps the photograph's own colour."""
    p, size = canvas.place, person.height / 1.75
    tone = linear(photo)
    lum = bright(tone)
    waist = person.rig.world[person.rig["hips"]][1] + 0.02 * size
    upper = canvas.extra[..., 0] > waist
    for name, where in (("top", upper), ("bottom", ~upper)):
        colour, area = colours.get(name), where & canvas.cover
        if colour is None or not area.any():
            continue
        shade = lum / max(1e-3, float(np.median(lum[area])))
        shade = np.clip(shade, 0.25, 2.2)[..., None] ** 0.8
        tone = np.where(where[..., None], np.asarray(colour, np.float32) * shade, tone)
    height = folds(p, person, dress) * look["folds"] if not shoes else np.zeros(p.shape[:2])
    detail = lum - blur(lum, 2.0)
    height = height + np.clip(detail, -0.08, 0.08) * 0.003
    sx, sy = canvas.slopes(height)
    if normal is not None:
        nx, ny = unbend(normal)
        sx, sy = sx + nx * 1.5, sy + ny * 1.5
    # where the relief is hollow it is dark, where it stands out it is worn
    hollow = (np.roll(sx, -1, 1) - np.roll(sx, 1, 1)) + (np.roll(sy, -1, 0) - np.roll(sy, 1, 0))
    hollow = hollow * canvas.cover
    curve = blur(hollow, 1.2) * 0.9 + blur(hollow, 5) * 1.6
    cavity = np.clip(1 - np.clip(curve, 0, 0.45), 0, 1)
    ridge = np.clip(-curve * 1.5, 0, 0.6)
    mottled = cloudy(p * 9, 91, 4)
    tone = tone * (1 + 0.16 * mottled + 0.10 * noise(p / 0.0035, 93))[..., None]
    worn = np.clip(ridge * 1.6 * (0.5 + step(-0.4, 0.6, mottled)), 0, 1) * look["wear"]
    pale = bright(tone)[..., None] * 1.7 + 0.03
    tone = tone + (pale - tone) * worn[..., None] * 0.7
    tone = tone * (cavity[..., None] ** 0.9)
    dirt = step(0.55 * size, 0.0, p[..., 1]) * 0.8 + step(0.15, 0.9, cloudy(p * 6, 95, 4)) * 0.8
    dirt = np.clip(dirt * (0.55 + 0.6 * cloudy(p * 25, 97, 3)) + (1 - cavity) * 0.4, 0, 1)
    tone = tone + (np.array([0.075, 0.057, 0.037]) - tone) * (dirt * look["dirt"])[..., None]
    dry = rough + 0.08 * mottled - 0.12 * worn
    if look["stains"]:
        blot = cloudy(p * 7 + 3, 101, 4) + 0.35 * cloudy(p * 30, 103)
        rim = np.exp(-(((blot - 0.32) / 0.035) ** 2)) * 0.55 + step(0.3, 0.42, blot) * 0.6
        tone = tone * (1 - (rim * look["stains"])[..., None] * np.array([0.42, 0.56, 0.74]))
        old = step(0.42, 0.6, cloudy(p * 8 + 9, 105, 4) + 0.3 * noise(p * 50, 107))
        tone = (
            tone + (np.array([0.06, 0.010, 0.006]) - tone) * (old * look["stains"] * 0.8)[..., None]
        )
    out = {
        "base": srgb(np.clip(tone, 0, 1)),
        "normal": bend(sx, sy),
        "orm": np.dstack([cavity, np.clip(dry, 0.25, 1), np.zeros_like(dry)]),
    }
    if look["torn"]:
        low = canvas.extra[..., 1]  # metres above the hem straight below
        ragged = 0.5 + 0.5 * noise(
            np.stack([p[..., 0] * 38, p[..., 1] * 5, p[..., 2] * 38], -1), 111
        )
        ragged = ragged * 0.6 + 0.4 * (0.5 + 0.5 * noise(p * np.array([120, 14, 120]), 113))
        gone = low < ragged**2 * 0.17 * look["torn"] * size
        holes = cloudy(p * 13 + 5, 115, 4) > 0.95 - 0.25 * look["torn"]
        out["alpha"] = np.where(gone | holes, 0.0, 1.0)
        frayed = step(0.03, 0.0, low - ragged**2 * 0.17 * look["torn"] * size)
        out["base"] = out["base"] * (1 - 0.35 * frayed[..., None])
    return out


# ---------------------------------------------------------------- hair


def strands(size: int, seed: int = 7):
    """Four cards of hair side by side: the brightness and the holes between the strands."""
    h, w = size * 4, size * 4
    rng = np.random.default_rng(seed)
    grey, alpha = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    card, y = w // 4, np.arange(h)
    for c in range(4):
        count = (46, 38, 26, 16)[c]
        for _ in range(count):
            u = rng.random()
            root = rng.random() * 0.05 if rng.random() < 0.4 else 0.35 + rng.random() * 0.12
            long = 1 - abs(u * 2 - 1) ** 3 * 0.45 - rng.random() * 0.4
            sway, phase = rng.normal(0, 0.05), rng.random() * 6
            t = y / h
            x = (0.08 + 0.84 * u) + sway * t**2 + 0.012 * np.sin(t * 7 + phase)
            x = (x + (0.5 - x) * t**2 * 0.30) * card
            thick = (1.3 + rng.random() * 1.3) * w / 1024 * np.clip(1.2 - t, 0.35, 1)
            shown = (t >= root) & (t <= long)
            shade = 0.45 + 0.55 * rng.random()
            for dx in range(-3, 4):
                col = np.floor(x).astype(int) + dx
                fill = np.clip(thick - np.abs(col + 0.5 - x) + 0.5, 0, 1) * shown
                ok = (col >= 1) & (col < card - 1) & (fill > 0)
                rows, cols = y[ok], col[ok] + c * card
                f = fill[ok]
                grey[rows, cols] = grey[rows, cols] * (1 - f) + shade * f
                alpha[rows, cols] = np.maximum(alpha[rows, cols], f)
    # the colour runs on under the holes, or the edges of the strands turn black at a distance
    soft_a, soft_g = blur(alpha, 3), blur(grey * alpha, 3)
    full = np.where(alpha > 0.5, grey, soft_g / np.maximum(soft_a, 0.02))
    return np.clip(full, 0.2, 1), alpha


def hair_picture(path, size: int, colour):
    """A photograph of hair (left three quarters) and the strand cards (right), in one colour."""
    wide, side = size * 3 // 4, size // 4
    photo = load(path, (wide, size), alpha=True)
    rgb, alpha = linear(photo[..., :3]), photo[..., 3]
    lum = bright(rgb)
    shown = alpha > 0.5
    lum = lum / max(1e-3, float(np.median(lum[shown]))) if shown.any() else lum
    grey, holes = strands(side)
    grey = np.asarray(Image.fromarray(grey).resize((side, size), Image.Resampling.LANCZOS))
    holes = np.asarray(Image.fromarray(holes).resize((side, size), Image.Resampling.LANCZOS))
    if colour is None:
        tint = np.median(rgb[shown], 0) if shown.any() else np.array([0.1, 0.07, 0.05])
    else:
        tint = np.asarray(colour, np.float32)
    tint = np.maximum(tint, 0.011)  # real black hair still gives back about one hundredth
    # pale hair shows its shadows less: the light goes through the strands
    depth = 0.85 - 0.6 * float(np.clip(bright(tint) * 2.5, 0, 1))
    value = np.concatenate([np.clip(lum, 0.12, 3) ** depth, 0.45 + 1.1 * grey], 1)
    tone = value[..., None] * tint
    slope = np.clip((np.roll(value, -1, 1) - np.roll(value, 1, 1)), -0.8, 0.8)
    rise = np.clip((np.roll(value, -1, 0) - np.roll(value, 1, 0)), -0.4, 0.4)
    dry = np.clip(0.62 - 0.14 * (value - 1), 0.36, 0.8)
    return {
        "base": srgb(np.clip(tone, 0, 1)),
        "alpha": np.concatenate([alpha, holes], 1),
        "normal": bend(slope, rise * 0.5),
        "orm": np.dstack([np.clip(value, 0.4, 1), dry, np.zeros_like(dry)]),
    }


def uv_of(surface: Surface):
    uvs = np.asarray(surface.uvs, np.float32)
    return uvs[np.array([[t for _, t in tri] for tri in surface.triangles()])]


def scatter(points, tris, count: int, rng, uvs):
    """count random places on a mesh: positions, their triangles and their texture places."""
    a, b, c = (points[tris[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pick = rng.choice(len(tris), count, p=area / area.sum())
    u, v = np.sqrt(rng.random(count)), rng.random(count)
    shares = np.stack([1 - u, u * (1 - v), u * v], 1)
    return (
        (
            shares[:, 0, None] * a[pick]
            + shares[:, 1, None] * b[pick]
            + shares[:, 2, None] * c[pick]
        ),
        pick,
        (shares[..., None] * uvs[pick]).sum(1),
    )


def closest(spots, points):
    out = np.empty(len(spots), int)
    square = (points**2).sum(1)
    for i in range(0, len(spots), 256):
        out[i : i + 256] = (square - 2 * spots[i : i + 256] @ points.T).argmin(1)
    return out


def hair_cards(hair: Surface, skin: Surface, person, look: dict, alpha) -> Surface:
    """Strips of strands over a hair model: they break its outline and hide its hard edge."""
    rng = np.random.default_rng(11)
    size = person.height / 1.75
    base = np.asarray(hair.points, np.float32)
    normal = np.asarray(hair.normals(), np.float32)
    head = np.asarray(person.rig.world[person.rig["head"]], np.float32)
    crown = np.array([0, base[:, 1].max(), head[2] - 0.01 * size], np.float32)
    middle = crown - np.array([0, 0.085 * size, -0.005 * size], np.float32)
    flip = ((base - middle) * normal).sum(1) < 0
    flip &= base[:, 1] > head[1]
    normal[flip] *= -1
    tris = np.array([[p for p, _ in t] for t in hair.triangles()])
    outside = ((base[tris].mean(1) - middle) * normal[tris].mean(1)).sum(1) > 0
    tris = tris[outside] if outside.sum() > 50 else tris
    long = base[:, 1].min() < person.rig.world[person.rig["neck"]][1] + 0.02 * size
    count = int(look.get("count", 1100 if long else 1700))
    length = float(look.get("length", 0.20 if long else 0.034)) * size
    parts_n = 6 if long else 3
    if long:  # the outer side is the one away from the neck, whatever way the strip was drawn
        flat = base - (0, 0, head[2] - 0.01 * size)
        out_ = (flat[:, 0] * normal[:, 0] + flat[:, 2] * normal[:, 2]) < 0
        normal[out_ & (base[:, 1] < crown[1] - 0.05 * size)] *= -1
    root, pick, uv = scatter(
        base,
        tris,
        count * 3,
        rng,
        uv_of(hair)[outside] if len(tris) == outside.sum() else uv_of(hair),
    )
    h, w = alpha.shape  # no strand grows where the photograph of the hair is empty
    grown = (
        alpha[
            np.clip((uv[:, 1] * h).astype(int), 0, h - 1),
            np.clip((uv[:, 0] * w).astype(int), 0, w - 1),
        ]
        > 0.8
    )
    root, pick = root[grown][:count], pick[grown][:count]
    count = len(root)
    n = normal[tris[pick]].mean(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    veil = float(look.get("veil", 0))
    if veil:  # strands that start along the hairline and fall over the face
        extra = int(170 * veil)
        # wet locks: strands gather in a few places and leave one eye and the mouth free
        locks = np.array([-0.060, -0.049, -0.032, 0.047, 0.061])
        x = (
            rng.choice(locks, extra, p=[0.24, 0.2, 0.22, 0.14, 0.2]) + rng.normal(0, 0.0035, extra)
        ) * size
        front = base[base[:, 1] > head[1]]
        spots = np.stack(
            [x, np.full(extra, crown[1] - 0.030 * size), np.full(extra, front[:, 2].max())], 1
        )
        spots[:, 1] -= rng.random(extra) * 0.02 * size
        body = np.asarray(skin.points, np.float32)
        at = closest(spots, body)
        root = np.concatenate([root, body[at] + (0, 0.004, 0.006)])
        n = np.concatenate([n, np.asarray(skin.normals(), np.float32)[at]])
        count += extra
    # what the strands may not enter: the head, neck and shoulders, and the hair below them
    body = np.asarray(skin.points, np.float32)
    keep = body[:, 1] > head[1] - 0.32 * size
    solid = np.concatenate([body[keep], base])
    solid_n = np.concatenate([np.asarray(skin.normals(), np.float32)[keep], normal])
    way = root - crown
    way[:, 1] *= 0.35
    way += (
        np.stack(
            [
                rng.normal(0, 0.016, count),
                np.full(count, -0.028 if not long else -0.16),
                np.full(count, 0.012 if not long else 0.0),
            ],
            1,
        )
        * size
    )
    way += rng.normal(0, 0.012, (count, 3)) * size
    reach = length * rng.uniform(0.65, 1.25, count)
    if not long:  # short along the hairline, where the skin shows between the strands
        rim = base[sorted({i for e in hair.border() for i in e})]
        if len(rim):
            gap = np.linalg.norm(root - rim[closest(root, rim)], axis=1)
            reach = reach * (0.45 + 0.55 * step(0.0, 0.03 * size, gap))
    if veil:
        reach[-extra:] = rng.uniform(0.17, 0.30, extra) * size
        way[-extra:] = np.stack(
            [rng.normal(0, 0.05, extra), np.full(extra, -1.0), np.zeros(extra)], 1
        )
    lift = float(look.get("lift", 0.0035 if long else 0.006)) * size
    path, bends = [root - n * 0.002 * size], [n]
    spot, facing = root.copy(), n
    for k in range(1, parts_n + 1):
        t = k / parts_n
        way = way - (way * facing).sum(1, keepdims=True) * facing
        way /= np.linalg.norm(way, axis=1, keepdims=True) + 1e-9
        spot = spot + way * (reach / parts_n)[:, None]
        at = closest(spot, solid)
        facing = solid_n[at]
        deep = ((spot - solid[at]) * facing).sum(1)
        gap = lift * (0.4 + (1.1 if long else 1.6) * t * rng.uniform(0.3, 1.2, count))
        far = np.linalg.norm(spot - solid[at], axis=1) > 0.035 * size
        spot = spot + facing * np.where(far & ~(deep < 0), 0, gap - deep)[:, None]
        if veil:  # hanging free in front of the face: straight down, never into it
            near = (
                np.abs(body[None, keep][0][:, None, :2] - spot[None, -extra:, :2]).max(-1)
                < 0.014 * size
            )
            wall = np.where(near, body[keep][:, None, 2], -9).max(0) + 0.007 * size
            spot[-extra:, 2] = np.maximum(wall, path[-1][-extra:, 2] - 0.004 * size)
            spot[-extra:, 0] = path[-1][-extra:, 0] + rng.normal(0, 0.0015, extra) * size
            spot[-extra:, 1] = path[-1][-extra:, 1] - reach[-extra:] / parts_n
            facing[-extra:] = (0, 0.1, 1)
        path.append(spot.copy())
        bends.append(facing)
        way = way + np.array([0, -0.9 if long else -0.16, 0])
    width = (0.026 if long else 0.017) * size * rng.uniform(0.7, 1.3, count)
    if veil:
        width[-extra:] = rng.uniform(0.007, 0.018, extra) * size
    kind = rng.integers(0, 4, count)
    out = Surface([], [], [], [], [], [])
    owner = [person.body.weights, hair.weights]
    anchor = closest(root, base)
    head_joint = person.rig["head"]
    whole = np.stack(path, 1)
    off = np.stack(
        [
            np.linalg.norm(whole[:, k] - base[closest(whole[:, k], base)], axis=1)
            for k in range(parts_n + 1)
        ],
        1,
    ).max(1)
    rising = (np.diff(whole[..., 1], axis=1) > 0.012 * size).any(1)
    stray = (off > (0.035 if long else 0.03) * size) | (long & rising)
    if veil:
        stray[-extra:] = False
    chosen = np.flatnonzero(~stray)
    for i in chosen:
        first = len(out.points)
        over_face = veil and i >= count - extra
        row = {head_joint: 1.0} if over_face or not long else owner[1][anchor[i]]
        turn = rng.uniform(-0.25, 0.25)
        for k in range(parts_n + 1):
            ahead = path[min(k + 1, parts_n)][i] - path[max(k - 1, 0)][i]
            side = np.cross(bends[k][i], ahead)
            side /= np.linalg.norm(side) + 1e-9
            side = side + bends[k][i] * turn
            t = k / parts_n
            half = side * width[i] * 0.5 * (1 - 0.35 * t)
            for s in (-1, 1):
                out.points.append(tuple(float(c) for c in path[k][i] + half * s))
                out.weights.append(
                    row
                    if k < 2 or not long or over_face
                    else owner[1][closest(path[k][i][None], base)[0]]
                )
                column = (kind[i] + (0.02 if s < 0 else 0.98)) / 4
                row_v = t if long else 0.35 + 0.65 * t  # short cards show the ends of the strands
                out.uvs.append((0.75 + 0.25 * column, row_v * 0.985 + 0.008))
                shade = 0.62 + 0.38 * t
                out.colours.append((shade, shade, shade))
            if k:
                a = first + 2 * k
                out.faces.append((a, a + 1, a - 1, a - 2))
                out.corners.append(out.faces[-1])
    out.bends = [
        tuple(float(c) for c in bends[k][i])
        for i in chosen
        for k in range(parts_n + 1)
        for _ in (0, 1)
    ]
    return out


# ---------------------------------------------------------------- shade


def sky(surfaces: list[Surface], cell: float) -> list:
    """For every point of every surface, the share of the space around it that is open."""
    points = [np.asarray(s.points, np.float32) for s in surfaces]
    low = np.concatenate(points).min(0) - 0.3
    shape = np.ceil((np.concatenate(points).max(0) + 0.3 - low) / cell).astype(int)
    full = np.zeros(shape, bool)
    for s, p in zip(surfaces, points):
        tris = np.array([[i for i, _ in t] for t in s.triangles()])
        for a, b in (
            (0, 0),
            (0.5, 0),
            (0, 0.5),
            (0.5, 0.5),
            (0.33, 0.33),
            (1, 0),
            (0, 1),
            (0.25, 0.25),
            (0.75, 0.1),
            (0.1, 0.75),
        ):
            spot = p[tris[:, 0]] * (1 - a - b) + p[tris[:, 1]] * a + p[tris[:, 2]] * b
            at = ((spot - low) / cell).astype(int)
            full[at[:, 0], at[:, 1], at[:, 2]] = True
    k = np.arange(48) + 0.5
    polar, turn = np.arccos(1 - 2 * k / 48), math.pi * (1 + 5**0.5) * k
    ways = np.stack([np.sin(polar) * np.cos(turn), np.cos(polar), np.sin(polar) * np.sin(turn)], 1)
    out = []
    for s, p in zip(surfaces, points):
        n = np.asarray(getattr(s, "bends", None) or s.normals(), np.float32)
        light, total = np.zeros(len(p)), np.zeros(len(p))
        for way in ways.astype(np.float32):
            face = n @ way
            use = face > 0.05
            clear = np.ones(len(p), bool)
            for far in np.array([2.2, 3.4, 5, 7, 10, 14, 20]) * cell:
                at = ((p + n * cell * 1.2 + way * far - low) / cell).astype(int)
                at = np.clip(at, 0, shape - 1)
                clear &= ~full[at[:, 0], at[:, 1], at[:, 2]]
            light += np.where(use & clear, face, 0)
            total += np.where(use, face, 0)
        out.append(light / np.maximum(total, 1e-6))
    return out


def hem(surface: Surface) -> np.ndarray:
    """For every point, metres above the lowest edge of the cloth in its direction."""
    p = np.asarray(surface.points)
    edge = sorted({i for e in surface.border() for i in e})
    if not edge:
        return np.full(len(p), 9.0)
    rim = p[edge]
    rim = rim[rim[:, 1] < p[:, 1].min() + 0.25 * np.ptp(p[:, 1])]
    if not len(rim):
        return np.full(len(p), 9.0)
    turn = np.arctan2(p[:, 0], p[:, 2])
    rim_turn = np.arctan2(rim[:, 0], rim[:, 2])
    gap = np.abs((turn[:, None] - rim_turn[None] + math.pi) % (2 * math.pi) - math.pi)
    return p[:, 1] - rim[gap.argmin(1), 1]


def loosen(surface: Surface, person, amount: float) -> None:
    """Cloth that hangs from the chest instead of holding the waist."""
    rig, p = person.rig, np.asarray(surface.points, np.float64)
    top, low = rig.world[rig["chest"]][1], rig.world[rig["hips"]][1] - 0.04 * person.height
    axis = rig.world[rig["spine"]]
    owner = [rig.names[max(row, key=row.get)] for row in surface.weights]
    middle = ("hips", "spine", "chest", "neck", "thigh_L", "thigh_R")
    trunk = np.array([o in middle for o in owner])
    flat = p[:, [0, 2]] - (axis[0], axis[2])
    turn, far = np.arctan2(flat[:, 0], flat[:, 1]), np.hypot(*flat.T)

    def ring(level):
        near = trunk & (np.abs(p[:, 1] - level) < 0.035 * person.height)
        bins = np.linspace(-math.pi, math.pi, 25)
        middle = (bins[1:] + bins[:-1]) / 2
        gap = np.abs((turn[None] - middle[:, None] + math.pi) % (2 * math.pi) - math.pi)
        wide = np.where(near[None] & (gap < 0.3), far[None], 0).max(1)
        full = wide > 0
        return np.interp(turn, middle[full], wide[full], period=2 * math.pi) if full.any() else far

    upper, under = ring(top), ring(low)
    t = np.clip((top - p[:, 1]) / (top - low), 0, None)
    wanted = np.where(t < 1, upper + (under - upper) * t, under * (1 + 0.10 * (t - 1)))
    grow = np.maximum(wanted / np.maximum(far, 1e-6), 1)
    grow = 1 + (grow - 1) * amount * trunk * step(0, 0.25, t)
    p[:, 0] = axis[0] + flat[:, 0] * grow
    p[:, 2] = axis[2] + flat[:, 1] * grow
    surface.points = [tuple(float(c) for c in row) for row in p]

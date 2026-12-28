"""A person of human_model.py with the close finish: see model_close.py. Not a command."""

from __future__ import annotations

import human_model
import make_model as base
import model_close as close
import model_packs as packs
import numpy as np
from make_model import FLOAT, InputError
from model_skin import Surface

LIDS = {"eye-left-closure": 1.0, "eye-right-closure": 1.0}
FACES = {"blink": LIDS, "talk": {"mouth-open": 0.45, "mouth-part-later": 0.3}}
STYLE = {"count", "length", "lift", "veil"}


class ClosePerson(human_model.Person):
    """Collects every surface first, because the shade of each one depends on all the others."""

    def __init__(self, spec: dict, name: str, texture: int = 512, detail: int = 1024) -> None:
        close.ready()
        self.detail, self.later, self.faces_out = detail, [], []
        self.marks = self.table("skin_marks", dict.fromkeys(close.MARKS, 0.0), spec)
        self.look = self.table("cloth", close.CLOTH, spec)
        self.style = spec.get("hair_style", {})
        if not isinstance(self.style, dict) or set(self.style) - STYLE:
            raise InputError(f"hair_style has {', '.join(sorted(STYLE))}")
        super().__init__(spec, name, texture)

    @staticmethod
    def table(key: str, usual: dict, spec: dict) -> dict:
        given = spec.get(key, {})
        if not isinstance(given, dict) or set(given) - set(usual):
            raise InputError(f"{key} has {', '.join(usual)}")
        return {k: human_model.number(given, k, v, 0, 2) for k, v in usual.items()}

    # ------------------------------------------------ surfaces, kept until all are known

    def later_add(
        self,
        surface: Surface,
        material: int,
        normals=None,
        shade: float = 1.0,
        moves: dict | None = None,
    ) -> None:
        self.later.append((surface, material, normals, shade, moves))

    def dress(self) -> None:
        self.sheet.add, write = self.later_add, self.sheet.add
        try:
            super().dress()
        finally:
            del self.sheet.add
        solid = [s for s, _, _, shade, _ in self.later if shade]
        light = iter(close.sky(solid, 0.009 * self.height / 1.75))
        for surface, material, normals, shade, moves in self.later:
            if shade:
                open_ = 0.22 + 0.78 * np.clip(next(light) * 1.25, 0, 1) ** shade
                old = (
                    np.asarray(surface.colours if surface.colours else [(1, 1, 1)]) * open_[:, None]
                )
                surface.colours = [tuple(float(c) for c in row) for row in old]
            before = len(self.sheet.primitives)
            write(surface, material, normals or getattr(surface, "bends", None))
            if moves is not None and len(self.sheet.primitives) > before:
                self.targets(self.sheet.primitives.pop(), surface, moves)

    def targets(self, primitive: dict, surface: Surface, moves: dict) -> None:
        """The morph targets of one part of the face, in the order the writer stored its points."""
        order = list(
            dict.fromkeys(
                pair if surface.uvs else pair[0] for tri in surface.triangles() for pair in tri
            )
        )
        rows = [pair[0] for pair in order] if surface.uvs else order
        primitive["targets"] = [
            {
                "POSITION": self.sheet.out.accessor(
                    [tuple(float(c) for c in moved[i]) for i in rows],
                    "VEC3",
                    FLOAT,
                    base.ARRAY_BUFFER,
                    bounds=True,
                )
            }
            for moved in moves.values()
        ]
        self.faces_out.append(primitive)

    def face_parts(self) -> tuple:
        return self.faces_out, tuple(self.expressions())

    def expressions(self) -> dict[str, dict]:
        wanted = {**FACES, **self.spec.get("faces", {})}
        for name, units in wanted.items():
            if not isinstance(units, dict):
                raise InputError(f"faces: {name} is an object of expression units")
        return {name: units for name, units in wanted.items() if units}

    def moved(self) -> dict[str, np.ndarray]:
        """How far every point of the body goes in each facial expression."""
        if not hasattr(self, "_moved"):
            self._moved = {}
            still, head = self.body.points, self.spec.get("size", {}).get("head", 1.0)
            for name, units in self.expressions().items():
                self.body.points = [(0.0, 0.0, 0.0)] * len(still)
                self.body.morph(
                    {
                        f"expression/units/{self.origin}/{unit}": float(v)
                        for unit, v in units.items()
                    }
                )
                self._moved[name] = np.asarray(self.body.points) * self.scale * head
            self.body.points = still
        return self._moved

    def fitted_moves(self, file: str) -> dict:
        _, d = packs.read_pack(self.body.folder / file)
        refs = np.asarray(d["refs"]).reshape(-1, 3)
        shares = np.asarray(d["weights"], np.float64).reshape(-1, 3)
        return {
            name: (moved[refs] * shares[..., None]).sum(1) for name, moved in self.moved().items()
        }

    # ------------------------------------------------ pictures

    def path(self, name: str):
        return self.body.folder / "textures" / name

    def paint(
        self,
        name: str,
        maps: dict,
        both: bool = False,
        mask: float | None = None,
        bump: float = 1.0,
        orm_down: int = 1,
    ) -> int:
        """A material from baked maps."""
        sheet, orm = self.sheet, maps["orm"]
        for _ in range(orm_down):
            orm = close.halve(orm)
        return sheet.material(
            name,
            (1, 1, 1),
            1.0,
            1.0,
            both=both,
            mask=mask,
            bump=bump,
            base=sheet.picture(
                f"{name}_colour", close.picture(maps["base"], 90, maps.get("alpha"))
            ),
            normal=sheet.picture(f"{name}_normal", close.picture(maps["normal"], 88)),
            orm=sheet.picture(f"{name}_orm", close.picture(orm, 85)),
        )

    # ------------------------------------------------ parts

    def wear(self, kind: str, name: str, colour=None, **more) -> None:
        item = self.item(kind, name)
        look = item["material"]
        if kind in ("eyebrows", "eyelashes"):
            surface, _, _ = self.body.fitted(item["file"])
            photo = close.load(self.path(look["diffuse"]), (256, 256), alpha=True)
            rgb = photo[..., :3]
            if colour:
                rgb = close.srgb(
                    np.broadcast_to(human_model.linear(self.palette.hex(colour)), rgb.shape) * 1.0
                )
            self.later_add(
                surface,
                self.sheet.material(
                    name,
                    (1, 1, 1),
                    0.7,
                    both=True,
                    blend=True,
                    base=self.sheet.picture(name, close.picture(rgb, alpha=photo[..., 3])),
                ),
                shade=0,
                moves=self.fitted_moves(item["file"]),
            )
            return
        surface, hidden, _ = self.body.fitted(item["file"])
        self.hidden |= hidden
        if kind == "hats":
            rows = sorted(p[1] for p in surface.points)
            self.band = rows[len(rows) // 3]
        if kind == "hair":
            self.hair(name, surface, look, colour)
            return
        shoes = kind != "outfits"
        size = self.detail // 2 if shoes else self.detail
        if self.look["loose"] and not shoes:
            close.loosen(surface, self, self.look["loose"])
        middle, edge = close.parts(surface), close.hem(surface)
        canvas = close.Canvas(surface, (size, size), np.stack([middle, edge], 1))
        photo = close.load(self.path(look["diffuse"]), (size, size))
        normal = close.load(self.path(look["normal"]), (size, size)) if look.get("normal") else None
        colours = colour if isinstance(colour, dict) else {"top": colour, "bottom": colour}
        if set(colours) - {"top", "bottom"}:
            raise InputError('outfit_colour is a colour, or {"top": colour, "bottom": colour}')
        colours = {
            k: human_model.linear(self.palette.hex(v)) if v else None for k, v in colours.items()
        }
        ys = [p[1] for p in surface.points]
        rig = self.rig
        dress = (
            not shoes
            and min(ys) < rig.world[rig["hips"]][1] - 0.06 * self.height
            and float(np.ptp(middle)) < 0.25 * self.height
            and not self.trousers(surface)
        )
        rough = {"outfits": 0.88, "hats": 0.9}.get(kind, 0.5)
        maps = close.cloth_maps(
            canvas,
            photo,
            normal,
            self,
            colours,
            {**self.look, **({"torn": 0.0, "stains": 0.0} if shoes else {})},
            rough,
            dress,
            shoes,
        )
        self.later_add(
            surface,
            self.paint(
                name, maps, both=look["doubleSided"] or dress, mask=0.5 if "alpha" in maps else None
            ),
            shade=0.8,
        )

    def trousers(self, surface: Surface) -> bool:
        """Does a garment go round each leg? A skirt has cloth between the shins."""
        knee = self.rig.world[self.rig["shin_L"]]
        row = [p[0] for p in surface.points if abs(p[1] - knee[1]) < 0.05 * self.height]
        return bool(row) and min(abs(x) for x in row) > 0.012 * self.height

    def hair(self, name: str, surface: Surface, look: dict, colour) -> None:
        if self.band is not None:
            surface = human_model.under(surface, self.band)
        if not surface.faces:
            return
        tint = human_model.linear(self.palette.hex(colour)) if colour else None
        maps = close.hair_picture(self.path(look["diffuse"]), self.detail, tint)
        cards = close.hair_cards(
            surface,
            self.body.skin_surface(set()),
            self,
            self.style,
            maps["alpha"][:, : self.detail * 3 // 4],
        )
        surface.uvs = [(u * 0.75, v) for u, v in surface.uvs]
        whole, first, first_uv = surface, len(surface.points), len(surface.uvs)
        bends = surface.normals() + cards.bends
        whole.colours = [(0.75, 0.75, 0.75)] * first + cards.colours
        whole.points = list(whole.points) + cards.points
        whole.weights = list(whole.weights) + cards.weights
        whole.uvs += cards.uvs
        whole.faces = list(whole.faces) + [tuple(i + first for i in f) for f in cards.faces]
        whole.corners = list(whole.corners) + [
            tuple(i + first_uv for i in f) for f in cards.corners
        ]
        whole.bends = bends
        self.later_add(whole, self.paint("hair", maps, both=True, mask=0.35), shade=0.7)

    def eyes(self) -> None:
        file = self.body.catalog["eyeMesh"]
        surface, _, _ = self.body.fitted(file)
        look = self.item("eyes", self.spec.get("eyes", "darkbrown"))["material"]
        photo = close.load(self.path(look["diffuse"]), (512, 512), alpha=True)
        tone, white = close.linear(photo[..., :3]), 0.62  # the white of an eye is never white
        red = self.marks["sockets"] * 0.25
        tone = tone * white * np.array([1.0, 1 - red, 1 - red])
        more = {}
        if self.spec.get("eye_glow"):
            more["glow"] = human_model.linear(self.palette.hex(self.spec["eye_glow"]))
        points = np.asarray(surface.points)
        eye = np.array(
            [self.rig.world[self.rig[f"eye_{'L' if x > 0 else 'R'}"]] for x in points[:, 0]]
        )
        up = (points - eye)[:, 1] / (0.0125 * self.height / 1.75)
        shade = np.clip(
            0.95 - 0.55 * close.step(0.05, 0.75, up) - 0.2 * close.step(-0.3, -0.9, up), 0, 1
        )
        surface.colours = [(float(s),) * 3 for s in shade]
        self.later_add(
            surface,
            self.sheet.material(
                "eyes",
                rough=0.08,
                mask=0.5,
                base=self.sheet.picture(
                    "eyes", close.picture(close.srgb(tone), alpha=photo[..., 3])
                ),
                **more,
            ),
            shade=0,
        )

    def skin(self) -> None:
        w, h = (round(self.detail * s) for s in (0.75, 1.375))
        look, tint, rough = self.skin_look()
        photo = self.path(look)
        whole = self.body.skin_surface(self.hidden)
        normals = whole.normals()
        u0, v0, u1, v1 = close.HEAD
        uv = np.asarray(whole.uvs)
        inside = (uv[:, 0] > u0) & (uv[:, 0] <= u1) & (uv[:, 1] > v0) & (uv[:, 1] < v1)
        head = [i for i, c in enumerate(whole.corners) if inside[list(c)].all()]
        chosen = set(head)
        rest = [i for i in range(len(whole.faces)) if i not in chosen]
        for name, rows, size in (("face", head, (w, h)), ("skin", rest, (self.detail,) * 2)):
            if not rows:
                continue
            is_face = name == "face"
            part = Surface(
                whole.points,
                [whole.faces[i] for i in rows],
                whole.weights,
                whole.uvs,
                [whole.corners[i] for i in rows],
            )
            if is_face:
                part.uvs = [((a - u0) / (u1 - u0), (b - v0) / (v1 - v0)) for a, b in whole.uvs]
            canvas = close.Canvas(part, size)
            maps = close.skin_maps(
                canvas,
                close.srgb(
                    close.linear(close.load(photo, size, close.HEAD if is_face else None))
                    * np.asarray(tint)
                ),
                self,
                self.marks,
                rough,
                is_face,
            )
            if not is_face:
                maps["normal"] = close.halve(maps["normal"])
            self.later_add(
                part, self.paint(name, maps), normals, 0.75, self.moved() if is_face else None
            )

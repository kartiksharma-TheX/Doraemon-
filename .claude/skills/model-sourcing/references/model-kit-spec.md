# Model kit spec

Contents: a small example, the file, placing a part, shapes, colours, realistic finish, joints and
rigs, clips, before a model is done, other tools that work without Blender.

`model_kit.py` turns one JSON file into one `.glb`. Metres, Y up, the model looks towards +Z, its
left side is +X. Keep the spec in `art-source/`; it is the source of the model.

## A small example

```json
{"name": "Signpost", "height": 1.6, "palette": {"iron": "#59606b"},
 "parts": [
  {"note": "post", "shape": "tube", "colour": "hair", "sides": 6,
   "path": [[0, 0, 0, 0.06], [0.02, 1.5, 0, 0.045]]},
  {"note": "board", "shape": "box", "colour": "hair+", "size": [0.7, 0.2, 0.05],
   "at": [0.2, 1.2, 0.06], "rot": [0, 0, 4]},
  {"note": "nails", "shape": "blob", "colour": "iron", "detail": 1, "radii": [0.02, 0.02, 0.02],
   "at": [0, 1.2, 0.09], "repeat": {"count": 2, "step": [0.3, 0.02, 0]}}]}
```

## The file

| Key | Meaning |
|---|---|
| `name`, `about` | The mesh name; one line for people. |
| `height` | Metres. The finished model is scaled to it (`--height` wins). |
| `palette` | Names to `#rrggbb`. The roles main, accent, skin, dark, hair and light come from `--bible` or `--palette` when given; other names stay as written and the report warns about them. |
| `base` | A `make_model.py` body to dress: `{"kind": "humanoid", "height": 1, "build": 1, "head": 1.3, "top": "hair", "seed": 3}`. Parts then hang on its joints. |
| `rig` | `biped`, `quadruped`, `spider`, `flyer`, `chain`, `swimmer`, `blob`, `float`, `vehicle` or `none`. Set by `base` when there is one. |
| `joints` | Name to `{"at": [x, y, z], "parent": "name"}`, the root first. |
| `parts` | The list of shapes. |
| `clips` | Extra clips, or `null` to remove a ready one. |
| `shading` | `flat` (default, faceted) or `smooth` for every part. |
| `finish`, `materials` | `realistic`, and what each colour is made of: see Realistic finish. |

## Placing a part

Order: `scale`, `rot`, `ring`, `repeat`, `at`, `anchor`, `mirror`.

| Key | Meaning |
|---|---|
| `at`, `rot`, `scale` | Position, degrees about X, Y, Z in that order, one factor or three. |
| `anchor` | A joint: `at` is measured from it, and the part moves with it unless `joint` says another. |
| `joint` | The joint that moves the part; `auto` shares it between the two nearest bones. |
| `mirror` | `true` adds the copy on the other side; joint names ending in `_L` and `_R` swap. |
| `repeat` | `{"count": 5, "step": [x, y, z], "turn": [x, y, z], "scale": 0.9}`: a row, a stair, a spine. |
| `ring` | `{"count": 8, "radius": 1.6, "axis": "y", "arc": 360, "start": 0}`: spokes, battlements, petals. |
| `colour`, `glow` | A colour; `glow: true` makes it give light (eyes, windows, crystals, engines). |
| `paint` | Rules over the colour, last wins: `{"axis": "y", "below": 0.3, "colour": "light"}`, `{"near": [x, y, z], "radius": 0.1, "colour": "accent"}`, `{"facing": [0, -1, 0], "colour": "light"}`. World positions before the final scaling. |
| `shading` | `flat` or `smooth` for this part. |
| `bump` | `[height, size]` in metres: uneven surface with lumps of that size (muscle, folds, rock). |
| `floats` | `true` when the part is meant to touch nothing. |

## Shapes

| Shape | Keys | Good for |
|---|---|---|
| `tube` | `path` of `[x, y, z, radius]` or `[x, y, z, rx, rz]`, `sides`, `caps` round or flat, `joints` (one per point), `spin` | Limbs, bodies, handles, horns, hulls, capes (a very flat one) |
| `lathe` | `profile` of `[y, radius]`, `sides` | Bottles, wheels, towers, crystals, flames |
| `box` | `size`, `bevel` (a small chamfer by default), `taper` of the top | Furniture, walls, armour plates, machines |
| `extrude` | `points` `[x, y]` around an outline (concave is fine), `depth`, `bevel` (half the depth gives an edge) | Blades, wings, roofs, fins, flags, car bodies |
| `blob` | `radii`, `detail` 1 to 4, `rough`, `seed` | Heads, rocks, eyes, bushes |
| `torus` | `radius`, `thickness`, `arc`, `sides`, `tube_sides` | Rings, tyres, handles, arches |
| `leaves` | `radii`, `count`, `leaf` `[length, width]`, `hollow` 0 to 1, `seed` | Tree crowns, bushes, tufts of grass |
| `blend` | `items`, `smooth` (metres of fusion), `detail` (cells along the longest side) | One skin over a whole creature |
| `use` | `model` (a recipe, or a `.json` path next to this spec), `colours` such as `{"main": "accent"}` | A weapon in a hand, props on a building |

A `blend` item is one of `{"ball": radius or [rx, ry, rz], "at": ...}`, `{"limb": [[x, y, z, r],
...]}` or `{"block": [x, y, z], "at": ..., "round": 0.02}`, with its own `joint`, `colour` and
`mirror`; `"cut": true` carves it out. Skin weights blend between the joints of neighbouring
items, so a blended creature bends without cracks. Triangles grow with the square of `detail`: 16
to 26 for a prop or a small creature, up to 60 for a hero.

## Colours

A role, a name of `palette` or `#rrggbb`, then any number of `+` (lighter) or `-` (darker):
`main-`, `steel++`. Two or three steps of one colour on neighbouring parts read as detail.

## Realistic finish

`"finish": "realistic"` in the spec, or `--finish realistic` on any recipe. Shapes get more
sides and rounded edges, every surface gets a PBR material (colour, normal and roughness textures
computed by the script, seamless), and creases are darkened. `materials` names the surface of a
palette colour; colours not named are guessed from their name (`skin`, `steel`, `bark`...).

```json
"materials": {"coat": "leather", "blade": {"surface": "metal", "rough": 0.4},
              "wall": {"folder": "free/castle_brick", "tile": 2}}
```

| Kind | Surfaces |
|---|---|
| Body | `skin`, `hair`, `fur`, `scales`, `bone` |
| Worn | `cloth`, `leather`, `rubber`, `plastic` |
| Hard | `metal`, `rust`, `paint`, `glass`, `gem`, `plain` (smooth, no texture) |
| Built | `wood`, `stone`, `blocks`, `brick`, `plaster`, `tiles`, `thatch` |
| Nature | `bark`, `ground`, `foliage` |

- Settings: `tile` (metres per repeat), `rough` and `metal` 0 to 1, `bump` 0 to 4 (relief),
  `alpha` 0 to 1 for see-through ones.
- `folder` is a downloaded PBR texture folder next to the spec (`free-assets`, Poly Haven or
  ambientCG, CC0): the scan looks more real than a computed surface, so prefer it for whatever fills the
  screen. Files are found by name (`albedo` or `diff`, `nor_gl`, `arm`), PNG or JPG, best at 1k.
- `--texture 128|256|512|1024` sets the computed size (512 by default); a file is 0.4 to 6 MB.
- `--max-triangles` rises to 80,000. The recipes have 400 to 72,000 triangles and 1 to 6
  materials, over the default mesh budgets: write `triangles_asset` and `materials_per_mesh` in
  the `budgets` of `game.yaml` first, sized for the target device, and stay under them.
- Realism comes from proportion first. Start from `person`, `wolf`, `oak` or `rocks`, work from
  photos and real measurements, build bodies with `blend` and `bump`, use asymmetry, muted
  colours, and light it in the engine with a sky and shadows.
- What it reaches: believable props, plants, animals and people at gameplay distance. It does not
  reach a scanned face or film quality: for a close-up hero use a scan or Blender.

## Joints and rigs

| Rig | Joints it needs | Clips |
|---|---|---|
| `biped` | hips, spine, chest, head, and with `_L` and `_R`: upperarm, forearm, thigh, shin, foot | idle, walk, run, jump, attack, hit, death |
| `quadruped` | hips, spine, chest, neck, head, tail1, tail2, and front and hind `_upper_`, `_lower_`, `_paw_` with L and R; optional wing_L, wing_R | the same seven |
| `spider` | leg1_upper_L, leg1_lower_L, leg1_upper_R... for any number of pairs | idle, walk, run, attack, hit, death |
| `flyer` | wing_L, wing_R; optional wingtip_L, wingtip_R | idle, fly, attack, hit, death |
| `chain` | seg0 (root, near the head), seg1, seg2...; optional head | idle, walk, attack, hit, death |
| `swimmer` | seg0, seg1, seg2... from head to tail | idle, swim, attack, hit, death |
| `blob` | one joint on the floor | idle, walk (hops), attack, hit, death |
| `float` | one joint in the middle | idle, fly, attack, hit, death |
| `vehicle` | a body and joints whose names start with `wheel` | idle, drive |

`model_kit.py joints <spec>` prints every joint with its position, for `anchor`.

## Clips

```json
"clips": {
 "open": {"length": 0.8, "rot": {"lid": [[0, 0, 0, 0], [0.7, -112, 0, 0], [1, -106, 0, 0]]}},
 "burn": {"length": 0.9, "loop": true, "scale": {"flame": [[0, 1, 1, 1], [0.5, 0.9, 1.2, 0.9], [1, 1, 1, 1]]}}}
```

- A key is `[time 0-1, x, y, z]`: degrees in `rot`, shares of the model's height in `move`,
  factors in `scale`. Motion eases in and out of every key; first and last key are equal in a loop.
- `"ground": true` keeps the feet on the floor in every pose (`"all"`: the whole body, for a
  fall); `lift`, keys `[time, height]`, adds height on top.
- Signs: `rot` X above 0 leans a body forwards and swings a hanging limb backwards; a knee bends
  with X above 0, an elbow with X below 0; `rot` Y above 0 turns the front to the model's left.
- An action reads when it has a wind-up, a fast strike and a slower return.

## Before a model is done

Look at `model_preview.py` sheets, not at the numbers:

1. `--silhouette`: the thing is recognisable in black, from the side the game shows.
2. Big shapes first: two or three masses of clearly different size, then details on one third of
   the surface, not everywhere.
3. No part pokes through another by accident; nothing thin enough to vanish at game distance.
4. Three to five colours with their `+` and `-` shades; the lightest or most saturated one where
   the player should look.
5. `--clips`: feet on the line, no part left behind by a joint, the attack readable at 40 to 60 %.
6. It is not a recipe with other colours: the silhouette is the game's own.

## Other tools that work without Blender

| Tool | Use it when | Note |
|---|---|---|
| [img2threejs](https://github.com/img2threejs/img2threejs) (Apache-2.0) | A three.js game must rebuild an object from a picture | Its result is code, not a `.glb`; needs Node |
| [manifold3d](https://pypi.org/project/manifold3d/) (Apache-2.0) | Exact holes and unions on hard surfaces | A Python package; `blend` with `cut` covers soft cuts without it |

Both need an install, so the brief's `allowed.install_tools` decides.

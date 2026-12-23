# People and creatures

Contents: which tool, a person's spec, covers, gear, making a creature from a person, the animal
library, checks, engine settings, licence.

## Which tool

| The game needs | Use |
|---|---|
| A person of any age, realistic or nearly | `human_model.py` |
| Elf, dwarf, orc, goblin, zombie, demon, alien: two legs, two arms, a face | `human_model.py` |
| Wolf, dog, fox, deer, stag, frog, raptor, T. rex, triceratops, wyvern | `creature_model.py`, either finish |
| Cartoon or blocky people, monsters, slimes, robots, mechs | `creature_model.py`, stylised |
| A body in neither (spider, snake, fish, four-legged dragon), or no packs and no network | `model_kit.py` |
| 2D or pixel art | not here: `art-2d` |

## A person's spec

One JSON object. Copy the nearest recipe and change it. Every field but `name` is optional.
`human_model.py list` prints every name of hair, clothes, skins, eyes and shapes.

| Field | Meaning |
|---|---|
| `height` | Metres, top of the head |
| `male` | 0 female, 1 male, anything between |
| `age` | 10 to 90. Under 18 always wears a shirt, and has no adult shapes |
| `muscle`, `weight`, `proportions` | 0 to 1; 0.5 is average, `proportions` 1 is a fashion drawing |
| `origin` | `caucasian`, `african`, `asian`, or shares: `{"asian": 0.7, "african": 0.3}` |
| `shape` | `{"nose/nose-hump": 0.5}`: -1 to 1 for people, up to 2 either way for creatures. Both sides of the body move together |
| `expression` | `{"mouth-open": 0.6}`: units such as `eyebrows-left-down`, `mouth-corner-puller`, `eye-left-slit`; name both sides |
| `size` | Whole parts bigger or smaller: `{"head": 1.3, "hands": 1.2}`; also `arms`, `legs`, `feet`, `torso`, `neck` |
| `posture` | Degrees added to a joint in every clip: `{"chest": [14, 0, 0]}` is a hunch |
| `skin`, `skin_colour`, `skin_rough` | A photographic skin; a tint for creatures (the colour the skin should end up); 0.3 is wet, 0.55 normal |
| `eyes`, `eye_glow`, `brows`, `brow_colour`, `lashes` | `brows` and `lashes` take `false` |
| `hair`, `hair_colour`, `hat` | Hair above a hat's band is cut away; none is drawn under a `helmet` cover |
| `outfit`, `outfit_colour`, `shoes`, `shoes_colour` | One name, or a list for `outfit`. A colour tints the photographed cloth. `outfit_colour` also takes `{"top": "#4d5342", "bottom": null}`: null keeps the photograph's own colour, which is best for jeans |
| `skin_marks` | 0 to 1 each: `sockets` (tired, sunken eyes), `veins`, `grime`, `blood` (from the mouth), `pallor` |
| `cloth` | `folds` 1, `wear` 0.35, `dirt` 0.25, `torn`, `stains`, `loose` (a dress hangs instead of holding the waist): the values are the defaults, the last three 0 |
| `hair_style` | `count` of strips, `length` and `lift` in metres, `veil` 0 to 1 (wet locks over the face) |
| `faces` | Named expressions the game can play, from the units of `expression`: `{"scream": {"mouth-open": 1}}`. `blink` and `talk` are always there |
| `covers`, `gear`, `palette`, `materials` | Below; palette and materials as in the model kit |
| `clips` | Default idle, walk, run, jump, attack, hit, death; also punch, kick, aim, shoot, run_shoot, guard, interact, wave, roll, run_back, run_left, run_right |

Every character needs its own face: change age, origin and at least three `face` shapes (nose,
chin, cheek, mouth, eyes, head) before the clothes.

## The two finishes

`--finish close`, the default, paints each character's pictures on its own shape: pores and creases
taken from the photographed skin, oily and dry zones, folds at the elbows and the knees, dark seams
and pale worn edges, dirt from the ground up, strips of strands over the hair, and the shade of
every corner of the body in the vertex colours. Nobody looks real without `cloth` and `skin_marks`
set to what the person has lived: a night watchman wears `wear` 0.8 and `dirt` 0.6, a bride 0.

`--detail` is the video memory: 1024 for a hero, 512 for others or for a card with 4 GB or less that
also draws a rich place, 2048 only for a film-close shot. `--finish plain` is the raw model: one
colour of skin, hair and cloth. It is for crowds and far away.

Light and dark matter more than detail: black hair, a black coat and a dark room make a black
shape. Give the coat a middle value (`#4d5342`, not `#1c1f1a`) and put a light behind the character.

## Covers: clothes and armour cut from the body

`{"area": "chest", "colour": "steel", "surface": "metal", "out": 0.03}`. The piece is cut from the
body, so it always fits and moves with it.

- `area`: shirt, tee, vest, chest, shoulders, bracers, gloves, belt, trousers, shorts, thighs,
  greaves, boots (add plain shoes themselves), helmet (open face), beard.
- `surface`: any of the model kit's (cloth, leather, metal, rubber, plastic, fur, scales...).
- `out`: metres off the skin. Layers need different values: shirt 0.007, vest 0.02, plate 0.03,
  belt 0.036. Two pieces at one height flicker through each other.
- `from`, `to`: where on the limb a piece starts and ends, 0 to 1. `smooth`: more rounds hide the
  muscles below; plate wants 12 to 18. `depth`: thickness of the edge.
- A cover over a loose `outfit` is cut through by its folds. Use covers over covers, or over the
  body.

## Gear: things it carries

Parts of [the model kit](model-kit-spec.md) in metres, on this skeleton. `"hold": "R"` puts a part
or a whole weapon recipe in the closed hand, grip at the origin, pointing up along Y in the fist:
`{"shape": "use", "model": "sword", "hold": "R"}`. A gun is built with its barrel along +Z (see the
`soldier` recipe). `"anchor": "head"` (or `jaw`, `chest`, `spine`, `forearm_L`...) fixes horns,
visors, pouches; `"mirror": true` makes the other side. Horns go near `[0.055, 0.15, 0.05]` from
the head joint, a visor near `[0, 0.047, 0.1]`.

## A creature from a person

Change in this order: `size` (head, hands, legs) for the silhouette, `posture`, `shape` past 1 for
the skull, jaw, nose and ears, `skin_colour`, eyes, then gear such as tusks and horns. The recipes
`orc`, `goblin`, `demon` and `alien` show one each. A silhouette that still reads as a person in
paint needs more of the first two.

## The animal library

`creature_model.py list` marks as natural the ones with true proportions: only those become
realistic. On a cartoon body `--finish realistic` gives a toy with fur, which can be right for a
stylised film look and never for a realistic game.

- `info <name>` prints the colour names; give each one from the bible's palette with `--colours`.
- `--height` is the highest point in idle, antlers and raised tails included: a wolf 0.95, a fox
  0.5, a stag 2.2, a T. rex 5.
- Realistic fur draws several layers. `--shells 4` for a pack or a herd, 8 for one animal, 16 for a
  close-up. Keep the stylised file as the far LOD: the skeleton and the clips are the same.
- `--no-markings` for one flat coat; the default darkens the back and lightens the belly.
- Clips are renamed idle, walk, run, attack, hit, death, jump where the file has them; `info` lists
  them. A flyer has `fly` in place of idle and walk.

## Before it is done

1. `model_preview.py <file> --out a.png`, and again with `--clips`: no skin through the clothes, no
   weapon through a leg, feet on the floor. JPEG skins need Pillow (`uv sync --extra images`);
   without it they are drawn in one neutral colour.
2. A capture of the face in the game at the closest distance the camera reaches.
3. `forjia review mesh`, with `triangles_asset` 45000 (90000 for realistic fur) and
   `materials_per_mesh` 16 in `game.yaml` for a realistic game; stylised creatures pass the
   defaults.

## In the engine

A good model still looks like plastic under one flat light. For a realistic game set these. In
three.js copy `threejs-tsl/assets/realistic-characters.js`: `dressCharacter(gltf.scene)` gives the
skin, hair and eyes their light, and `Life` adds breath, a wandering head, leaning and blinking over
any clip.

| Part | Unreal | Unity HDRP | Godot | three.js |
|---|---|---|---|---|
| Skin | Subsurface Profile shading model | Lit, Subsurface Scattering with a skin diffusion profile | `subsurf_scatter_enabled`, skin mode, strength 0.1 to 0.3 | `dressCharacter`: light wraps red around the shape and glows through ears and fingers |
| Hair and fur | Masked, dithered, with TSR | Alpha clipping with TAA | Alpha hash, with TAA | `dressCharacter`: two highlights along the strands; the mask stays at 0.35 |
| Eyes | Low roughness and one clear light to reflect | the same | the same | the same |
| Face light | A key light from the side, a weaker rim from behind, sky light | the same | the same | the same |

The face is a mesh of its own with the morph targets `blink`, `talk` and those of `faces`; play them
with `Life.face(name, 0 to 1)` or the engine's blend shapes. Add a small random offset in the idle clip of each
character in a group, and a blend of 0.15 to 0.25 s between clips (common practice).

## Limits

No cloth or hair simulation, no lip-sync shapes beyond `talk`, one level of detail. A film-close face
needs a sculpted or scanned head (`character-modeling`, `free-assets`).

## Licence

Both packs are CC0: commercial use, changes and no credit needed. Record every model in
`docs/assets.csv` with the `record` rows the build prints. Credit is still good manners.

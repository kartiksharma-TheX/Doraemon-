---
name: model-sourcing
description: >
  Gives every character, creature and key object of a 3D game a real model, never an engine
  capsule or cube: a model map (docs/model-map.json), one source order (CC0 bank, Blender, own
  generators, primitive only as a placeholder), generators that write people with real anatomy,
  animals with fur or scales, vehicles, buildings and props as .glb, a preview renderer and a
  checker. Use for "the game uses boxes and capsules", "the characters look bad", "real models",
  "3D characters", no Blender, placeholders or a 3D one-shot run. Not for modelling craft in
  Blender (use blender-modeling or character-modeling) or engine import (use blender-to-engine).
---

# Model sourcing

Every thing the player looks at in a 3D game is a model made for it or picked for it, never the
engine's default shape. This skill decides where each model comes from, in one order that works
with any agent, any host and no installed tools, records it in `docs/model-map.json`, and proves
with a script that the game shows those models: the map is complete, every model is a real mesh
(rigged and animated for anything alive), and no scene or script still builds a character or a
key object from an engine primitive.

## When to use

- A 3D or 2.5D game needs its player, characters, creatures and key objects (pickups, doors,
  levers, weapons, vehicles, landmarks) as models.
- A build shows capsules, cubes, spheres or cylinders where a character or an object should be.
- A one-shot run reaches the `model-map`, `characters`, `environment-art`, `integration` or
  `final-review` task of a 3D plan.

**Not this skill:** how to model well in Blender (`blender-modeling`, `character-modeling`),
rigs and clips in Blender (`blender-rigging-anim`), finding textures and sounds (`free-assets`),
import presets and collision (`blender-to-engine`), 2D sprites (`art-2d`).

## Inputs

- `docs/assets.csv` (`asset-production-plan`): what the game needs.
- `docs/style-bible.md` (`game-soul`): Palette and the art Cohesion rows; `docs/art-direction.md`.
- `.forjia/brief.json` `allowed` (`install_tools`, `network`) and `forjia env detect`: whether a
  bank can be reached and whether Blender is there.
- `.forjia/decisions.json`. Decide yourself: file layout, generator options, triangle counts
  inside the budgets.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. The look is judged by a
fresh reviewer and the soul guardian from captures, not by the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Where may the characters come from? | A CC0 base reworked to the bible when one fits (fastest; recoloured and reshaped so it is not a stock look) / Made for this game (Blender script or a changed generator spec, more work) | Before step 2, when the kickoff did not settle it (`free-assets` card); made for the game when the person asked for it |
| How stylised are the characters? | Chunky low-poly with a big head (reads at game distance, cheap) / Realistic (free scans, Blender, or the generator's realistic finish; more review) | Before step 3, when the art direction does not say |

## Workflow

1. **List what must be real.** Write `docs/model-map.json` (format in the script's help and
   [the map format](assets/model-map-format.md)): the player first, then every character,
   creature and key object of the asset list. Scenery that is plainly architecture (walls,
   floors) may stay simple shapes; list such files in `allowed_primitives` with the bible rule
   that allows it.
2. **Take each model from the first source that works**, and record in `tried` why the earlier
   ones did not:
   1. **CC0 bank** (`cc0`): `python <skills>/free-assets/scripts/fetch_free_assets.py search
      polyhaven "<thing>" --type models`, then `get polyhaven <id> --res 1k --out art-source/free`
      (props, nature, furniture; models come as glTF), and `search registry "<thing>"` (CC0 GLB
      props and scenery). Kenney and Quaternius packs (characters, animals, kits) by their
      direct downloads when the network allows them (`free-assets`, sources reference). A CC0
      character with no clips gets CC0 clips from the Mesh2Motion library, retargeted in Blender
      (`blender-rigging-anim`) or made by `make_model.py` when Blender is missing.
      Rework it to the palette (`free-assets` step 5). Characters too, unless the card or the
      person asked for them made for the game.
   2. **Blender script** (`blender`): one generator per asset (`blender-modeling` step 4;
      characters with `character-modeling` and `blender-rigging-anim`), run with
      `forjia blender run`, exported with `forjia export`.
   3. **Generators** (`generated`), with nothing installed. A missing Blender or network is never a
      reason to keep a primitive.
      - **A realistic person or a two-legged creature** (soldier, elf, orc, zombie, alien):
        `python scripts/human_model.py recipe <nearest> --out art-source/<id>/<id>.json`, change
        it to the character sheet, `uv run --with pillow --with numpy python
        scripts/human_model.py build <spec> --out <path>.glb`. Real anatomy, skin with pores, worn
        clothes with folds, strands of hair, a face that blinks, hand-made clips. Never ship
        `--finish plain` for anyone the camera comes near. In three.js also use `threejs-tsl`'s
        `realistic-characters.js`: without it skin is clay and hair is a helmet.
      - **An animal, a dinosaur, a monster, a robot, or a stylised person**: `python
        scripts/creature_model.py list`, then `build <name> --out <path>.glb --height <m>
        --colours "..."`, with `--finish realistic` for fur, scales or skin.
      - Both read [people and creatures](references/people-and-creatures.md) first, and download
        free CC0 packs once (97 and 34 MB). With no network and no copy they stop with exit 2:
        use the next two. A character in a game that is not blocky, tiny or abstract comes from
        these two whenever the packs are there; tubes and blobs never look like a person.
      - With no packs, a plain person or animal; and always a barrel, lantern, bottle, mushroom, tree or rock: `python
        scripts/make_model.py humanoid|quadruped|... --out <path>.glb --bible
        docs/style-bible.md` with `--height`, `--build`, `--head`, `--top` and `--seed` set from
        the character sheet.
      - Anything else (a weapon, vehicle, building, prop, or a body no pack has: a spider, a
        snake, a dragon on four legs): `python scripts/model_kit.py list`, copy the nearest recipe with `model_kit.py
        recipe <name> --out art-source/<id>/<id>.json`, change its parts to the game's own design
        with [the spec format](references/model-kit-spec.md), then `model_kit.py build <spec>
        --out <path>.glb --bible docs/style-bible.md`.
      - Look at every result before it goes on: `python scripts/model_preview.py <path>.glb --out
        <id>.png`, and with `--clips` for anything animated. Fix the spec and repeat, two or
        three rounds: parts that do not touch, a silhouette that does not read (`--silhouette`),
        proportions, colours.
      - For a realistic game add `--finish realistic`: PBR materials with relief, rounded shapes
        and 72,000-triangle people instead of flat colours. Use downloaded CC0 PBR folders for the
        surfaces that fill the screen, and set the mesh budgets first ([realistic
        finish](references/model-kit-spec.md)). A free scan still beats it where one fits.
      An unchanged recipe is a stock look, as an unchanged CC0 model is.
   4. **Primitive** (`primitive`): only in the prototype, with `"placeholder": true`, and only
      until step 2 gives the real model. No task that delivers art is done while one remains.
3. **Shape it to the game.** Characters follow `character-design` (silhouette, proportions);
   every model uses only the bible's palette and passes `forjia review mesh` and
   `forjia review palette` on its capture.
4. **Put it in the game.** The scene or code that showed the placeholder loads the model
   instead (Godot: instance the imported `.glb`; three.js: `GLTFLoader`; Unity and Unreal: the
   imported asset), plays its clips (`idle` and the one it moves with, then `attack`, `hit`,
   `jump` and `death` on their events; the clips stay in place and the game moves the body), and keeps its collision shape (a capsule
   *collider* is fine; only the visible mesh must be the model).
5. **Check.** `python scripts/check_model_map.py plan docs/model-map.json`, then `files
   docs/model-map.json --final`, then `scenes docs/model-map.json --root .`; capture each model
   in the engine (`forjia engine capture`).

## Defaults

| Item | Default | Source |
|---|---|---|
| Source order | CC0 bank, Blender script, make_model.py or model_kit.py, primitive placeholder | ForjIA rule: reuse a free model before making one, unless the person asks for it made |
| Model format | `.glb` (glTF 2.0), Y up, metres, front +Z, origin at the feet | Khronos glTF 2.0 specification |
| Fewest triangles | player and characters 200, creatures 150, objects 12 | common practice |
| Shape tolerance | 4 % of the extent, before a mesh counts as a box, sphere, cylinder, capsule or cone | common practice |
| People from `human_model.py` | 32,000 to 51,000 triangles, 54 joints with fingers, 6 to 15 materials | measured on the 14 recipes |
| Video memory of one person's textures | About 50 MB at `--detail 1024`, a quarter of that at 512, four times at 2048 | uncompressed RGBA with mipmaps, computed from the pixels of two built characters |
| Animals from `creature_model.py` | stylised 600 to 12,000 triangles; realistic 16,000 to 80,000, most of it fur layers | measured on the library |
| Characters | rig and at least one clip; the generators give idle, walk, run, jump, attack, hit and death on two or four legs, and fitting sets for spiders, flyers, snakes, fish, slimes and ghosts | common practice |
| Generated triangles | props 150 to 1,200, characters 1,000 to 3,000, a blended hero creature up to 8,000 | measured on the recipes |
| Realistic finish | props 400 to 5,000 triangles, creatures 6,000 to 38,000, a person 72,000; 1 to 6 materials; 512 px textures | measured on the recipes |
| Generated colours | the bible's `## Palette`, in the order main, accent, skin, dark, hair, light | ForjIA convention |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | A CC0 base for every model that has one; the generators for the rest. |
| indie | CC0 bases for props and for characters that fit the bible; Blender scripts, else the generators, for what has no base or the person wants made. |
| aa | Every character from Blender (`character-modeling`); the generators only for props and as a stand-in that a later task replaces. |
| aaa | Every hero model original; CC0 only for background props; the checker in CI on every asset change. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Map complete | `python scripts/check_model_map.py plan docs/model-map.json --final` | exit 0: a player, every source with what it needs, no primitive |
| Real models | `python scripts/check_model_map.py files docs/model-map.json --root . --final` | exit 0: every file there, enough triangles, not only primitive shapes, characters rigged and animated |
| Used in the game | `python scripts/check_model_map.py scenes docs/model-map.json --root .` | exit 0: no engine primitive outside `allowed_primitives`, every model referenced |
| Game-ready | `forjia review mesh <model>.glb` | exit 0 |
| Seen in the game | `forjia engine capture` of each model | the reviewer and the guardian accept |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| The finished game shows capsules and cubes | The prototype's greybox was never replaced; nothing checked it | The map lists every model; `scenes` fails while a primitive stands in |
| Characters look like mannequins: tube arms, a mask for a face | Built with `make_model.py` or `model_kit.py`, which know no anatomy | `human_model.py` or `creature_model.py`; keep the part generators for objects |
| Two characters look like the same person in other clothes | Only clothes and hair were changed | Change age, origin, muscle, weight and three or more `shape` values per character |
| Hair or fur has hard, noisy edges in the engine | Cut-out alpha without help | Turn on alpha to coverage, alpha hash or temporal anti-aliasing for those materials |
| A worker reports "Blender missing, kept placeholders" | Primitive treated as the fallback | The fallback is `make_model.py` and `model_kit.py`, which need nothing |
| A character is a capsule body with a sphere head | Built from engine shapes in code | `files` fails a model made only of primitive shapes; use a real mesh |
| The model exists but the game shows the old shape | The scene still builds the primitive | `scenes` lists the line; load the `.glb` there |
| A CC0 character looks like a stock demo | Taken as it was downloaded | Recolour to the palette and change the proportions, or generate one from the sheet |
| The character slides without moving its legs | Model loaded without its clips | Play `walk` while moving and `idle` while still |
| `model_kit.py` says a part floats | It touches nothing connected to the biggest part | Move it, or set `"floats": true` for a halo or an orbiting stone |
| A weapon points the wrong way in a hand | Weapon recipes stand up along Y with the grip at the origin | `"anchor": "hand_R", "rot": [82, 0, 0]`, as in the `knight` recipe |
| A jump goes twice as high as designed | Height added by the clip and by the physics | Generated clips have no height; move only the body |
| `forjia review mesh` refuses a realistic model | The default budget is for stylised assets | Set `triangles_asset` and `materials_per_mesh` in `game.yaml` for the device, or lower `detail` |
| A realistic model looks like plastic | Wrong or missing surface; no sky or shadows in the scene | Name the surface in `materials`; light it with a sky, a sun and shadows |
| Walls fail `scenes` | Architecture made of boxes on purpose | List the file in `allowed_primitives` with the bible's rule |

## Resources

- `scripts/check_model_map.py`: `plan`, `files` and `scenes`; `--help` for the map format.
  Run at step 5 and in the review tasks.
- `scripts/human_model.py`: realistic people and creatures with a human body, dressed, armed and
  animated, from 13 recipes in `assets/people/`; `list`, `recipe`, `build`. Run at step 2.3.
- `scripts/creature_model.py`: 80 rigged CC0 creatures, recoloured and resized, with an optional
  realistic finish; `list`, `info`, `build`. Run at step 2.3.
- `scripts/model_packs.py`: shows, downloads or takes from a file the two packs those need. Run it
  before a stage that will have no network.
- `scripts/make_model.py`: rigged characters and shaped props as `.glb` with the standard library
  only; `--list` shows kinds and options. Run at step 2.3.
- `scripts/model_kit.py`: any other object, creature, vehicle or building from a JSON list of
  parts, with 32 recipes in `assets/recipes/`; `list`, `recipe`, `joints`, `build`; `--finish realistic`
  for PBR materials (`model_real.py`, `model_surface.py`). Run at step 2.3.
- `scripts/model_preview.py`: a `.glb` as a PNG sheet (views, clips, silhouette) with no engine or
  browser. Run after every build at step 2.3, and on downloaded CC0 models.
- [people and creatures](references/people-and-creatures.md): the person's spec, the creatures,
  what to set in each engine. Read before using either script.
- [model kit spec](references/model-kit-spec.md): shapes, colours, joints, clips, and the checks
  before a model is done. Read before writing or changing a spec.
- [model map format](assets/model-map-format.md): every field with an example. Read at step 1.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `game-orchestrator`: the `model-map` task and the checks in the art and review tasks.

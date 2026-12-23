---
name: terrain-systems
description: >
  Plans and builds game terrain: world size and heightmap resolution per engine (Unreal
  Landscape sizes, Unity's 2^n+1 heightmaps, Godot Terrain3D), metres per vertex, 16-bit
  height precision, erosion and hand sculpting, material layers and splat maps, holes and
  caves, terrain LOD and collision, and import from World Machine, Gaea or Houdini. A script
  checks resolution, terracing, memory and layer counts. Use for "make a terrain", "landscape
  looks stepped", heightmaps, mountains, big outdoor maps. Not for streaming cells (use
  open-world-streaming) or grass and trees (use vegetation-foliage).
---

# Terrain systems

Delivers outdoor ground that looks right at eye level and fits memory: a terrain plan in
`docs/terrain.json` checked by `scripts/terrain_plan.py`, the heightmap pipeline from the
generator to the engine, material layers with blending rules, collision, and captures from the
player's eye height.

## When to use

- Outdoor levels with hills, valleys, mountains, beaches; open worlds; racing tracks through
  landscape.
- "Make a terrain", "the hills look like stairs", "textures stretch on cliffs", "the
  landscape is too big for memory", "import from Gaea".

**Not this skill:** loading the world in cells (`open-world-streaming`); grass, trees and rocks
scattered on it (`vegetation-foliage`); LOD of placed meshes (`lod-hlod`); noise and
generation algorithms in code (`procedural-gen`); level layout and guidance (`level-design`).

## Inputs

1. `game.yaml`: engine, devices, camera (first person sees detail, top-down sees shape).
2. Map size from `level-design` or the game sheet, the height range (sea floor to peaks).
3. The art style profile (`art-style-profiles`): realistic, painted or low poly terrain.
4. `.forjia/decisions.json`. Choose resolution, layers and tools yourself and say what you
   chose; ask only the card below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the recommended option,
record it with `"auto": true`, and let a reviewer agent judge the eye-level captures of step 8.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How is the terrain made? | Generated (erosion in Gaea or World Machine), then sculpted by hand where play happens / Fully hand-sculpted (small maps) / Real-world elevation data as a base | At step 2 |

## Workflow

1. **Write `docs/terrain.json`** from `assets/terrain.json`: world side length, engine,
   heightmap resolution, height range, bit depth, number of material layers, splat map
   resolution and layers per component.
2. **Check**: `python scripts/terrain_plan.py docs/terrain.json`. Fix resolution rules,
   terracing and memory first.
3. **Generate the base**: erosion, rivers and flow maps in the generator; export a 16-bit PNG
   or RAW at the engine's resolution plus masks (flow, slope, wear) for material layers.
4. **Sculpt play spaces**: flatten building plots and paths, shape sightlines and landmarks
   (`level-design`); keep slopes the character can walk under the controller's limit.
5. **Materials**: 4 to 8 layers (grass, dirt, rock, sand, snow) blended by height-aware masks
   (slope for rock, height for snow); triplanar or world-aligned projection on cliffs to stop
   stretching; detail and macro variation to hide tiling.
6. **Holes and caves**: terrain holes plus meshes for overhangs and caves; terrain cannot
   overhang.
7. **Collision and LOD**: engine terrain LOD; collision at the same or half resolution;
   test the character and vehicles on the steepest slopes.
8. **Captures** at eye height on a slope, a cliff and a plain, and one from the highest point;
   check terracing, stretching and tiling.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Metres per vertex | 1 m (0.5 m for close first-person, 2 m for vehicles and strategy) | Common practice; Unreal's default landscape scale is 1 m per quad |
| Height precision | 16-bit heightmaps | Engine import formats (Unreal, Unity) |
| Unreal sizes | 1009, 2017, 4033 or 8129 vertices per side | Unreal Engine, Landscape Technical Guide |
| Unity sizes | 2^n + 1 from 33 to 4097 | Unity manual, Terrain settings |
| Material layers | 4 to 8 per terrain, at most 4 painted per component | Common practice (Unity URP adds a pass per 4 layers) |
| Walkable slope | Up to the controller's limit, often 45 degrees | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | One engine terrain sculpted by hand, 3 layers. |
| indie | Checked plan, generated base with hand-sculpted play spaces, 4 to 6 layers with slope and height rules. |
| aa | Several terrain tiles with streaming, flow-driven materials, virtual texturing or runtime virtual textures, caves with meshes. |
| aaa | World-scale pipeline from the generator with rebuild scripts, procedural material rules, terrain and foliage edited together. |

## Review gate

- **Plan** (always): `python scripts/terrain_plan.py docs/terrain.json --json` exits 0.
- **Captures** (always): eye-level captures from step 8 show no terracing, no stretched cliff
  textures and no obvious tiling; judged by a reviewer agent or the person.
- **Walkability** (indie and up): a bot walks the main routes; a log shows no fall-through and
  no stuck point on slopes.

## Gotchas

- Hills look like stairs → 8-bit heightmap or a huge height range → 16-bit, smaller range, or
  smoothing after import.
- Unity rejects the heightmap → resolution not 2^n + 1 → resample to 513, 1025, 2049 or 4097.
- Unreal landscape has an odd edge row or wasted components → size not in the recommended
  table → use a listed size.
- Rock textures stretch on cliffs → top-down UVs → triplanar or world-aligned projection on
  steep slopes.
- Tiling visible across fields → one scale for each layer → macro variation and distance-based
  scale blending.
- The player sees the world edge → terrain ends at the play area → extend low-detail terrain or
  mountains beyond, block with level design.

## Resources

- `assets/terrain.json`: example terrain plan.
- `scripts/terrain_plan.py`: metres per vertex, height step, engine resolution rules, memory
  and layer checks; run after changing size, resolution or layers.
- `references/terrain-pipelines.md`: read when exporting from a generator, importing into
  Unreal, Unity or Godot, or writing layer blending rules.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `materials-procedural`, `textures-to-engine`: terrain textures.

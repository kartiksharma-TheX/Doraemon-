---
name: lod-hlod
description: >
  Plans level of detail for meshes and whole areas: LOD chains with triangle reductions per
  step, switch points by screen size, pixels per triangle at each switch, cross-fade or dither
  to hide pops, cull distances, impostors, HLOD that merges distant clusters into proxy
  meshes, and virtualised geometry (Nanite) where it fits, in Unreal, Unity LOD Groups, Godot
  automatic LOD and visibility ranges, and three.js. A script checks every chain's reductions,
  switch order and triangle density. Use for "too many triangles", "objects pop", LODs,
  HLOD, impostors. Not for terrain LOD (use terrain-systems) or foliage (use
  vegetation-foliage).
---

# LOD and HLOD

Delivers geometry that costs what it shows: a LOD table in `docs/lods.json` checked by
`scripts/lod_check.py`, LOD chains for every mesh above a size, switch points by screen size,
HLOD for distant clusters, and pop and triangle-density checks in captures.

## When to use

- Scenes with many detailed meshes at varied distances; open areas with long views; any
  project whose triangle budget fails.
- "Too many triangles", "objects pop when I walk", "the city in the distance kills the frame
  rate", "should we use Nanite", "make LODs".

**Not this skill:** terrain LOD and heightmaps (`terrain-systems`); grass and trees
(`vegetation-foliage`); cell streaming (`open-world-streaming`); GPU timing captures
(`gpu-profiling`); modelling LODs by hand in Blender (`blender-modeling`).

## Inputs

1. The mesh list with triangle counts and bounding sizes (export from the engine or Blender).
2. `docs/platform.json`: base resolution per device; `docs/performance.md`: triangle and draw
   budgets.
3. The art style profile (`art-style-profiles`): low poly and pixel styles need fewer or no
   LODs; realistic needs more.
4. `.forjia/decisions.json`. Choose reductions, switch sizes and HLOD layers yourself and say
   what you chose; ask only the card below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the recommended option,
record it with `"auto": true`, and let a reviewer agent judge the pop captures of step 7.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Distant objects change detail: how visible may it be? | Dithered cross-fade, nearly invisible (small cost) / Plain switch at small screen sizes (cheapest) / Engine virtualised geometry where available (no LOD pops, desktop only) | At step 4 |

## Workflow

1. **List meshes** in `docs/lods.json` from `assets/lods.json`: per mesh, its LODs with
   triangle counts and the screen size (share of screen height) where each starts.
2. **Check**: `python scripts/lod_check.py docs/lods.json --height 1080`. Fix chains that do not
   reduce, switch out of order or keep too many triangles per pixel.
3. **Make LODs**: engine reduction (Unreal auto LOD, Godot automatic mesh LOD on import, Unity
   LOD Group with meshes reduced in Blender or a tool such as meshoptimizer); keep silhouettes
   and UV seams; hand-make LODs for heroes.
4. **Switch points**: by screen size, not distance, so field of view and resolution are
   handled; hide switches with the chosen transition.
5. **Cull distances** for small props by screen size; disable shadows on low LODs.
6. **HLOD**: group distant clusters (buildings of a block) into merged or simplified proxies
   with baked materials; in Unreal through World Partition HLOD layers; in other engines as
   proxy meshes swapped by distance per cell.
7. **Captures**: walk and fly toward the densest area; record pop moments; GPU timings of the
   farthest view (`gpu-profiling`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Reduction per LOD | About 50 % of the previous LOD's triangles | Common practice |
| Number of LODs | 3 to 5 for large meshes, 1 to 2 for small props | Common practice |
| Pixels per triangle at a switch | 10 or more (tiny triangles waste GPU quad shading) | Common practice; GPUs shade in 2 x 2 pixel quads |
| Shadows | Off from the third LOD on | Common practice |
| HLOD | Clusters beyond the streaming range, merged with baked material | Unreal Engine documentation, HLOD |
| Virtualised geometry | Unreal Nanite on supported desktop and console targets | Unreal Engine documentation, Nanite |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine automatic LOD on import; nothing else. |
| indie | Checked LOD table for large meshes, screen-size switches, cull distances for props. |
| aa | Dithered transitions, HLOD for distant areas, impostors for repeated big objects, per-device LOD bias. |
| aaa | Virtualised geometry where available, automated LOD generation in the asset pipeline with checks in CI, HLOD per streaming grid. |

## Review gate

- **Table** (always): `python scripts/lod_check.py docs/lods.json --height HEIGHT --json`
  exits 0 for the base height of each device profile.
- **Pops** (indie and up): captures from step 7 judged by a reviewer agent or the person; no
  pop noticed at normal play speed.
- **Budget** (indie and up): the farthest view's triangle count and GPU time hold the budget.

## Gotchas

- LODs do not help → switch points too small, LOD 0 drawn almost everywhere → screen-size
  switches tuned so LOD 1 starts early.
- Visible pops → big reductions at large screen sizes → smaller steps or cross-fade.
- Shading changes at the switch → LODs with different normals or UVs → transfer normals,
  keep UV seams.
- Far city still costs a lot → each building still a draw call → HLOD merges.
- LOD bias set per device but not tested → mobile shows LOD 0 forever → check the bias on each
  device profile.
- Nanite enabled where unsupported → fallback meshes used unknowingly → check target platform
  support and fallback triangle counts.

## Resources

- `assets/lods.json`: example LOD table.
- `scripts/lod_check.py`: reductions, switch order and pixels per triangle at each switch; run
  after adding meshes or changing switch sizes.
- `references/lod-recipes.md`: read when setting LODs in Unreal, Unity, Godot or three.js,
  building HLOD, or baking impostors.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `gpu-profiling`, `performance-budgets`, `engine-optimization`: measuring the gain.

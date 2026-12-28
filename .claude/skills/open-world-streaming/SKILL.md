---
name: open-world-streaming
description: >
  Builds open worlds that stream: a world grid with cell size and loading range sized from
  travel speed and load times, resident memory per cell, HLOD for distant cells, data layers,
  persistent state for changed cells, floating-point precision far from the origin (origin
  rebasing, doubles, Unreal Large World Coordinates), and Unreal World Partition, Unity
  additive scenes with Addressables, and Godot background loading. A script checks the cell
  plan against speed, load time, memory and precision. Use for open worlds, "the world pops
  in", "jitter far from spawn", seamless maps. Not for load screens and shader stutter (use
  loading-and-streaming) or terrain making (use terrain-systems).
---

# Open-world streaming

Delivers a seamless world that loads ahead of the player and fits memory: a streaming plan in
`docs/streaming.json` checked by `scripts/stream_plan.py`, the cell layout in the engine, HLOD
for the distance, persistence for changed cells, a precision strategy, and a fast-travel and
max-speed test with a load log.

## When to use

- A world larger than one level that the player crosses without loading screens.
- "The world pops in", "I outrun the streaming on the bike", "physics jitter far from spawn",
  "memory grows the farther I travel", "items I dropped are gone when I come back".

**Not this skill:** load times, loading screens, shader compile stutter and texture streaming
settings (`loading-and-streaming`); making terrain (`terrain-systems`); LOD chains and HLOD
build settings in depth (`lod-hlod`); the world's layout and points of interest
(`level-design`).

## Inputs

1. World size, the fastest traversal (sprint, mount, vehicle, flying) and fast travel.
2. `docs/platform.json` and `docs/performance.md`: memory budget and the slowest storage
   (HDD, SD card) per device.
3. Measured load time and memory of a typical cell on the slowest device (build a test cell
   first).
4. `.forjia/decisions.json`. Choose cell size, ranges and precision strategy yourself and say
   what you chose; ask only the card below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the recommended option,
record it with `"auto": true`, and run the max-speed route of step 9 as a bot.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| The fastest vehicle outruns loading: what gives? | Cap its top speed or route it on roads with long sightlines / Lower detail of the cells ahead at high speed / Short fade or tunnel transitions at area borders | At step 2, when the max-speed check fails |

## Workflow

1. **Measure a test cell** on the slowest device: load time from storage to ready, resident
   memory. Write `docs/streaming.json` from `assets/streaming.json`.
2. **Check**: `python scripts/stream_plan.py docs/streaming.json`. It fails when the player can
   reach unloaded cells at top speed, when resident cells exceed memory, or when precision is
   too low at the world's edge.
3. **Grid**: Unreal World Partition runtime grids (cell size, loading range per grid; a
   coarser grid for large landmarks); Unity additive scenes per cell loaded by Addressables
   around the player; Godot sub-scenes loaded with `ResourceLoader.load_threaded_request` and
   added when ready.
4. **Distance**: HLOD (merged, simplified meshes per cell cluster) for everything beyond the
   loading range; terrain and skyline landmarks always visible at low detail (`lod-hlod`).
5. **Layers**: data layers or tags for quest states, seasons and events so cells load only
   what the current state needs.
6. **Persistence**: changed cell state (opened chests, dropped items, destroyed objects) saved
   by stable ids in a world-state file, applied when the cell loads (`save-systems`).
7. **Precision**: keep gameplay within about 8 km of the origin in single precision; beyond,
   use double-precision coordinates (Unreal Large World Coordinates by default in UE5, Godot
   built with `precision=double`) or origin rebasing (shift the world when the player passes a
   threshold).
8. **Fast travel**: fade out, load the destination cells, wait for ready, fade in.
9. **Test**: the max-speed route through the densest cells on the slowest device, with a load
   log (cell requested, ready, visible) and memory over time.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Unreal runtime grid | Cell size 12,800 cm, loading range 25,600 cm | Unreal Engine documentation, World Partition defaults |
| Load lead time | The next cell is ready at least one load time before the player can see it unloaded | Arithmetic |
| Precision limit | Single-precision floats lose about 1 mm of resolution beyond 8 km from the origin | IEEE 754 arithmetic |
| Memory headroom | 15 to 20 % below the device's memory budget | Common practice |
| Cell persistence | Stable ids per placed object, deltas only | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Not needed; one level. |
| indie | Checked plan, grid of additive cells, HLOD or low-detail proxies, persistence for changed objects. |
| aa | Several grids (detail and landmarks), data layers, origin rebasing or doubles, fast travel, max-speed test in CI. |
| aaa | World Partition at scale with streaming sources for vehicles and cameras, server-side streaming for multiplayer, per-platform cell budgets. |

## Review gate

- **Plan** (always): `python scripts/stream_plan.py docs/streaming.json --json` exits 0.
- **Max-speed run** (indie and up): the step 9 load log shows every cell ready before it is
  within view distance, and memory stays under the budget for the whole route.
- **Persistence** (indie and up): a test drops an item, leaves until the cell unloads, returns;
  the item is there.

## Gotchas

- Pop-in at speed → loading range too short for the speed and load time → script check; cap
  speed or raise range.
- Memory grows as you travel → unloaded cells leave objects (references, pooled actors,
  textures) → track resident memory per cell; release on unload.
- Jitter, shaking animations or broken physics far from spawn → single-precision coordinates
  far from the origin → doubles or origin rebasing.
- Changes vanish when returning → state lived in the cell's objects → world-state deltas by
  stable id.
- Hitches when a cell loads → main-thread work on load (spawning, scripts, collision building)
  → spread activation across frames (`loading-and-streaming`).
- Distant world looks empty → nothing beyond the loading range → HLOD and always-loaded
  landmarks.

## Resources

- `assets/streaming.json`: example plan.
- `scripts/stream_plan.py`: lead time at top speed, load throughput, resident memory and
  floating-point precision at the world's edge; run when cell sizes, ranges, speeds or measured
  load times change.
- `references/streaming-recipes.md`: read when setting up World Partition, Unity additive
  scenes with Addressables, Godot threaded loading, origin rebasing or world-state persistence.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `terrain-systems`, `vegetation-foliage`: what fills the cells.

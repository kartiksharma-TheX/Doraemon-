---
name: loading-and-streaming
description: >
  Cuts load times and the hitches that loading causes: measures time to menu and to gameplay
  cold and warm, removes shader and pipeline (PSO) compile stutter with warm-up and caches, moves
  loads off the game thread, streams worlds, textures and meshes within memory, and checks a
  load report by script on each platform's storage, from HDD to SD card. Use for "loads too
  slow", "stutters the first time", "hitch entering an area", open-world streaming or blurry
  textures. Not for frame-rate bottlenecks (use engine-optimization), budgets (use
  performance-budgets) or loading screen design (use menu-system).
---

# Loading and streaming

Get players into the game fast and keep play smooth while content loads. Deliver measured cold
and warm load times per platform, a shader warm-up plan, async loading and streaming set up in
the engine, every hitch over budget classified and fixed or hidden behind a loading screen, and
a load report (`docs/load-report.json`) that a script checks.

## When to use

- "The game takes forever to start", "loading screens are too long".
- "It stutters the first time an enemy, spell or effect appears", "smooth on the second run".
- "Hitch when I enter a new area", "textures are blurry then pop", "fell through the world".
- Planning an open world, seamless levels or streaming on handhelds and SD cards.
- Before a milestone or release, to prove load times on the slowest storage.

**Not this skill:** steady low frame rate and per-frame CPU or GPU cost (`engine-optimization`,
`performance-optimization`); choosing the budgets and the measuring route
(`performance-budgets`); what the loading screen looks like, progress display and platform
time limits such as Xbox XR-001 (`menu-system`); texture formats and audio load types
(`textures-to-engine`, `audio-to-engine`); packaging the build (`build-and-ship`).

## Inputs

- `game.yaml`: `engine`, `scope`, `targets`, and the `budgets:` block from
  [performance-budgets](../performance-budgets/SKILL.md) (frame budget, memory, reference
  hardware).
- `.forjia/decisions.json`: read first; ask only the cards below not recorded there.
- The menu flow and loading screens from [menu-system](../menu-system/SKILL.md).
- A release-like build and the reference hardware, installed on the storage players use.
- Decide yourself and say what you chose: async API per engine, compression method, cvar
  values, cell size, pool sizes, capture tools, how caches are cleared.

## Decision points

Decision cards (`decision-cards`). Times in the options are common practice, not published limits;
the platform limits live in `menu-system`.

One-shot or phased run: ask none; take the option the brief or pillars imply, else the recommended
one, and record it with `"auto": true`. A reviewer agent or a bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How long may players wait to start playing? | quick: menu in about 15 s and a level in about 30 s on the slowest target / relaxed: up to about a minute with a progress bar (big worlds, slow handhelds) / instant feel: under about 5 s, needs small scenes and much more work | *Always*, at step 1 |
| Loading screens or one seamless world? | loading screens between areas (simplest, easiest to keep smooth) / hidden loads in corridors, elevators and doors (feels seamless, some level-design cost) / fully streamed open world (no breaks; most memory, testing and time) | at step 1, before level layout |
| How should the game avoid shader stutter? | short "Preparing shaders" screen at first launch and after updates (smooth play, a wait once) / compile in the background during play (no wait; some objects appear a moment late) / do nothing (2D or few shaders; first-use hitches) | *Always* for 3D games, at step 5 |
| Should the game run well from slow storage (hard drives, SD cards)? | yes: test and tune on the slowest storage players use (handhelds, older PCs) / no: require an SSD and say so on the store page (big 3D worlds) | at step 2 when a target can use HDD or SD |

## Workflow

1. **Set targets.** Ask the wait card (and the seamless card). Copy
   [the example](assets/load-report.json) to `docs/load-report.json` and set `budgets`:
   `time_to_menu_s`, `time_to_gameplay_s`, and `max_hitch_ms` from the frame budget in
   `performance-budgets` (twice the frame budget is common practice: 67 ms at 30 fps). Format:
   [load report format](assets/load-report-format.md).
2. **Pick platforms and storage.** One entry per reference device, installed where players
   install (ask the storage card). Record `storage` for each.
3. **Measure.** Release-like build, at least 3 cold and 3 warm runs per platform, one cold run
   with shader caches cleared. Capture frame times through loads and the traversal route.
   Read [measuring load times](references/measuring-load-times.md).
4. **List and classify hitches.** Run
   `python scripts/check_load_report.py docs/load-report.json --frames <capture>
   --frames-platform <id>`; every long frame that is unlisted, or listed shorter than it was, is
   reported (the capture is read by `performance-budgets`' `frame_stats.py`). Classify each as `io`,
   `decompression`, `shader`, `instantiation`, `gc`, `streaming` or `script` with the profiler.
5. **Fix shader stutter first** if any `shader` hitch is in play: ask the shader card and apply
   it with [shader and PSO stutter](references/shader-and-pso-stutter.md).
6. **Fix one other cause, the largest.** I/O and game-thread loads:
   [async loading](references/async-loading.md). Traversal, memory and blurry textures:
   [world and texture streaming](references/world-and-texture-streaming.md). GC: unload and
   collect behind the loading screen.
7. **Re-measure** with the same protocol, build string updated. Keep the old report in
   `docs/load-reports/<date>.json` so the log shows each fix's effect.
8. **Repeat 6–7** until every median is within budget and no hitch over `max_hitch_ms` is in
   play. A hitch may stay only with `loading_screen: true`.
9. **Run the checker** on the final report, once per platform with that platform's route
   capture (`--frames`, `--frames-platform`); fix every problem, read every warning.
10. **Hand off.** Loading screen visuals and progress to `menu-system`; steady frame-rate
    problems to `engine-optimization`; build packaging and compression settings to
    `build-and-ship`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Runs per start type | ≥ 3 cold and ≥ 3 warm per platform; compare the median | common practice |
| Cold run | after a reboot; one per platform with shader caches cleared | common practice; UE PSO docs (`-clearPSODriverCache`) |
| `max_hitch_ms` | 2 × frame budget (33 ms at 60 fps) during play | common practice |
| Static screen limits | as in `menu-system` (Xbox XR-001) | XR-001 via `menu-system` |
| Unreal shader stutter | PSO precaching on (default per the UE 5.9 docs; first default version (unverified)) plus a bundled PSO cache for the menu and first level | UE docs |
| Unreal runtime PSO hitch log | `r.PSO.RuntimeCreationHitchThreshold` 20 ms | UE PSO precaching docs |
| Unity shader stutter | `GraphicsStateCollection` trace and `WarmUp` at load (experimental); `ShaderVariantCollection.WarmUp` only on D3D11, OpenGL, WebGL | Unity 6 manual |
| Godot shader stutter | Forward+ or Mobile on 4.4+; shader baker on export (4.5+); Compatibility: show each material once while loading | Godot docs |
| Godot async load | `ResourceLoader.load_threaded_request`, poll once per frame | Godot class reference |
| Unity async load | Addressables or `SceneManager.LoadSceneAsync`; LZ4 bundles for local content | Unity manual; LZ4 choice common practice |
| Unreal async load | soft references + `FStreamableManager::RequestAsyncLoad`; Oodle Kraken pak compression | UE docs |
| World Partition | Cell Size 12,800 cm, Loading Range 25,600 cm to start | UE docs (defaults) |
| Unity texture budget | Memory Budget just above `Texture.desiredTextureMemory` in the heaviest area | Unity manual |
| Godot texture streaming | 4.8+ only, experimental; off before that | Godot 4.8 docs |
| Memory headroom for streaming | room for the largest cell twice over | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Time to menu and gameplay measured warm and cold once on the dev machine; no `preload` of whole levels; loading screen between levels; checker optional. |
| indie | Full report on the minimum-spec PC and one handheld or SD card; shader warm-up per engine; async level loads; checker passes each milestone. |
| aa | Streaming or hidden loads; PSO cache or trace collections per platform and API; texture streaming budgets; traversal hitch captures in CI-like runs. |
| aaa | World Partition or equivalent with data layers; per-platform storage and memory budgets; automated cold-boot and cleared-cache runs on every target; load telemetry. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Report is complete and within budget | `python scripts/check_load_report.py docs/load-report.json --json` | exit 0; medians within budget on every platform |
| No unclassified long frames | the same command with `--frames <route capture>` per platform | exit 0; `data.frames.unlisted` is 0 |
| First-run shader stutter measured | a cold run with `shader_cache_cleared: true` per platform in the report | present; no `shader` hitch over budget outside a loading screen |
| Slow storage covered | the report's `storage` values | includes the slowest storage players use, or the store page requires an SSD |
| Loads are async | a profiler capture of a level load | the render thread keeps presenting frames (loading animation moves) |
| Streaming holds up | screen recording of the fastest traversal on the smallest target | no holes, no falling through, no textures blurry for more than a moment |

## Gotchas

- **Smooth on the developer's PC, stutters for players** → warm driver and shader caches →
  measure a cold run with caches cleared on a clean machine.
- **Stutter returns after a GPU driver update** → driver cleared its pipeline cache → re-run
  the warm-up when the cache is empty or the driver version changes.
- **Unity warm-up does nothing on D3D12 or Vulkan** → `ShaderVariantCollection.WarmUp` lacks
  render state → `GraphicsStateCollection` traces per platform and API.
- **Unreal objects appear a moment late** → PSO precache not ready, draw skipped → bundled
  PSO cache or a preparing screen for the first areas.
- **Godot Compatibility stutters with every new material** → no ubershaders there → show each
  material once during the loading screen.
- **Loading bar freezes, then jumps** → synchronous load on the main thread → engine async API.
- **Async load done but still a hitch** → instancing or scene activation on the main thread →
  spread over frames or hide behind the screen.
- **Godot `load_threaded_get` freezes** → called before `THREAD_LOAD_LOADED` → poll status
  first.
- **Unity loads stall forever** → `allowSceneActivation` or `activateOnLoad` false blocks the
  queue → activate promptly.
- **Unreal asset unloads right after async load** → no handle or hard reference kept → store
  the handle.
- **Hitch a few seconds after a load** → garbage collection → unload and collect before the
  loading screen closes.
- **Main menu slow** → menu scene hard-references the whole game (`preload`, hard refs) →
  soft references; load the menu during logos (`menu-system`).
- **Fast on SSD, minutes on HDD or SD** → thousands of small reads → pack files, bigger
  chunks, LZ4 or Oodle, test on the slow device.
- **Textures blurry and never sharpen** → streaming pool too small → size it from the heaviest
  area.
- **Player falls through the world when driving fast** → load distance too short for top
  speed → larger loading range, speed cap, or block on slow streaming (counts as a hitch).

## Resources

- [Measuring load times](references/measuring-load-times.md): read at step 3 for cold and warm
  starts, clearing caches per engine, timing methods, frame captures and classifying hitches.
- [Shader and PSO stutter](references/shader-and-pso-stutter.md): read at step 5 and for the
  shader card: why it happens, warm-up strategies, Unreal, Unity, Godot, O3DE and CRYENGINE,
  testing on a clean machine.
- [Async loading](references/async-loading.md): read at step 6 for I/O, decompression,
  instantiation, script and GC causes: async APIs per engine, compression, unloading, storage
  and DirectStorage.
- [World and texture streaming](references/world-and-texture-streaming.md): read at step 6 for
  streaming causes and the seamless card: chunks, load distance, memory headroom, World
  Partition, additive scenes, texture and mesh streaming, the traversal test.
- [Example report](assets/load-report.json) and [format guide](assets/load-report-format.md):
  copy at step 1, fill at steps 3–8.
- `scripts/check_load_report.py`: run at steps 4 and 9. `--frames FILE`, `--frames-platform ID`,
  `--column NAME`, `--json`; exit 0 pass, 1 problems, 2 bad input. `--frames` needs
  `performance-budgets` installed alongside (it reuses `frame_stats.py`'s reader).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`, `engine-cryengine`,
  `engine-threejs`: running builds and captures in each engine.
- `open-world-streaming`: cell size, loading ranges and origin shifting for large worlds;
  `lod-hlod` for what distant cells show.

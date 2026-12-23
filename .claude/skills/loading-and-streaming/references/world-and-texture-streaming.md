# World and texture streaming

Contents: when to stream · chunk design · memory headroom · hitch budget during traversal ·
Unreal World Partition · Unity additive scenes · Godot background instancing · O3DE ·
CRYENGINE · texture and mesh streaming per engine · traversal test.

## When to stream

Stream the world when one level cannot fit in memory or loads too slowly, or when the design
wants no loading screens. Otherwise loading screens between areas are simpler, cheaper to test
and easier to keep hitch-free. The loading-screens-or-seamless decision card decides this.

Hybrid tricks hide loads without full streaming: a corridor, elevator, door that opens slowly,
or a squeeze through rocks gives a few seconds to load the next area (common practice).

## Chunk design

- Split the world into cells (chunks) on a grid, or into hand-made areas (rooms, districts).
- Keep everything a cell needs inside it; cross-cell references load neighbours by surprise.
- Keep always-needed things (player, HUD, core effects, audio banks) in a persistent part that
  never unloads.
- Load distance: far enough that a cell finishes loading before the player can see or reach
  it at top speed. Time to load one cell on the slowest storage × top speed ≈ minimum load
  distance (common practice). Fast vehicles need a bigger radius or a speed cap.
- Unload distance: larger than the load distance (hysteresis), so walking back and forth on
  a border does not load and unload the same cell repeatedly (common practice).
- Use low-detail stand-ins (HLOD, impostors) for distant cells so the horizon is not empty.

## Memory headroom

- Streaming needs room for the cells being loaded while the old ones are still in memory.
  Reserve headroom inside the memory budget from `performance-budgets`; a common starting point
  is room for the largest cell twice over (common practice).
- Watch peak memory, not average, during the fastest traversal on the smallest-memory target.
- When memory runs out, engines either drop texture quality (blurry textures), skip loading
  (holes), or crash on consoles and phones. Test the fastest traversal on the smallest target.

## Hitch budget during traversal

- During play, every frame should stay under `max_hitch_ms` in the load report; a common
  starting point is twice the frame budget (common practice), so 33 ms at 60 fps.
- Typical traversal hitch causes: creating many objects when a cell activates
  (instantiation), first-use shaders (shader), texture uploads (streaming), physics body
  creation (instantiation), garbage collection after unloading (gc).
- Fixes: time-slice activation over frames, warm shaders for streamed content, cap cells
  loading at once, unload in small steps.

## Unreal World Partition

- The world is split into cells by a runtime grid. Cell states: Unloaded, Loaded (in memory,
  not ticking or colliding), Activated (visible, ticking, colliding).
- Defaults for the main grid in the UE docs: Cell Size 12,800 cm, Loading Range 25,600 cm,
  Block on Slow Streaming off.
- Streaming sources: player controllers by default (Enable Streaming Source); other actors
  with the World Partition Streaming Source component, target state Loaded or Activated.
- **Data Layers** switch groups of actors (a quest's props, a night version) on and off; an
  Unloaded data layer keeps its actors out even in an activated cell.
- **HLODs** draw far cells cheaply; build them with Build > World Partition > Build HLODs.
- Debug: `wp.Runtime.ToggleDrawRuntimeHash2D`, `wp.Runtime.ToggleDrawStreamingSources`,
  `wp.Runtime.ToggleDrawStreamingPerfs`; `wp.Runtime.MaxLoadingStreamingCells` (default 4)
  caps cells loading at once.
- Block on Slow Streaming pauses the game while a needed cell loads instead of letting the
  player fall through; it prevents holes but is itself a long hitch. Treat each block as a
  hitch in the load report.
- Engine Streaming settings (Async Loading Time Limit and the actor and component time limits)
  trade traversal smoothness against load speed.

## Unity additive scenes and Addressables

- One persistent scene (player, managers) plus area scenes loaded with
  `SceneManager.LoadSceneAsync(name, LoadSceneMode.Additive)` or `Addressables.LoadSceneAsync`
  and unloaded with `SceneManager.UnloadSceneAsync` (or by releasing the Addressables handle).
- Trigger loads with volumes or distance checks around each area; keep the unload radius
  larger than the load radius, as above.
- Activation of a big scene runs `Awake` and `OnEnable` on every object in one frame; keep
  area scenes small or enable objects over several frames.
- Big open worlds: Unity has no built-in world partition; teams build cell grids of additive
  scenes or use packages (common practice).

## Godot background instancing

- Request the next area with `ResourceLoader.load_threaded_request`, then instance it when
  `THREAD_LOAD_LOADED` and add it to the tree.
- `instantiate()` and `add_child()` are main-thread work. For a large area, add its children in
  batches over several frames, or split the area into smaller scenes.
- Free far areas with `queue_free()`; drop references to their `PackedScene` so the resources
  unload.
- Godot has no built-in world partition; chunk managers are project code or addons
  (common practice).

## O3DE

- Areas can be prefabs spawned at runtime (spawnables, spawn tickets) and despawned when far.
- Built-in open-world streaming beyond prefab spawning and terrain is (unverified) in the
  official docs.

## CRYENGINE

- CRYENGINE supports segmented or layered large worlds in its docs for older versions; the
  current workflow and names are (unverified).

## Texture and mesh streaming

Streaming loads only the mip levels (or mesh detail) the camera needs and keeps the rest on
disk, so memory stays inside a pool.

| Engine | What exists | Key settings |
|---|---|---|
| Unreal | Texture streaming with a pool; Streaming Virtual Texturing | `r.TextureStreaming`, `r.Streaming.PoolSize` (MB; 0 = unlimited), `r.Streaming.MipBias`, `r.Streaming.FramesForFullUpdate`; virtual texture memory pools in project settings |
| Unity | Mipmap streaming (Quality settings > Textures > Mipmap Streaming) | Memory Budget (MB, covers streamed and non-streamed textures), Max Level Reduction (also the mip loaded at startup), per-camera Streaming Controller, `Texture.desiredTextureMemory` to size the budget, `QualitySettings.streamingMipmapsActive` |
| Godot 4.8+ | Texture streaming (mip levels), experimental | `rendering/textures/streaming/enabled` (editor restart), `.../memory_budget_mb`, `.../min_lod`, `.../max_lod`; textures imported as "Texture2D Streamed"; `TextureStreaming` singleton for runtime overrides and `get_memory_budget_bytes_used()` |
| Godot before 4.8 | No texture streaming; all mips load with the texture | Use smaller textures or split scenes |
| O3DE | (unverified) | — |
| CRYENGINE | Texture streaming exists in older docs; current settings (unverified) | — |

Rules:

- Size the pool from measurement: run the heaviest area and read what the engine wants
  (Unity `Texture.desiredTextureMemory`; Unreal texture streaming metrics view), then add headroom.
- A pool that is too small shows as blurry textures that never sharpen; a pool that is too big
  can push the game out of memory on small targets.
- UI, fonts and textures shown in close-up cutscenes often must not stream (they look blurry
  for a moment); mark them non-streaming or preload them.
- Fast camera cuts and teleports need a short preload of the destination, or textures pop.
- Audio streaming is owned by `audio-to-engine`.

## Traversal test

1. Pick the fastest route through the world (vehicle, fast travel, sprint) on the slowest
   storage and smallest-memory target.
2. Capture frame times and memory for the whole route, three times.
3. Count frames over `max_hitch_ms`; classify each (streaming, instantiation, shader, gc).
4. Watch for holes, falling through the floor, missing collision, blurry textures that stay.
5. Add hitches to the load report and run the checker with `--frames`.

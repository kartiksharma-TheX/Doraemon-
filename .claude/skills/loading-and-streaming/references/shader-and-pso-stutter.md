# Shader and pipeline (PSO) stutter

Contents: why it happens · how to see it · warm-up strategy · Unreal · Unity · Godot · O3DE ·
CRYENGINE · testing on a clean machine · what to record.

## Why it happens

Modern graphics APIs (Direct3D 12, Vulkan, Metal) draw with a pipeline state object (PSO): the
compiled shaders plus the fixed render state (blend, depth, vertex layout, render target
formats). The GPU driver compiles a PSO into machine code the first time it is needed. That
can take from a few to hundreds of milliseconds, and if the game thread or render thread waits,
the frame stalls. Unreal's PSO precaching page shows precache misses of 5–10 ms in its own
example capture, next to a 117 ms hitch it calls noticeable to the player.

Three things make it worse:

- **First use in play.** A new enemy, spell or material appears mid-fight, so its PSO compiles
  then.
- **Caches hide it.** The driver keeps compiled pipelines on disk, so the second run is smooth.
  Developers test on warm machines and never see what a new player sees. Driver updates usually
  delete the cache, so players see the stutter again after updating.
- **Variant explosion.** Every keyword or option combination is a separate shader variant.
  More variants mean more to compile, more to ship and more chances to miss one.

Older APIs (Direct3D 11, OpenGL, WebGL) hide much of this inside the driver, but can still
stall when a shader variant is first used.

## How to see it

1. Clear the engine's shader cache and the driver's pipeline cache (per engine below).
2. Run a release-like build and play the route that shows the most effects.
3. Capture frame times; frames over the hitch budget that vanish on a second run are almost
   always shader or pipeline compiles.
4. Confirm with the engine counter (Unreal PSO precache stats and log lines, Unity
   `GraphicsStateCollection` tracing, Godot pipeline compilation monitors).

## Warm-up strategy

Pick one per game with the shader warm-up decision card.

| Strategy | What the player sees | When it fits |
|---|---|---|
| Preparing screen | A short "Preparing shaders" screen on first launch and after a driver or game update | 3D games with many materials; the safest option |
| Compile in the background during play | Smooth play; some objects appear a moment late (Unreal skips the draw until the PSO is ready) | Games that accept brief pop-in |
| Warm at each loading screen | Longer loading screens, smooth play | Level-based games |
| None | Hitches on first use | 2D games with few shaders, jams |

Rules that hold everywhere:

- Warm behind something the player expects to wait for (boot, a loading screen), never in play.
- Show progress if the warm-up can take more than a few seconds; `menu-system` owns the screen
  and its time limits.
- Re-run the warm-up after the cache is invalidated (driver update, game patch).
- Keep a hidden instance of each spawned effect or enemy in the level so its pipelines exist
  before it appears (Godot docs recommend this; the same idea works everywhere).
- Change graphics settings only on a settings screen with a loading step, because new settings
  mean new pipelines.

## Unreal Engine 5

**PSO precaching** (on by default per the UE 5.9 docs, `r.PSOPrecaching`; the first version with that default is (unverified)): when a component
loads, the engine works out every PSO it could need and compiles them on background threads.

- If a PSO is not ready when the component would draw, the default
  (`r.PSOPrecache.ProxyCreationWhenPSOReady` on, `r.PSOPrecache.ProxyCreationDelayStrategy` 0)
  delays its render proxy and skips the draw. Value 1 draws it with the default material
  instead. Neither hitches; both cause brief pop-in.
- Compile threads default to 75 % of hardware threads, minimum 2
  (`r.pso.PrecompileThreadPoolPercentOfHardwareThreads`, `r.pso.PrecompileThreadPoolSizeMin`).
  The docs warn each compile thread can use up to 2 GB, so cap the count on low-memory machines.
- `r.PSO.RuntimeCreationHitchThreshold` (20 ms) is the length above which a runtime PSO
  creation is logged as a hitch.
- Validation: `r.PSOPrecache.Validation` (1 light, 2 detailed), then `stat PSOPrecache`, log
  lines "PSO PRECACHING MISS", and Unreal Insights timers "PSOPrecache: Missed" and
  "PSOPrecache: Too Late".
- Test with `-clearPSODriverCache`; the docs say the driver cache hides hitches otherwise. They
  also suggest `-corelimit=n` and `-processaffinity=n` (about 8 cores) to match common PCs.

**Bundled PSO cache** (manual, older and still supported): record PSOs by playing, ship them.

1. Set `bShareMaterialShaderCode=True` and `bSharedMaterialNativeLibraries=True` in
   `DefaultGame.ini` (`[/Script/UnrealEd.ProjectPackagingSettings]`), and
   `NeedsShaderStableKeys=true` under `[DevOptions.Shaders]` in the platform engine ini.
2. Set `r.ShaderPipelineCache.Enabled` 1, package, run with `-logPSO`, play every path and
   graphics setting. Recordings land in `Saved/CollectedPSOs`.
3. Copy the `.shk` files from the cooked `Metadata/PipelineCaches` folder next to the
   recordings and run the `ShaderPipelineCacheTools expand` commandlet to get a `.spc` file.
4. Put the `.spc` in `Build/<Platform>/PipelineCaches` and package again; the log must report
   "Wrote N binary PSOs" with N > 0.
5. At runtime `r.ShaderPipelineCache.StartupMode` picks how it compiles (0 paused, 1 fast,
   2 background, 3 precompile). Use fast during a preparing screen, background otherwise.

With precaching on, a bundled cache may not be needed; to collect only what precaching misses,
use `r.ShaderPipelineCache.ExcludePrecachePSO` (needs `r.PSOPrecache.Validation`).

## Unity

**Unity 6 PSO tracing and warming** (`GraphicsStateCollection`, marked experimental in the
manual):

1. In a development build, create a `GraphicsStateCollection`, call `BeginTrace` at startup,
   play the game, call `EndTrace`.
2. Save with `SaveToFile` (a `.graphicsstate` file) or send it to the Editor with
   `SendToEditor` (needs Development Build and Autoconnect Profiler).
3. Keep one collection per graphics API and build platform; states differ between them.
4. At load, call `WarmUp` (all PSOs) or `WarmUpProgressively` (a set number per call, to avoid
   blocking). Both return a job handle. Warmed PSOs are cached to disk for the next run.
5. Tracing works only in development builds; for release builds the manual points to a
   `Shaders.VariantsUploadedToGpuLastFrame` counter (exact use unverified).

**Older warm-up APIs**: `ShaderVariantCollection.WarmUp`, `Shader.WarmupAllShaders` and
`Experimental.Rendering.ShaderWarmup`. The manual says they are not recommended on Vulkan,
Direct3D 12 and Metal because they can create the wrong PSOs (missing render state); use them
on Direct3D 11, OpenGL, OpenGL ES and WebGL. `GraphicsStateCollection` falls back to shader
warm-up on those APIs from Unity 6.1.

**Variant stripping** shortens builds, shrinks the player and leaves fewer variants to warm:
turn off unused render-pipeline features in the pipeline asset, remove unused keywords, and
strip in code with `IPreprocessShaders` (see the Unity manual on shader variant stripping).

## Godot 4.x

- **Godot 4.4+** adds ubershaders and pipeline precompilation in the Forward+ and Mobile
  renderers: pipelines are compiled when a mesh or material is loaded, and an ubershader draws
  in the meantime. The Compatibility renderer (OpenGL 3.3, OpenGL ES 3.0, WebGL 2) has neither;
  there, show every material, shader and particle effect for at least one frame in view
  during loading.
- **Godot 4.5+** adds the shader baker: the export preset option Shader Baker > Enabled ships
  compiled shaders so first launch is faster. It does not bake final pipelines, lengthens
  export, adds a few MB, and works only for drivers the editor's platform supports (Vulkan and
  Direct3D 12 on Windows, Vulkan and Metal on macOS, Vulkan on Linux and Android). Not on web
  or Compatibility; `--headless` exports (unverified).
- The debugger's Monitors tab counts pipeline compilations by the step that triggered them
  (canvas, mesh, surface, draw, specialization). Counts only go up. Draw-step compilations
  should not happen; the docs ask to report them as bugs.
- Limits: 2D canvas pipelines are not precompiled; material overrides cannot compile at the
  mesh step; only one MSAA level is tracked; changing tracked features in play stutters.
- Practice from the docs: load a scene that uses each rendering feature early (hidden behind a
  `ColorRect` or in an off-screen `SubViewport`), load meshes on a background thread, keep a
  hidden instance of dynamically added effects with scripts disabled.
- Driver pipeline caches live outside the project and are cleared by driver updates; to test a
  first run, clear the driver cache or test on a freshly set up machine.

## O3DE

- Shaders compile offline in the Asset Processor. Each `.shader` produces a root variant
  (`.azshadervariant`) that can run any branch at runtime, plus baked variants listed in an
  optional `.shadervariantlist` file. Baked variants are faster; every option multiplies the
  count, so list only the combinations the game uses.
- When a baked variant is missing at runtime the root variant draws (slower shader, not a
  compile stall); how and when missing variants are compiled in shipped builds is (unverified).
- A pipeline state cache on disk for Direct3D 12 and Vulkan is (unverified) in the public docs.
- Test: build the release, delete the user cache folder and the driver cache, run the route,
  and check frame times as for any engine.

## CRYENGINE

- CRYENGINE 5 docs describe generating a shader cache before release: collect the shader
  combinations used while playing, compile them with the remote shader compiler, and ship the
  result in shader cache paks (pages "Generating Shader Combinations", "Remote Shader
  Compiler", "ShaderCache Generation").
- Exact cvar names, pak names and what a shipped build does with a missing combination are
  (unverified): the doc pages did not render on the check date. Read them before relying on a
  name.

## Testing on a clean machine

1. Use the release-like build the players get, never the editor.
2. Clear caches: the engine's user shader cache (Unreal `-clearPSODriverCache`; Unity and
   Godot: delete the project's cache folder under the user data path and the GPU driver's
   shader cache), or use a machine or OS account that never ran the game.
3. Reboot for a cold start; record `shader_cache_cleared: true` in the run.
4. Play the same route every time: boot, menu, first level, the effect-heaviest fight.
5. Capture frame times; list every frame over `max_hitch_ms` with cause `shader` when it is
   gone on the second run.
6. Repeat after each fix; a fix counts only when the cleared-cache run improves.

## What to record

- The strategy chosen and where warm-up runs (boot, each loading screen).
- Warm-up time on the slowest platform, cold, caches cleared.
- Shader hitches per platform in the load report, with `loading_screen: true` for the ones
  inside the preparing screen.

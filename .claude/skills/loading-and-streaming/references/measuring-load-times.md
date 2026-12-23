# Measuring load times and hitches

Contents: what to measure · cold and warm starts · clearing caches per engine · timing
methods · frame capture for hitches · classifying a hitch · the load log · common mistakes.

## What to measure

| Measure | Starts | Ends |
|---|---|---|
| `time_to_menu_s` | The player launches the game (process start) | The main menu accepts input |
| `time_to_gameplay_s` | The player presses Continue or New Game | The player has control in the level |
| Area load | The player triggers a load (door, fast travel) | Control returns |
| Hitch | — | Any frame longer than `max_hitch_ms` |

Measure on the reference hardware from `performance-budgets`, with a release-like build,
installed where players install it (the storage type goes in the report). Never measure in
the editor: it caches assets, compiles shaders differently and runs editor code.

## Cold and warm starts

- **Cold**: first launch after a reboot, so the operating system's file cache is empty and
  every byte comes from the disk. Players see this after turning the machine on.
- **Cold with caches cleared**: also delete shader and pipeline caches first. Players see this
  on first install and after driver updates. Required at least once per platform.
- **Warm**: launch again right after quitting. Files are in the OS cache. Players see this
  when restarting after a crash or a settings change.

Run at least 3 of each (common practice) and report the median. The gap between cold and warm
shows how much time is disk I/O: a large gap points at I/O, a small gap at CPU work
(decompression, instantiation, scripts, shaders).

## Clearing caches per engine

| Engine | Engine-side cache | How to start clean |
|---|---|---|
| Unreal | PSO cache, driver cache | Run with `-clearPSODriverCache` (UE PSO precaching docs) |
| Unity | PSO cache written by warm-up, driver cache | Delete the player's cache under the persistent data path and the GPU driver shader cache (exact paths unverified; check your platform) |
| Godot | Shader cache in the user data folder, driver pipeline cache | Delete the project's `shader_cache` in the user data folder (path unverified per OS) and the driver cache |
| O3DE | Asset and shader caches | Use a fresh install of the release build (paths unverified) |
| CRYENGINE | Shader cache paks and user shader folder | Use a fresh install of the release build (paths unverified) |

Driver caches: the GPU vendor control panels and OS settings can clear them; the safest clean
start is a machine or user account that never ran the game. Record what you cleared in the
platform `notes`.

## Timing methods

1. **In-game timestamps (best).** Log a monotonic timestamp at process start (or as early as
   the engine allows) and when the menu accepts input; log another pair for Continue → control.
   Engine clocks: Godot `Time.get_ticks_msec()` (from engine start), Unity
   `Time.realtimeSinceStartup`, Unreal `FPlatformTime::Seconds()`.
2. **Process start gap.** The engine clock starts after the executable and engine boot; add the
   time from double-click to the first log line, measured once with a stopwatch or screen
   recording, or a launcher script that records the launch time.
3. **Screen recording.** Record the screen at 60 fps and count frames from the click to the
   menu. Works on consoles and handhelds without code.
4. **Engine profilers** for detail: Unreal Insights (loading and asset loading channels),
   Unity Profiler and Profile Analyzer (loading markers), Godot's debugger and monitors.

Write the numbers into `docs/load-report.json` right after each run.

## Frame capture for hitches

- Capture every frame's duration in ms while loading and while traversing the route.
- Export one frame time per line, or a CSV with a `frame_ms` column, and pass it with
  `--frames` to the checker; it lists frames over `max_hitch_ms` that are not in the report.
- Use the capture tools from `performance-budgets` (its measuring reference covers each
  engine).
- Start the capture at a known moment (launch, or the Continue press) so `at_s` values match.
- Turn vsync off for captures, or frame times are rounded to the refresh interval.

## Classifying a hitch

| Signal in the profiler | Cause |
|---|---|
| Main or render thread waiting on file reads; much worse cold than warm | `io` |
| CPU busy in decompression (Oodle, LZ4, LZMA, zlib, texture transcoding) | `decompression` |
| Pipeline or shader creation markers; gone on the second run | `shader` |
| Spawning, instancing, component registration, physics body creation | `instantiation` |
| GC markers, `UnloadUnusedAssets`, purge of pending-kill objects | `gc` |
| Texture uploads, cell activation, mesh LOD loading during traversal | `streaming` |
| Game code: save parsing, level setup, AI or navigation init | `script` |

When two causes overlap, list the larger and note the other. Fix one cause at a time, then
re-measure with the same protocol, so each change has a measured effect.

## The load log

- `docs/load-report.json`: the latest round.
- `docs/load-reports/<date>.json`: each round kept, with a `build` string that says what
  changed ("LZ4 bundles", "shader warm-up screen").
- The checker result (`--json`) next to it, or in the milestone notes.

## Common mistakes

- Measuring warm only; cold is what new players get.
- Measuring on a fast NVMe development PC when players use hard drives or SD cards.
- Using one run; disk and OS background work vary between runs.
- Clearing the engine cache but not the driver cache, so shader hitches stay hidden.
- Counting the loading screen's own fade-in animation as load time, or stopping the timer
  before the player can actually move.
- Comparing runs from different builds or different install locations.

# Async loading per engine

Contents: rules for every engine · Godot · Unity · Unreal · O3DE · CRYENGINE · asset size and
compression · garbage and unloading after loads · storage and DirectStorage.

## Rules for every engine

- **Never load on the game thread during play.** A synchronous load blocks the frame until the
  disk and the decompressor finish. Use the engine's async call and keep drawing.
- **Separate reading from creating.** Async APIs read and decode in the background, but
  creating objects (instancing a scene, spawning actors, activating a scene) usually runs on
  the main thread. Spread creation over frames or hide it behind a loading screen.
- **Reference lazily.** A hard reference loads its target with the owner. A level that
  hard-references every weapon loads every weapon. Use soft references or paths for things
  that are not needed at once.
- **Preload the next area.** Start loading when the player commits (walks into the corridor,
  opens the map) so the load is done when they arrive.
- **Split big scenes.** One huge scene loads as one block. Split into a persistent part and
  streamed parts, or into rooms.
- **Measure before and after**; async code can be slower in total and still feel better.

## Godot 4.x

Threaded loading with `ResourceLoader`:

```gdscript
const LEVEL := "res://levels/harbor.tscn"

func start_loading() -> void:
    ResourceLoader.load_threaded_request(LEVEL)

func _process(_delta: float) -> void:
    var progress := []
    var status := ResourceLoader.load_threaded_get_status(LEVEL, progress)
    if status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
        $LoadingBar.value = progress[0] * 100.0
    elif status == ResourceLoader.THREAD_LOAD_LOADED:
        var scene: PackedScene = ResourceLoader.load_threaded_get(LEVEL)
        get_tree().change_scene_to_packed(scene)
        set_process(false)
```

- Signature: `load_threaded_request(path, type_hint = "", use_sub_threads = false,
  cache_mode = CACHE_MODE_REUSE)`. `use_sub_threads = true` loads faster but can slow the main
  thread.
- Poll `load_threaded_get_status` once per frame, not in a loop; `progress[0]` is 0.0–1.0.
  Statuses: `THREAD_LOAD_INVALID_RESOURCE`, `THREAD_LOAD_IN_PROGRESS`, `THREAD_LOAD_FAILED`,
  `THREAD_LOAD_LOADED`.
- `load_threaded_get` blocks like `load()` if loading has not finished; check the status first.
- Instancing (`instantiate()`) and adding to the tree run on the main thread. For a big
  scene, add children over several frames or behind the loading screen.
- `preload()` loads when the script loads; a `preload` chain in an autoload slows time to
  menu. Use `load_threaded_request` for anything big.
- Godot frees resources by reference counting when nothing holds them; keep a reference to
  preloaded areas or they unload before use.

## Unity

- **Scenes**: `SceneManager.LoadSceneAsync(name, LoadSceneMode.Additive)` loads without
  blocking. With `allowSceneActivation = false`, progress stops at 0.9 and the scene waits;
  the manual warns the async queue stalls until it is activated, so activate promptly.
- **Addressables**: `Addressables.LoadSceneAsync` and `Addressables.LoadAssetAsync<T>` load by
  address. `activateOnLoad = false` blocks the queue, including other Addressable loads, until
  `ActivateAsync` is called. With `LoadSceneMode.Single`, the current scene unloads and
  `Resources.UnloadUnusedAssets` runs. Keep the handle and release it when done, or memory
  leaks.
- `Application.backgroundLoadingPriority` affects both scene loads: higher priority loads
  faster and takes more frame time.
- **Resources folder**: `Resources.LoadAsync` works but everything in `Resources` is in the
  build and indexed at startup; prefer Addressables for anything large (common practice).
- **AssetBundle compression** (Addressables group setting): LZMA is the default and smallest;
  reading any asset decompresses the whole bundle. LZ4 (`ChunkBasedCompression`) compresses
  128 KB chunks and loads only what is needed, at near-uncompressed speed. Uncompressed is
  biggest and fastest. Bundles downloaded as LZMA are recompressed to LZ4 in the cache. Use
  LZ4 for local content (common practice); measure the size difference.
- Instantiating a large prefab is main-thread work; spread it over frames or use
  `Object.InstantiateAsync` where available (check the manual for your version).

## Unreal Engine 5

- **Soft references**: `TSoftObjectPtr` / `TSoftClassPtr` hold an `FSoftObjectPath` without
  loading. In Blueprint, use soft object references and the Async Load Asset node.
- **`FStreamableManager::RequestAsyncLoad`**: pass paths and a delegate; it calls back when the
  load finishes (even if some fail). The manager keeps loaded assets alive only until the
  delegate runs; keep the returned handle or a hard reference to keep them.
- Synchronous loads (`LoadSynchronous`, `SynchronousLoad`) stall the game thread; the docs say
  they suit small objects only.
- **Project Settings > Engine > Streaming**: Async Loading Thread Enabled, Async Loading Time
  Limit (ms per frame of async loading work), Priority Async Loading Extra Time, Use Background
  Level Streaming, Actor Initialization Update Time Limit, Components Registration Granularity.
  Lower per-frame limits mean smoother frames and longer loads.
- **Level streaming**: sublevels loaded with Load Stream Level or streaming volumes; the
  persistent level stays. For open worlds use World Partition (see the streaming reference).
- **Pak and IoStore compression**: Oodle Data is the plugin used for `.pak` and IoStore
  compression. Pak File Compression Format(s) = Oodle; `PackageCompressionMethod` Kraken is
  the usual choice; Mermaid and Selkie decode faster with less compression, Leviathan
  compresses more and decodes slower. `PackageCompressionLevel_Distribution` (default 7)
  changes packaging time, not decode speed.

## O3DE

- Levels and prefabs become spawnables (`.spawnable`) at build time. Spawn them at runtime from
  Script Canvas with a `SpawnableScriptAssetRef` variable, a Create Spawn Ticket node and the
  spawn nodes, as in the "Spawn and Despawn a Prefab" tutorial; in C++ the
  `SpawnableEntitiesInterface` does the same.
- How much of a spawn runs off the main thread, and the asset loading API names for async
  preloading, are (unverified); profile a spawn before relying on it in play.

## CRYENGINE

- CRYENGINE streams levels in layers and loads assets through its pak system; the current
  API names for async streaming and level layers are (unverified). Read the engine docs for
  your version and measure a spawn on the reference hardware.

## Asset size and compression

- Smaller data reads faster from slow storage; fast decompression matters on weak CPUs.
- Textures: GPU-compressed formats (`textures-to-engine`) load straight to the GPU; PNG or
  uncompressed textures must be converted at load.
- Audio: stream long files, decompress short ones on load (`audio-to-engine`).
- Many tiny files load slower than one pack of the same size on hard drives and SD cards
  (seek time); engines pack by default; keep it on.
- Duplicate assets across bundles or paks waste both space and load time; check the build
  report (Unity Addressables Analyze, Unreal Asset Audit) (common practice).

## Garbage and unloading after loads

- Unload what the last area used before loading the next, or memory peaks with both.
- Unity: `Resources.UnloadUnusedAssets()` (async; returns an `AsyncOperation`) walks the whole
  hierarchy and is slow; call it behind a loading screen, never in play. Single-mode scene
  loads call it already. Release Addressables handles first or nothing unloads.
- Unity C#: allocations during the load trigger garbage collection later; incremental GC
  (`GarbageCollector.incrementalTimeSliceNanoseconds`) spreads collection over frames. A
  `System.GC.Collect()` at the end of a loading screen moves the pause out of play (common
  practice).
- Unreal: garbage collection runs on a timer; forcing it at the end of a loading screen
  (`GEngine->ForceGarbageCollection(true)` or `CollectGarbage`) moves the pause out of play
  (common practice). GC settings are under Project Settings > Engine > Garbage Collection.
- Godot: resources are reference counted and free when the last reference goes; C# scripts
  also have the .NET garbage collector. Free big nodes with `queue_free()` behind the loading
  screen.

## Storage and DirectStorage

- Read speed differs greatly between NVMe SSDs, SATA SSDs, hard drives and SD cards; the
  slowest storage players use is the reference (common practice). Handhelds
  often run games from an SD card.
- Hard drives are slow at seeks: many small reads are much slower than one big read.
- **Unity**: Player Settings > Other Settings > Configuration > Enable DirectStorage (Windows;
  the manual recommends Windows 11). Unity uses it only for textures, meshes and Entities
  data, and does not use DirectStorage GPU decompression. A Unity post dates the feature to
  Unity 6.4 and lists Windows and Xbox Series X|S.
- **Unreal**: PC DirectStorage support in the shipped engine is (unverified) in Epic's public
  docs; consoles use their own I/O.
- **Godot, O3DE, CRYENGINE**: no DirectStorage support found in official docs (unverified).
- Test on the slowest storage you claim to support, and state minimum storage on the store
  page if an SSD is required.

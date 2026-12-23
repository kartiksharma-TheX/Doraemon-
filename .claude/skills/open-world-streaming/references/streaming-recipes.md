# Streaming recipes

Contents: Unreal World Partition, Unity additive scenes, Godot threaded loading, origin
rebasing, world-state persistence, load log.

## Unreal World Partition

1. New open world map or convert with the World Partition conversion commandlet.
2. World Settings > World Partition Setup: runtime grids with Cell Size and Loading Range;
   add a second grid with larger cells for big landmarks.
3. Actors set their runtime grid and whether they are spatially loaded; always-loaded actors
   (game mode helpers, sky) are not spatially loaded.
4. Streaming sources: the player controller by default; add a World Partition Streaming
   Source component to vehicles or cameras that need loading elsewhere.
5. HLOD layers (instancing, merged mesh, simplified mesh) built with the HLOD builder
   commandlet; Data Layers for states.
6. Large World Coordinates: UE5 uses doubles for world positions; keep custom maths in
   `FVector` (double) and convert to float only for rendering-local data.

## Unity additive scenes

1. One scene per cell, named by grid coordinate (`cell_12_-3`), marked Addressable.
2. A streamer keeps the set of cells within range; `Addressables.LoadSceneAsync(key,
   LoadSceneMode.Additive)` for new ones, `Addressables.UnloadSceneAsync(handle)` for far ones.
3. Limit activations per frame (`allowSceneActivation`, spread heavy `Awake` work).
4. Precision: Unity uses floats; shift the world (move root objects, reset physics, update
   cameras) when the player passes the threshold, or keep the world small.

## Godot threaded loading

1. One scene per cell; `ResourceLoader.load_threaded_request(path)` when the cell enters range.
2. Poll `load_threaded_get_status`; when loaded, `instantiate()` and `add_child` (main thread),
   spreading big cells over frames.
3. `queue_free` cells out of range; keep the PackedScene cache small.
4. Precision: official builds are single precision; build the engine with `precision=double`
   for very large worlds, or rebase the origin.

## Origin rebasing

```text
if |player.position| > threshold:
   offset = round(player.position / cell) * cell
   for root in world_roots: root.position -= offset
   world_origin += offset            # keep the absolute origin for saves and networking
   notify physics, particles, audio, AI paths and cached positions
```

Do it during a quiet frame; save positions as world_origin + local.

## World-state persistence

- Each placed object has a stable id (GUID set at placement, never regenerated).
- Store deltas: destroyed ids, moved objects with new transforms, spawned objects with type and
  transform, container contents.
- On cell load: spawn the cell, then apply deltas for ids in that cell.

## Load log

One line per event: `time, cell, requested|loaded|activated|visible|unloaded, memory_mb`.
A cell becoming visible before `activated` is pop-in; graph memory over the route to find
leaks.

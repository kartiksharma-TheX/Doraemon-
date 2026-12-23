---
name: blender-to-engine
description: >
  Moves models from Blender into Godot, Unity, Unreal or O3DE intact: one-command export with
  each engine's preset (glTF for Godot and O3DE, FBX with the right axis and scale for Unity and
  Unreal), rigged presets with deform-only bones and every clip, and naming that the importers
  act on (Godot -col/-colonly suffixes, Unreal UCX_ collision and SOCKET_ prefixes, Unity _LOD0
  groups). Use when the user asks to export a model, "it imports huge or rotated", "collision is
  missing" or "LODs don't work". Not for modeling (use blender-modeling) or textures (use
  textures-to-engine).
---

# Blender to engine

Deliver an exported file per asset that the engine imports at the right size and orientation,
with collision, LODs, sockets and animation clips recognised automatically, and an import log
without warnings.

## When to use

- Every time a Blender asset goes into the game, and when re-exporting after changes.
- Imports that are 100× too big or small, rotated 90°, mirrored, or missing parts.
- Setting up collision meshes, LOD sets, sockets/attachment points, or animation clips.
- Choosing between glTF and FBX.

**Not this skill:** making the mesh (`blender-modeling`), rigs and clips (`blender-rigging-anim`),
packing and compressing textures (`textures-to-engine`), engine-side scene setup (engine skills).

## Inputs

- `game.yaml`: `engine.name` and `version`, `conventions.exchange_3d`, `budgets`.
- The `.blend` that passed `blender-modeling`'s gate (applied transforms, review mesh clean).
- Decide format and settings with the table in Defaults; never ask about them.
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the player bump into this object? | Simple shapes like boxes and capsules (recommended: smooth movement, cheap) / an exact shape that follows the model (precise, but the player can snag on details) | At step 1 when the asset has no collision mesh yet |
| Add simpler versions of the model for when it is far away? | Yes (recommended for big scenes or objects repeated many times: steadier frame rate) / no, one model (less work; fine for small scenes) | At step 1 for a hero asset or one repeated many times |
| It looks the wrong size next to the player: which size is right? | The size in the Blender file, measured against the 1 m cube (recommended) / a size you name, like "as tall as a door" | *Always*, at step 6 when the capture shows a size mismatch |

## Workflow

1. **Name for the importer.** Ask the collision and distance-detail cards (Decision points) when
   they apply. Rename objects per [naming cheat sheet](assets/naming-cheatsheet.md):
   collision meshes, LODs, sockets. Then check:
   `forjia blender run skills/blender-to-engine/scripts/naming_report.py --blend FILE.blend -- --engine unreal`.
2. **Group per exported file.** One collection per asset (`Crate`), holding the render mesh, its
   collision and LODs. Export by collection so helpers and references stay out.
3. **Export.**
   - Static meshes: `forjia export FILE.blend --engine godot|unity|unreal|o3de [--collection Crate] [--out DIR]`.
   - Rigged or animated, web, or custom: `forjia blender run skills/blender-to-engine/scripts/export_with_preset.py --blend FILE.blend -- --preset unreal-rigged --out export/unreal/SK_Hero.fbx`
     (presets in `assets/export-presets.json`: `godot-static`, `godot-rigged`, `o3de-static`,
     `gltf-web`, `unity-static`, `unity-rigged`, `unreal-static`, `unreal-rigged`).
4. **Check the file.** glTF: `forjia asset check export/godot/Crate.glb --strict` (triangles,
   materials, UVs, scale hints, animations). FBX: check sizes after import (step 6), since
   `forjia asset check` reads glTF only.
5. **Import.** `forjia engine asset.import --file export/<engine>/Crate.glb --dest <folder>`.
   Per-engine import settings and checks: [engine import](references/engine-import.md).
6. **Verify in the engine.** `forjia engine logs --since 10m` (no import warnings), then
   `forjia engine capture` of a test scene with the asset next to a 1 m reference cube and the
   player capsule: right size, facing forward, standing on the floor, collision visible in the
   debug view. If the size looks wrong next to the player, ask the size card.
7. **Re-export on every change** with the same command; never fix scale or rotation inside the
   engine.

## Defaults

| Engine | Format | Axis / scale | Source |
|---|---|---|---|
| Godot 4 | glTF binary (`.glb`), modifiers applied, +Y up | 1 unit = 1 m | Godot recommends glTF 2.0; `forjia export` |
| O3DE | glTF (`.glb`) as `forjia` exports; FBX also supported by O3DE's Scene Pipeline | 1 unit = 1 m | `forjia export` |
| Unity | FBX, Apply Scalings "FBX All", forward −Z, up Y, Apply Transform (bake space) for static | imports at scale 1, no −90° X rotation | `forjia export` preset |
| Unity rigged | FBX, as above without baked space transform, deform bones only, all actions | Humanoid/Generic rig set in Unity | `unity-rigged` preset |
| Unreal | FBX, scale none (metres in; Unreal converts to cm), forward −Z, up Y, tangent space, no leaf bones | 1 Blender m = 100 Unreal cm | `forjia export` preset |
| Unreal rigged | FBX, as above, deform bones only, all actions | root bone at origin | `unreal-rigged` preset |
| Web / three.js / Babylon | GLB with meshopt geometry and KTX2 textures | 1 unit = 1 m | `forjia export --engine threejs` (runs glTF Transform when installed: `npm install -D @gltf-transform/cli@4`, KTX2 needs `toktx`); `gltf-web` preset for Draco only |
| Smoothing | Face smoothing written in FBX (`mesh_smooth_type="FACE"`) | avoids "no smoothing group" warnings | common practice |
| Names | ASCII, `_` and `-`; prefixes `SM_`, `SK_` for Unreal | Unreal asset naming | Epic FBX pipeline docs |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | `forjia export` per asset; collision as Godot `-colonly` boxes or engine primitives. |
| indie | Naming report clean; collision and LODs authored in Blender; import checked with logs and a capture. |
| aa | Export presets versioned in the repo; batch export of all assets in CI; naming report in CI; engine-side import scripts (run headless) for repeatable re-imports. |
| aaa | Asset pipeline tools with metadata (budgets, LOD distances, physics materials) carried into the engine; automated import validation; per-platform LOD and collision settings. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Names | `naming_report.py --engine ENGINE` | exit 0, warnings understood |
| Export | `forjia export ...` or `export_with_preset.py ...` | `ok: true`, file written |
| glTF content | `forjia asset check FILE.glb --strict` | exit 0; `animations` equals clip count for rigged assets |
| Game-ready | `forjia review mesh FILE.glb` | exit 0: within budget, ≤ 2 primitives per mesh, meshopt and KTX2 for web targets |
| Import | `forjia engine asset.import ...` then `forjia engine logs --since 10m` | no errors or warnings for the asset |
| Size and orientation | `forjia engine capture` next to a 1 m cube | the asset's height matches the asset plan, front faces the camera's forward |

## Gotchas

- **100× too small in Unreal or too big in Unity** → wrong unit/scale options → use the
  presets; never set scale on the imported asset.
- **Rotated −90° on X in Unity** → space transform not baked → `forjia export --engine unity`
  (bakes it for static meshes).
- **Collision missing in Unreal** → `UCX_` name does not match the render mesh exactly, or the
  collision mesh is concave → name `UCX_<RenderMesh>_NN`, split into convex pieces.
- **Collision missing in Godot** → suffix misspelled (`_collision`) → `-col`, `-convcol`,
  `-colonly`, `-convcolonly`; `naming_report.py` flags near misses.
- **LODs imported as separate objects in Unity** → names lack `_LOD0.._LODn` or a gap → rename;
  the report checks contiguity.
- **Extra bones and Rigify controls in the engine** → static preset used for a rig → `*-rigged`
  preset (deform-only).
- **Only one animation** → actions not kept → `blender-rigging-anim` `actions_to_nla.py`, then
  export again.
- **Materials pink or missing textures** → textures not packed/next to the file, or unsupported
  node setups → keep Principled BSDF with Image Texture nodes; `textures-to-engine` for maps.
- **A bridge needs both apps open** → live links between Blender and an engine editor stall an
  autonomous run → export with `forjia export`, import with `forjia engine asset.import`.

## Resources

- [naming cheat sheet](assets/naming-cheatsheet.md): read at step 1; per-engine prefixes and
  suffixes.
- [engine import](references/engine-import.md): read at steps 5–6 (import settings per engine,
  glTF vs FBX).
- `assets/export-presets.json`: exporter arguments per engine and kind.
- `scripts/naming_report.py`: names vs conventions; in Blender or with `--names` standalone.
- `scripts/export_with_preset.py`: export with a preset (rigged, web, custom).
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `engine-optimization`: when a frame-rate fix asks for LOD meshes or lighter geometry.
- `blender-modeling`, `blender-rigging-anim`, `blender-uv-bake`: what gets exported.
- `asset-conventions`: names and folders across the project.
- Engine skills (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`): import operation and logs.
- `verify`: capture and logs.

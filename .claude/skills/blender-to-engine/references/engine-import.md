# Engine import settings and checks

Contents: glTF vs FBX · Godot · Unity · Unreal · O3DE · test scene.

## glTF vs FBX

| | glTF 2.0 | FBX |
|---|---|---|
| Spec | Open (Khronos), metres, +Y up, PBR metallic-roughness | Proprietary (Autodesk), units and axes configurable |
| Best in | Godot, O3DE, web engines | Unity, Unreal |
| Materials | PBR materials and textures travel with the file | Only basic material slots; textures re-linked in the engine |
| Checked by `forjia asset check` | Yes | No (check after import) |

Unity and Unreal can import glTF through packages or plug-ins (Unity glTFast, Unreal's glTF
Importer plug-in), but FBX remains their mainstream path for skeletal meshes and animations.

## Godot 4

1. Copy the `.glb` into the project (`forjia engine asset.import`). Godot imports it as a scene.
2. Import dock / Advanced Import Settings: Meshes > Generate LODs (on by default), Light Baking
   (Static Lightmaps if using LightmapGI), physics per mesh if not done by suffix.
3. Animations: Loop Mode per clip (if names lack `loop`/`cycle`).
4. Check: `forjia engine logs` shows no import errors; open the scene; collision shapes visible
   with Debug > Visible Collision Shapes.
5. Inherit, do not edit: make an inherited scene from the imported `.glb` for scripts and extra
   nodes, so re-imports keep your changes.

## Unity

1. Copy the `.fbx` into `Assets/` (`forjia engine asset.import`).
2. Model tab: Scale Factor 1, Convert Units on, Bake Axis Conversion if the axes still look
   wrong; Read/Write off unless needed; Mesh Compression Off or Low; Generate Colliders only for
   level geometry.
3. Rig tab: None (static), Generic, or Humanoid (bipeds; configure the Avatar).
4. Animation tab: one clip per take; Loop Time for loops; rename takes.
5. Materials tab: Extract Materials, then assign textures (`textures-to-engine`).
6. Check: the Console has no import warnings; the asset's bounds in the Inspector match the
   asset plan size.

## Unreal

1. Import the `.fbx` into `/Game/<Folder>` (`forjia engine asset.import`).
2. Static Mesh: Auto Generate Collision off when `UCX_`/`UBX_` meshes exist; Combine Meshes on
   for single-asset files; Generate Lightmap UVs on for static lighting.
3. Skeletal Mesh: Import Animations on; Skeleton: reuse the character's existing skeleton for
   new clips; Use T0 As Ref Pose off unless frame 0 is the rest pose.
4. Normal maps: textures-to-engine sets Flip Green Channel for OpenGL maps.
5. Check: the Message Log (Asset Tools) has no warnings; Static Mesh Editor shows collision
   (Show > Simple Collision) and LODs.

## O3DE

1. Place the `.glb` (or `.fbx`) in the project's asset folder; the Asset Processor builds it.
2. Scene Settings (right-click the asset > Edit Settings): Meshes, PhysX colliders, Actors
   (skinned), Motions (clips).
3. Check: `forjia engine logs` reports no Asset Processor errors for the file.

## Test scene

Keep `tests/import_check` scene in the engine project: a floor, a 1 m cube, a player-sized
capsule, a camera and a light. Drop new assets there and capture with
`forjia engine capture --scene <test scene> --out .forjia/verify/import.png`.

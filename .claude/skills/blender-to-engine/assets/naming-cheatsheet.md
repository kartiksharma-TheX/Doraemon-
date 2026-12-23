# Naming cheat sheet for engine import

All engines: ASCII letters, digits, `_` and `-`; no spaces; no Blender `.001` suffixes. Name the
mesh data like the object (`naming_report.py` checks object names).

## Godot 4 (glTF)

Suffix on the object name; also accepted with `_` or `$` instead of `-`; case-insensitive.

| Suffix | Result on import |
|---|---|
| `-col` | Keeps the mesh, adds a static body with a trimesh (concave) collision |
| `-convcol` | Keeps the mesh, adds a convex collision |
| `-colonly` | Removes the mesh, keeps only a trimesh collision (invisible collider) |
| `-convcolonly` | Removes the mesh, keeps only a convex collision |
| `-navmesh` | Mesh becomes a navigation mesh |
| `-occ` / `-occonly` | Adds an occluder / becomes only an occluder |
| `-rigid` | Imported as a RigidBody3D |
| `-vehicle`, `-wheel` | VehicleBody3D and VehicleWheel3D |
| `-noimp` | Not imported |
| material `-alpha`, `-vcol` | Material with alpha / vertex colours |
| animation `loop`/`cycle` at start or end | Imported with loop enabled (no separator needed) |

`-colonly` on an Empty with display type Cube, Sphere, Single Arrow or Image makes a box,
sphere, separation ray or world-boundary shape.

Examples: `Crate`, `Crate-colonly` (simple box collider), `Fence-convcol`, `Level_floor-navmesh`.

## Unreal Engine (FBX)

| Name | Meaning |
|---|---|
| `SM_<Name>` | Static mesh |
| `SK_<Name>` | Skeletal mesh |
| `UBX_<RenderMesh>_NN` | Box collision (a rectangular box) |
| `UCP_<RenderMesh>_NN` | Capsule collision |
| `USP_<RenderMesh>_NN` | Sphere collision (8 segments is enough) |
| `UCX_<RenderMesh>_NN` | Convex collision (any closed convex shape) |
| `SOCKET_<RenderMesh>_NN` | Socket from an empty (attachment point) |

`<RenderMesh>` is the full render mesh name: `SM_Crate` → `UCX_SM_Crate_00`, `UCX_SM_Crate_01`.
Box and sphere collision fail on non-uniformly scaled meshes. LODs: Unreal reads LODs from an
FBX LOD Group, which Blender's FBX exporter does not write; import LOD1+ as separate files with a
headless Python script (`unreal.StaticMeshEditorSubsystem.import_lod`), or let Unreal
generate LODs (or Nanite for static meshes in UE5).

## Unity (FBX)

| Name | Meaning |
|---|---|
| `<Name>_LOD0` .. `<Name>_LOD7` | LOD Group created on import; LOD0 most detailed; no gaps |

Collision is set in Unity (Mesh Collider or primitive colliders); names do not create colliders.
Use separate low-poly meshes named `<Name>_collider` by project convention and assign them to a
Mesh Collider.

## O3DE

O3DE's Scene Settings decide what each mesh becomes (render, PhysX collider). Use
`<Name>_phys` by project convention for collision meshes and assign them in the PhysX tab of
the scene settings; there is no name-based rule in this skill's sources.

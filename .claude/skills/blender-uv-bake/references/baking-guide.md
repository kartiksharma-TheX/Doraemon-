# Baking guide

Contents: high/low preparation · extrusion vs cage · exploded bakes · mirrored and overlapping
UVs · lightmap UVs · more maps · resolution and memory.

## High and low preparation

- Same origin and position; apply transforms on both (`apply_transforms.py -- --origin keep`).
- The high mesh may be any topology (sculpt, Boolean result, subdivided); only its surface
  matters. Recalculate its normals outward.
- The low mesh carries the final UVs, smoothing and hard edges. Triangulate it before the bake
  if the engine import triangulates differently (rare with glTF; FBX importers triangulate
  quads in their own way): bake and game must see the same triangles for a perfect match.
- Name pairs `<Asset>_low` / `<Asset>_high`; for multi-part bakes put each high part in a
  collection and pass the collection name as `--high`.

## Extrusion vs cage

| Method | How | When |
|---|---|---|
| Extrusion | Rays start this far outside the low surface along its normals (`--extrusion`, metres) | Simple shapes; start at 1–2 % of the object size |
| Max ray distance | Rays stop after this distance (`--max-ray`) | Avoid hitting far parts; set just above the largest gap between low and high |
| Cage | A copy of the low mesh (same topology), pushed out (Alt+S / Displace) to enclose the high mesh (`--cage NAME`) | Hard surfaces with large angle changes, where extrusion makes waves or splits at hard edges |

Make a cage headless: duplicate the low object's mesh, add a Displace modifier with strength
= extrusion, apply via the evaluated mesh, name it `<Asset>_cage`. Topology must be identical
to the low mesh.

## Exploded bakes

When parts of one model are close together (a gun's grip and body), rays hit the wrong part.
Move each part (high and low together) apart by a fixed offset, bake, move back. Script it:
keep a dict of offsets per part name and apply/revert in the same run so the file is unchanged.

## Mirrored and overlapping UVs

- For unique detail (AO, baked damage) no overlaps at all.
- Symmetric parts may share UVs to save space: keep one side in 0–1, move the mirrored copy by
  exactly +1 in U before the bake (it bakes outside the image and is ignored), move it back after.
- Stacked identical parts (bolts, planks) can overlap the same way.
- The engine shows both copies with the same detail; asymmetric dirt must then come from a
  second UV set or a detail texture.

## Lightmap UVs

Static lighting in Unity (Progressive Lightmapper) and Unreal (Lightmass) needs a second UV
channel with no overlap and generous padding.

- Unity: Model import setting Generate Lightmap UVs, or author UV2 in Blender.
- Unreal: Static Mesh import Generate Lightmap UVs (Light Map Coordinate Index 1).
- Godot: LightmapGI uses UV2; set the import option Light Baking: Static Lightmaps, which
  generates UV2.
- Authoring in Blender: add a second UV map `UVLightmap`, Lightmap Pack or Smart UV with a
  larger margin (2–4× the texture padding).

## More maps

| Map | Bake type in Cycles | Use |
|---|---|---|
| Normal | `NORMAL` (tangent space) | Lighting detail |
| AO | `AO` | Crevice darkening; goes in ORM red channel |
| Curvature, cavity | Not a direct bake type; use Cycles Pointiness in a node mask (`texture-painting` `paint_wear.py`) or Material Maker from the normal map | Edge wear masks |
| Thickness | Not direct; Material Maker generates it from the mesh maps | Subsurface masks |
| ID / colour mask | `DIFFUSE` with only colour contribution, materials with flat colours on the high mesh | Material selection in painters |
| Height / displacement | `EMIT` from a height-encoding shader, or Material Maker | Parallax, tessellation |

`bake_maps.py` covers normal and AO. Add other types in a copy of the script by extending
`BAKE_TYPES` and passing `pass_filter` for `DIFFUSE` (`{"COLOR"}`).

## Resolution and memory

Uncompressed RGBA8 memory = width × height × 4 bytes × 1.33 (mip chain). A 2048² map is
about 21 MiB uncompressed with mips, about 5.3 MiB as BC7 or ASTC 4×4 (8 bits per pixel) with
mips. `forjia budget` sums uncompressed PNG memory against
`budgets.texture_memory_mb`.

# Terrain pipelines

Contents: generator export, engine import, layer rules, caves, Godot terrain.

## Generator export (Gaea, World Machine, Houdini)

1. Set the build resolution to the engine size (Unreal 4033, Unity 4097 or 2049).
2. Export height as 16-bit PNG or RAW (R16), with the world height range written down: the
   engine needs it to set the vertical scale.
3. Export masks at the same or half resolution: flow (rivers), wear or erosion, deposits,
   slope, snow. They drive material layers.
4. Keep the generator file and the export settings in `art-source/terrain/` so the terrain can
   be rebuilt.

## Engine import

| Engine | Import |
|---|---|
| Unreal | Landscape Mode > Import from File; pick the section size and components from the recommended table; set Z scale so the range matches (Z scale 100 gives -256 m to 256 m); World Partition landscapes split into streaming proxies |
| Unity | Terrain > Import Raw (16-bit, byte order matching the file); heightmap resolution 2^n + 1; terrain size sets metres; height sets the vertical range; Terrain Layers for materials |
| Godot | No built-in terrain: Terrain3D (GDExtension, import heightmaps as EXR, R16 or PNG and paint up to 32 textures) or HTerrain; or meshes from Blender for small maps |
| three.js | `PlaneGeometry` displaced in a vertex shader by the heightmap, or chunked meshes; LOD by chunk |

## Layer rules (auto-material)

| Layer | Rule |
|---|---|
| Rock | slope above 35 to 40 degrees, blended over 5 degrees |
| Grass | slope below 30 degrees, below the snow line |
| Dirt | flow and wear masks, paths painted by hand |
| Sand | height near water level, deposits mask |
| Snow | height above the snow line with noise, less on steep slopes |

Height-based blending (blend by each layer's height map, not linear) keeps edges natural.

## Caves and overhangs

Terrain is a height field: one height per point. Cut a hole (Unreal Visibility layer, Unity
Terrain Holes, Terrain3D holes) and place cave meshes; hide the seam with rocks.

## Godot notes

- Terrain3D supports regions (tiles), LOD clipmaps, collision generation, holes, foliage
  instancing and up to 32 textures; check its documentation for the version matching the
  project's Godot release.

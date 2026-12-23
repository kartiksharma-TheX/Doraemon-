# Material Maker guide

Contents: graph structure · parameters and variants · export profiles and file names · command
line · when to use Blender nodes instead.

## Graph structure

One graph per material family, left to right:

1. **Shape**: patterns (bricks, tiles, planks, noise, Voronoi, SDF shapes) that define the
   height map. Everything else derives from height.
2. **Height**: combine shapes and noise into one height map (0 = deepest, 1 = highest).
3. **Masks** from height and its derivatives: edges (wear), cavities (dirt), random per-tile
   values (colour variation).
4. **Channels**: albedo from colour ramps driven by masks; roughness from masks plus noise;
   metallic as 0/1 masks; normal from height (Normal Map node); AO from height (Occlusion node).
5. **Material** node (the output): connect every channel. Its export profiles decide files.

Keep the graph tileable: use only tileable nodes; check by previewing a 2 × 2 repeat in the 2D
preview.

## Parameters and variants

- Add a **Remote** node; link the parameters a variant should change (base hue, wear amount,
  dirt amount, tile count, seed).
- Variants are `.ptex` copies whose only difference is Remote values: `brick_clean.ptex`,
  `brick_mossy.ptex`. Diff the files to confirm only parameter values changed.
- Seeds: change the seed parameter, not the graph, to make non-repeating variations of the
  same material.

## Export profiles and file names

Profiles of the Material node (read from `material.mmg`), with the texture files each writes.
`<n>` is the graph file name without extension.

| Profile (`-t`) | Files |
|---|---|
| `Godot/Godot 4 Standard`, `Godot/Godot 4 ORM` | `<n>_albedo.png`, `<n>_orm.png`, `<n>_normal.png`, optional `_emission`, `_heightmap`, `_sss` |
| `Unity/3D`, `Unity/URP` | `<n>_albedo.png`, `<n>_metal_smoothness.png`, `<n>_normal.png`, `<n>_occlusion.png`, optional `_height`, `_emission` |
| `Unity/HDRP` | `<n>_albedo.png`, `<n>_maskmap.png`, `<n>_normal.png`, optional `_height`, `_emission` |
| `Unreal/Unreal Engine 5` (and `Unreal Engine 4`) | `<n>_albedo.png`, `<n>_orm.png`, `<n>_normal.png`, optional `_emission`, `_height` |
| `GLTF/Plane` | `<n>_albedo.png`, `<n>_orm.png`, `<n>_normal.png`, optional `_emission` |
| `Blender` | `<n>_albedo.png`, `<n>_rough.exr`, `<n>_metal.exr`, `<n>_normal.png`, `<n>_occlusion.exr`, optional others |

Profiles also write engine material files (for example a Godot `.tres`); the texture files are
what `mm_export.py` checks. Because Material Maker already packs ORM, metal-smoothness and mask
maps, `textures-to-engine` only has to compress these.

## Command line

```bash
material_maker --export-material -t "Unreal/Unreal Engine 5" -o OUT_DIR --size 2048 graphs/*.ptex
```

Flags read from the source (`parse_args.gd`): `--export-material` (or `--export`),
`-t/--target` (default `Godot/Godot 4 Standard`), `-o/--output-dir` (created if missing),
`--output-file` (name pattern: `%f` file name, `%n` lower-case material name), `--size`
(default 2048), then input files; `*` wildcards are expanded by Material Maker itself. There is
no `--help` flag. The app renders on the GPU: it opens a window briefly. `mm_export.py` wraps the
call and checks the outputs.

## When to use Blender nodes instead

- The material only exists on one baked asset: paint or bake it (`texture-painting`).
- Geometry-dependent effects (dirt by world height, moss on top faces): bake in Blender from a
  node setup (`texture-painting` `paint_wear.py` builds masks this way).
- Material Maker covers tileable surfaces and trim sheets best.

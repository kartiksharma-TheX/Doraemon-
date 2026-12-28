# LOD recipes

Contents: engine LOD setup, HLOD, impostors, transitions.

## Engine LOD setup

| Engine | Setup |
|---|---|
| Unreal | Static Mesh Editor > LOD Settings: number of LODs, reduction settings (percent triangles), Screen Size per LOD (auto or manual); LOD Group presets per asset type; per-platform minimum LOD; Nanite per mesh for supported targets |
| Unity | `LOD Group` component: renderers per LOD with transition as a share of screen height; Fade Mode cross-fade with `LOD_FADE_CROSSFADE` in shaders; LOD Bias in Quality settings per device |
| Godot | Automatic mesh LOD generated on import (`lod_bias` on GeometryInstance3D, Mesh LOD threshold in project settings); manual LODs and HLOD with `visibility_range_begin/end` and fade modes |
| three.js | `THREE.LOD` with `addLevel(object, distance)` (distance based: convert screen size to distance from the field of view); meshoptimizer's simplifier (WebAssembly) to build levels |

Screen size to distance: `distance = bounds_radius / (screen_size x tan(fov_y / 2))`.

## HLOD

1. Cluster: group actors per cell or per block (Unreal HLOD layers do this per World Partition
   grid cell).
2. Build: merge meshes (keeps instancing out), simplify to a target triangle count, bake
   materials into one atlas (albedo, normal, roughness).
3. Show the proxy when the cluster is beyond the loading range; hide it when the real cell is
   loaded.
4. Rebuild HLOD in the pipeline when source cells change (Unreal: HLOD builder commandlet).

## Impostors

- Billboards or octahedral impostors for repeated big objects (trees, rocks, distant
  buildings); bake normals and depth for lighting and parallax.
- Use at very small screen sizes or beyond the HLOD range.

## Transitions

| Method | Cost | Notes |
|---|---|---|
| Plain switch | None | Fine below about 5 % of screen height |
| Dithered cross-fade | Both LODs drawn during the fade, with a dither pattern | Works with opaque deferred rendering; pairs well with TAA |
| Alpha cross-fade | Transparency sorting | Avoid on opaque meshes |
| Geomorphing | Vertex shader work | Terrain and continuous LOD only |

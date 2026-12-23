---
name: blender-uv-bake
description: >
  Unwraps and bakes game meshes in Blender: UVs without overlaps, consistent texel density,
  padding sized for the texture resolution, and high-to-low bakes of normal and ambient
  occlusion maps with a cage or extrusion, all headless. Use when the user asks for UVs, "the
  texture is stretched", "seams show", "bake the high poly", a normal map or AO map, or
  lightmap UVs. Not for modeling the mesh (use blender-modeling), painting the textures (use
  texture-painting) or packing maps for an engine (use textures-to-engine).
---

# Blender UVs and baking

Deliver a low-poly mesh with clean, non-overlapping UVs at the project's texel density, plus
normal and AO maps baked from the high-poly version that show detail without artefacts. Every
step runs headless and ends with an artifact: a mesh report and the baked PNGs.

## When to use

- A mesh has no UVs, overlapping UVs, stretched or blurry textures, or visible seams.
- Making a game mesh look detailed by baking a sculpt or high-poly model onto it.
- Preparing a second UV channel for lightmaps (Unity, Unreal static lighting).
- Choosing texture resolution and padding for a set of assets.

**Not this skill:** the mesh shape and LODs (`blender-modeling`), surface painting and
materials (`texture-painting`, `materials-procedural`), channel packing and compression
(`textures-to-engine`).

## Inputs

- `game.yaml`: `game.scope`, `game.dims`, camera from the design (first person, third person,
  top-down), `budgets.texture_memory_mb`, `engine.name`.
- The `.blend` with the low-poly (and high-poly, if baking) mesh, transforms applied.
- `.forjia/decisions.json`: choices already made. Ask the cards in Decision points that are still
  open; decide padding, seams and bake settings yourself and say what you chose in one line.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How sharp should textures be up close? | 512 px per metre (third-person view, balanced size) / 1024 px per metre (first person or close-ups, sharper, four times the pixels) / 128–256 px per metre (top-down, mobile or background, smallest download) | *Always*, before step 1, when not already set for the project |
| Should the model get baked detail from a high-detail version? | Yes, normal and AO maps (looks detailed, stays cheap to draw) / No bakes, flat colours or trim sheets (fastest, fine for a jam) | Before step 5, when a high-poly version exists or could be made |

## Workflow

1. **Pick texel density and resolution**: ask the sharpness card, then size by the object: a 2 m
   crate at 512 px/m needs about 1024 px for its unwrapped surface. Write both in the asset plan.
2. **Mark hard edges as seams** (for organic meshes, mark seams where they are hidden). Every
   hard (split-normal) edge must be a UV seam, or the normal bake shows a gradient there.
3. **Unwrap.**
   `forjia blender run skills/blender-uv-bake/scripts/uv_unwrap.py --blend FILE.blend -- --resolution 2048 --padding-px 16`
   (`--method seams` for marked seams, `--atlas` to share one texture between several objects,
   `--force` to redo existing UVs).
4. **Check overlap and density.** `forjia review mesh FILE.blend` (fails on UV overlap above
   2 %), and `forjia blender run mesh_report --blend FILE.blend -- --texture-size 2048` for
   `texel_density_px_per_m` per mesh. Values across a set should be within ±20 % of the target.
5. **Prepare the bake** if the baked-detail card says yes. High and low share the same position; the
   high mesh covers the low one completely. Start with extrusion ≈ 1–2 % of the object size; use a
   cage object (a copy of the low mesh, pushed out along normals until it encloses the high mesh)
   when extrusion causes wavy or missing areas. Details: [baking guide](references/baking-guide.md).
6. **Bake.**
   `forjia blender run skills/blender-uv-bake/scripts/bake_maps.py --blend FILE.blend -- --high Rock_high --low Rock_low --out-dir art/textures/rock --resolution 2048 --margin-px 16`
7. **Inspect.** Open each PNG. Normal map: mostly lavender (128,128,255), no hard colour
   breaks inside an island, no red/green blotches at the edges (ray misses). AO: white on open
   surfaces, dark in crevices, no black islands. Then `forjia review texture art/textures/rock`.
8. **Fix and rebake** with the Gotchas table; rerun only the failing map with `--maps normal`.
9. **Hand off** to `texture-painting` or `materials-procedural` for colour and roughness, and
   to `textures-to-engine` for packing and compression.

## Defaults

| Item | Default | Source |
|---|---|---|
| Texel density, third person / indie | 512 px/m (5.12 px/cm) | common practice |
| Texel density, first person, close-up props | 1024 px/m (10.24 px/cm) | common practice |
| Texel density, top-down, mobile, background | 128–256 px/m | common practice |
| Padding (island gap and bake margin) | 4 px at 512, 8 at 1024, 16 at 2048, 32 at 4096 | common practice: doubles with resolution so mip levels do not bleed; Blender's bake margin default is 16 px |
| Smart UV angle limit | 66° | Blender default |
| UV overlap allowed | 0 % for baked maps; mirrored halves only when they share identical detail and are offset during the bake | `forjia review mesh` limit 2 % |
| Normal map space | Tangent space, MikkTSpace, OpenGL (Y+) as baked in Blender | Blender, Godot and Unity use Y+; Unreal Y− (flip in `textures-to-engine`) |
| Bake colour space | Non-Color for normal and AO | they are data, not colour |
| Bake samples | 64 for AO (raise to 128 if noisy) | common practice |
| Resolution | Power of two, ≤ 4096 | `forjia review texture` default limit 4096 |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Smart UV, no bakes; flat colours or trim sheets. |
| indie | Smart or seam UVs with the texel density table; normal + AO bakes for hero assets. |
| aa | Texel density per asset class in the asset plan and checked for every asset; cages for all bakes; lightmap UVs where static lighting is used; trim sheets and atlases for kits. |
| aaa | Density standards per platform, automatic UV QA in CI (`forjia review mesh`), bakes from sculpts with cages and per-part explosions, curvature and thickness maps for material authoring, second reviewer on hero assets. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| UVs exist, no overlap | `forjia review mesh FILE.blend` | exit 0 (overlap ≤ 2 %) |
| Texel density | `forjia blender run mesh_report --blend FILE.blend -- --texture-size N` | each mesh within ±20 % of the target |
| Maps written | `bake_maps.py` envelope | `maps` lists every requested file |
| Maps valid | `forjia review texture DIR` | power of two, ≤ 4096, within texture memory budget |
| Bake clean | open the PNGs, describe them | no ray-miss blotches, no seams inside islands, AO without black islands |
| In engine | `forjia engine capture` after import | lit surface shows the detail, no lighting seams |

## Gotchas

- **Red or green blotches on the normal map** → rays missed the high mesh → increase extrusion
  or use a cage; set `--max-ray` slightly above the gap between meshes.
- **Detail from one part projected onto another** (a handle onto the body) → rays hit the wrong
  surface → bake parts separately ("exploded" bake: move parts apart in both high and low, bake,
  move back).
- **Visible seam lines in the engine** → too little padding, or a hard edge not split in UVs →
  padding from the table; mark hard edges as seams.
- **Gradient banding across flat faces** → smoothing on the low mesh does not match the bake →
  bake and export with the same normals; export tangents; split hard edges.
- **Lighting looks inverted in Unreal** → OpenGL normal map in a DirectX engine → flip green in
  `textures-to-engine`, never by re-baking.
- **Blurry texture on one object of a set** → texel density lower than the others →
  `--atlas` unwrap the set together or scale its islands to the target density.
- **`smart_project` poll failed** → not in edit mode or no active object → `uv_unwrap.py`
  sets both; reuse its pattern in custom scripts.
- **Asking "what texel density?"** → a non-expert cannot judge → ask the sharpness card in plain
  words (sharp up close vs small download), plus "Other".
- **AO is pitch black** → the low mesh itself occludes, or the high mesh is inside out →
  recalculate normals on the high mesh; bake AO from the high mesh only (selected to active).

## Resources

- [baking guide](references/baking-guide.md): read at step 5 and whenever a bake shows
  artefacts (cages, explosions, mirrored UVs, lightmap UVs, extra maps).
- `scripts/uv_unwrap.py`: step 3; `--resolution`, `--padding-px`, `--method`, `--atlas`, `--force`.
- `scripts/bake_maps.py`: step 6; `--high`, `--low`, `--maps`, `--extrusion`, `--cage`, `--max-ray`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `verify`: final in-engine capture.

---
name: materials-procedural
description: >
  Creates tileable PBR materials procedurally and from free libraries: CC0 sources first (Poly
  Haven, ambientCG), Material Maker graphs with batch command-line export per engine, correct
  PBR channels and values, and many variants from one graph. Use when the user asks for a
  material, "stone floor", "rusty metal", a tileable texture, trim sheets, texture variants or
  "make the surfaces look real". Not for hand-painting a specific model (use texture-painting)
  or packing and compressing maps for an engine (use textures-to-engine).
---

# Procedural materials

Deliver tileable, physically plausible materials (base colour, normal, roughness, metallic,
AO, optional height and emission) for every surface type in the asset plan, exported in the
layout the engine expects, with variants made from one source graph so the set stays
consistent.

## When to use

- Floors, walls, terrain, rock, wood, metal, fabric: any surface that repeats.
- Trim sheets and decals for modular kits.
- Several variants (clean, dirty, mossy, damaged) of one material.
- Checking that existing materials have sane PBR values.

**Not this skill:** unique painted detail on one model (`texture-painting`), UVs and bakes
(`blender-uv-bake`), engine import and compression (`textures-to-engine`), shader code
(`shader-programming` upstream), lighting and mood (`lighting-and-mood`).

## Inputs

- `game.yaml`: `game.art_style`, `engine.name` (picks the export profile), `game.scope`,
  `budgets.texture_memory_mb`, `tools.materials`.
- The material list in the asset plan (surface, real-world tile size, variants).
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that the
  art style and the log do not answer.
- The style family's profile for this stage: `docs/art-direction.md`, or `python
  <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What should the surfaces look like? | Follow the game's art style (keeps everything consistent) / Realistic, from free CC0 scans (Poly Haven, ambientCG) / Stylised, made in Material Maker | *Always*, before step 2, when the art style does not decide it |
| New or weathered? | Lightly weathered (lived-in) / Clean and new / Heavily aged, with rust, cracks and dirt | Before step 3; show a tiled preview of each when cheap |
| How sharp should surface textures be? | 2048 px for hero surfaces, 1024 common, 512 small or distant (balanced) / 1024 px for everything (smaller download, softer up close) / 2048 px for everything (sharpest, more memory) | Before step 5, when the asset plan gives no size |
| How many versions of each material? | One per material, plus variants only where repeats show / Several variants per material (hides repetition, more files to review) | Before step 4 |

## Workflow

1. **List surfaces** and the real size one tile covers (a brick wall tile: 2 × 2 m; a floor
   plank tile: 1 × 1 m). Write them in the asset plan.
2. **Library first.** Ask the surface-look card. For realistic or semi-realistic styles, look for a
   CC0 match on Poly Haven or ambientCG before authoring. Steps and checks:
   [sources and licences](references/sources-and-licences.md). Record source URL and licence in the
   asset plan. Tint its base colour to the bible colour of that surface
   (`magick in.png -fill "#rrggbb" -tint 70 out.png`): the same scans are in thousands of games.
3. **Author what the library lacks** (wear level from the new-or-weathered card) in Material Maker
   (stylised styles, trim sheets, specific variants). One `.ptex` graph per material family; expose
   parameters (colour, wear, scale, seed) on a Remote node so variants differ only by parameters.
   Graph patterns: [Material Maker guide](references/material-maker-guide.md).
4. **Variants.** Ask the versions card. Save each variant as its own `.ptex` (a copy with different
   Remote values), named `<material>_<variant>.ptex`. Never fork the graph structure for a variant.
5. **Batch export.**
   `python skills/materials-procedural/scripts/mm_export.py art/materials/src/*.ptex --engine godot --out art/materials/godot --size 2048`
   (size from the sharpness card).
   Engines: `godot`, `godot-orm`, `unity`, `unity-urp`, `unity-hdrp`, `unreal`, `gltf`, `blender`.
   Exit 1 lists graphs with missing maps; exit 3 means Material Maker is missing (`tool-setup`).
6. **Check values.** `forjia review texture art/materials/godot` (size, power of two, memory).
   Then check the PBR ranges in [PBR values](references/pbr-values.md) on the base colour and
   roughness of each material, by sampling the PNGs.
7. **Preview tiled.** In Blender, apply the maps to a 4 × 4 m plane with UVs scaled to the tile
   size and render with `skills/blender-modeling/scripts/contact_sheet.py`; look for visible
   repetition and seams. Or `forjia engine capture` on a test scene.
8. **Hand off** to `textures-to-engine` for packing (if the export profile did not already pack)
   and compression, then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Tileable material resolution | 2048² hero surfaces, 1024² common, 512² small or distant | common practice |
| Export size flag | `--size 2048` | Material Maker CLI default is 2048 |
| Base colour (non-metal) range | 30–50 to 240 sRGB; avoid pure black and pure white | Adobe PBR Guide |
| Metal base colour | 180–255 sRGB (reflectance of the metal) | Adobe PBR Guide |
| Metallic | 0 or 1; in-between only on transitions (rust edges, dirt over metal) | Unreal "Physically Based Materials" |
| Roughness | Never 0 or 1 across a whole surface; vary it at the scale of the detail | common practice |
| Normal map | OpenGL (Y+), Non-Color; strength from the height range, not maxed | Material Maker exports Y+ |
| AO in material | Only small-scale crevices; large-scale AO comes from the engine or bakes | common practice |
| Colour spaces | Base colour and emission sRGB; everything else linear | glTF 2.0 spec |
| Sources | CC0 libraries first, then own Material Maker graphs | licence simplicity |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | 3–6 library materials at 1024²; no variants. |
| indie | Library plus a few Material Maker graphs; 1–3 variants per key surface; values checked. |
| aa | A material library with naming, a value chart per material class, trim sheets for kits, a calibrated preview scene in the engine, decals for variation. |
| aaa | Material standards per surface class (scanned reference values), shared master graphs, automated batch export in CI, per-platform resolutions, art-director review of every material in the calibrated scene. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Every map exported | `mm_export.py ...` | exit 0, `missing` empty |
| Texture files valid | `forjia review texture DIR` | exit 0 |
| PBR ranges | sample PNGs as in [PBR values](references/pbr-values.md) | base colour and metal values within range |
| On the bible palette | `forjia review palette art/materials/<engine>` (base colour maps) | exit 0: 70 % or more near a palette colour |
| Tiling | tiled preview PNG (contact sheet or engine capture) | no visible seams; repetition not obvious at gameplay distance |
| Licence | asset plan entry | source and licence recorded for every library material |

## Gotchas

- **Material looks plastic** → uniform roughness → add roughness variation tied to the detail
  (scratches, dirt, wear) and check metallic is 0 or 1.
- **Lighting looks flat or "chalky"** → base colour has baked lighting or AO → remove shading
  from base colour; keep AO in its own channel.
- **Lighting is inverted in Unreal** → OpenGL normal map → `textures-to-engine` flips green.
- **Visible grid of repeats** → tile too small or a distinctive feature → larger tile size,
  break up with decals or a second detail layer, use variants.
- **Colours wrong after import** → base colour imported as linear or roughness as sRGB → fix
  per map in `textures-to-engine`.
- **CLI export produces nothing on a headless Linux machine** → Material Maker renders with the
  GPU and needs a display → run on the user's desktop, or try `xvfb-run` (not verified).
- **Open question "weathered or new?"** → a non-expert stalls → ask the card with concrete options
  and a tiled preview, plus "Other".
- **Variants drift apart** → copied and edited graph structure → keep one graph, variants as
  parameter sets only.

## Resources

- [sources and licences](references/sources-and-licences.md): read at step 2 (Poly Haven,
  ambientCG, licence records, download steps).
- [Material Maker guide](references/material-maker-guide.md): read at steps 3–5 (graph
  structure, Remote parameters, export profiles and file names, CLI details).
- [PBR values](references/pbr-values.md): read at step 6 and when a material "looks wrong".
- `scripts/mm_export.py`: batch export and map check; `--engine`, `--out`, `--size`, `--dry-run`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `asset-conventions`: file names and folders.

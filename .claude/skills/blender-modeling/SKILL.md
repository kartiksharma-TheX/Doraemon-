---
name: blender-modeling
description: >
  Builds and fixes game-ready 3D models in Blender, headless first: bpy scripts that use the data
  API, idempotent rebuilds, Geometry Nodes variation, applied transforms, origin at the base,
  clean quads, LODs and a rendered contact sheet as proof. Use when the user asks to model a
  prop, building, weapon, rock or kit piece, "make it low poly", "add LODs", or when Blender
  scripts fail with "context is incorrect". Not for rigging or animation (use
  blender-rigging-anim), UVs and baking (use blender-uv-bake) or engine export (use
  blender-to-engine).
---

# Blender modeling

Deliver a mesh that drops into any engine at the right size, facing the right way, with sane
topology, LODs and a preview image that proves it looks as intended. Every mesh is game-ready
(budget, LODs, few draw calls) and belongs to this game only: its shapes and colours come from
the style bible, never from a default primitive or a stock look. Work headless through
`forjia blender run` with scripts that can be rerun safely. Every step runs without a window, so
an agent finishes the mesh alone.

## When to use

- Modeling props, architecture, modular kits, weapons, vehicles, rocks and foliage cards.
- Turning a concept or blockout into a game mesh; making procedural variations (Geometry Nodes).
- Fixing scale, rotation, origin, n-gons, shading or triangle count before export.
- Making LOD0..LOD3 and a preview sheet for review.

**Not this skill:** characters' design and proportions (`character-modeling`), skeletons and
clips (`blender-rigging-anim`), UV layout and baking (`blender-uv-bake`), materials
(`materials-procedural`, `texture-painting`), engine export presets (`blender-to-engine`).

## Inputs

- `game.yaml`: `game.art_style`, `game.scope`, `conventions.units` and `up_axis`, `budgets`
  (`triangles_*`), `engine.name`.
- The asset entry in the asset plan (`asset-production-plan`): name, real-world size, use
  (hero, background, kit piece), camera distance.
- Reference images or a concept if they exist.
- `docs/style-bible.md` (`game-soul`): Palette, and the Cohesion rows for art and scenery.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open; decide everything technical.
- The style family's profile for this stage: `docs/art-direction.md`, or `python
  <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What shape style should the models have? | Follow the game's art style and references (keeps the set consistent) / Rounded and toy-like / Sharp and realistic | *Always*, before step 3, when no reference or concept exists; show a quick blockout of each |
| How detailed should this model be? | Background prop, 100–2k triangles (cheap, many on screen) / Hero prop, 2k–10k triangles (seen up close) | Before step 2, when `game.yaml` budgets do not settle it |
| How many variations do you want? | A few seeded variations from one setup (rocks, trees, fences; varied at little cost) / One hand-shaped model / Many variations for a large world (more review time) | Before step 5, for rocks, trees, fences or debris |
| How far can the player see this model? | Near and middle distance: LOD1 and LOD2 (recommended, every game) / Far, in open views: LOD1 to LOD3 (`--ratios 0.5,0.25,0.1`) | Before step 8, for scenery and big props |

## Workflow

1. **Check the tool.** `forjia env detect` lists Blender and its version. Exit 3 from any
   command means Blender is missing: hand to `tool-setup`.
2. **Pick the size and budget.** Ask the detail card if the budget is not set. Use real-world metres
   (a door is 2.1 m, a crate 0.6–1 m) and the triangle budget from the table in Defaults or
   `game.yaml`. Write both in the asset plan.
3. **Shape language from the bible.** Read the bible's Palette and its art and scenery Cohesion
   rows. Write your first idea for the shape, then drop it and use one the seed explains
   (`game-soul`). In the generator's docstring list three traits that make the asset this
   game's own: a proportion push (squat, tall, leaning), an edge treatment (chamfer, round,
   chipped) and one detail from the seed. No primitive ships as it was created: each one gets
   at least a proportion change and the edge treatment.
4. **Write one generator script per asset** (shape style from its card) in the game repo
   (`art/source/<asset>/build_<asset>.py`), following [bpy patterns](references/bpy-patterns.md):
   data API, objects reused or deleted by name, one `FORJIA_RESULT` line at the end. Run it:
   `forjia blender run art/source/crate/build_crate.py --blend art/source/crate/crate.blend`.
   The script owns the mesh: edit the script and rerun, never patch the result by hand. Spend
   triangles on the silhouette, not on flat faces; bevels of 1-2 segments or weighted normals
   instead of more loops.
5. **Variation with Geometry Nodes.** For rocks, trees, fences, debris, ask the variations card:
   build one node group, expose seed and size inputs, create N objects that share it with different
   seeds. Apply (realise) before export: exporters write the evaluated mesh, but engines cannot run
   nodes.
6. **Fix transforms and origin.**
   `forjia blender run skills/blender-modeling/scripts/apply_transforms.py --blend FILE.blend`
   applies rotation and scale with the data API, puts the origin at the base centre and sets
   metric units ×1.0. Pass `-- --origin center` for things that spin around their middle
   (wheels, coins); for doors and lids pass `-- --origin keep` and set the hinge in the script.
7. **Colour with the palette atlas** for stylised and low-poly games (the default when the art
   style is not realistic): give each part a material in its bible colour, then
   `forjia blender run skills/blender-modeling/scripts/palette_atlas.py --blend FILE.blend -- --bible docs/style-bible.md --out art/textures/palette.png`.
   Every mesh ends with one material and one tiny shared texture: one draw call, no UV unwrap,
   colours only from the bible. `data.far` lists parts whose colour was not from the bible: fix
   their material, not the atlas. Realistic styles go to `blender-uv-bake` and
   `materials-procedural` instead.
8. **LODs, always.** Per the distance card:
   `forjia blender run skills/blender-modeling/scripts/create_lod.py --blend FILE.blend -- --style unity`
   (or `unreal`, `godot`; `unity` naming for three.js). Ratios 0.5, 0.25, 0.125 by default.
   Check silhouettes of LOD2+ in the sheet; if the outline breaks, raise the ratio or
   hand-model that LOD. Only meshes under 500 triangles and collision meshes skip LODs; in
   Godot the importer makes them (keep Generate LODs on).
9. **Clean and check.** Quads where the mesh deforms or will be subdivided; triangles are fine
   on rigid props. `forjia review mesh FILE.blend` fails on n-gons, non-manifold edges,
   zero-area faces, loose vertices, missing LODs, more than 2 materials per mesh, triangles over
   the budget (`budgets.triangles_asset`, else 3k jam, 10k indie, 30k aa, 100k aaa) and textures
   larger than the model can show. It warns when UV seams and hard edges double the vertices.
10. **Preview and compare.** `forjia blender run skills/blender-modeling/scripts/contact_sheet.py --blend FILE.blend -- --out art/review/crate_sheet.png`.
    Open the PNG and describe it in one sentence. `data.problems` lists meshes without a
    material, missing image files and objects hidden from render. For a family (props of one
    kit, buildings, enemies) run `forjia review silhouettes FILE.blend --collection NAME`: two
    shapes that read the same at a glance fail. Then `forjia review palette` on the textures and
    on an engine capture: under 70 % on the bible palette means a stock look; recolour it.
11. **Organic shapes without sculpting.** Need a sculpted look: build it from modifiers in the
    generator script (Subdivision, Displace with a noise texture, Remesh, Smooth) and rerun
    steps 6–10. No step opens the Blender window.
12. **Hand off.** UVs and bakes → `blender-uv-bake`; export → `blender-to-engine` (for the
    browser `forjia export --engine threejs` also compresses the glb with meshopt and KTX2);
    then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Units | Metric, unit scale 1.0, 1 unit = 1 m | Blender scene units; glTF uses metres ([glTF 2.0 spec](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)) |
| Up / forward in Blender | +Z up, model faces −Y (front view) | Blender convention; exporters convert axes |
| Origin | Base centre for props and characters; hinge point for doors, lids | common practice |
| Rotation and scale | Applied (rotation 0, scale 1) before export | engines read object scale as a transform; non-uniform scale breaks collision |
| Hero prop (third person, indie) | 2k–10k triangles | common practice; set the real figure in `game.yaml` budgets |
| Background prop | 100–2k triangles | common practice |
| Modular kit grid | 1 m, 2 m or 4 m snap; pivots on grid corners | common practice |
| LOD ratios | LOD1 50 %, LOD2 25 %, LOD3 12.5 % of LOD0 triangles | common practice |
| LODs required | Every render mesh of 500 triangles or more, at least LOD1 and LOD2 | common practice; `forjia review mesh` |
| Triangles per asset | 3k jam, 10k indie, 30k aa, 100k aaa, unless `budgets.triangles_asset` | common practice; `forjia review mesh` |
| Materials per mesh | 1 (palette atlas or trim sheet), at most 2 | each material is a draw call; `budgets.materials_per_mesh` |
| Palette atlas | One column per bible colour, 4 shades, 16 px swatches, Closest filtering | this skill's `palette_atlas.py` |
| Bevel on hard edges | 1–2 segments or weighted normals instead of more geometry | common practice |
| Smoothing | Auto smooth / "Smooth by Angle" 30° | Blender default angle |
| Preview | Workbench, 512 px per view, 4 views | this skill's `contact_sheet.py` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Reworked primitives and kitbash with the bible's shape traits; one generator script per kit; palette atlas; LODs from the script; sheet for the hero only. |
| indie | Every asset scripted or saved with its script; applied transforms; LODs on every mesh over 500 triangles; silhouettes per family; sheet per asset. |
| aa | Modular kits with a documented grid; LODs and collision for every placed mesh; triangle budgets in `game.yaml` enforced by `forjia review mesh --budget`. |
| aaa | Asset specs per class (hero, mid, background) with texel density, LOD distances and budgets; batch generation in CI; a second reviewer signs off each sheet. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Game-ready | `forjia review mesh FILE.blend [--budget KEY]` | exit 0: clean topology, applied scale, LODs, ≤ 2 materials, within budget |
| This game's own | `forjia review silhouettes` per family; `forjia review palette` on textures and a capture | exit 0 for both; the three traits listed in the generator |
| Transforms idempotent | rerun `apply_transforms.py` | `applied` and `origin_moved` are empty |
| LODs reduce cost | `create_lod.py` output | each level has fewer triangles than the previous |
| Looks right | `contact_sheet.py` PNG | opened and described; `data.problems` empty |
| Exported file valid | `forjia asset check export/...glb --strict` (after `blender-to-engine`) | exit 0 |

## Gotchas

- **`RuntimeError: Operator bpy.ops.* poll() failed, context is incorrect`** → operators need an
  active object, a mode or a 3D view that headless Blender does not have → use the data API
  (`bpy.data`, `mesh.transform`, `bmesh`); if an operator is unavoidable, set the active object
  and mode first or use `bpy.context.temp_override(...)`.
- **Second run duplicates everything (`Cube.001`)** → the script always creates → look up by
  name and reuse or delete first; see [bpy patterns](references/bpy-patterns.md).
- **Mesh is 100× too big or tiny in the engine** → unit scale not 1.0 or scale not applied →
  `apply_transforms.py`; never fix size in the engine.
- **Object lies on its back in Unity** → Blender Z-up vs Unity Y-up axis conversion not baked →
  export with `forjia export --engine unity`, which bakes the space transform.
- **Black or faceted shading** → flipped normals or no smoothing → recalculate outside, Smooth by
  Angle; check the sheet.
- **Geometry Nodes result missing in the engine** → exported an unrealised instance set or a
  modifier the exporter skipped → realise instances; `forjia export` applies modifiers.
- **Decimated LOD has holes** → collapse on thin or open parts → raise the ratio, or use
  `Planar`/`Un-Subdivide` decimation or a hand-made LOD for that level.
- **Looks like a free asset pack or a Blender default** (plain cubes and cylinders, even
  bevels, grey or stock colours) → shapes and colours did not come from the bible → step 3
  traits, palette atlas, and a guardian review of the sheet next to the other domains' work.
- **Open question "what should it look like?"** → a non-expert stalls → ask a card with concrete
  shape styles and a quick blockout, plus "Other".
- **Contact sheet is grey** → Workbench shows texture colour only with image textures linked to
  Base Color → check material links; for lit materials render in the engine (`forjia engine capture`).

## Resources

- [bpy patterns](references/bpy-patterns.md): read before writing any generator script
  (data API vs operators, idempotency, Geometry Nodes from Python, result line).
- `scripts/apply_transforms.py`: step 6; bpy, runs through `forjia blender run`.
- `scripts/palette_atlas.py`: step 7; `--bible` or `--colours`, `--out`, `--shades`.
- `scripts/create_lod.py`: step 8; `--ratios`, `--style unity|unreal|godot`.
- `scripts/contact_sheet.py`: step 10; `--out`, `--size`, `--shading`.
- `assets/generator-template.py`: copy as the start of every generator script.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `asset-conventions`: file names and folders.

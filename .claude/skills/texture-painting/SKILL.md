---
name: texture-painting
description: >
  Paints a model's texture set with no window: colours per part, wear on edges and dirt in
  cavities baked by a headless Blender script from a small paint spec, decals and touch-ups with
  ImageMagick, then measures the exported maps instead of trusting them: all maps present, same
  size, valid normal map, sane base colour and metal values. Use when the user asks to "paint the character", add wear, dirt,
  decals or hand-painted detail to one model. Not for tileable surface materials (use
  materials-procedural) or 2D sprites (use art-2d).
---

# Texture painting

Deliver the painted texture set of one model (base colour, normal, roughness, metallic, AO,
optional emission and height), exported in the engine's layout and proven valid by a script,
with a render that shows it on the model.

## When to use

- Hero props, characters, weapons and vehicles that need unique wear, dirt, decals, logos or
  hand-painted style.
- Layering smart materials over baked maps (normal, AO, curvature) of one model.
- Fixing a painted texture: seams, blur, wrong colours.

**Not this skill:** repeating surfaces (`materials-procedural`), UVs and bakes
(`blender-uv-bake`), sprites and UI art (`art-2d`), engine packing and compression
(`textures-to-engine`).

## Inputs

- `game.yaml`: `game.art_style`, `engine.name`, `game.scope`, `tools`.
- The low-poly mesh with clean UVs and its bakes (`blender-uv-bake`): normal, AO.
- The art direction (style guide, palette) and reference images.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that the
  style guide and the log do not answer.
- The style family's profile for this stage: `docs/art-direction.md`, or `python
  <skills>/art-style-profiles/scripts/style_profile.py show STYLE_FAMILY --device DEVICE` before it
  exists (`art-style-profiles`). Follow its rules and budgets; record any change with its reason.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should this model be painted? | Colours per part with wear and dirt baked from a paint spec (unique per model, no cost) / Free CC0 materials per part from `free-assets` (realistic, less unique) / One tileable material from `materials-procedural` (fastest) | *Always*, before step 2 |
| New or worn? | Lightly used: wear on edges, dirt in cavities / Clean and new / Heavily battle-worn, with scratches and grime | *Always*, before step 3; show a quick render of each on the model when cheap |
| What painting style? | Follow the game's art style (keeps assets consistent) / Realistic materials / Hand-painted look with painted light and shade | Before step 3, when the style guide does not say |
| How sharp should the textures be? | 2048 px for heroes, 1024 px for props (balanced) / 1024 px for everything (smaller download, softer) / 4096 px for close-up heroes (sharpest, largest; aa and aaa) | Before step 4, when the asset plan gives no resolution |

## Workflow

1. **Check the inputs.** `forjia review mesh MODEL.blend` passes (UVs, no overlap). Normal and
   AO bakes exist (`blender-uv-bake`). Every part that needs its own look has its own material
   slot, named for the part (`Metal`, `Wood`, `Cloth`).
2. **Pick the method**: ask the how-to-paint card, then use [tool choice](references/tool-choice.md).
3. **Write the paint spec** (`art-source/<asset>/paint.json`): base colour, roughness and
   metallic per part from the palette in the style guide, then wear and dirt amounts from the
   new-or-worn card (clean 0.1/0.1, lightly used 0.35/0.4, battle-worn 0.7/0.7; common practice).
4. **Bake the maps** at the resolution from the asset plan or its card:
   `forjia blender run skills/texture-painting/scripts/paint_wear.py --blend MODEL.blend --
   --object Crate --spec art-source/crate/paint.json --out-dir art/textures/crate --resolution 1024`.
   It writes base colour, roughness and metallic; the normal and AO come from the bake step.
5. **Measure the maps.**
   `python skills/texture-painting/scripts/map_set_check.py art/textures/crate --name crate --set separate`
   (`--set orm` for packed ORM, `unity-urp` or `unity-hdrp` for Unity layouts). Fix every
   problem, re-export, run again.
6. **Decals and touch-ups** with ImageMagick on the PNG (recipes in
   [tool choice](references/tool-choice.md)): composite a logo SVG exported by Inkscape at its UV
   position, shift a colour toward the palette; never edit normal maps by painting colour on them.
   Run step 5 again afterwards.
7. **Render on the model.** Link the maps in Blender and run
   `forjia blender run skills/blender-modeling/scripts/contact_sheet.py --blend MODEL.blend -- --out art/review/<asset>_painted.png --shading texture`;
   or import into the engine and `forjia engine capture`.
8. **Hand off** to `textures-to-engine` (compression, colour space), then `verify`.

## Defaults

| Item | Default | Source |
|---|---|---|
| Hero character or weapon texture set | 2048² (4096² only at aa/aaa for close-ups) | common practice |
| Prop texture set | 1024² | common practice |
| Export format | PNG 8-bit for colour, roughness, metal, AO; 16-bit PNG or EXR for height | common practice |
| Normal map convention | OpenGL (Y+) on export; `textures-to-engine` flips for Unreal | Blender, Godot, Unity use Y+ |
| Wear | On convex edges (curvature), 1–5 cm wide at character scale | common practice |
| Dirt | In cavities (AO) and on upward faces | common practice |
| Base colour limits | 30–50 to 240 sRGB for non-metals | Adobe PBR Guide |
| Bake | Cycles on the CPU, 16 samples, 16 px margin | `paint_wear.py`; common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No painting: flat colours per material slot or one tileable material. |
| indie | Paint specs for the hero assets; materials-procedural or free CC0 materials for the rest; maps checked. |
| aa | A shared library of part presets (metal, wood, cloth) reused across paint specs; specs and bakes under Git LFS; every set checked and rendered; art review. |
| aaa | Painting standards per asset class, texel density and wear scale rules, versioned source projects, per-platform export presets, second reviewer and calibrated lighting scene. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Maps complete and consistent | `map_set_check.py DIR --name ASSET --set SET` | exit 0 |
| Texture files valid | `forjia review texture DIR` | exit 0 |
| On the model | contact sheet or `forjia engine capture` | PNG described; no visible seams, correct colours, wear where expected |
| Within budget | `forjia budget` | no texture memory problem |

## Gotchas

- **Seams visible on the model** → painting across UV islands without padding, or texture
  dilation off → raise the export padding/dilation; check the bake padding (`blender-uv-bake`).
- **Base colour too dark in the engine** → AO baked into base colour and also applied by the
  engine → keep AO in its own channel; `map_set_check.py` flags extreme values.
- **Metal looks like plastic** → metallic painted as grey 0.5 → use 0 or 1; the check flags
  more than 10 % mid values.
- **Normal map check fails with a colourful average** → exported the base colour as normal, or a
  height map → re-export with the right preset.
- **Exported sizes differ** → per-layer resolution changes → set the project texture resolution
  once before painting; the check flags mixed sizes.
- **Wear shows on flat faces or nowhere** → pointiness depends on mesh density → raise or lower
  the wear amount, or add a bevel or a few edge loops to the low mesh; low-poly props often need
  the wear painted as a decal instead.
- **Open question "how should it look?"** → a non-expert stalls → ask the new-or-worn card with
  concrete options and a quick render, plus "Other".
- **A painting app is chosen and the run stalls** → it needs a window and a person → use the
  paint spec and ImageMagick; both run on a server.

## Resources

- [tool choice](references/tool-choice.md): read at steps 2 and 6 (paint spec, free materials,
  ImageMagick decal and touch-up recipes).
- `scripts/paint_wear.py`: step 4; Blender headless bake of base colour, roughness, metallic.
- `scripts/map_set_check.py`: step 5; `--set`, `--name`, `--max-decode`, `--json`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `character-design`, `character-modeling`: the look and the mesh.

---
name: textures-to-engine
description: >
  Prepares texture sets for each engine: channel packing (ORM for Unreal and glTF, Unity URP
  metal-smoothness and HDRP mask maps, separate maps or ORM for Godot) with smoothness inverted
  from roughness, normal-map green flip for DirectX engines, sRGB vs linear per map, mipmaps,
  power-of-two sizes and GPU compression (BC7, BC5, ASTC, KTX2/Basis for web and mobile). Use
  when the user asks to import textures, "the material looks wrong in the engine", "textures use
  too much memory" or "normal map looks inverted". Not for painting or authoring maps (use
  texture-painting or materials-procedural).
---

# Textures to engine

Deliver each texture set in the channel layout the engine's standard material reads, with the
right colour space, compression and mipmaps per map, within the texture memory budget, and
verified by a script and an in-engine capture.

## When to use

- Every texture set going into an engine, and every time a set is re-exported.
- "Too shiny/too matte", "colours washed out", "lighting looks inverted", "memory too high".
- Targeting web or mobile, where compressed GPU formats matter most.

**Not this skill:** creating the maps (`texture-painting`, `materials-procedural`,
`blender-uv-bake`), shader code (`shader-programming` upstream), model export
(`blender-to-engine`).

## Inputs

- `game.yaml`: `engine.name` (and render pipeline for Unity: URP or HDRP), `targets`
  (desktop, mobile, web), `budgets.texture_memory_mb`.
- The texture folder with `<name>_<map>.png` files (albedo/basecolor, normal, roughness,
  metallic, ao, emission).
- Decide formats and settings from Defaults; never ask about them.
- `.forjia/decisions.json`: choices already taken. Ask only the cards in Decision points.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Textures use more memory than the budget: what gives? | Lower the resolution of distant and small assets (recommended: players rarely notice) / share textures with atlases or trim sheets (more art work) / raise the memory budget (higher minimum hardware) | At step 6 when over budget |
| On phones, sharper textures or less memory? | Balanced (recommended) / sharper: about twice the memory / smaller and blurrier: for distant objects | At step 4 when `targets` includes mobile and `collaboration.questions` is many |
| Does the asset look right? | Yes, keep it (recommended when it matches the reference) / too shiny or too dull: adjust roughness / colours washed out or too dark | *Always*, at step 7 with the capture |

## Workflow

1. **Validate the source set.** `python skills/texture-painting/scripts/map_set_check.py art/textures/crate --name crate`
   (complete, same size, power of two, normal map sane).
2. **Pack for the engine.**
   `python skills/textures-to-engine/scripts/engine_pack.py art/textures/crate --name crate --engine unreal --out game/Textures/crate`
   Engines: `unreal`, `gltf`, `godot`, `godot-orm`, `unity-urp`, `unity-hdrp`. It writes the
   packed map through `forjia texture pack` (or the standard library when Pillow is missing),
   inverts roughness into smoothness for Unity, fills a missing AO with white and a missing
   metallic with black, and prints the import settings for every map.
3. **Normal map convention.** Blender, Material Maker, Godot and Unity use OpenGL (Y+). For
   Unreal set Flip Green Channel on import (preferred), or write a DirectX copy with
   `--flip-normal-green`. Never flip twice.
4. **Compression: let the engine compress** for Godot, Unity and Unreal. Commit PNG sources;
   set compression per map in the import settings (table in Defaults); for mobile targets with
   `collaboration.questions: many`, ask the phone-sharpness card (balanced, sharper, smaller map to
   ASTC 6×6, 4×4, 8×8). Only precompress
   with `forjia texture compress IN --format ktx2|astc|bc7 [--normal-map]` for web/glTF
   runtimes (three.js, Babylon.js) or custom engines: [compression](references/compression.md).
5. **Import.** `forjia engine asset.import --file game/Textures/crate/crate_orm.png ...`, then
   apply the printed settings (sRGB off for data maps, normal map type, mipmaps).
6. **Budget.** `forjia review texture game/Textures` (power of two, ≤ 4096 px, memory) and
   `forjia budget` against `texture_memory_mb`. Over budget → ask the texture-memory card.
7. **Look.** `forjia engine capture` of the asset under neutral light next to a reference
   (e.g. a grey 50 % sphere); describe: metal reads as metal, rough as rough, no inverted
   lighting, colours not washed out. Then ask the look card with the capture.

## Defaults

| Item | Default | Source |
|---|---|---|
| ORM layout | R ambient occlusion, G roughness, B metallic | glTF 2.0 (occlusion R; metallicRoughness G and B); Unreal convention |
| Unity URP metallic map | R metallic, A smoothness (Smoothness Source: Metallic Alpha) | Unity URP Lit shader |
| Unity HDRP mask map | R metallic, G AO, B detail mask, A smoothness | Unity HDRP Lit shader |
| Godot | Separate maps on StandardMaterial3D with channel selectors, or ORM on ORMMaterial3D; glTF imports keep ORM | Godot material docs |
| Smoothness | 1 − roughness | Unity uses smoothness |
| Colour space | sRGB: base colour, emission, UI. Linear: normal, roughness, metallic, AO, ORM, masks, height | glTF 2.0 spec |
| Normal maps | OpenGL Y+ except Unreal (DirectX Y−: Flip Green Channel) | engine docs |
| Desktop compression | BC7 colour (8 bpp), BC5 normals (8 bpp, two channels), BC4 single masks (4 bpp), BC1 opaque colour when memory is tight (4 bpp) | Microsoft block compression docs |
| Mobile | ASTC 6×6 (3.56 bpp) default, 4×4 (8 bpp) for normals and UI, 8×8 (2 bpp) for distant | Arm ASTC guide; `forjia texture compress` uses 6×6 |
| Web / glTF runtime | KTX2 with Basis Universal UASTC (transcodes to BC7 or ASTC on the device) | Khronos KTX2 / `KHR_texture_basisu` |
| Mipmaps | On for 3D; off for UI and pixel-art 2D | common practice |
| Size | Power of two, ≤ 4096; multiples of 4 required by block compression | block formats use 4×4 blocks |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Engine defaults; check normal map type and sRGB flags; no packing unless Unreal/Unity require it. |
| indie | Packing per engine with `engine_pack.py`, compression per map type, budget checked each milestone. |
| aa | Import presets in the engine (Unity Presets, Unreal Texture Groups, Godot import defaults), per-platform overrides, streaming/mip budgets, texture atlases and trim sheets. |
| aaa | Automated import validation in CI, per-platform resolution tiers, virtual texturing where available, texture memory profiling on target hardware each milestone. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Source set valid | `map_set_check.py DIR --name NAME` | exit 0 |
| Packed for the engine | `engine_pack.py ... --engine ENGINE` | `ok: true`; packed file listed |
| Packed set valid | `map_set_check.py OUT --name NAME --set SET` (orm, unity-urp or unity-hdrp) | exit 0 |
| Files and memory | `forjia review texture OUT` and `forjia budget` | exit 0, no budget problem |
| Looks right | `forjia engine capture` | metal/rough/colour read correctly, lighting not inverted |

## Gotchas

- **Washed-out or too dark colours** → base colour imported as linear, or a data map as sRGB →
  set sRGB on only for colour maps; `engine_pack.py` prints the flag per map.
- **Lighting looks inverted on bumps** → OpenGL normal map in Unreal without Flip Green Channel
  (or flipped twice) → one flip only.
- **Everything shiny in Unity** → roughness used as smoothness → `engine_pack.py --engine unity-urp|unity-hdrp`
  inverts it.
- **Black object in glTF viewers** → missing AO packed as 0 → `engine_pack.py` fills AO with
  white; `forjia texture pack` alone fills missing channels with 0.
- **Normal map blocky or banded** → compressed as colour (BC1/BC7 with sRGB) → normal map type
  (BC5 or engine's normal setting), linear.
- **Shimmering at distance** → mipmaps off on a 3D texture → enable mipmaps.
- **Blurry pixel art** → mipmaps and filtering on → off/nearest for pixel art.
- **KTX2 files committed for Unity/Unreal/Godot** → those engines re-import from source formats
  → keep PNG sources there; KTX2 only for web and custom runtimes.

## Resources

- [compression](references/compression.md): read at step 4 and for mobile/web targets (formats,
  bits per pixel, quality choices, KTX2/Basis, per-engine import settings).
- `assets/engine-texture-settings.json`: layouts and import settings per engine (read by the script).
- `scripts/engine_pack.py`: packing plan and execution; `--prepare-only`, `--dry-run`,
  `--flip-normal-green`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `loading-and-streaming`: texture streaming pools and budgets.
- `texture-painting`, `materials-procedural`, `blender-uv-bake`: produce the maps;
  `map_set_check.py` lives in `texture-painting`.
- `performance-budgets`: texture memory as part of the frame and memory budgets.
- Engine skills: material set-up and import automation.

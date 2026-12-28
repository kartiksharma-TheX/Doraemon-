---
name: unity-shaders
description: >
  Writes Unity URP shaders in Shader Graph and hand-written HLSL: graph structure, Custom
  Function nodes, sub graphs, keywords and variant control, SRP Batcher compatibility,
  lighting with URP's includes, full-screen and renderer feature passes, and per-platform
  quality. A script checks hand-written shaders keep every material property in
  UnityPerMaterial. Use for "Shader Graph", "URP shader", "custom lit shader in Unity",
  "shader variants take forever", "SRP Batcher not compatible". Not for effect maths (use
  shader-programming) or C# gameplay (use unity-csharp-scripting).
---

# Unity shaders (URP, Shader Graph and HLSL)

Delivers shaders for a Unity URP project that batch, compile in reasonable time and look the
same on every target: Shader Graphs for artist-tuned materials, hand-written HLSL where the
graph cannot express the pass, `scripts/srp_batcher_check.py` passing on every `.shader`, and
a variant count kept in check. Targets Unity 6.3 LTS with URP; HDRP and the built-in pipeline
differ and are out of scope.

## When to use

- Making a material look in Unity URP: toon, water, dissolve, hologram, triplanar, foliage
  wind, stylised terrain.
- Choosing between Shader Graph and HLSL, writing Custom Function nodes, sub graphs.
- "SRP Batcher: not compatible", builds slow from shader variants, a shader pink on one
  platform, full-screen effects through renderer features.

**Not this skill:** the maths of an effect (`shader-programming`, `toon-shading`,
`water-shaders`, `raymarching-sdf`), compute kernels (`compute-shaders`), C# scripting
(`unity-csharp-scripting`), build size (`unity-build-size`), profiling (`gpu-profiling`).

## Inputs

1. `game.yaml`: engine version, `platform.profiles`, `style_family`.
2. `docs/art-direction.md`: the profile's shader rules.
3. The URP asset and renderer data: depth and opaque textures on or off, rendering path
   (Forward, Forward+, Deferred), renderer features in use.
4. `.forjia/decisions.json`. This skill's choices are technical; make them with the
   defaults and say what you chose.

## Decision points

Decision cards (`decision-cards`). Shader Graph versus HLSL, keywords, precision and passes are
technical: decide them with the Defaults and record them in `docs/art-direction.md`'s shader plan.

One-shot or phased run: ask none; take the recommended option, record it with `"auto": true`, and
send any look review to a fresh reviewer agent (autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Phones cannot afford every effect: what changes there? | A lighter version of each costly shader, same style / The same shaders with fewer objects and lower resolution / Phones get the full look and a lower frame rate | At step 7, when the brief has a mobile profile and a capture misses its budget |

## Workflow

1. **Choose the tool per shader**: Shader Graph for surface materials artists tune; HLSL
   `.shader` for multi-pass work (hull outlines), custom lighting loops, or tight variant
   control. Record the choice.
2. **Shader Graph**: pick the target (URP Lit, Unlit, Sprite, Fullscreen); expose properties
   with references starting `_`; reuse sub graphs for shared logic; Custom Function nodes in
   File mode for HLSL, with `_float` and `_half` versions of the function.
3. **HLSL**: start from `assets/ToonLit.shader`: URP includes, one `UnityPerMaterial` buffer in
   `HLSLINCLUDE`, textures outside it, `TRANSFORM_TEX` for tiling, `GetMainLight` with the
   shadow coordinate, a ShadowCaster and DepthOnly (and DepthNormals when SSAO or the depth
   normals texture is used) pass so the object casts shadows and writes depth.
4. **Keywords**: `shader_feature_local` for material toggles (stripped when no material
   uses them), `multi_compile` only for keywords set at runtime (main light shadows,
   additional lights, fog). Each keyword doubles the variants it touches.
5. **Check batching**: `python scripts/srp_batcher_check.py Assets/` and the Inspector line
   "SRP Batcher: compatible" on each shader asset.
6. **Full-screen passes**: the Full Screen Pass Renderer Feature with a Fullscreen Shader
   Graph; custom features in Unity 6 record their passes with the render graph API.
7. **Compile and look on every target**: build for each platform in the brief; check the
   console for shader errors and the shader's "Compile and show code" for the variant
   count; capture each target (`forjia engine capture` or the device).
8. **Profile**: the Frame Debugger shows the SRP Batch groups and passes; a GPU capture gives
   the cost (`gpu-profiling`).

## Defaults

| Decision | Default | Source |
|---|---|---|
| Material properties | One `UnityPerMaterial` CBUFFER, the same in every pass | Unity manual, SRP Batcher |
| Engine properties | `UnityPerDraw`, declared by URP's `Core.hlsl` | Unity manual, SRP Batcher |
| Material toggles | `#pragma shader_feature_local` | Unity manual, shader keywords |
| Runtime-set keywords | `#pragma multi_compile` (`_fragment` when only the pixel stage reads it) | Unity manual, shader keywords |
| Colour precision | `half` for colours and normals, `float` for positions, UVs and time | Common practice; mobile GPUs |
| Custom Function | File mode, `Name_float` and `Name_half` | Unity Shader Graph docs, Custom Function Node |
| Ramp and LUT sampling | A point-clamp sampler (`sampler_point_clamp`) | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Shader Graphs only, built-in targets, no keywords. |
| indie | Graphs plus hand-written passes where needed, SRP Batcher check passing, keywords kept local. |
| aa | Shared sub graph library, variant stripping (`IPreprocessShaders`) with a variant budget, quality tiers per platform, shader warm-up collections. |
| aaa | Custom lighting models across the project, build-time variant reports in CI, per-platform shader tiers verified on devices. |

## Review gate

- **Batching** (always): `python scripts/srp_batcher_check.py Assets/ --json`. Pass: exit 0.
- **Compile** (always): a player build for each target with no shader errors in the build log.
- **Captures** (always): each material on each target platform matches the editor.
- **Variants** (indie and up): the build log's shader variant count for the project's shaders,
  recorded in `docs/performance.md`; a rise of more than double since the last build is
  explained.

## Gotchas

- "SRP Batcher: not compatible" → a property outside `UnityPerMaterial`, or the buffer differs
  between passes → one buffer in `HLSLINCLUDE` (the script).
- Pink material in a build → shader stripped or the platform lacks a feature → check
  `shader_feature` toggles are used by a material in the build, and the target's graphics
  API.
- Builds take an hour → `multi_compile` for material toggles → `shader_feature_local`.
- No shadow from a hand-written shader → no ShadowCaster pass → add one.
- Object missing from SSAO or depth effects → no DepthOnly or DepthNormals pass → add them.
- Ramp bands blur → bilinear sampler → point clamp sampler.
- Shader Graph Custom Function "undeclared identifier" → function name without the
  precision suffix → `Name_float` and `Name_half`.
- Colours banded on phones → `half` for UVs or world positions → `float` for those.
- Transparent water draws over particles → render queue → set queue and depth write
  explicitly.

## Resources

- `assets/ToonLit.shader`: a URP toon shader with a ShadowCaster pass, SRP Batcher
  compatible; a start for hand-written passes.
- `scripts/srp_batcher_check.py`: run on `Assets/` after any `.shader` change.
- `references/urp-shaders.md`: read when writing HLSL for URP, a Custom Function node,
  keywords and variant stripping, or a renderer feature.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `engine-unity`: project setup, builds and captures.

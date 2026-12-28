# URP shaders

Contents: hand-written pass skeleton · lights and shadows · Custom Function node · keywords and
variants · renderer features · platform notes.

Targets URP in Unity 6.3 LTS. Include paths are from the URP package
(`Packages/com.unity.render-pipelines.universal/ShaderLibrary/`).

## Hand-written pass skeleton

`assets/ToonLit.shader` is a complete example. The parts every URP shader needs:

| Part | Why |
|---|---|
| `Tags { "RenderPipeline" = "UniversalPipeline" }` on the SubShader | URP picks this SubShader; others fall back |
| `HLSLINCLUDE` with `Core.hlsl` and one `CBUFFER_START(UnityPerMaterial)` | SRP Batcher: every material property in one buffer, the same in every pass |
| Textures and samplers outside the buffer (`TEXTURE2D`, `SAMPLER`) | Textures are not constant-buffer data |
| `float4 _BaseMap_ST;` inside the buffer | Tiling and offset are per-material vectors |
| A `UniversalForward` pass | The lit colour pass (`"LightMode" = "UniversalForward"`) |
| A `ShadowCaster` pass | Casts shadows; without it the object casts none |
| A `DepthOnly` pass, and `DepthNormals` when SSAO or the depth-normals texture is used | Depth prepass, soft particles, SSAO, depth-based water |

A production ShadowCaster applies URP's shadow bias (`ApplyShadowBias` from `Shadows.hlsl`,
with `_LightDirection` set by URP), or includes URP's own `ShadowCasterPass.hlsl` with the
property names it expects; the sample's bare pass shows the structure only and may show
shadow acne.

## Lights and shadows

```hlsl
// Main light with shadows (needs the _MAIN_LIGHT_SHADOWS multi_compile keywords).
float4 shadowCoord = TransformWorldToShadowCoord(positionWS);
Light mainLight = GetMainLight(shadowCoord);
half ndl = saturate(dot(normalWS, mainLight.direction)) * mainLight.shadowAttenuation;

// Additional lights (Forward: per-object list; Forward+: clustered, same loop macro).
uint count = GetAdditionalLightsCount();
LIGHT_LOOP_BEGIN(count)
    Light light = GetAdditionalLight(lightIndex, positionWS, half4(1, 1, 1, 1));
    half add = saturate(dot(normalWS, light.direction)) * light.distanceAttenuation
             * light.shadowAttenuation;
    // step `add` through the same ramp for toon shading
LIGHT_LOOP_END
```

Under Forward+ the loop macro needs `InputData` with `normalizedScreenSpaceUV` and
`positionWS` in scope (URP's own lit shaders show the pattern), and the pass needs the
clustered-lighting keyword in its `multi_compile` list: `_CLUSTER_LIGHT_LOOP` from Unity 6.1,
which replaced `_FORWARD_PLUS` (Unity 6.1 upgrade guide).

## Custom Function node

File mode, `Assets/Shaders/Include/ToonRamp.hlsl`:

```hlsl
#ifndef TOON_RAMP_INCLUDED
#define TOON_RAMP_INCLUDED
void ToonRamp_float(float NdotL, UnityTexture2D Ramp, UnitySamplerState Point, out float Band)
{
    Band = SAMPLE_TEXTURE2D(Ramp.tex, Point.samplerstate, float2(saturate(NdotL), 0.5)).r;
}
void ToonRamp_half(half NdotL, UnityTexture2D Ramp, UnitySamplerState Point, out half Band)
{
    Band = SAMPLE_TEXTURE2D(Ramp.tex, Point.samplerstate, float2(saturate(NdotL), 0.5)).r;
}
#endif
```

In the node set Name to `ToonRamp`; Shader Graph appends the precision suffix. Feed the
ramp's Sampler State input from a Sampler State node set to Point and Clamp. The main light
direction in a graph comes from a Custom Function that calls `GetMainLight()` inside
`#ifdef SHADERGRAPH_PREVIEW` / `#else` (the preview has no lights).

## Keywords and variants

| Keyword use | Pragma | Variants |
|---|---|---|
| Material toggle (a checkbox in the material) | `#pragma shader_feature_local _RIM_ON` | Only combinations used by materials in the build |
| Set at runtime by URP or game code | `#pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE` | Every combination, always |
| Only the pixel stage reads it | `multi_compile_fragment` / `shader_feature_local_fragment` | Halves the vertex variants |

Every independent keyword set multiplies the variant count. Strip unused URP features in the
URP asset (and the "Strip Unused Variants" setting), and with an `IPreprocessShaders` build
callback for project rules. Log the count from the build report.

## Renderer features

- Full-screen effect: add Full Screen Pass Renderer Feature to the renderer data and give it
  a material from a Fullscreen Shader Graph (URP Sample Buffer node reads the camera colour).
- Draw some objects again (hull outlines, x-ray): Render Objects renderer feature with a layer
  mask and an override material.
- Custom C# features in Unity 6: a `ScriptableRendererFeature` that enqueues a
  `ScriptableRenderPass` implementing `RecordRenderGraph`; the render graph handles the
  barriers and texture lifetimes.

## Platform notes

| Target | Watch |
|---|---|
| Android and iOS | `half` for colours only; MSAA cheap on tiled GPUs, depth and opaque textures cost bandwidth |
| WebGL 2 | No compute shaders; fewer texture units; test the build, not the editor |
| WebGPU (Unity 6 web) | Compute available; check the browser list in `shader-programming` |
| Desktop Vulkan and D3D12 | Shader compile hitches at first use: warm up with a shader variant collection |

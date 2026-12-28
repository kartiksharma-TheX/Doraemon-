// HDRP's Physically Based Sky with this game's own night painted behind the air. HdrpAtmosphere gives this material to the sky,
// and HDRP draws it twice: pass 0 into the cube map that lights the town, pass 1 on the screen.
Shader "Nightpost/HD Night Sky"
{
    Properties
    {
        // Colours are vectors, so Unity passes them on as they are, in nits.
        _Top ("Top", Vector) = (0.13, 0.09, 0.24, 1)
        _Middle ("Middle", Vector) = (0.56, 0.28, 0.38, 1)
        _Bottom ("Horizon", Vector) = (0.54, 0.29, 0.33, 1)
        _Glow ("Light under the horizon", Vector) = (0.5, 0.2, 0.12, 1)
        _GlowDir ("Towards that light", Vector) = (1, 0, 0, 0)
        _MoonDir ("Towards the moon", Vector) = (0, 0.6, 0.8, 0)
        _MoonColor ("Moon", Vector) = (1.7, 1.33, 1.36, 1)
        _MoonSize ("Moon radius, radians", Float) = 0.021
        _Halo ("Painted halo", Float) = 0.5
        _Air ("Moonlight in the air", Float) = 0.35
        _MoonTex ("Moon face", 2D) = "white" {}
        _StarMap ("Stars", Cube) = "black" {}
        _Stars ("Star brightness", Float) = 1
    }

    HLSLINCLUDE
    #pragma vertex Vert
    #pragma target 4.5
    #pragma editor_sync_compilation
    #pragma only_renderers d3d11 vulkan metal

    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Common.hlsl"
    #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/ShaderLibrary/ShaderVariables.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/Sky/PhysicallyBasedSky/PhysicallyBasedSkyCommon.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/Sky/SkyUtils.hlsl"
    #include "Packages/com.unity.render-pipelines.high-definition/Runtime/Sky/PhysicallyBasedSky/PhysicallyBasedSkyEvaluation.hlsl"

    TEXTURE2D(_MoonTex);
    TEXTURECUBE(_StarMap);
    #define NIGHT_MOON(uv) SAMPLE_TEXTURE2D_LOD(_MoonTex, s_linear_clamp_sampler, uv, 0).rgb
    #define NIGHT_STARS(dir) SAMPLE_TEXTURECUBE_LOD(_StarMap, s_linear_clamp_sampler, dir, 0).rgb
    #include "NightSky.hlsl"

    int _RenderSunDisk;
    float _Air;

    struct Attributes { uint vertexID : SV_VertexID; UNITY_VERTEX_INPUT_INSTANCE_ID };
    struct Varyings { float4 positionCS : SV_POSITION; UNITY_VERTEX_OUTPUT_STEREO };

    Varyings Vert(Attributes input)
    {
        Varyings output;
        UNITY_SETUP_INSTANCE_ID(input);
        UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(output);
        output.positionCS = GetFullScreenTriangleVertexPosition(input.vertexID, UNITY_RAW_FAR_CLIP_VALUE);
        return output;
    }

    float3 Sky(float4 positionCS)
    {
        float3 d = -GetSkyViewDirWS(positionCS.xy); // away from the camera
        float3 painted = NightSky(d, _Time.y, _RenderSunDisk != 0);
        // Moonlight scattered by the air, worked out by HDRP, on top of the paint.
        float3 air = 0, opacity = 0;
        if (d.y >= 0) EvaluateDistantAtmosphere(d, air, opacity);
        return painted + air * _Air * smoothstep(0, 0.12, d.y) * _IntensityMultiplier; // eased in, so there is no line at the horizon
    }

    float4 FragBaking(Varyings input) : SV_Target { return float4(Sky(input.positionCS), 1); }

    float4 FragRender(Varyings input) : SV_Target
    {
        UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(input);
        return float4(Sky(input.positionCS) * GetCurrentExposureMultiplier(), 1);
    }
    ENDHLSL

    SubShader
    {
        Tags { "RenderPipeline" = "HDRenderPipeline" }
        Pass
        {
            Name "Night Sky Cubemap"
            ZWrite Off ZTest Always Blend Off Cull Off
            HLSLPROGRAM
            #pragma fragment FragBaking
            ENDHLSL
        }
        Pass
        {
            Name "Night Sky"
            ZWrite Off ZTest LEqual Blend Off Cull Off
            HLSLPROGRAM
            #pragma fragment FragRender
            ENDHLSL
        }
    }
    Fallback Off
}

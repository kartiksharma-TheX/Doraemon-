// The night sky for URP. What it looks like is in NightSky.hlsl, which HDRP's HdNightSky.shader shares.
Shader "Nightpost/Night Sky"
{
    Properties
    {
        _Top ("Top", Color) = (0.05, 0.05, 0.12, 1)
        _Middle ("Middle", Color) = (0.2, 0.15, 0.25, 1)
        _Bottom ("Horizon", Color) = (0.1, 0.1, 0.15, 1)
        _Glow ("Light under the horizon", Color) = (0.5, 0.25, 0.2, 1)
        _GlowDir ("Towards that light", Vector) = (1, 0, 0, 0)
        _MoonDir ("Towards the moon", Vector) = (0, 0.6, 0.8, 0)
        _MoonColor ("Moon", Color) = (1, 0.9, 0.9, 1)
        _MoonSize ("Moon radius, radians", Float) = 0.026
        _Halo ("Halo", Float) = 1
        _MoonTex ("Moon face", 2D) = "white" {}
        _StarMap ("Stars", Cube) = "black" {}
        _Stars ("Star brightness", Float) = 1
    }
    SubShader
    {
        Tags { "Queue" = "Background" "RenderType" = "Background" "PreviewType" = "Skybox" }
        Cull Off ZWrite Off

        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"

            sampler2D _MoonTex;
            samplerCUBE _StarMap;
            #define NIGHT_MOON(uv) tex2Dlod(_MoonTex, float4(uv, 0, 0)).rgb
            #define NIGHT_STARS(dir) texCUBElod(_StarMap, float4(dir, 0)).rgb
            #include "NightSky.hlsl"

            struct v2f { float4 pos : SV_POSITION; float3 dir : TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO };

            v2f vert (appdata_base v)
            {
                v2f o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos = UnityObjectToClipPos(v.vertex);
                o.dir = v.vertex.xyz;
                return o;
            }

            half4 frag (v2f i) : SV_Target
            {
                float3 c = NightSky(normalize(i.dir), _Time.y, true);
                // A little noise hides banding in dark gradients.
                c += (frac(sin(dot(i.pos.xy, float2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
                return half4(max(c, 0), 1);
            }
            ENDHLSL
        }
    }
}

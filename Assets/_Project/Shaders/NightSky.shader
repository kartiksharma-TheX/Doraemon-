// The night sky for URP: gradient, last light under the horizon, stars, thin clouds and the moon.
// HDRP works its own sky out from the air itself (HdrpAtmosphere) and does not use this.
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

            half4 _Top, _Middle, _Bottom, _Glow, _MoonColor;
            float4 _GlowDir, _MoonDir;
            float _MoonSize, _Stars;
            sampler2D _MoonTex;
            samplerCUBE _StarMap;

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

            float hash (float2 p) { p = frac(p * float2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }
            float noise (float2 p)
            {
                float2 i = floor(p), f = frac(p);
                f = f * f * (3 - 2 * f);
                return lerp(lerp(hash(i), hash(i + float2(1, 0)), f.x), lerp(hash(i + float2(0, 1)), hash(i + 1), f.x), f.y);
            }

            half4 frag (v2f i) : SV_Target
            {
                float3 d = normalize(i.dir);
                float h = saturate(d.y);
                float3 c = lerp(_Bottom.rgb, _Middle.rgb, smoothstep(0.0, 0.16, h));
                c = lerp(c, _Top.rgb, smoothstep(0.12, 0.75, h));

                // Last light: strongest low down and towards where the sun went, gone at the horizon line itself so it meets the fog.
                float side = saturate(dot(normalize(d.xz + 1e-4), normalize(_GlowDir.xz)) * 0.5 + 0.5);
                c += _Glow.rgb * side * side * side * smoothstep(0.0, 0.07, h) * exp(-h * 4.5);

                // Thin clouds on a flat layer overhead, drifting, lit by the moon and the last light.
                float2 p = d.xz / (h + 0.12) * 1.3 + _Time.y * float2(0.004, 0.0015);
                float n = noise(p) * 0.55 + noise(p * 2.3 + 7.1) * 0.28 + noise(p * 5.1 + 3.7) * 0.17;
                float cloud = smoothstep(0.48, 0.85, n) * smoothstep(0.03, 0.22, h);

                float3 m = normalize(_MoonDir.xyz);
                float away = acos(clamp(dot(d, m), -1, 1));
                float3 right = normalize(cross(float3(0, 1, 0), m)), up = cross(m, right);
                float2 uv = float2(dot(d, right), dot(d, up)) / _MoonSize * 0.5 + 0.5;
                float disc = dot(d, m) > 0 ? smoothstep(_MoonSize, _MoonSize * 0.96, away) : 0;
                float3 face = tex2Dlod(_MoonTex, float4(uv, 0, 0)).rgb;

                float3 stars = texCUBElod(_StarMap, float4(d, 0)).rgb * _Stars * smoothstep(0.02, 0.35, h);
                c += stars * (1 - disc) * (1 - cloud);
                float halo = exp(-away * 22) * 0.34 + exp(-away * 5) * 0.12;
                c = lerp(c, _MoonColor.rgb * face * 1.5, disc);
                c += _MoonColor.rgb * halo * (1 - disc * 0.7);
                float3 lit = _Middle.rgb * 0.75 + _MoonColor.rgb * (0.05 + 0.4 * exp(-away * 4)) + _Glow.rgb * side * 0.35;
                c = lerp(c, lit, cloud * 0.55);

                // A little noise hides banding in dark gradients.
                c += (frac(sin(dot(i.pos.xy, float2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
                return half4(max(c, 0), 1);
            }
            ENDHLSL
        }
    }
}

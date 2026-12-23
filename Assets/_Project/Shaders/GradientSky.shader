// Three-colour night sky for URP. HDRP has its own gradient sky and does not use this.
Shader "Nightpost/Gradient Sky"
{
    Properties
    {
        _Top ("Top", Color) = (0.05, 0.05, 0.12, 1)
        _Middle ("Middle", Color) = (0.2, 0.15, 0.25, 1)
        _Bottom ("Horizon", Color) = (0.1, 0.1, 0.15, 1)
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

            half4 _Top, _Middle, _Bottom;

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
                float h = saturate(normalize(i.dir).y);
                half3 c = lerp(_Bottom.rgb, _Middle.rgb, smoothstep(0.0, 0.16, h));
                c = lerp(c, _Top.rgb, smoothstep(0.12, 0.75, h));
                // A little noise hides banding in dark gradients.
                c += (frac(sin(dot(i.pos.xy, float2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
                return half4(c, 1);
            }
            ENDHLSL
        }
    }
}

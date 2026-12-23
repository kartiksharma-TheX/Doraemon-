#ifndef NIGHTPOST_NIGHT_SKY
#define NIGHTPOST_NIGHT_SKY
// The painted part of the night sky, shared by the URP skybox and the HDRP sky material: gradient, last light, stars, thin clouds and the moon.
// Before including this, define NIGHT_MOON(uv) and NIGHT_STARS(dir) to read the two textures.

float4 _Top, _Middle, _Bottom, _Glow, _MoonColor;
float4 _GlowDir, _MoonDir;
float _MoonSize, _Stars, _Halo;

float NightHash(float2 p) { p = frac(p * float2(0.1031, 0.1030)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x); }

float NightNoise(float2 p)
{
    float2 i = floor(p), f = frac(p);
    f = f * f * (3 - 2 * f);
    return lerp(lerp(NightHash(i), NightHash(i + float2(1, 0)), f.x), lerp(NightHash(i + float2(0, 1)), NightHash(i + float2(1, 1)), f.x), f.y);
}

float3 NightSky(float3 d, float seconds, bool withMoon)
{
    float h = saturate(d.y);
    float3 c = lerp(_Bottom.rgb, _Middle.rgb, smoothstep(0.0, 0.16, h));
    c = lerp(c, _Top.rgb, smoothstep(0.12, 0.75, h));

    // Last light: strongest low down and towards where the sun went, gone at the horizon line itself so it meets the fog.
    float side = saturate(dot(normalize(d.xz + 1e-4), normalize(_GlowDir.xz)) * 0.5 + 0.5);
    c += _Glow.rgb * side * side * side * smoothstep(0.0, 0.07, h) * exp(-h * 4.5);

    // Thin clouds on a flat layer overhead, drifting, lit by the moon and the last light.
    float2 p = d.xz / (h + 0.12) * 1.3 + seconds * float2(0.004, 0.0015);
    float n = NightNoise(p) * 0.55 + NightNoise(p * 2.3 + 7.1) * 0.28 + NightNoise(p * 5.1 + 3.7) * 0.17;
    float cloud = smoothstep(0.48, 0.85, n) * smoothstep(0.03, 0.22, h);

    float3 m = normalize(_MoonDir.xyz);
    float away = acos(clamp(dot(d, m), -1.0, 1.0));
    float3 right = normalize(cross(float3(0, 1, 0), m)), up = cross(m, right);
    float2 uv = float2(dot(d, right), dot(d, up)) / _MoonSize * 0.5 + 0.5;
    float disc = withMoon && dot(d, m) > 0 ? 1 - smoothstep(_MoonSize * 0.96, _MoonSize, away) : 0;
    float3 face = NIGHT_MOON(uv);

    float3 stars = NIGHT_STARS(d) * _Stars * smoothstep(0.02, 0.35, h);
    c += stars * (1 - disc) * (1 - cloud);
    float halo = (exp(-away * 22) * 0.34 + exp(-away * 5) * 0.12) * _Halo;
    c = lerp(c, _MoonColor.rgb * face * 1.5, disc);
    c += _MoonColor.rgb * halo * (1 - disc * 0.7);
    float3 lit = _Middle.rgb * 0.75 + _MoonColor.rgb * _Halo * (0.05 + 0.4 * exp(-away * 4)) + _Glow.rgb * side * 0.35;
    return max(lerp(c, lit, cloud * 0.55), 0);
}
#endif

using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>
    /// Everything that depends on the render pipeline goes through here, so gameplay code never
    /// references HDRP or URP. Nightpost.Hdrp (PC) or Nightpost.Urp (Android) registers itself at startup.
    /// </summary>
    public interface IAtmosphere
    {
        void Build(Transform parent);
        void SetSky(SkyPhase phase, float blendSeconds);
        void Configure(Camera camera, QualitySettingsPlan quality);
        /// <summary>Clears the air for a cutscene, so the eye reaches this many metres. 0 brings the night's own fog back.</summary>
        void ClearAir(float metres);
        Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour);
        /// <summary>The moon's strength now, in the lux that AddLight's lumens would give, so a lamp can be set as a share of it.</summary>
        float MoonLux { get; }
    }

    public static class Atmosphere
    {
        public static IAtmosphere Current = new PlainAtmosphere();
    }

    /// <summary>Fallback when no pipeline module is present.</summary>
    sealed class PlainAtmosphere : IAtmosphere
    {
        public void Build(Transform parent)
        {
            var go = new GameObject("Moon");
            go.transform.SetParent(parent, false);
            go.transform.rotation = Quaternion.Euler(38, 205, 0);
            var l = go.AddComponent<Light>();
            l.type = LightType.Directional; l.intensity = 0.5f; l.color = new Color(0.75f, 0.7f, 0.9f);
            RenderSettings.fog = true; RenderSettings.fogDensity = 0.008f;
        }

        public void SetSky(SkyPhase phase, float blendSeconds)
            => RenderSettings.fogColor = phase == SkyPhase.RoseDusk ? new Color(0.36f, 0.24f, 0.32f)
                : phase == SkyPhase.DeepBlue ? new Color(0.07f, 0.09f, 0.18f) : new Color(0.22f, 0.05f, 0.06f);

        public float MoonLux => 1.5f;

        public void Configure(Camera camera, QualitySettingsPlan quality) { }

        public void ClearAir(float metres) => RenderSettings.fogDensity = metres > 0 ? 1 / metres : 0.008f;

        public Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour)
        {
            var l = on.AddComponent<Light>();
            l.type = type; l.range = range; l.color = colour; l.intensity = lumens / 400f;
            return l;
        }
    }
}

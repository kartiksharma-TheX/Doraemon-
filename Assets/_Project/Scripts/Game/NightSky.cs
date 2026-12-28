using System.Collections;
using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>One sky phase. Each pipeline has its own table, because the units differ.</summary>
    public struct NightLook
    {
        public Color Top, Middle, Bottom;
        public Color Glow;                // the light still under the horizon
        public Color Moon, Fog;
        public float MoonPower, FogMetres, Stars;
        public float MoonNits;            // how bright the moon itself looks, HDRP only

        public static NightLook Lerp(NightLook a, NightLook b, float t) => new NightLook
        {
            Top = Color.Lerp(a.Top, b.Top, t), Middle = Color.Lerp(a.Middle, b.Middle, t), Bottom = Color.Lerp(a.Bottom, b.Bottom, t),
            Glow = Color.Lerp(a.Glow, b.Glow, t), MoonNits = Mathf.Lerp(a.MoonNits, b.MoonNits, t),
            Moon = Color.Lerp(a.Moon, b.Moon, t), Fog = Color.Lerp(a.Fog, b.Fog, t),
            MoonPower = Mathf.Lerp(a.MoonPower, b.MoonPower, t), FogMetres = Mathf.Lerp(a.FogMetres, b.FogMetres, t), Stars = Mathf.Lerp(a.Stars, b.Stars, t)
        };
    }

    /// <summary>What the HDRP and URP atmospheres share: where the moon and the last daylight are, and blending between sky phases.</summary>
    public abstract class NightSky : MonoBehaviour, IAtmosphere
    {
        public const float MoonYaw = 25, MoonHeight = 38, GlowYaw = 98; // compass degrees and degrees up, as seen by the player
        protected static readonly Quaternion MoonAngle = Quaternion.Euler(MoonHeight, MoonYaw + 180, 0);

        NightLook now;
        Coroutine blend;

        protected static Texture2D MoonFace => Resources.Load<Texture2D>("Sky/Moon");
        protected abstract NightLook LookOf(SkyPhase phase);
        protected abstract void Apply(NightLook look);
        public abstract void Build(Transform parent);
        public abstract void Configure(Camera camera, QualitySettingsPlan quality);
        public abstract float MoonLux { get; }
        public abstract Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour);

        public void SetSky(SkyPhase phase, float seconds)
        {
            if (blend != null) StopCoroutine(blend);
            var to = LookOf(phase);
            if (seconds <= 0) Show(to); else blend = StartCoroutine(Blend(now, to, seconds));
        }

        IEnumerator Blend(NightLook a, NightLook b, float seconds)
        {
            for (float t = 0; t < 1; t += Time.deltaTime / seconds) { Show(NightLook.Lerp(a, b, t)); yield return null; }
            Show(b);
        }

        /// <summary>Metres the eye reaches in a cutscene, or 0 for the night's own fog.</summary>
        protected float Reach { get; private set; }
        public void ClearAir(float metres) { Reach = metres; Apply(now); }

        void Show(NightLook look) { now = look; Apply(look); }
    }
}

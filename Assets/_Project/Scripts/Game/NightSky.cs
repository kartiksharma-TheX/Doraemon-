using System.Collections;
using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>One sky phase. Each pipeline has its own table, because the units differ.</summary>
    public struct NightLook
    {
        public Color Top, Middle, Bottom, Moon, Fog;
        public float MoonPower, FogMetres;

        public static NightLook Lerp(NightLook a, NightLook b, float t) => new NightLook
        {
            Top = Color.Lerp(a.Top, b.Top, t), Middle = Color.Lerp(a.Middle, b.Middle, t), Bottom = Color.Lerp(a.Bottom, b.Bottom, t),
            Moon = Color.Lerp(a.Moon, b.Moon, t), Fog = Color.Lerp(a.Fog, b.Fog, t),
            MoonPower = Mathf.Lerp(a.MoonPower, b.MoonPower, t), FogMetres = Mathf.Lerp(a.FogMetres, b.FogMetres, t)
        };
    }

    /// <summary>What the HDRP and URP atmospheres share: the moon's direction and blending between sky phases.</summary>
    public abstract class NightSky : MonoBehaviour, IAtmosphere
    {
        protected static readonly Quaternion MoonAngle = Quaternion.Euler(38, 205, 0);

        NightLook now;
        Coroutine blend;

        protected abstract NightLook LookOf(SkyPhase phase);
        protected abstract void Apply(NightLook look);
        public abstract void Build(Transform parent);
        public abstract void Configure(Camera camera, QualitySettingsPlan quality);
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

        void Show(NightLook look) { now = look; Apply(look); }
    }
}

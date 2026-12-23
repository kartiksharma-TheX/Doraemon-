using System.Collections;
using Nightpost.Core;
using Nightpost.Game;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace Nightpost.Hdrp
{
    /// <summary>Night sky, fog, exposure and physically based lights. The three sky phases blend over time.</summary>
    public sealed class HdrpAtmosphere : MonoBehaviour, IAtmosphere
    {
        struct Look { public Color Top, Middle, Bottom, Moon, Fog; public float Lux, FogMetres; }

        // Sky colours are HDR and in the same scale as the moonlight, so exposure treats them together.
        static readonly Look[] Looks =
        {
            new Look { Top = new Color(0.10f, 0.08f, 0.20f), Middle = new Color(0.62f, 0.30f, 0.36f), Bottom = new Color(0.30f, 0.17f, 0.20f), Moon = new Color(1.0f, 0.78f, 0.80f), Fog = new Color(0.85f, 0.66f, 0.72f), Lux = 2.4f, FogMetres = 170 },
            new Look { Top = new Color(0.02f, 0.03f, 0.09f), Middle = new Color(0.08f, 0.12f, 0.26f), Bottom = new Color(0.04f, 0.06f, 0.12f), Moon = new Color(0.66f, 0.76f, 1.0f), Fog = new Color(0.55f, 0.64f, 0.85f), Lux = 1.5f, FogMetres = 120 },
            new Look { Top = new Color(0.05f, 0.01f, 0.03f), Middle = new Color(0.34f, 0.07f, 0.06f), Bottom = new Color(0.16f, 0.03f, 0.03f), Moon = new Color(1.0f, 0.42f, 0.34f), Fog = new Color(0.80f, 0.42f, 0.38f), Lux = 1.5f, FogMetres = 75 }
        };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Register()
        {
            if (!(GraphicsSettings.currentRenderPipeline is HDRenderPipelineAsset)) return;
            var go = new GameObject("Atmosphere");
            DontDestroyOnLoad(go);
            Atmosphere.Current = go.AddComponent<HdrpAtmosphere>();
        }

        Light moon;
        GradientSky sky;
        Fog fog;
        Look now;
        Coroutine blend;

        public void Build(Transform parent)
        {
            transform.SetParent(parent, false);
            var go = new GameObject("Moon");
            go.transform.SetParent(transform, false);
            go.transform.rotation = Quaternion.Euler(38, 205, 0);
            go.AddHDLight(LightType.Directional);
            moon = go.GetComponent<Light>();
            moon.shadows = LightShadows.Soft;

            var volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            volume.sharedProfile = profile;

            var env = profile.Add<VisualEnvironment>();
            env.skyType.Override((int)SkyType.Gradient);
            env.skyAmbientMode.Override(SkyAmbientMode.Dynamic);
            sky = profile.Add<GradientSky>();
            sky.gradientDiffusion.Override(1.4f);
            fog = profile.Add<Fog>();
            fog.enabled.Override(true);
            fog.baseHeight.Override(8);
            fog.maximumHeight.Override(90);
            var exposure = profile.Add<Exposure>();
            exposure.mode.Override(ExposureMode.Automatic);
            exposure.limitMin.Override(-1.5f);  // keeps night dark instead of lifting it to grey
            exposure.limitMax.Override(6);
            exposure.compensation.Override(-0.4f);
            var bloom = profile.Add<Bloom>();
            bloom.intensity.Override(0.16f);
            var vignette = profile.Add<Vignette>();
            vignette.intensity.Override(0.26f);
            var grain = profile.Add<FilmGrain>();
            grain.intensity.Override(0.2f);
        }

        public void SetSky(SkyPhase phase, float seconds)
        {
            if (blend != null) StopCoroutine(blend);
            var to = Looks[(int)phase];
            if (seconds <= 0) Apply(to); else blend = StartCoroutine(Blend(now, to, seconds));
        }

        IEnumerator Blend(Look a, Look b, float seconds)
        {
            for (float t = 0; t < 1; t += Time.deltaTime / seconds)
            {
                Apply(new Look
                {
                    Top = Color.Lerp(a.Top, b.Top, t), Middle = Color.Lerp(a.Middle, b.Middle, t), Bottom = Color.Lerp(a.Bottom, b.Bottom, t),
                    Moon = Color.Lerp(a.Moon, b.Moon, t), Fog = Color.Lerp(a.Fog, b.Fog, t),
                    Lux = Mathf.Lerp(a.Lux, b.Lux, t), FogMetres = Mathf.Lerp(a.FogMetres, b.FogMetres, t)
                });
                yield return null;
            }
            Apply(b);
        }

        void Apply(Look l)
        {
            now = l;
            sky.top.Override(l.Top); sky.middle.Override(l.Middle); sky.bottom.Override(l.Bottom);
            fog.meanFreePath.Override(l.FogMetres); fog.albedo.Override(l.Fog); fog.tint.Override(l.Fog);
            moon.color = l.Moon;
            moon.intensity = l.Lux; // a directional light's own unit is lux
        }

        public void Configure(Camera camera, QualitySettingsPlan q)
        {
            if (!camera.TryGetComponent(out HDAdditionalCameraData data)) data = camera.gameObject.AddComponent<HDAdditionalCameraData>();
            data.antialiasing = q.Tier >= QualityTier.High ? HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing : HDAdditionalCameraData.AntialiasingMode.FastApproximateAntialiasing;
            fog.enableVolumetricFog.Override(q.Tier >= QualityTier.High);
        }

        public Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour)
        {
            on.AddHDLight(type);
            var l = on.GetComponent<Light>();
            l.range = range; l.color = colour;
            l.lightUnit = LightUnit.Lumen;
            l.intensity = LightUnitUtils.ConvertIntensity(l, lumens, LightUnit.Lumen, LightUnitUtils.GetNativeLightUnit(type));
            return l;
        }
    }
}

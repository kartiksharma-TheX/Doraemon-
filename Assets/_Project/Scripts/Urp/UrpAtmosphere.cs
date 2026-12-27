using Nightpost.Core;
using Nightpost.Game;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.Scripting;

[assembly: AlwaysLinkAssembly] // nothing references this assembly, so code stripping would remove it

namespace Nightpost.Urp
{
    /// <summary>
    /// The Android version of the night: night sky shader, distance fog, trilight ambient and URP post effects.
    /// URP has no automatic exposure, so these colours are already at display brightness.
    /// </summary>
    public sealed class UrpAtmosphere : NightSky
    {
        // Fog does not cover the skybox in URP, so Bottom (the horizon) matches Fog to hide the seam.
        static readonly NightLook[] Looks =
        {
            new NightLook { Top = new Color(0.36f, 0.28f, 0.44f), Middle = new Color(0.60f, 0.43f, 0.51f), Bottom = new Color(0.50f, 0.36f, 0.42f), Fog = new Color(0.50f, 0.36f, 0.42f), Moon = new Color(1.0f, 0.78f, 0.80f), MoonPower = 1.0f, FogMetres = 170, Glow = new Color(0.62f, 0.30f, 0.28f), Stars = 0.3f },
            new NightLook { Top = new Color(0.03f, 0.045f, 0.12f), Middle = new Color(0.11f, 0.15f, 0.28f), Bottom = new Color(0.08f, 0.11f, 0.20f), Fog = new Color(0.08f, 0.11f, 0.20f), Moon = new Color(0.66f, 0.76f, 1.0f), MoonPower = 0.7f, FogMetres = 120, Glow = new Color(0.05f, 0.09f, 0.20f), Stars = 1.1f },
            new NightLook { Top = new Color(0.07f, 0.02f, 0.04f), Middle = new Color(0.36f, 0.09f, 0.08f), Bottom = new Color(0.20f, 0.06f, 0.06f), Fog = new Color(0.20f, 0.06f, 0.06f), Moon = new Color(1.0f, 0.42f, 0.34f), MoonPower = 0.6f, FogMetres = 75, Glow = new Color(0.55f, 0.07f, 0.04f), Stars = 0.12f }
        };

        const float CandelaToUrp = 0.2f; // URP lights have no real unit; this puts a street lamp near 1 on the ground below it

        static readonly int TopId = Shader.PropertyToID("_Top"), MiddleId = Shader.PropertyToID("_Middle"), BottomId = Shader.PropertyToID("_Bottom"),
            GlowId = Shader.PropertyToID("_Glow"), MoonId = Shader.PropertyToID("_MoonColor"), StarsId = Shader.PropertyToID("_Stars");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Register()
        {
            if (!(GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset)) return;
            var go = new GameObject("Atmosphere");
            DontDestroyOnLoad(go);
            Atmosphere.Current = go.AddComponent<UrpAtmosphere>();
        }

        Light moon;
        Material sky;
        UniversalRenderPipelineAsset asset;
        float oldScale, oldShadows;
        int oldMsaa, oldCascades;
        bool oldRealtimeProbes;
        ReflectionProbe probe;
        Camera view;
        Vector3 probeAt = new Vector3(1e6f, 1e6f, 1e6f);
        float nextProbeRefresh;
        float sampleSeconds, secondSeconds, lowestSecond = float.MaxValue;
        int sampleFrames, secondFrames;

        protected override NightLook LookOf(SkyPhase phase) => Looks[(int)phase];

        public override void Build(Transform parent)
        {
            transform.SetParent(parent, false);
            var go = new GameObject("Moon");
            go.transform.SetParent(transform, false);
            go.transform.rotation = MoonAngle;
            moon = go.AddComponent<Light>();
            moon.type = LightType.Directional;
            moon.shadows = LightShadows.Soft;

            var set = MaterialSet.Active;
            if (set != null && set.sky != null)
            {
                RenderSettings.skybox = sky = new Material(set.sky);
                sky.SetVector("_MoonDir", -(MoonAngle * Vector3.forward));
                sky.SetVector("_GlowDir", Quaternion.Euler(0, GlowYaw, 0) * Vector3.forward);
                sky.SetTexture("_MoonTex", MoonFace);
                sky.SetTexture("_StarMap", StarField.Map);
            }
            RenderSettings.sun = moon;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;

            var volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            volume.sharedProfile = profile;
            profile.Add<Tonemapping>().mode.Override(TonemappingMode.Neutral); // ACES expects automatic exposure and turned this nearly black
            var bloom = profile.Add<Bloom>();
            bloom.threshold.Override(1); bloom.intensity.Override(0.5f); bloom.scatter.Override(0.65f);
            profile.Add<Vignette>().intensity.Override(0.28f);
            profile.Add<FilmGrain>().intensity.Override(0.2f);
            var grade = profile.Add<ColorAdjustments>();
            grade.colorFilter.Override(new Color(0.95f, 0.98f, 1.0f));
            grade.contrast.Override(1.06f);
            grade.saturation.Override(0.94f);

            // URP supports on-demand realtime probes. A small probe and a long refresh interval keep Android's frame budget intact.
            var probeObject = new GameObject("Local reflection probe");
            probeObject.transform.SetParent(transform, false);
            probe = probeObject.AddComponent<ReflectionProbe>();
            probe.mode = ReflectionProbeMode.Realtime;
            probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
            probe.timeSlicingMode = ReflectionProbeTimeSlicingMode.IndividualFaces;
            probe.resolution = 64;
            probe.intensity = 0.9f;
            probe.size = new Vector3(55, 25, 55);
            probe.farClipPlane = 90;
            probe.shadowDistance = 12;
        }

        protected override void Apply(NightLook l)
        {
            if (sky != null) { sky.SetColor(TopId, l.Top); sky.SetColor(MiddleId, l.Middle); sky.SetColor(BottomId, l.Bottom); sky.SetColor(GlowId, l.Glow); sky.SetColor(MoonId, l.Moon); sky.SetFloat(StarsId, l.Stars); }
            RenderSettings.ambientSkyColor = l.Middle * 1.2f;
            RenderSettings.ambientEquatorColor = l.Middle;
            RenderSettings.ambientGroundColor = l.Bottom * 0.6f;
            RenderSettings.fogColor = l.Fog;
            RenderSettings.fogDensity = 1 / (Reach > 0 ? Reach : l.FogMetres); // the same falloff as HDRP's mean free path
            moon.color = l.Moon;
            moon.intensity = l.MoonPower;
        }

        public override void Configure(Camera camera, QualitySettingsPlan q)
        {
            bool low = q.Tier == QualityTier.Low, high = q.Tier >= QualityTier.High;
            var data = camera.GetUniversalAdditionalCameraData();
            data.renderPostProcessing = true;
            data.antialiasing = low ? AntialiasingMode.FastApproximateAntialiasing : AntialiasingMode.None; // others use MSAA
            camera.allowDynamicResolution = true;

            if (asset == null)
            {
                asset = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
                oldScale = asset.renderScale; oldShadows = asset.shadowDistance; oldMsaa = asset.msaaSampleCount; oldCascades = asset.shadowCascadeCount;
                oldRealtimeProbes = QualitySettings.realtimeReflectionProbes;
            }
            QualitySettings.realtimeReflectionProbes = true;
            asset.renderScale = q.PhoneScale;
            asset.shadowDistance = q.PhoneShadowMetres;
            asset.msaaSampleCount = low ? 1 : 2;
            asset.shadowCascadeCount = high ? 2 : 1;
            view = camera;
            if (probe != null)
            {
                probe.resolution = low ? 32 : high ? 128 : 64;
                probe.shadowDistance = q.PhoneShadowMetres;
                nextProbeRefresh = 0;
            }
        }

        void Update()
        {
            if (view != null && probe != null)
            {
                var at = view.transform.position + Vector3.down * 1.2f;
                if ((at - probeAt).sqrMagnitude > 36 || Time.unscaledTime >= nextProbeRefresh)
                {
                    probe.transform.position = at;
                    probeAt = at;
                    probe.RenderProbe();
                    nextProbeRefresh = Time.unscaledTime + 12;
                }
            }
            if (!Application.isMobilePlatform) return;

            // Evidence for the launch log, not a new judge threshold. The existing governor still owns render scale.
            float dt = Time.unscaledDeltaTime;
            if (dt <= 0) return;
            sampleSeconds += dt; sampleFrames++;
            secondSeconds += dt; secondFrames++;
            if (secondSeconds >= 1)
            {
                lowestSecond = Mathf.Min(lowestSecond, secondFrames / secondSeconds);
                secondSeconds = 0; secondFrames = 0;
            }
            if (sampleSeconds < 10) return;
            float lowest = lowestSecond == float.MaxValue ? 0 : lowestSecond;
            Debug.Log("NIGHTPOST VISUAL FRAME RATE average=" + (sampleFrames / sampleSeconds).ToString("0.00")
                + " lowest-second=" + lowest.ToString("0.00") + " target=" + Application.targetFrameRate
                + " render-scale=" + (asset != null ? asset.renderScale : 0).ToString("0.00"));
            sampleSeconds = 0; sampleFrames = 0; lowestSecond = float.MaxValue;
        }

        // In the editor the pipeline asset is a real file, so put it back after Play mode.
        void OnDestroy()
        {
            if (asset == null) return;
            asset.renderScale = oldScale; asset.shadowDistance = oldShadows; asset.msaaSampleCount = oldMsaa; asset.shadowCascadeCount = oldCascades;
            QualitySettings.realtimeReflectionProbes = oldRealtimeProbes;
        }

        public override float MoonLux => moon.intensity / CandelaToUrp;

        public override Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour)
        {
            var l = on.AddComponent<Light>();
            l.type = type; l.range = range; l.color = colour;
            // The same lumen to candela rule HDRP uses: the whole sphere for a point, a fixed cone for a spot.
            l.intensity = lumens / (type == LightType.Point ? 4 * Mathf.PI : Mathf.PI) * CandelaToUrp;
            return l;
        }
    }
}

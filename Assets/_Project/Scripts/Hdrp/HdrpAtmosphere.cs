using Nightpost.Core;
using Nightpost.Game;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.Scripting;

[assembly: AlwaysLinkAssembly] // nothing references this assembly, so code stripping would remove it

namespace Nightpost.Hdrp
{
    /// <summary>The PC version of the night: HDRP's Physically Based Sky with this game's own sky painted behind the air (HdNightSky.shader), fog, exposure and lights.</summary>
    public sealed class HdrpAtmosphere : NightSky
    {
        // Sky colours are in nits, on the same scale as the moonlight (lux), so exposure treats them together. They also light the town.
        static readonly NightLook[] Looks =
        {
            new NightLook { Top = new Color(0.13f, 0.09f, 0.24f), Middle = new Color(0.56f, 0.28f, 0.38f), Bottom = new Color(0.54f, 0.29f, 0.33f), Glow = new Color(0.50f, 0.20f, 0.12f), Moon = new Color(1.0f, 0.78f, 0.80f), MoonPower = 2.4f, MoonNits = 1.7f, Fog = new Color(0.85f, 0.66f, 0.72f), FogMetres = 170, Stars = 0.25f },
            new NightLook { Top = new Color(0.005f, 0.008f, 0.026f), Middle = new Color(0.013f, 0.021f, 0.056f), Bottom = new Color(0.012f, 0.018f, 0.040f), Glow = new Color(0.005f, 0.012f, 0.032f), Moon = new Color(0.66f, 0.76f, 1.0f), MoonPower = 1.8f, MoonNits = 0.5f, Fog = new Color(0.55f, 0.64f, 0.85f), FogMetres = 120, Stars = 0.45f },
            new NightLook { Top = new Color(0.012f, 0.003f, 0.006f), Middle = new Color(0.052f, 0.007f, 0.006f), Bottom = new Color(0.036f, 0.006f, 0.006f), Glow = new Color(0.10f, 0.009f, 0.004f), Moon = new Color(1.0f, 0.42f, 0.34f), MoonPower = 1.5f, MoonNits = 0.6f, Fog = new Color(0.80f, 0.42f, 0.38f), FogMetres = 75, Stars = 0.06f }
        };

        static readonly int TopId = Shader.PropertyToID("_Top"), MiddleId = Shader.PropertyToID("_Middle"), BottomId = Shader.PropertyToID("_Bottom"),
            GlowId = Shader.PropertyToID("_Glow"), MoonId = Shader.PropertyToID("_MoonColor"), StarsId = Shader.PropertyToID("_Stars");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Register()
        {
            if (!(GraphicsSettings.currentRenderPipeline is HDRenderPipelineAsset)) return;
            var go = new GameObject("Atmosphere");
            DontDestroyOnLoad(go);
            Atmosphere.Current = go.AddComponent<HdrpAtmosphere>();
        }

        Light moon;
        Material sky;
        Fog fog;
        ScreenSpaceReflection reflections;
        ScreenSpaceAmbientOcclusion occlusion;
        ReflectionProbe probe;
        HDAdditionalReflectionData probeData;
        Camera view;
        Vector3 probeAt = new Vector3(1e6f, 1e6f, 1e6f);
        float nextProbeRefresh;

        protected override NightLook LookOf(SkyPhase phase) => Looks[(int)phase];

        public override void Build(Transform parent)
        {
            transform.SetParent(parent, false);
            var go = new GameObject("Moon");
            go.transform.SetParent(transform, false);
            go.transform.rotation = MoonAngle;
            go.AddHDLight(LightType.Directional);
            moon = go.GetComponent<Light>();
            moon.shadows = LightShadows.Soft;
            go.GetComponent<HDAdditionalLightData>().interactsWithSky = true; // HDRP works out how the air scatters this light

            var volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            volume.sharedProfile = profile;

            var env = profile.Add<VisualEnvironment>();
            env.skyType.Override((int)SkyType.PhysicallyBased);
            env.skyAmbientMode.Override(SkyAmbientMode.Dynamic);
            env.renderingSpace.Override(RenderingSpace.Camera); // the simpler model, for a player who never leaves the ground
            var air = profile.Add<PhysicallyBasedSky>();
            air.groundTint.Override(new Color(0.05f, 0.05f, 0.06f));
            air.atmosphericScattering.Override(false); // haze over kilometres; the town has its own fog
            var set = MaterialSet.Active;
            if (set != null && set.sky != null)
            {
                sky = new Material(set.sky);
                sky.SetVector("_MoonDir", -(MoonAngle * Vector3.forward));
                sky.SetVector("_GlowDir", Quaternion.Euler(0, GlowYaw, 0) * Vector3.forward);
                sky.SetTexture("_MoonTex", MoonFace);
                sky.SetTexture("_StarMap", StarField.Map);
                air.renderingMode.Override(PhysicallyBasedSky.RenderingMode.Material);
                air.material.Override(sky);
            }
            else Debug.LogError("The HDRP night sky material is missing from Resources/Materials.asset. Run Nightpost > Set Up Project.");
            fog = profile.Add<Fog>();
            fog.enabled.Override(true);
            fog.baseHeight.Override(8);
            fog.maximumHeight.Override(90);
            var exposure = profile.Add<Exposure>();
            exposure.mode.Override(ExposureMode.Automatic);
            exposure.limitMin.Override(-1.5f);  // keeps night dark instead of lifting it to grey
            exposure.limitMax.Override(6);
            exposure.compensation.Override(-0.4f);
            profile.Add<Tonemapping>().mode.Override(TonemappingMode.Neutral); // HDRP's own default, ACES, turned the ground and dark rooms solid black
            var bloom = profile.Add<Bloom>();
            bloom.intensity.Override(0.16f);
            var vignette = profile.Add<Vignette>();
            vignette.intensity.Override(0.26f);
            var grain = profile.Add<FilmGrain>();
            grain.intensity.Override(0.2f);

            // Screen-space reflections and contact shadows make the wet road and glass read at street level.
            // Ray tracing stays off: this is the PC counterpart of the bounded URP probe, not a second expensive effect.
            reflections = profile.Add<ScreenSpaceReflection>();
            reflections.enabled.Override(true);
            reflections.enabledTransparent.Override(false);
            reflections.reflectSky.Override(true);
            reflections.sampleCount.Override(4);
            reflections.depthBufferThickness.Override(0.5f);
            reflections.fullResolution = false;
            reflections.minSmoothness = 0.35f;
            reflections.rayLength = 80;
            reflections.rayMaxIterations = 32;
            occlusion = profile.Add<ScreenSpaceAmbientOcclusion>();
            occlusion.intensity.Override(0.4f);
            occlusion.radius.Override(1.4f);
            occlusion.directLightingStrength.Override(0.35f);
            occlusion.rayTracing.Override(false);
            occlusion.temporalAccumulation.Override(false);
            var grade = profile.Add<ColorAdjustments>();
            grade.colorFilter.Override(new Color(0.94f, 0.97f, 1.0f));
            grade.contrast.Override(1.08f);
            grade.saturation.Override(0.94f);

            // One local probe follows the player at a walking distance. It is refreshed on demand, never every frame.
            var probeObject = new GameObject("Local reflection probe");
            probeObject.transform.SetParent(transform, false);
            probe = probeObject.AddComponent<ReflectionProbe>();
            probe.mode = ReflectionProbeMode.Realtime;
            probe.refreshMode = ReflectionProbeRefreshMode.ViaScripting;
            probe.resolution = 128;
            probe.intensity = 1;
            probe.boxProjection = true;
            probe.size = new Vector3(70, 35, 70);
            probe.farClipPlane = 140;
            probe.shadowDistance = 60;
            probeData = probeObject.AddComponent<HDAdditionalReflectionData>();
            probeData.mode = ProbeSettings.Mode.Realtime;
            probeData.realtimeMode = ProbeSettings.RealtimeMode.OnDemand;
            probeData.timeSlicing = true;
            probeData.multiplier = 1;
            probeData.fadeDistance = 12;
        }

        protected override void Apply(NightLook l)
        {
            if (sky != null)
            {
                sky.SetVector(TopId, l.Top); sky.SetVector(MiddleId, l.Middle); sky.SetVector(BottomId, l.Bottom);
                sky.SetVector(GlowId, l.Glow); sky.SetVector(MoonId, l.Moon * l.MoonNits); sky.SetFloat(StarsId, l.Stars);
                // HDRP cannot see that the material changed, and would go on lighting the town with the old sky.
                (RenderPipelineManager.currentPipeline as HDRenderPipeline)?.RequestSkyEnvironmentUpdate();
            }
            fog.enabled.Override(Reach <= 0); // its fog hid a whole valley, even 600 m up
            fog.meanFreePath.Override(l.FogMetres); fog.albedo.Override(l.Fog); fog.tint.Override(l.Fog);
            moon.color = l.Moon;
            moon.intensity = l.MoonPower; // a directional light's own unit is lux
        }

        public override void Configure(Camera camera, QualitySettingsPlan q)
        {
            if (!camera.TryGetComponent(out HDAdditionalCameraData data)) data = camera.gameObject.AddComponent<HDAdditionalCameraData>();
            data.antialiasing = q.Tier >= QualityTier.High ? HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing : HDAdditionalCameraData.AntialiasingMode.FastApproximateAntialiasing;
            fog.enableVolumetricFog.Override(q.Tier >= QualityTier.High);
            view = camera;
            if (reflections != null)
            {
                reflections.sampleCount.Override(q.Tier >= QualityTier.High ? 8 : 4);
                reflections.fullResolution = q.Tier >= QualityTier.High;
            }
            if (occlusion != null) occlusion.intensity.Override(q.Tier >= QualityTier.High ? 0.5f : 0.35f);
            if (probe != null)
            {
                probe.resolution = q.Tier >= QualityTier.High ? 256 : 128;
                nextProbeRefresh = 0; // quality changes also change the captured image
            }
        }

        void Update()
        {
            if (view == null || probe == null || probeData == null) return;
            var at = view.transform.position + Vector3.down * 1.2f;
            if ((at - probeAt).sqrMagnitude <= 36 && Time.unscaledTime < nextProbeRefresh) return;
            probe.transform.position = at;
            probeAt = at;
            probeData.PrepareCulling();
            probeData.RequestRenderNextUpdate();
            nextProbeRefresh = Time.unscaledTime + 12;
        }

        public override float MoonLux => moon.intensity * 1.8f; // lamps in a scene are set by this; indoors on PC they have to do more of the work

        public override Light AddLight(GameObject on, LightType type, float lumens, float range, Color colour)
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

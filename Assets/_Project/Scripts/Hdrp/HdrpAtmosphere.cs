using Nightpost.Core;
using Nightpost.Game;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.Scripting;

[assembly: AlwaysLinkAssembly] // nothing references this assembly, so code stripping would remove it

namespace Nightpost.Hdrp
{
    /// <summary>Physically based night sky, moon, clouds, fog, exposure and lights for the PC build.</summary>
    public sealed class HdrpAtmosphere : NightSky
    {
        // The sky is worked out from the air and these lights. Powers are in lux.
        static readonly NightLook[] Looks =
        {
            new NightLook { Glow = new Color(1.0f, 0.74f, 0.84f), GlowPower = 320, Air = new Color(0.95f, 0.70f, 1.0f), AirPower = 5, Moon = new Color(1.0f, 0.78f, 0.80f), MoonPower = 2.4f, Fog = new Color(0.85f, 0.66f, 0.72f), FogMetres = 170, Stars = 0.25f },
            new NightLook { Glow = new Color(0.45f, 0.60f, 1.0f), GlowPower = 26, Air = new Color(0.72f, 0.82f, 1.0f), AirPower = 9, Moon = new Color(0.66f, 0.76f, 1.0f), MoonPower = 1.5f, Fog = new Color(0.55f, 0.64f, 0.85f), FogMetres = 120, Stars = 1 },
            new NightLook { Glow = new Color(1.0f, 0.16f, 0.11f), GlowPower = 210, Air = new Color(1.0f, 0.20f, 0.12f), AirPower = 7, Moon = new Color(1.0f, 0.42f, 0.34f), MoonPower = 1.5f, Fog = new Color(0.80f, 0.42f, 0.38f), FogMetres = 75, Stars = 0.1f }
        };

        const float MoonDegrees = 2.4f; // about five times life size, so it reads as a moon on a screen
        const float MoonNits = 7, HaloNits = 0.5f, StarNits = 1.6f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Register()
        {
            if (!(GraphicsSettings.currentRenderPipeline is HDRenderPipelineAsset)) return;
            var go = new GameObject("Atmosphere");
            DontDestroyOnLoad(go);
            Atmosphere.Current = go.AddComponent<HdrpAtmosphere>();
        }

        Light moon, glow, air;
        HDAdditionalLightData moonData;
        PhysicallyBasedSky sky;
        Fog fog;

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
            moonData = go.GetComponent<HDAdditionalLightData>();
            moonData.interactsWithSky = true;
            moonData.angularDiameter = 1;
            moonData.diameterMultiplerMode = false;
            moonData.diameterOverride = MoonDegrees;
            moonData.surfaceTexture = MoonFace;
            moonData.flareSize = 9; moonData.flareFalloff = 6;
            // These two light only the air. With one below the horizon and one above, no phase change has to rebuild the sky's tables.
            glow = SkyOnly("Light under the horizon", Quaternion.Euler(-2.5f, GlowYaw + 180, 0));
            air = SkyOnly("Moonlight in the air", MoonAngle);

            var volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            volume.sharedProfile = profile;

            var env = profile.Add<VisualEnvironment>();
            env.skyType.Override((int)SkyType.PhysicallyBased);
            env.skyAmbientMode.Override(SkyAmbientMode.Dynamic);
            env.cloudType.Override((int)CloudType.CloudLayer);
            sky = profile.Add<PhysicallyBasedSky>();
            sky.groundTint.Override(new Color(0.05f, 0.05f, 0.06f));
            sky.spaceEmissionTexture.Override(StarField.Map);
            var clouds = profile.Add<CloudLayer>();
            clouds.opacity.Override(0.55f);
            clouds.layerA.opacityR.Override(0.15f); clouds.layerA.opacityB.Override(0.7f); clouds.layerA.opacityA.Override(0.5f); // mostly thin, high cloud
            clouds.layerA.altitude.Override(5000);
            clouds.layerA.tint.Override(new Color(0.6f, 0.6f, 0.65f));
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

        protected override void Apply(NightLook l)
        {
            glow.color = l.Glow; glow.intensity = l.GlowPower;
            air.color = l.Air; air.intensity = l.AirPower;
            sky.spaceEmissionMultiplier.Override(l.Stars * StarNits);
            fog.meanFreePath.Override(l.FogMetres); fog.albedo.Override(l.Fog); fog.tint.Override(l.Fog);
            moon.color = l.Moon;
            moon.intensity = l.MoonPower; // a directional light's own unit is lux
            // HDRP spreads the light's whole power over the disc, which is thousands of times too bright to look at in this exposure.
            float disc = 2 * Mathf.PI * (1 - Mathf.Cos(MoonDegrees / 2 * Mathf.Deg2Rad)) / Mathf.Max(0.01f, l.MoonPower);
            moonData.surfaceTint = new Color(MoonNits * disc, MoonNits * disc, MoonNits * disc).gamma;
            moonData.flareTint = Color.white; moonData.flareMultiplier = HaloNits * disc;
        }

        Light SkyOnly(string name, Quaternion angle)
        {
            var go = new GameObject(name);
            go.transform.SetParent(transform, false);
            go.transform.rotation = angle;
            go.AddHDLight(LightType.Directional);
            var data = go.GetComponent<HDAdditionalLightData>();
            data.interactsWithSky = true;
            data.affectDiffuse = data.affectSpecular = false;
            data.volumetricDimmer = 0;
            data.diameterMultiplerMode = false; data.diameterOverride = 0; // no disc of its own
            data.flareMultiplier = 0;
            var l = go.GetComponent<Light>();
            l.shadows = LightShadows.None;
            return l;
        }

        public override void Configure(Camera camera, QualitySettingsPlan q)
        {
            if (!camera.TryGetComponent(out HDAdditionalCameraData data)) data = camera.gameObject.AddComponent<HDAdditionalCameraData>();
            data.antialiasing = q.Tier >= QualityTier.High ? HDAdditionalCameraData.AntialiasingMode.TemporalAntialiasing : HDAdditionalCameraData.AntialiasingMode.FastApproximateAntialiasing;
            fog.enableVolumetricFog.Override(q.Tier >= QualityTier.High);
        }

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

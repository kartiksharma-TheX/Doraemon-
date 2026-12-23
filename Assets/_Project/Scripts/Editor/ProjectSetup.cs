using System;
using System.IO;
using System.Linq;
using Nightpost.Core;
using Nightpost.Game;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;
using UnityEngine.Rendering.Universal;

namespace Nightpost.EditorTools
{
    /// <summary>
    /// Makes the assets Unity has to write itself and points the project at one render pipeline:
    /// HDRP for Windows, URP for Android. Everything else in the project is shared.
    /// Runs when the project is first opened, when the build target changes, and from the Nightpost menu.
    /// </summary>
    public sealed class ProjectSetup : IActiveBuildTargetChanged, IPreprocessBuildWithReport
    {
        const string Root = "Assets/_Project", Settings = Root + "/Settings", Art = Root + "/Art/Materials", BootScene = Root + "/Scenes/Boot.unity";
        const string UrpPackage = "Packages/com.unity.render-pipelines.universal";

        public int callbackOrder => int.MinValue; // before the pipelines check the project

        [InitializeOnLoadMethod]
        static void FirstOpen()
        {
            GameData.Source = Tables.Read; // for the edit mode tests and the setup below
            if (!Application.isBatchMode && !File.Exists(BootScene)) EditorApplication.delayCall += Run;
        }

        public void OnActiveBuildTargetChanged(BuildTarget was, BuildTarget now) => SetUp(now);

        public void OnPreprocessBuild(BuildReport report)
        {
            bool android = report.summary.platform == BuildTarget.Android;
            if (android != GraphicsSettings.defaultRenderPipeline is UniversalRenderPipelineAsset)
                throw new BuildFailedException("The project is set to the wrong render pipeline for this platform. Use Nightpost > Build, or Nightpost > Set up project.");
        }

        [MenuItem("Nightpost/Set up project")]
        public static void Run() => SetUp(EditorUserBuildSettings.activeBuildTarget);

        static void SetUp(BuildTarget target)
        {
            bool android = target == BuildTarget.Android;
            foreach (string folder in new[] { Settings, Art + "/HDRP", Art + "/URP", Root + "/Art/Textures", Root + "/Scenes", Root + "/Resources" }) Directory.CreateDirectory(folder);
            AssetDatabase.Refresh();

            GraphicsSettings.defaultRenderPipeline = android ? UrpAsset() : HdrpAsset();
            FillMaterials(android);
            KeepFogShaders();
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.companyName = PlayerSettings.productName = GameData.Name("title");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone, "com.nightpost.game");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.nightpost.game");
            UseInputSystem();

            if (!File.Exists(BootScene))
            {
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                EditorSceneManager.SaveScene(scene, BootScene);
            }
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(BootScene, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("Nightpost is set up for " + (android ? "Android (URP)" : "PC (HDRP)") + ". Open " + BootScene + " and press Play.");
        }

        // ---- pipelines ----

        static HDRenderPipelineAsset HdrpAsset()
        {
            const string path = Settings + "/HDRP.asset";
            var asset = AssetDatabase.LoadAssetAtPath<HDRenderPipelineAsset>(path);
            if (asset != null) return asset;
            asset = ScriptableObject.CreateInstance<HDRenderPipelineAsset>();
            AssetDatabase.CreateAsset(asset, path);
            return asset;
        }

        static UniversalRenderPipelineAsset UrpAsset()
        {
            const string path = Settings + "/URP.asset";
            var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
            if (asset != null) return asset;

            var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
            renderer.renderingMode = RenderingMode.ForwardPlus; // plain Forward allows 8 lights per object, too few for one big terrain
            renderer.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(UrpPackage + "/Runtime/Data/PostProcessData.asset");
            AssetDatabase.CreateAsset(renderer, Settings + "/URP_Renderer.asset");
            ResourceReloader.ReloadAllNullIn(renderer, UrpPackage);

            asset = UniversalRenderPipelineAsset.Create(renderer);
            asset.supportsHDR = true;
            asset.msaaSampleCount = 2;
            asset.shadowDistance = 40;
            AssetDatabase.CreateAsset(asset, path);
            // These two have no public setter.
            var fields = new SerializedObject(asset);
            fields.FindProperty("m_AdditionalLightShadowsSupported").boolValue = true;
            fields.FindProperty("m_SoftShadowsSupported").boolValue = true;
            fields.ApplyModifiedPropertiesWithoutUndo();
            return asset;
        }

        // The Boot scene has no fog of its own, so Unity would strip the fog shaders that URP turns on at runtime.
        static void KeepFogShaders()
        {
            var settings = new SerializedObject(GraphicsSettings.GetGraphicsSettings());
            var mode = settings.FindProperty("m_FogStripping");
            var keep = settings.FindProperty("m_FogKeepExp");
            if (mode == null || keep == null) { Debug.LogWarning("Fog shader settings were not found. Set Graphics > Fog Modes to Custom with Exponential on."); return; }
            mode.intValue = 1; // custom
            keep.boolValue = true;
            settings.ApplyModifiedProperties();
        }

        // There is no public API for "Active Input Handling", so set it on the asset. 1 = Input System only.
        static void UseInputSystem()
        {
            // Not loaded by path: on a first run the file may not have been written yet, and touch would silently not work.
            var settings = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            var handler = settings.FindProperty("activeInputHandler") ?? throw new InvalidOperationException("Unity has no activeInputHandler setting. Set Active Input Handling to Input System by hand.");
            if (handler.intValue == 1) return;
            // The editor has already compiled for the old input by now, so a build in this session would not match it.
            if (Application.isBatchMode) throw new BuildFailedException("ProjectSettings.asset must have activeInputHandler: 1 before Unity starts.");
            handler.intValue = 1;
            settings.ApplyModifiedProperties();
            Debug.LogWarning("The Input System was switched on. Restart Unity once before pressing Play.");
        }

        // ---- materials ----

        // Each material exists twice, under the same name. Resources/Materials.asset lists the set for this platform only.
        static void FillMaterials(bool urp)
        {
            const string path = Root + "/Resources/Materials.asset";
            var set = AssetDatabase.LoadAssetAtPath<MaterialSet>(path);
            if (set == null)
            {
                set = ScriptableObject.CreateInstance<MaterialSet>();
                AssetDatabase.CreateAsset(set, path);
            }
            string folder = Art + (urp ? "/URP/" : "/HDRP/");
            set.paints = Array.ConvertAll(Palette.Names, name => Keep(folder + name + ".mat", () => urp ? UrpPaint(name) : HdrpPaint(name)));
            set.land = Keep(folder + "Terrain.mat", () => new Material(Need(urp ? "Universal Render Pipeline/Terrain/Lit" : "HDRP/TerrainLit")) { enableInstancing = true });
            set.sky = Keep(folder + "Sky.mat", () => new Material(Need(urp ? "Nightpost/Night Sky" : "Nightpost/HD Night Sky")));
            EditorUtility.SetDirty(set);
        }

        /// <summary>Returns the material at this path, making it only if it is missing, so hand edits survive.</summary>
        static Material Keep(string path, Func<Material> make)
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = make();
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        static Material Plain(string shader, string name)
        {
            var m = new Material(Need(shader)) { enableInstancing = true };
            m.SetColor("_BaseColor", Palette.Of(name));
            m.SetFloat("_Smoothness", Palette.Smooth(name));
            if (name == "Brass") m.SetFloat("_Metallic", 0.3f); // old brass; pure metal is black in a room with nothing to reflect
            return m;
        }

        static Material HdrpPaint(string name)
        {
            var m = Plain("HDRP/Lit", name);
            if (Palette.Glows(name)) HDMaterial.SetEmissiveColor(m, Palette.Of(name).linear * (name == "Window" ? 6 : 14));
            if (name == "Blossom")
            {
                CutOut(m, "_BaseColorMap");
                m.SetFloat("_AlphaCutoffEnable", 1); m.SetFloat("_AlphaCutoff", 0.35f);
                m.SetFloat("_DoubleSidedEnable", 1); m.SetFloat("_DoubleSidedNormalMode", 2); // 2 = leave normals alone
            }
            HDMaterial.ValidateMaterial(m);
            return m;
        }

        static Material UrpPaint(string name)
        {
            var m = Plain("Universal Render Pipeline/Lit", name);
            if (name == "Blossom")
            {
                CutOut(m, "_BaseMap");
                m.SetFloat("_AlphaClip", 1); m.SetFloat("_Cutoff", 0.35f); m.SetFloat("_Cull", (float)CullMode.Off);
                m.EnableKeyword("_ALPHATEST_ON");
                m.SetOverrideTag("RenderType", "TransparentCutout");
                m.renderQueue = (int)RenderQueue.AlphaTest;
            }
            if (!Palette.Glows(name)) return m;
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive; // with None, URP turns the glow off again
            m.SetColor("_EmissionColor", Palette.Of(name).linear * (name == "Window" ? 1.6f : 4));
            return m;
        }

        // Both pipelines use the same blossom texture, which already has its colour.
        static void CutOut(Material m, string slot)
        {
            const string path = Root + "/Art/Textures/Blossom.asset";
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (tex == null)
            {
                const int size = 512;
                tex = new Texture2D(size, size, TextureFormat.RGBA32, true) { anisoLevel = 4, wrapMode = TextureWrapMode.Clamp };
                tex.SetPixelData(BlossomArt.Paint(size), 0);
                tex.Apply(true);
                AssetDatabase.CreateAsset(tex, path);
            }
            m.SetTexture(slot, tex);
            m.SetColor("_BaseColor", new Color(0.94f, 0.86f, 0.89f));
        }

        static Shader Need(string name) => Shader.Find(name) ?? throw new InvalidOperationException("The shader '" + name + "' was not found. Check that the HDRP and URP packages are installed.");

        // ---- builds ----

        [MenuItem("Nightpost/Build PC (HDRP)")]
        public static void BuildWindows()
        {
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x); // IL2CPP for Windows can only be built on Windows
            Build(NamedBuildTarget.Standalone, BuildTargetGroup.Standalone, BuildTarget.StandaloneWindows64, "Builds/Windows/Nightpost.exe");
        }

        [MenuItem("Nightpost/Build Android (URP)")]
        public static void BuildAndroid()
        {
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.targetSdkVersion = AndroidSdkVersions.AndroidApiLevel36;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
            PlayerSettings.openGLRequireES31 = true;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            EditorUserBuildSettings.buildAppBundle = false;
            Build(NamedBuildTarget.Android, BuildTargetGroup.Android, BuildTarget.Android, "Builds/Android/Nightpost.apk");
        }

        static void Build(NamedBuildTarget named, BuildTargetGroup group, BuildTarget target, string output)
        {
            if (EditorUserBuildSettings.activeBuildTarget != target && !EditorUserBuildSettings.SwitchActiveBuildTarget(named, target))
                throw new BuildFailedException("Unity could not switch to " + target + ". Add its build support module in Unity Hub.");
            SetUp(target);
            SetVersion();
            string rules = RuleCheck.Run();
            string folder = Path.GetDirectoryName(output);
            if (Directory.Exists(folder)) Directory.Delete(folder, true);
            Directory.CreateDirectory(folder);
            var summary = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { BootScene }, target = target, targetGroup = group, locationPathName = output }).summary;
            if (summary.result != BuildResult.Succeeded) throw new BuildFailedException("Build failed: " + summary.totalErrors + " errors.");
            string line = string.Format("{0:yyyy-MM-dd HH:mm}  {1}  {2}  {3:0.0} MB  built in {4:0} s  {5}",
                DateTime.UtcNow, target, GraphicsSettings.defaultRenderPipeline.GetType().Name, SizeOnDisk(folder) / 1048576.0, summary.totalTime.TotalSeconds, rules);
            File.AppendAllText("Builds/sizes.txt", line + "\n");
            Debug.Log("Built " + output + ". " + line);
        }

        // Everything that ships. Unity marks its debug folders DoNotShip.
        static long SizeOnDisk(string folder)
            => new DirectoryInfo(folder).GetFiles("*", SearchOption.AllDirectories).Where(f => !f.FullName.Contains("DoNotShip")).Sum(f => f.Length);

        // The cloud build passes its run number, so a phone always sees a newer version.
        static void SetVersion()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-androidVersionCode");
            if (i < 0 || i + 1 >= args.Length || !int.TryParse(args[i + 1], out int number) || number <= 0) return;
            PlayerSettings.Android.bundleVersionCode = number;
            PlayerSettings.bundleVersion = "0.2." + number;
        }
    }
}

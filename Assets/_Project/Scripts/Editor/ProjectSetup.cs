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
            // The edit-mode rule tests read the source assets beside the tables; Unity otherwise leaves this offline reader path null.
            GameData.SourceFolder = Path.GetFullPath(Path.Combine(Application.dataPath, "_Project", "Resources", "Data"));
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

            GraphicsSettings.defaultRenderPipeline = android ? (RenderPipelineAsset)UrpAsset() : HdrpAsset();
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
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<HDRenderPipelineAsset>();
                AssetDatabase.CreateAsset(asset, path);
            }
            var settings = asset.currentPlatformRenderPipelineSettings;
            if (!settings.supportSSR || !settings.supportSSAO || settings.supportSSRTransparent)
            {
                settings.supportSSR = true;
                settings.supportSSRTransparent = false; // opaque wet road and glass are enough; transparent SSR costs more
                settings.supportSSAO = true;
                asset.currentPlatformRenderPipelineSettings = settings;
                EditorUtility.SetDirty(asset);
            }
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
            set.paints = Palette.Names.Select(name => Keep(folder + name + ".mat", () => urp ? UrpPaint(name) : HdrpPaint(name)))
                .Concat(Props.Where(name => Map(name, "colour") != null).Select(name => Keep(folder + name + ".mat", () => PropPaint(name, urp)))).ToArray();
            foreach (var paint in set.paints) WetPaint(paint);
            // Only the road is wet; the open ground keeps its rough, dark surface.
            set.layers = new[] { Ground("brown_mud_leaves_01", 2.6f, new Vector4(0.42f, 0.5f, 0.75f, 1), 0.35f), Ground("cobblestone_floor_04", 2, new Vector4(0.44f, 0.41f, 0.5f, 1), 0.82f) }.Where(l => l != null).ToArray();
            set.land = Keep(folder + "Terrain.mat", () =>
            {
                var m = new Material(Need(urp ? "Universal Render Pipeline/Terrain/Lit" : "HDRP/TerrainLit")) { enableInstancing = true };
                if (!urp) HDMaterial.ValidateMaterial(m);
                return m;
            });
            if (set.layers.Length > 0)
            {
                // After the file exists: HDRP clears these when it first imports a material, and the ground then became a mirror.
                set.land.EnableKeyword("_NORMALMAP"); set.land.EnableKeyword("_MASKMAP");
                EditorUtility.SetDirty(set.land);
            }
            else Debug.LogWarning("The downloaded textures are missing, so the town will have plain colours. Run Tools/get-assets.py.");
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

        // ---- downloaded textures, from Tools/get-assets.py ----

        static readonly string[] Props = { "street_lamp_01", "painted_wooden_bench", "wine_barrel_01", "wooden_crate_02" };

        /// <summary>Paints that have a photographed surface: its file, how many metres one copy covers, and a tint.</summary>
        static bool Surface(string paint, out string file, out float metres, out Color tint)
        {
            switch (paint)
            {
                case "Plaster": file = "white_plaster_02"; metres = 2.2f; tint = new Color(0.94f, 0.92f, 0.93f); return true;
                case "Brick": file = "red_brick_03"; metres = 1; tint = new Color(1, 0.88f, 0.82f); return true;
                case "Stone": file = "rock_wall_08"; metres = 1.8f; tint = Color.white; return true;
                case "Slate": file = "roof_slates_02"; metres = 3; tint = new Color(0.42f, 0.47f, 0.62f); return true;
                case "Timber": file = "weathered_brown_planks"; metres = 1.8f; tint = new Color(0.76f, 0.71f, 0.67f); return true;
                case "Bark": file = "bark_brown_02"; metres = 1; tint = new Color(0.58f, 0.48f, 0.53f); return true;
                default: file = null; metres = 1; tint = Color.white; return false;
            }
        }

        static Texture2D Map(string file, string kind)
        {
            string path = Root + "/Art/Downloaded/" + file + "_" + kind + ".jpg";
            if (!File.Exists(path)) path = Path.ChangeExtension(path, ".png");
            if (!File.Exists(path)) return Application.isBatchMode ? throw new BuildFailedException(path + " was not fetched. Run Tools/get-assets.py.") : (Texture2D)null;
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t != null) return t;
            string before = Known(path);
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t == null) throw new BuildFailedException(path + " is on disk but Unity does not give it as a texture. Before importing it again: " + before + ". After: " + Known(path) + ".");
            Debug.LogWarning(path + " had to be imported again. Before: " + before + ". After: " + Known(path) + ".");
            return t;
        }

        static string Known(string path)
        {
            var importer = AssetImporter.GetAtPath(path);
            return "id '" + AssetDatabase.AssetPathToGUID(path) + "', type " + AssetDatabase.GetMainAssetTypeAtPath(path) + ", " + (importer is TextureImporter i ? i.textureType + " " + i.textureShape : "importer " + importer)
                + ", holds " + string.Join(" + ", AssetDatabase.LoadAllAssetsAtPath(path).Select(a => a == null ? "nothing" : a.GetType().Name + " " + a.name));
        }

        // Glass and water are deliberately reflective; the road's mask supplies the wet variation elsewhere.
        static void WetPaint(Material m)
        {
            if (m == null) return;
            string name = Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(m));
            if (name.Length == 0) name = m.name;
            if (name != "Glass" && name != "Water") return;
            m.SetFloat("_Smoothness", name == "Glass" ? 0.96f : 0.98f);
            m.SetFloat("_Metallic", name == "Glass" ? 0.15f : 0);
            EditorUtility.SetDirty(m);
        }

        /// <summary>Colour, bumps, and a mask of metal, shade and smoothness, which both Lit shaders read the same way.</summary>
        static void Photograph(Material m, string file, float metres, Color tint, bool urp)
        {
            var colour = Map(file, "colour");
            if (colour == null) return;
            var mask = Map(file, "mask");
            string slot = urp ? "_BaseMap" : "_BaseColorMap"; // its tiling is used for the other maps too
            m.SetTexture(slot, colour);
            m.SetTextureScale(slot, Vector2.one / metres);
            m.SetColor("_BaseColor", tint);
            m.SetTexture(urp ? "_BumpMap" : "_NormalMap", Map(file, "normal"));
            m.SetFloat("_Smoothness", 1); // URP multiplies the mask by it
            if (!urp) { m.SetTexture("_MaskMap", mask); return; }
            m.SetTexture("_MetallicGlossMap", mask); m.SetTexture("_OcclusionMap", mask);
            m.EnableKeyword("_NORMALMAP"); m.EnableKeyword("_METALLICSPECGLOSSMAP"); m.EnableKeyword("_OCCLUSIONMAP");
        }

        static Material PropPaint(string name, bool urp)
        {
            var m = new Material(Need(urp ? "Universal Render Pipeline/Lit" : "HDRP/Lit")) { enableInstancing = true, name = name };
            Photograph(m, name, 1, Color.white, urp);
            if (name == "street_lamp_01") Holes(m, urp, 0.5f); // its panes, so that the light inside shows
            if (!urp) HDMaterial.ValidateMaterial(m);
            return m;
        }

        /// <summary>Leaves out the parts of a texture that are see-through, and draws both sides.</summary>
        static void Holes(Material m, bool urp, float cut)
        {
            if (urp)
            {
                m.SetFloat("_AlphaClip", 1); m.SetFloat("_Cutoff", cut); m.SetFloat("_Cull", (float)CullMode.Off);
                m.EnableKeyword("_ALPHATEST_ON");
                m.SetOverrideTag("RenderType", "TransparentCutout");
                m.renderQueue = (int)RenderQueue.AlphaTest;
                return;
            }
            m.SetFloat("_AlphaCutoffEnable", 1); m.SetFloat("_AlphaCutoff", cut);
            m.SetFloat("_DoubleSidedEnable", 1); m.SetFloat("_DoubleSidedNormalMode", 2); // 2 = leave normals alone
        }

        /// <summary>darken is worked out on linear colour: the photographs were taken by day.</summary>
        static TerrainLayer Ground(string file, float metres, Vector4 darken, float shine)
        {
            var colour = Map(file, "colour");
            if (colour == null) return null;
            string path = Root + "/Art/Textures/" + file + ".terrainlayer";
            var layer = AssetDatabase.LoadAssetAtPath<TerrainLayer>(path);
            if (layer != null)
            {
                // Keep the fetched textures and hand-tuned colour, but apply the current wet-road response.
                var remap = layer.maskMapRemapMax;
                remap.w = shine;
                layer.maskMapRemapMax = remap;
                EditorUtility.SetDirty(layer);
                return layer;
            }
            layer = new TerrainLayer { diffuseTexture = colour, normalMapTexture = Map(file, "normal"), maskMapTexture = Map(file, "mask"), tileSize = Vector2.one * metres, diffuseRemapMax = darken, maskMapRemapMax = new Vector4(1, 1, 1, shine) };
            AssetDatabase.CreateAsset(layer, path);
            return layer;
        }

        static Material Plain(string shader, string name)
        {
            var m = new Material(Need(shader)) { enableInstancing = true, name = name };
            m.SetColor("_BaseColor", Palette.Of(name));
            m.SetFloat("_Smoothness", Palette.Smooth(name));
            if (name == "Brass") m.SetFloat("_Metallic", 0.3f); // old brass; pure metal is black in a room with nothing to reflect
            WetPaint(m);
            return m;
        }

        static Material HdrpPaint(string name)
        {
            var m = Plain("HDRP/Lit", name);
            if (Palette.Glows(name)) HDMaterial.SetEmissiveColor(m, Palette.Of(name).linear * (name == "Window" ? 6 : 14));
            if (name == "Blossom") { CutOut(m, "_BaseColorMap"); Holes(m, false, 0.35f); }
            if (Surface(name, out string file, out float metres, out Color tint)) Photograph(m, file, metres, tint, false);
            HDMaterial.ValidateMaterial(m);
            return m;
        }

        static Material UrpPaint(string name)
        {
            var m = Plain("Universal Render Pipeline/Lit", name);
            if (name == "Blossom") { CutOut(m, "_BaseMap"); Holes(m, true, 0.35f); }
            if (Surface(name, out string file, out float metres, out Color tint)) Photograph(m, file, metres, tint, true);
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

using System;
using System.IO;
using Nightpost.Game;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.HighDefinition;

namespace Nightpost.EditorTools
{
    /// <summary>
    /// Makes the assets Unity has to write itself: the HDRP asset, greybox materials and the Boot scene.
    /// Runs once when the project is first opened, and again from the Nightpost menu whenever needed.
    /// </summary>
    public static class ProjectSetup
    {
        const string Root = "Assets/_Project", Pipeline = Root + "/Settings/HDRP.asset", BootScene = Root + "/Scenes/Boot.unity", Paints = Root + "/Resources/Paint";

        [InitializeOnLoadMethod]
        static void FirstOpen()
        {
            if (!Application.isBatchMode && !File.Exists(BootScene)) EditorApplication.delayCall += Run;
        }

        [MenuItem("Nightpost/Set up project")]
        public static void Run()
        {
            Directory.CreateDirectory(Root + "/Settings");
            Directory.CreateDirectory(Paints);
            Directory.CreateDirectory(Root + "/Scenes");
            AssetDatabase.Refresh();

            var asset = AssetDatabase.LoadAssetAtPath<HDRenderPipelineAsset>(Pipeline);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<HDRenderPipelineAsset>();
                AssetDatabase.CreateAsset(asset, Pipeline);
            }
            GraphicsSettings.defaultRenderPipeline = asset;
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.companyName = "Nightpost";
            PlayerSettings.productName = "Nightpost";
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone, "com.nightpost.game");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.nightpost.game");

            UseInputSystem();

            foreach (string name in Palette.Names) MakePaint(name);
            string land = Root + "/Resources/Terrain.mat";
            if (AssetDatabase.LoadAssetAtPath<Material>(land) == null)
                AssetDatabase.CreateAsset(new Material(Need("HDRP/TerrainLit")) { enableInstancing = true }, land);

            if (!File.Exists(BootScene))
            {
                var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                EditorSceneManager.SaveScene(scene, BootScene);
            }
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(BootScene, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("Nightpost is set up. Open " + BootScene + " and press Play.");
        }

        // There is no public API for "Active Input Handling", so set it on the asset. 1 = Input System only.
        static void UseInputSystem()
        {
            var all = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/ProjectSettings.asset");
            if (all.Length == 0) return;
            var settings = new SerializedObject(all[0]);
            var handler = settings.FindProperty("activeInputHandler");
            if (handler == null || handler.intValue == 1) return;
            handler.intValue = 1;
            settings.ApplyModifiedProperties();
            Debug.LogWarning("The Input System was switched on. Restart Unity once before pressing Play.");
        }

        static void MakePaint(string name)
        {
            string path = Paints + "/" + name + ".mat";
            if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) return; // keep hand edits
            var m = new Material(Need("HDRP/Lit")) { enableInstancing = true };
            var c = Palette.Of(name);
            m.SetColor("_BaseColor", c);
            m.SetFloat("_Smoothness", name == "Water" ? 0.94f : 0.25f);
            if (Palette.Glows(name)) HDMaterial.SetEmissiveColor(m, c.linear * (name == "Window" ? 6 : 14));
            HDMaterial.ValidateMaterial(m);
            AssetDatabase.CreateAsset(m, path);
        }

        static Shader Need(string name) => Shader.Find(name) ?? throw new InvalidOperationException(name + " was not found. Check that the HDRP package is installed.");

        [MenuItem("Nightpost/Build Windows")]
        public static void BuildWindows()
        {
            Run();
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { BootScene }, target = BuildTarget.StandaloneWindows64, targetGroup = BuildTargetGroup.Standalone,
                locationPathName = "Builds/Windows/Nightpost.exe"
            });
            Finish(report);
        }

        [MenuItem("Nightpost/Build Android")]
        public static void BuildAndroid()
        {
            // HDRP has no Android support, so this stops with a clear reason instead of producing a broken APK.
            if (GraphicsSettings.defaultRenderPipeline is HDRenderPipelineAsset)
                throw new BuildFailedException("HDRP does not support Android. See 'Android' in Docs/DECISIONS.md.");
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            Finish(BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { BootScene }, target = BuildTarget.Android, targetGroup = BuildTargetGroup.Android,
                locationPathName = "Builds/Android/Nightpost.apk"
            }));
        }

        static void Finish(BuildReport report)
        {
            if (report.summary.result != BuildResult.Succeeded) throw new BuildFailedException("Build failed: " + report.summary.totalErrors + " errors.");
            Debug.Log("Built " + report.summary.outputPath);
        }
    }
}

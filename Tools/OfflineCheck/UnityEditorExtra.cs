// Compile-only editor and importer API shapes; never included in the Unity project.
#pragma warning disable CS0067, CS0649, CS0169, CS0414, CS0108, CS0114
using System;
using System.Collections.Generic;
using UnityEngine;

namespace UnityEngine
{
    public enum CullMode { Off, Front, Back }
    public enum RenderQueue { Background = 1000, Geometry = 2000, AlphaTest = 2450, Transparent = 3000, Overlay = 4000 }
    public enum MaterialGlobalIlluminationFlags { None = 0, RealtimeEmissive = 1, BakedEmissive = 2 }
}

namespace UnityEditor
{
    public class AssetImporter { public string assetPath; public static AssetImporter GetAtPath(string path) => null; }
    public enum AudioCompressionFormat { PCM, Vorbis, MP3 }
    public class AudioImporterSampleSettings
    {
        public AudioClipLoadType loadType; public AudioCompressionFormat compressionFormat; public float quality; public bool preloadAudioData;
    }
    public class AudioImporter : AssetImporter
    {
        public bool forceToMono, loadInBackground; public AudioImporterSampleSettings defaultSampleSettings = new AudioImporterSampleSettings();
    }
    public enum ModelImporterAnimationType { None, Legacy, Generic, Human }
    public enum ModelImporterAnimationCompression { Off, KeyframeReduction }
    public enum ModelImporterMaterialImportMode { None, ImportViaMaterialDescription, ImportStandard }
    public enum ModelImporterMaterialLocation { InPrefab, OutsidePrefab }
    public enum ModelImporterNormals { None, Calculate, Import }
    public enum ModelImporterTangents { None, CalculateMikk, CalculateMikktspace }
    public class ModelImporter : AssetImporter
    {
        public bool importCameras, importLights, importBlendShapes, importAnimation, isReadable;
        public ModelImporterAnimationType animationType; public ModelImporterAnimationCompression animationCompression;
        public ModelImporterMaterialImportMode materialImportMode; public ModelImporterMaterialLocation materialLocation;
        public ModelImporterNormals importNormals; public ModelImporterTangents importTangents;
    }
    public enum TextureImporterShape { Texture2D, Texture3D, Cube, Texture2DArray }
    public enum TextureImporterType { Default, NormalMap, GUI, Sprite, Cursor }
    public enum TextureImporterCompression { Uncompressed, Compressed, CompressedHQ }
    public enum TextureImporterFormat { Automatic, ASTC_6x6, ASTC_8x8, BC6H, BC7 }
    public class TextureImporterPlatformSettings { public bool overridden; public int maxTextureSize; public TextureImporterFormat format; }
    public class TextureImporter : AssetImporter
    {
        public TextureImporterShape textureShape; public TextureImporterType textureType; public bool sRGBTexture;
        public int anisoLevel, maxTextureSize; public TextureImporterCompression textureCompression; public TextureWrapMode wrapMode;
        public TextureImporterPlatformSettings GetPlatformTextureSettings(string platform) => new TextureImporterPlatformSettings();
        public void SetPlatformTextureSettings(TextureImporterPlatformSettings settings) { }
    }
    public enum NewSceneSetup { EmptyScene, DefaultGameObjects }
    public enum NewSceneMode { Single, Additive }
    public static class EditorSceneManager
    {
        public static Scene NewScene(NewSceneSetup setup, NewSceneMode mode) => new Scene();
        public static bool SaveScene(Scene scene, string path) => true;
    }
    public static class Unsupported { public static UnityEngine.Object GetSerializedAssetInterfaceSingleton(string name) => null; }
    public static class ResourceReloader { public static void ReloadAllNullIn(object target, string package) { } }
}

namespace UnityEditor.Build
{
    public interface IActiveBuildTargetChanged { void OnActiveBuildTargetChanged(BuildTarget was, BuildTarget now); }
    public interface IPreprocessBuildWithReport { int callbackOrder { get; } void OnPreprocessBuild(UnityEditor.BuildReport report); }
}

// These namespaces are imported by the editor scripts. Their compile-time shapes live beside the other stand-ins.
namespace UnityEditor.Build.Reporting { internal class NamespaceMarker { } }
namespace UnityEditor.SceneManagement { internal class NamespaceMarker { } }

namespace UnityEditor.TestTools.TestRunner.Api
{
    public enum TestMode { EditMode, PlayMode }
    public enum TestStatus { Inconclusive, Passed, Failed, Skipped }
    public interface ITestAdaptor { }
    public interface ITestResultAdaptor
    {
        bool HasChildren { get; } TestStatus TestStatus { get; } string FullName { get; } string Message { get; }
    }
    public interface ICallbacks
    {
        void RunStarted(ITestAdaptor tests); void RunFinished(ITestResultAdaptor result);
        void TestStarted(ITestAdaptor test); void TestFinished(ITestResultAdaptor result);
    }
    public class Filter { public TestMode testMode; public string[] assemblyNames; }
    public class ExecutionSettings { public ExecutionSettings(Filter filter) { } public bool runSynchronously; }
    public class TestRunnerApi : ScriptableObject
    {
        public void RegisterCallbacks(ICallbacks callbacks) { } public void UnregisterCallbacks(ICallbacks callbacks) { }
        public void Execute(ExecutionSettings settings) { }
    }
}

namespace UnityEngine.Rendering.HighDefinition
{
    public static class HDMaterial
    {
        public static void ValidateMaterial(Material material) { }
        public static void SetEmissiveColor(Material material, Color color) { }
    }
}

namespace UnityEngine.Rendering.Universal
{
    public class PostProcessData : ScriptableObject { }
    public class UniversalRendererData : ScriptableObject { public RenderingMode renderingMode; public PostProcessData postProcessData; }
}

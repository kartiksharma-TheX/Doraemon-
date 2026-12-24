using UnityEditor;
using UnityEngine;

namespace Nightpost.EditorTools
{
    /// <summary>Import settings by folder, so new files need no hand setup.</summary>
    sealed class ImportRules : AssetPostprocessor
    {
        const string Audio = "Assets/_Project/Resources/Audio/", Sky = "Assets/_Project/Resources/Sky/", Models = "Assets/_Project/Resources/", People = "Assets/_Project/Resources/Characters/", Downloaded = "Assets/_Project/Art/Downloaded/";

        /// <summary>Raise this with every change here, or files that are already imported keep their old settings.</summary>
        public override uint GetVersion() => 3;

        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith(Audio)) return;
            var a = (AudioImporter)assetImporter;
            string name = assetPath.Substring(Audio.Length);
            bool loop = name.StartsWith("mus_") || name.StartsWith("amb_");
            a.forceToMono = true;
            a.loadInBackground = false;
            var s = a.defaultSampleSettings;
            // Loops are long, so they stay packed in memory. Short sounds are unpacked once and then cost nothing to start.
            s.loadType = loop ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = loop ? 0.55f : 0.7f;
            s.preloadAudioData = true;
            a.defaultSampleSettings = s;
        }

        // The game swaps the file's materials for its own by name, so the imported ones only carry the names.
        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Models)) return;
            var m = (ModelImporter)assetImporter;
            bool moves = assetPath.StartsWith(People);
            m.importCameras = m.importLights = m.importBlendShapes = false;
            m.importAnimation = moves;
            m.animationType = moves ? ModelImporterAnimationType.Legacy : ModelImporterAnimationType.None; // clips are played by name, so no state machine is needed
            if (moves) m.animationCompression = ModelImporterAnimationCompression.KeyframeReduction;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            m.importNormals = ModelImporterNormals.Import;
            m.importTangents = ModelImporterTangents.CalculateMikk;
            m.isReadable = assetPath.Contains("/Town/"); // some landmarks are their own collider
            if (assetPath.Contains("/Props/")) m.materialImportMode = ModelImporterMaterialImportMode.None; // each has one paint, made by ProjectSetup
        }

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith("Assets/_Project/") || !(assetImporter is TextureImporter t)) return;
            t.textureShape = TextureImporterShape.Texture2D; // a .meta with only an id, as Tools/meta.py writes, otherwise gives a cube map
            if (assetPath.StartsWith(Downloaded))
            {
                if (assetPath.Contains("_normal")) t.textureType = TextureImporterType.NormalMap;
                else t.sRGBTexture = assetPath.Contains("_colour");
                t.anisoLevel = 4;
                t.maxTextureSize = 2048;
                t.textureCompression = TextureImporterCompression.CompressedHQ;
                var phone = t.GetPlatformTextureSettings("Android");
                phone.overridden = true; phone.maxTextureSize = 1024; phone.format = TextureImporterFormat.ASTC_6x6;
                t.SetPlatformTextureSettings(phone);
                return;
            }
            if (!assetPath.StartsWith(Sky)) return;
            t.wrapMode = TextureWrapMode.Clamp;
            t.maxTextureSize = 512;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
        }
    }
}

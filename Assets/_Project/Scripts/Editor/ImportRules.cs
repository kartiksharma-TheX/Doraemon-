using UnityEditor;
using UnityEngine;

namespace Nightpost.EditorTools
{
    /// <summary>Import settings by folder, so new files need no hand setup.</summary>
    sealed class ImportRules : AssetPostprocessor
    {
        const string Audio = "Assets/_Project/Resources/Audio/", Sky = "Assets/_Project/Resources/Sky/", Cutscenes = "Assets/_Project/Resources/Cutscenes/";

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
            if (!assetPath.StartsWith(Cutscenes)) return;
            var m = (ModelImporter)assetImporter;
            m.importCameras = m.importLights = m.importBlendShapes = m.importAnimation = false;
            m.animationType = ModelImporterAnimationType.None;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.materialLocation = ModelImporterMaterialLocation.InPrefab;
            m.importNormals = ModelImporterNormals.Import;
            m.importTangents = ModelImporterTangents.CalculateMikk;
            m.isReadable = false;
        }

        void OnPreprocessTexture()
        {
            if (!assetPath.StartsWith(Sky)) return;
            var t = (TextureImporter)assetImporter;
            t.wrapMode = TextureWrapMode.Clamp;
            t.maxTextureSize = 512;
            t.textureCompression = TextureImporterCompression.CompressedHQ;
        }
    }
}

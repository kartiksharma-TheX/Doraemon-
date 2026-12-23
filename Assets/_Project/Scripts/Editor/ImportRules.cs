using UnityEditor;
using UnityEngine;

namespace Nightpost.EditorTools
{
    /// <summary>Import settings by folder, so new files need no hand setup.</summary>
    sealed class ImportRules : AssetPostprocessor
    {
        const string Audio = "Assets/_Project/Resources/Audio/", Sky = "Assets/_Project/Resources/Sky/";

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

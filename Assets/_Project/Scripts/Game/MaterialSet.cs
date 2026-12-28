using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>
    /// The materials for the pipeline being built. The setup tool fills Resources/Materials.asset from
    /// Art/Materials/HDRP or Art/Materials/URP, so a build only ever contains one of the two sets.
    /// </summary>
    public sealed class MaterialSet : ScriptableObject
    {
        public Material land, sky;
        public Material[] paints = new Material[0];
        public TerrainLayer[] layers = new TerrainLayer[0]; // open ground, then roads; empty if the textures were not fetched

        static MaterialSet active;
        public static MaterialSet Active => active != null ? active : active = Resources.Load<MaterialSet>("Materials");

        public Material Find(string name)
        {
            foreach (var m in paints) if (m != null && m.name == name) return m;
            return null;
        }
    }
}

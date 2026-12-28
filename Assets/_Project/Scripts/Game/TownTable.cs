using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Districts, landmarks and roads. The asset is Resources/Data/Town.</summary>
    [CreateAssetMenu(menuName = "Nightpost/Town table")]
    public sealed class TownTable : ScriptableObject
    {
        public DistrictRow[] districts;
        public RoadRow[] roads;
    }
}

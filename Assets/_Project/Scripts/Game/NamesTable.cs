using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>The game title, the town, the people, and every line of story text that is not part of an event. The asset is Resources/Data/Names.</summary>
    [CreateAssetMenu(menuName = "Nightpost/Names table")]
    public sealed class NamesTable : ScriptableObject
    {
        public TextRow[] names;
        public TextRow[] lines;
    }
}

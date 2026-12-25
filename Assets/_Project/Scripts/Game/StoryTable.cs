using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Main events, side events and the scare list. The asset is Resources/Data/Story.</summary>
    [CreateAssetMenu(menuName = "Nightpost/Story table")]
    public sealed class StoryTable : ScriptableObject
    {
        public EventRow[] events;
        public string[] scaresPart1, scaresPart2;
        /// <summary>The scenes a new game opens with, in order.</summary>
        public string[] openingScenes;
        /// <summary>The opening's scenes may be skipped whenever the player likes, on every new game. Each scene's own file says the same; the tests see that they agree.</summary>
        public bool openingSkippableAnytime;
    }
}

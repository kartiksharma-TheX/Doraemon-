using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Main events, side events and the scare list. The asset is Resources/Data/Story.</summary>
    [CreateAssetMenu(menuName = "Nightpost/Story table")]
    public sealed class StoryTable : ScriptableObject
    {
        public EventRow[] events;
        public ChapterRow[] chapters = System.Array.Empty<ChapterRow>();
        public TwistRow[] twists = System.Array.Empty<TwistRow>();
        public EpisodeRow[] episodes = System.Array.Empty<EpisodeRow>();
        public ExpansionHintRow[] hints = System.Array.Empty<ExpansionHintRow>();
        public CutsceneTriggerRow[] cutsceneTriggers = System.Array.Empty<CutsceneTriggerRow>();
        public string[] scaresPart1, scaresPart2;
        /// <summary>The scenes a new game opens with, in order.</summary>
        public string[] openingScenes;
    }
}

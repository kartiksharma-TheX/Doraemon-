using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Reads the three data tables from Resources/Data.</summary>
    public static class Tables
    {
        public static GameData Read()
        {
            var town = Need<TownTable>("Data/Town");
            var story = Need<StoryTable>("Data/Story");
            var names = Need<NamesTable>("Data/Names");
            return new GameData
            {
                Districts = town.districts, Roads = town.roads,
                Events = story.events, ScaresPart1 = story.scaresPart1, ScaresPart2 = story.scaresPart2,
                Chapters = story.chapters ?? System.Array.Empty<ChapterRow>(), Twists = story.twists ?? System.Array.Empty<TwistRow>(), Episodes = story.episodes ?? System.Array.Empty<EpisodeRow>(),
                Hints = story.hints ?? System.Array.Empty<ExpansionHintRow>(),
                CutsceneTriggers = story.cutsceneTriggers ?? System.Array.Empty<CutsceneTriggerRow>(),
                Names = names.names, Lines = names.lines, OpeningScenes = story.openingScenes ?? System.Array.Empty<string>()
            };
        }

        static T Need<T>(string path) where T : ScriptableObject
        {
            var t = Resources.Load<T>(path);
            // A copy, so nothing the game or a test changes can end up in the asset.
            return t != null ? Object.Instantiate(t) : throw new MissingReferenceException("The data table Resources/" + path + " did not load.");
        }
    }
}

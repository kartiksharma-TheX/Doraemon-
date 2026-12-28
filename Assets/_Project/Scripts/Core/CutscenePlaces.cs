using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>
    /// Which event of the story table a cutscene carries on from, and whether the game saves when it is over.
    /// The owner's cutscene law of 25 December: the autosave goes only at the end of a cutscene. Where that is, and which event a scene belongs to, is in the story table and nowhere else.
    /// </summary>
    public static class CutscenePlaces
    {
        static Dictionary<string, StoryEvent> ofScene = new Dictionary<string, StoryEvent>();
        static HashSet<string> saves = new HashSet<string>();

        /// <summary>The main event that a cutscene carries on from, or null when the story table names none for it.</summary>
        public static StoryEvent EventOf(string scene)
        {
            GameData.Ready();
            StoryCatalogue.ReadIfMadeFromElsewhere();
            return scene != null && ofScene.TryGetValue(scene, out var e) ? e : null;
        }

        /// <summary>True when the story table says the game makes its autosave once the cutscene is over.</summary>
        public static bool SavesWhenOver(string scene)
        {
            GameData.Ready();
            StoryCatalogue.ReadIfMadeFromElsewhere();
            return scene != null && saves.Contains(scene);
        }

        /// <summary>The cutscenes the story table names, in its order.</summary>
        public static IEnumerable<string> Scenes { get { GameData.Ready(); StoryCatalogue.ReadIfMadeFromElsewhere(); return ofScene.Keys; } }

        internal static void Read(GameData data)
        {
            ofScene = new Dictionary<string, StoryEvent>();
            saves = new HashSet<string>();
            if (data == null || data.Events == null) return;
            foreach (var r in data.Events)
            {
                if (r == null || r.side || string.IsNullOrEmpty(r.scene)) continue;
                var e = StoryCatalogue.Main == null ? null : Array.Find(StoryCatalogue.Main, m => m.Id == r.id);
                ofScene[r.scene] = e;
                if (r.autosaveAfter) saves.Add(r.scene);
            }
            // Drive 24 rows are the explicit scene-to-event link. Optional
            // expansion scenes deliberately have no eventId and therefore do
            // not fire a main beat.
            foreach (var row in data.CutsceneTriggers ?? Array.Empty<CutsceneTriggerRow>())
            {
                if (row == null || string.IsNullOrEmpty(row.scene)) continue;
                if (row.autosaveAfter) saves.Add(row.scene);
                if (string.IsNullOrEmpty(row.eventId)) continue;
                var e = StoryCatalogue.Main == null ? null : Array.Find(StoryCatalogue.Main, m => m.Id == row.eventId);
                if (e != null) ofScene[row.scene] = e;
            }
        }
    }
}

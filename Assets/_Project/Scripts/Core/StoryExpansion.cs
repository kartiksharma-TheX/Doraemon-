using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>A data row for a chapter; events and dialogue remain in the Story table, not in code.</summary>
    [Serializable]
    public sealed class ChapterRow
    {
        public string id = "", title = "";
        public int part;
        public float startMinute, endMinute;
        public string[] events = Array.Empty<string>(), oppressionZones = Array.Empty<string>();
    }

    /// <summary>A twist row. Two foreshadowing flags and a cutscene are required before delivery.</summary>
    [Serializable]
    public sealed class TwistRow
    {
        public string id = "", title = "";
        public int chapter;
        public string[] foreshadowFlags = Array.Empty<string>();
        public string cutscene = "", mechanic = "";
        public bool ngPlusOnly;
    }

    /// <summary>An expandable episode word and its town mutations.</summary>
    [Serializable]
    public sealed class EpisodeRow
    {
        public string id = "", word = "";
        public string[] townMutations = Array.Empty<string>();
    }

    public sealed class TwistDeliveryRow
    {
        public string id, tier;
        public int foreshadowingCount;
        public bool cutscenePlayed, delivered;
    }

    /// <summary>Reads Drive 21 expansion rows from GameData and produces a per-tier delivery audit.</summary>
    public static class StoryExpansion
    {
        public static ChapterRow[] Chapters { get { GameData.Ready(); return GameData.Current.Chapters ?? Array.Empty<ChapterRow>(); } }
        public static TwistRow[] Twists { get { GameData.Ready(); return GameData.Current.Twists ?? Array.Empty<TwistRow>(); } }
        public static EpisodeRow[] Episodes { get { GameData.Ready(); return GameData.Current.Episodes ?? Array.Empty<EpisodeRow>(); } }

        public static TwistRow FindTwist(string id)
        {
            foreach (var t in Twists) if (t.id == id) return t;
            return null;
        }

        public static TwistDeliveryRow[] ReportFor(IEnumerable<TwistRow> twists, StoryState state, DifficultyTier tier)
        {
            if (twists == null) throw new ArgumentNullException(nameof(twists));
            if (state == null) throw new ArgumentNullException(nameof(state));
            var rows = new List<TwistDeliveryRow>();
            foreach (var twist in twists)
            {
                int hints = 0;
                foreach (string flag in twist.foreshadowFlags ?? Array.Empty<string>()) if (state.Flags.Contains(flag)) hints++;
                bool scene = !string.IsNullOrEmpty(twist.cutscene) && state.Seen.Contains(twist.cutscene);
                bool ng = !twist.ngPlusOnly || state.Flags.Contains("ng_plus");
                rows.Add(new TwistDeliveryRow
                {
                    id = twist.id, tier = tier.ToString(), foreshadowingCount = hints,
                    cutscenePlayed = scene, delivered = hints >= 2 && scene && ng
                });
            }
            return rows.ToArray();
        }

        /// <summary>Difficulty never changes this report: every tier must deliver the same story.</summary>
        public static TwistDeliveryRow[] DeliveryReport(StoryState state)
        {
            var rows = new List<TwistDeliveryRow>();
            foreach (DifficultyTier tier in new[] { DifficultyTier.NOWHERE, DifficultyTier.HARD, DifficultyTier.STORY })
                rows.AddRange(ReportFor(Twists, state, tier));
            return rows.ToArray();
        }

        public static List<string> ValidateRows()
        {
            var bad = new List<string>();
            var words = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var t in Twists)
            {
                if (string.IsNullOrEmpty(t.id) || string.IsNullOrEmpty(t.title)) bad.Add("twist needs id and title");
                if ((t.foreshadowFlags ?? Array.Empty<string>()).Length < 2) bad.Add(t.id + " needs at least two foreshadowing flags");
                if (string.IsNullOrEmpty(t.cutscene)) bad.Add(t.id + " needs a cutscene");
            }
            foreach (var e in Episodes)
            {
                if (string.IsNullOrEmpty(e.word) || !words.Add(e.word)) bad.Add("episode words must be non-empty and unique");
                if ((e.townMutations ?? Array.Empty<string>()).Length == 0) bad.Add(e.id + " needs town mutations");
            }
            return bad;
        }
    }
}

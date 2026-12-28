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

    /// <summary>
    /// An optional, interactable expansion beat. These rows are deliberately not main or side
    /// story events: they add foreshadowing and reveal scenes without changing the locked gates.
    /// </summary>
    [Serializable]
    public sealed class ExpansionHintRow
    {
        public string id = "", district = "", title = "", text = "";
        public float x, z;
        public int chapter = 1, needsYumeMochi;
        public string flag = "", scene = "", futureObject = "";
        /// <summary>A flag committed after a valid completion or allowed skip and before the autosave. Entry-triggered rows may omit it.</summary>
        public string activationFlag = "";
        /// <summary>True when entering the hint's district starts the scene instead of offering an interaction.</summary>
        public bool entryTrigger;
        public string[] needsFlags = Array.Empty<string>(), needsItems = Array.Empty<string>();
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
        public static ExpansionHintRow[] Hints { get { GameData.Ready(); return GameData.Current.Hints ?? Array.Empty<ExpansionHintRow>(); } }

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

        /// <summary>True when an expansion beat is available now. It never changes a main/side gate.</summary>
        public static bool CanUse(ExpansionHintRow row, StoryState state)
        {
            if (row == null || state == null || state.Chapter < row.chapter) return false;
            if (state.Flags.Contains("expansion_used_" + row.id)) return false;
            if (row.ngPlusOnly && !state.Flags.Contains("ng_plus")) return false;
            if (!string.IsNullOrEmpty(row.futureObject) && state.Hardcore.deletedFutureObjects.Contains(row.futureObject)) return false;
            if (row.needsYumeMochi < 0 || state.Hardcore.yumeMochiEaten < row.needsYumeMochi) return false;
            foreach (string flag in row.needsFlags ?? Array.Empty<string>()) if (!state.Flags.Contains(flag)) return false;
            foreach (string item in row.needsItems ?? Array.Empty<string>()) if (!state.Items.Contains(item)) return false;
            return true;
        }

        /// <summary>The nearest available interactable expansion beat, in world metres. Entry-only and already completed scene reveals are not interactions.</summary>
        public static ExpansionHintRow NearestHint(IEnumerable<ExpansionHintRow> rows, StoryState state, float x, float z, float reach = 5)
        {
            if (rows == null || state == null || reach < 0) return null;
            ExpansionHintRow best = null;
            float bestDistance = reach;
            foreach (var row in rows)
            {
                if (row == null || row.entryTrigger || !CanUse(row, state) || SceneHandled(row, state) || !Position(row, out float hx, out float hz)) continue;
                float dx = x - hx, dz = z - hz;
                float distance = (float)Math.Sqrt(dx * dx + dz * dz);
                if (distance <= bestDistance) { best = row; bestDistance = distance; }
            }
            return best;
        }

        /// <summary>True inside the district that owns an entry-triggered reveal.</summary>
        public static bool EntryContains(ExpansionHintRow row, float x, float z)
        {
            if (row == null || !row.entryTrigger) return false;
            foreach (var district in TownPlan.Districts)
                if (district.Id == row.district) return district.Contains(x, z);
            return false;
        }

        static bool SceneHandled(ExpansionHintRow row, StoryState state)
        {
            if (string.IsNullOrEmpty(row.scene)) return false;
            if (state.Seen.Contains(row.scene) || state.Skipped.Contains(row.scene)) return true;
            var trigger = NowhereStory.ForScene(row.scene);
            return trigger != null && state.Flags.Contains("drive24_trigger_" + trigger.id);
        }

        /// <summary>Records the beat exactly once. The caller plays row.scene when it is non-empty.</summary>
        public static bool Use(ExpansionHintRow row, StoryState state)
        {
            if (!CanUse(row, state)) return false;
            if (!string.IsNullOrEmpty(row.futureObject) && !state.EatYumeMochi(row.futureObject)) return false;
            state.Flags.Add("expansion_used_" + row.id);
            if (!string.IsNullOrEmpty(row.flag)) state.Flags.Add(row.flag);
            return true;
        }

        static bool Position(ExpansionHintRow row, out float x, out float z)
        {
            x = z = 0;
            if (row == null) return false;
            foreach (var district in TownPlan.Districts)
                if (district.Id == row.district) { x = district.X + row.x; z = district.Z + row.z; return true; }
            return false;
        }

        public static List<string> ValidateRows()
        {
            var bad = new List<string>();
            var chapters = Chapters ?? Array.Empty<ChapterRow>();
            var chapterIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            double finalEnd = double.NegativeInfinity;
            foreach (var chapter in chapters)
            {
                if (chapter == null) { bad.Add("chapters cannot be null"); continue; }
                if (string.IsNullOrEmpty(chapter.id) || !chapterIds.Add(chapter.id)) bad.Add("chapters need unique ids");
                if (double.IsNaN(chapter.startMinute) || double.IsInfinity(chapter.startMinute) || double.IsNaN(chapter.endMinute) || double.IsInfinity(chapter.endMinute) || chapter.endMinute <= chapter.startMinute) bad.Add((chapter.id ?? "chapter") + " has an invalid clock range");
                if (chapter.startMinute < StoryClock.StartMinute || chapter.endMinute > StoryClock.EndMinute) bad.Add((chapter.id ?? "chapter") + " leaves the locked night");
                finalEnd = Math.Max(finalEnd, chapter.endMinute);
            }
            if (chapters.Length > 0 && Math.Abs(finalEnd - StoryClock.EndMinute) > 0.001) bad.Add("the last chapter must end at the locked Door time");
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
            var hintIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            var districtIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var d in TownPlan.Districts) districtIds.Add(d.Id);
            foreach (var h in Hints)
            {
                if (h == null || string.IsNullOrEmpty(h.id) || !hintIds.Add(h.id)) { bad.Add("expansion hints need unique ids"); continue; }
                if (!districtIds.Contains(h.district)) bad.Add(h.id + " names an unknown district");
                if (string.IsNullOrEmpty(h.title) || string.IsNullOrEmpty(h.text)) bad.Add(h.id + " needs playable text");
                if (h.chapter < 1 || h.needsYumeMochi < 0) bad.Add(h.id + " has an invalid requirement");
                if (h.entryTrigger && string.IsNullOrEmpty(h.scene)) bad.Add(h.id + " is entry-triggered but has no scene");
                if (!string.IsNullOrEmpty(h.flag) && h.flag.StartsWith("expansion_used_", StringComparison.Ordinal)) bad.Add(h.id + " uses a reserved flag");
            }
            return bad;
        }
    }
}

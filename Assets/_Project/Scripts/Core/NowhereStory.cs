using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>The four locked endings. D is never a normal-game choice.</summary>
    public enum NowhereEnding { A, B, C, D }

    /// <summary>
    /// Drive 24's clock, cutscene schedule and ending rules. The older event catalogue remains
    /// useful for save compatibility; this type owns the locked schedule and choice state.
    /// </summary>
    public static class NowhereStory
    {
        public const int PartOneEndMinute = 24 * 60 + 30;       // 00:30
        public const int SchoolGateMinute = 24 * 60 + 45;      // 00:45, fixed
        public const int CoreGateMinute = 24 * 60 + 135;       // 02:15
        public const int DoorCloseMinute = 24 * 60 + 213;      // 03:33

        public const string CoreChoiceFlag = "core_choice_made";
        public const string EndingChoicePrefix = "ending_choice_";

        public static CutsceneTriggerRow[] Triggers
        {
            get { GameData.Ready(); return GameData.Current.CutsceneTriggers ?? Array.Empty<CutsceneTriggerRow>(); }
        }

        public static CutsceneTriggerRow Find(string id)
        {
            foreach (var row in Triggers) if (row != null && row.id == id) return row;
            return null;
        }

        public static CutsceneTriggerRow ForScene(string scene)
        {
            foreach (var row in Triggers) if (row != null && row.scene == scene) return row;
            return null;
        }

        /// <summary>The main beat completed by a scheduled scene, if the row has one.</summary>
        public static StoryEvent LinkedEvent(CutsceneTriggerRow row)
            => row == null || string.IsNullOrEmpty(row.eventId)
                ? null
                : Array.Find(StoryCatalogue.Main, e => e.Id == row.eventId);

        /// <summary>True when the 00:30 boundary scene is due but has not completed.</summary>
        public static bool PartOneBoundaryReady(StoryState state)
        {
            if (state == null || state.Part != 1 || !PartOneHasEnded(state.Minute) || state.Flags.Contains("part_one_done")) return false;
            var row = Find("PART-1-END");
            var linked = LinkedEvent(row);
            return row != null && linked != null && linked.Gate.IsOpen(state)
                && !state.Seen.Contains(row.scene) && !state.Skipped.Contains(row.scene);
        }

        /// <summary>A fixed trigger becomes due at its authored minute, never before it.</summary>
        public static bool IsDue(CutsceneTriggerRow row, double minute)
            => row != null && row.minute >= 0 && !double.IsNaN(minute) && !double.IsInfinity(minute) && minute >= row.minute;

        public static bool SchoolGateIsDue(double minute) => IsDue(Find("CS-04"), minute);
        public static bool SchoolGateIsExact(double minute) => Math.Abs(minute - SchoolGateMinute) < 0.0001;
        public static bool PartOneHasEnded(double minute) => minute >= PartOneEndMinute;
        public static bool CanChooseTogether(StoryState state) => state != null && state.Flags.Contains("ng_plus");

        /// <summary>Maps A/B/C and the NG+ TOGETHER option to their locked endings.</summary>
        public static bool TryResolveEnding(StoryState state, string choice, out NowhereEnding ending)
        {
            ending = NowhereEnding.A;
            if (state == null || string.IsNullOrWhiteSpace(choice)) return false;
            string word = choice.Trim().ToUpperInvariant();
            if (word == "TOGETHER") word = "D";
            if (word == "DESTROY") word = "A";
            if (word == "GIVE") word = "B";
            if (word == "EAT") word = "C";
            if (word == "D" && !CanChooseTogether(state)) return false;
            if (word == "A") { ending = NowhereEnding.A; return true; }
            if (word == "B") { ending = NowhereEnding.B; return true; }
            if (word == "C") { ending = NowhereEnding.C; return true; }
            if (word == "D") { ending = NowhereEnding.D; return true; }
            return false;
        }

        public static NowhereEnding ResolveEnding(StoryState state, string choice)
        {
            if (!TryResolveEnding(state, choice, out NowhereEnding ending))
                throw new ArgumentException("That ending is not available in this story.", nameof(choice));
            return ending;
        }

        /// <summary>The ending chosen at the Core, stored as A, B, C or D in the save flags.</summary>
        public static string Choice(StoryState state)
        {
            if (state == null) return "";
            foreach (string choice in new[] { "A", "B", "C", "D" })
                if (state.Flags.Contains(EndingChoicePrefix + choice)) return choice;
            return "";
        }

        public static bool HasCoreChoice(StoryState state) => !string.IsNullOrEmpty(Choice(state));

        /// <summary>
        /// Reconcile saves written before the Drive 24 boundary and scene links.
        /// A fired main event is a promise that its rewards were granted; HashSets
        /// make replaying those grants harmless, and older saves gain the flags
        /// needed by the newer gates without being asked to replay the opening.
        /// </summary>
        public static void MigrateLegacySave(StoryState state, List<string> fired)
        {
            if (state == null) return;
            if (fired == null) fired = new List<string>();
            int partBefore = state.Part;
            bool later = state.Chapter >= 5
                || state.Flags.Contains("school_done") || state.Flags.Contains("radio_done")
                || state.Flags.Contains("gadgets_done") || state.Flags.Contains("letter_1")
                || state.Flags.Contains("letter_2") || state.Flags.Contains("letter_3")
                || state.Flags.Contains("letter_4") || fired.Contains("M05") || fired.Contains("M06")
                || fired.Contains("M07") || fired.Contains("M09") || fired.Contains("M10")
                || fired.Contains("M11") || fired.Contains("M12") || fired.Contains("M13");
            bool boundary = later || state.Chapter >= 4 || state.Flags.Contains("part_one_done") || fired.Contains("M08");
            if (boundary)
            {
                state.Flags.Add("part_one_done");
                if (!fired.Contains("M08")) fired.Add("M08");
                if (state.Chapter < 4) state.Chapter = 4;
                if (partBefore == 1 && state.Part == 2) state.SecondsIntoPart = 0;
            }
            // A save from beyond the handoff must not make the player sit through
            // the new Continue/recap presentation again.
            if (later)
            {
                state.Flags.Add("part_two_started");
                state.Flags.Add("part_two_recap_seen");
            }
            foreach (string key in new[] { "A", "B", "C", "D" })
                if (state.Flags.Contains(EndingChoicePrefix + key)) state.Flags.Add(CoreChoiceFlag);
            if (state.Seen.Contains("cs08") || state.Skipped.Contains("cs08")) state.Flags.Add("finale");
            // Re-grant only events the save itself says fired (plus the inferred
            // boundary). This also restores rewards missing from very old saves.
            foreach (var e in StoryCatalogue.Main)
                if (fired.Contains(e.Id)) e.Grant(state);
        }

        /// <summary>Records the untimed Core decision without starting the ending scene.</summary>
        public static bool TryChooseCore(StoryState state, string choice, out NowhereEnding ending)
        {
            if (!CanChooseCore(state, choice, out ending)) return false;
            foreach (string key in new[] { "A", "B", "C", "D" }) state.Flags.Remove(EndingChoicePrefix + key);
            state.Flags.Add(CoreChoiceFlag);
            state.Flags.Add(EndingChoicePrefix + ending.ToString());
            return true;
        }

        /// <summary>The number of Heart Events kept by this run.</summary>
        public static int HeartEvents(StoryState state)
        {
            if (state == null) return 0;
            int count = 0;
            foreach (string flag in state.Flags) if (flag.StartsWith("promise_", StringComparison.Ordinal)) count++;
            return count;
        }

        /// <summary>True once the Core scene has actually been reached or completed.</summary>
        public static bool ReachedCore(StoryState state)
        {
            if (state == null) return false;
            // M11 grants exchange_key as an item. Keep the old flag check for
            // saves written by builds that stored it in Flags instead.
            return state.Items.Contains("exchange_key") || state.Flags.Contains("exchange_key")
                || state.Flags.Contains("odile_truth") || state.Flags.Contains(CoreChoiceFlag)
                || state.Flags.Contains("finale") || state.Flags.Contains("letter_4")
                || state.Seen.Contains("cs07") || state.Skipped.Contains("cs07");
        }

        /// <summary>Whether a new Core choice is legal in the current run.</summary>
        public static bool CanChooseCore(StoryState state, string choice, out NowhereEnding ending)
        {
            if (!TryResolveEnding(state, choice, out ending)) return false;
            // A stored Core decision is part of the run's story state. It may be
            // delivered again, but it cannot be replaced by a later UI call.
            string stored = Choice(state);
            if (stored.Length > 0) return stored == ending.ToString();
            if (!ReachedCore(state)) return false;
            // Drive 18's True ending still requires main-story progress and any
            // four Heart Events. B/C are choices; D is already NG+-gated above.
            return ending != NowhereEnding.A || HeartEvents(state) >= EndingRules.PromisesNeeded;
        }

        /// <summary>The first locked scene whose time, activation and prerequisites have arrived. When x/z are supplied, entry reveals are due only in their own district.</summary>
        public static CutsceneTriggerRow NextDue(StoryState state, float? x = null, float? z = null)
        {
            if (state == null) return null;
            bool hasPosition = x.HasValue && z.HasValue;
            // An activation is an interaction, not a clock. Give an activated
            // reveal priority over the ordinary scene in the same district. The
            // flag and ownership come from data, so another expansion reveal can
            // use the same rule without another scene-specific branch.
            foreach (var row in Triggers)
            {
                if (row == null || row.automatic || string.IsNullOrEmpty(row.hintId) || row.part != state.Part || string.IsNullOrEmpty(row.scene)) continue;
                var hint = Array.Find(StoryExpansion.Hints, h => h != null && h.id == row.hintId);
                if (hint == null) continue;
                // Entry reveals need no activation flag; GameRoot's place check
                // restricts them to the hint's district. Radio and other interaction
                // reveals still require their flag.
                if (!hint.entryTrigger && (string.IsNullOrEmpty(hint.activationFlag) || !state.Flags.Contains(hint.activationFlag))) continue;
                if (hint.entryTrigger && hasPosition && !StoryExpansion.EntryContains(hint, x.Value, z.Value)) continue;
                if (state.Flags.Contains("drive24_trigger_" + row.id) || state.Seen.Contains(row.scene) || state.Skipped.Contains(row.scene)) continue;
                bool ready = true;
                foreach (string flag in row.requiresFlags ?? Array.Empty<string>())
                    if (!state.Flags.Contains(flag)) { ready = false; break; }
                if (ready && StoryExpansion.CanUse(hint, state)) return row;
            }
            foreach (var row in Triggers)
            {
                if (row == null || !row.automatic || row.part != state.Part || !IsDue(row, state.Minute)) continue;
                if (string.IsNullOrEmpty(row.scene)) continue;
                if (state.Flags.Contains("drive24_trigger_" + row.id)) continue;
                // A completed scene is also a completion marker in saves written
                // before drive24_trigger_* flags existed.
                if (state.Seen.Contains(row.scene) || state.Skipped.Contains(row.scene)) continue;
                // CS-08 is choice-driven, never a generic clock-triggered scene.
                if (row.id == "CS-08") continue;
                bool ready = true;
                foreach (string flag in row.requiresFlags ?? Array.Empty<string>())
                    if (!state.Flags.Contains(flag)) { ready = false; break; }
                if (!ready) continue;
                // A scene must not skip a main beat whose own prerequisites are
                // still unmet. This also keeps CS-07 behind M09/M10.
                var linked = LinkedEvent(row);
                if (!string.IsNullOrEmpty(row.eventId) && (linked == null || !linked.Gate.IsOpen(state))) continue;
                return row;
            }
            return null;
        }

        public static void MarkTriggered(StoryState state, CutsceneTriggerRow row)
        {
            if (state != null && row != null) state.Flags.Add("drive24_trigger_" + row.id);
        }

        /// <summary>Structural checks that do not claim Unity playback or visual review.</summary>
        public static List<string> ValidateRows()
        {
            var bad = new List<string>();
            var ids = new HashSet<string>(StringComparer.Ordinal);
            var scenes = new HashSet<string>(StringComparer.Ordinal);
            var main = StoryCatalogue.Main;
            var hints = StoryExpansion.Hints;
            foreach (var row in Triggers)
            {
                if (row == null || string.IsNullOrEmpty(row.id) || !ids.Add(row.id)) { bad.Add("cutscene triggers need unique ids"); continue; }
                if (string.IsNullOrEmpty(row.scene)) bad.Add(row.id + " has no scene");
                else if (!scenes.Add(row.scene)) bad.Add(row.id + " duplicates scene " + row.scene);
                if (row.seconds <= 0) bad.Add(row.id + " has no duration");
                if (double.IsNaN(row.minute) || double.IsInfinity(row.minute) || row.minute < -1) bad.Add(row.id + " has an invalid minute");

                var linked = LinkedEvent(row);
                if (!string.IsNullOrEmpty(row.eventId) && linked == null) bad.Add(row.id + " names an unknown event " + row.eventId);
                if (linked != null && linked.District != row.district) bad.Add(row.id + " must use its event district " + linked.District);
                if (!string.IsNullOrEmpty(row.hintId))
                {
                    var hint = Array.Find(hints, h => h != null && h.id == row.hintId);
                    if (hint == null) bad.Add(row.id + " names an unknown hint " + row.hintId);
                    else
                    {
                        if (hint.scene != row.scene) bad.Add(row.id + " and " + hint.id + " must name the same scene");
                        if (hint.district != row.district) bad.Add(row.id + " must use its hint district " + hint.district);
                    }
                }
                if (row.id == "CS-00" && (!string.IsNullOrEmpty(row.eventId) || Array.IndexOf(StoryCatalogue.OpeningScenes, row.scene) < 0))
                    bad.Add("CS-00 must remain an opening presentation scene");
                if (row.id == "CS-03B" || row.id == "CS-05B")
                {
                    if (!string.IsNullOrEmpty(row.eventId) || string.IsNullOrEmpty(row.hintId) || row.automatic)
                        bad.Add(row.id + " must be an optional hint-owned reveal, not a main-beat shortcut");
                    var hint = Array.Find(hints, h => h != null && h.id == row.hintId);
                    if (row.id == "CS-03B" && (hint == null || !hint.entryTrigger))
                        bad.Add("CS-03B must be entered after the second sweet, not offered as an ordinary interaction");
                    if (row.id == "CS-05B" && (hint == null || hint.entryTrigger || string.IsNullOrEmpty(hint.activationFlag)))
                        bad.Add("CS-05B must use the first Part 2 radio activation flag");
                }
                if (row.id == "PART-1-END" && (row.eventId != "M08" || string.IsNullOrEmpty(row.scene) || !row.automatic))
                    bad.Add("PART-1-END must be the automatic M08 boundary scene");
                if (row.id == "CS-07" && (row.choices ?? Array.Empty<string>()).Length < 3) bad.Add("CS-07 needs the three ordinary choices");
                if (row.id == "CS-08" && (row.automatic || !string.IsNullOrEmpty(row.eventId)))
                    bad.Add("CS-08 must be played only from the stored Core choice");
            }
            string[] required = { "CS-00", "CS-01", "CS-02", "CS-03", "CS-03B", "CS-04", "CS-05", "CS-05B", "CS-06", "CS-07", "CS-08" };
            foreach (string id in required) if (!ids.Contains(id)) bad.Add("missing " + id);
            var school = Find("CS-04");
            if (school == null || school.minute != SchoolGateMinute || school.seconds != 80) bad.Add("CS-04 must be 00:45 for 80 seconds");
            var partOne = Find("PART-1-END");
            if (partOne == null || partOne.minute != PartOneEndMinute) bad.Add("Part 1 must end at 00:30");
            var home = Find("CS-03B");
            if (home == null || home.seconds != 60) bad.Add("CS-03B must be approximately 60 seconds");
            var radio = Find("CS-05B");
            if (radio == null || radio.seconds != 45) bad.Add("CS-05B must be approximately 45 seconds");
            var core = Find("CS-07");
            if (core == null || core.minute != CoreGateMinute || core.seconds != 120) bad.Add("CS-07 must be 02:15 for 120 seconds");
            var endings = Find("CS-08");
            if (endings == null || endings.minute != DoorCloseMinute || endings.seconds != 60) bad.Add("CS-08 must be 03:33 for 60 seconds");

            // Every scene-bearing main beat has exactly one explicit completion link.
            foreach (var e in main)
            {
                if (string.IsNullOrEmpty(e.Scene)) continue;
                int links = 0;
                foreach (var row in Triggers) if (row != null && row.eventId == e.Id && row.scene == e.Scene) links++;
                if (links != 1) bad.Add(e.Id + " needs one matching cutscene trigger");
            }
            foreach (var twist in StoryExpansion.Twists)
                if ((twist.foreshadowFlags ?? Array.Empty<string>()).Length < 2) bad.Add(twist.id + " needs two foreshadows");
            return bad;
        }
    }
}

using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    [Flags]
    public enum SceneContext { None = 0, Dialogue = 1, Cutscene = 2, SideEventPlay = 4, MapOpen = 8 }

    public enum ScareVerdict { Allowed, TooSoon, BudgetSpent, AlreadyUsed, WrongMoment }

    /// <summary>
    /// Drive 24's budget: five in Part 1, seven in Part 2, ten minutes apart,
    /// and no scare is ever used twice. Callers that are refused must use a quiet beat.
    /// </summary>
    public sealed class ScareBudget
    {
        public const int PerPart = 6;
        public const int PartOneLimit = 5, PartTwoLimit = 7;
        public const double MinGapSeconds = 600;

        public static int Limit(int part) => part == 1 ? PartOneLimit : part == 2 ? PartTwoLimit : PerPart;

        readonly HashSet<string> used = new HashSet<string>();
        readonly int[] spent = new int[3];
        double lastAt = double.NegativeInfinity;

        public ScareBudget() { }

        /// <summary>For a new game: every scare may be used again, but the ten minutes since the last one still count.</summary>
        public ScareBudget(ScareBudget left, double leftAt) { if (left != null) KeepGap(left, leftAt, 0); }

        public IEnumerable<string> Used => used;
        public int SpentIn(int part) => spent[part];
        public double LastAt => lastAt;

        public ScareVerdict Check(string id, int part, double playedSeconds, SceneContext context)
        {
            if (context != SceneContext.None) return ScareVerdict.WrongMoment;
            if (used.Contains(id)) return ScareVerdict.AlreadyUsed;
            if (spent[part] >= Limit(part)) return ScareVerdict.BudgetSpent;
            if (playedSeconds - lastAt < MinGapSeconds) return ScareVerdict.TooSoon;
            return ScareVerdict.Allowed;
        }

        public ScareVerdict TrySpend(string id, int part, double playedSeconds, SceneContext context)
        {
            var v = Check(id, part, playedSeconds, context);
            if (v != ScareVerdict.Allowed) return v;
            used.Add(id);
            spent[part]++;
            lastAt = playedSeconds;
            return v;
        }

        /// <summary>
        /// Asks for the loud version of being caught, and spends it if it is allowed. If not, the catch must be quiet.
        /// Each one gets its own id, so each gets its own Staging.
        /// </summary>
        public bool MayStartle(int part, double playedSeconds)
            => TrySpend("caught_" + (used.Count + 1), part, playedSeconds, SceneContext.None) == ScareVerdict.Allowed;

        /// <summary>Which Staging the next startle uses.</summary>
        public int NextStaging => used.Count;

        /// <summary>
        /// A loaded save may be older than the last scare, and would allow the next one at once. The player still remembers it,
        /// so the time since then counts from the game just left.
        /// </summary>
        public void KeepGap(ScareBudget left, double leftAt, double nowAt)
        {
            double since = leftAt - left.lastAt;
            if (since < MinGapSeconds) lastAt = Math.Max(lastAt, nowAt - since);
        }

        public void Restore(IEnumerable<string> usedIds, int part1, int part2, double last)
        {
            used.Clear();
            foreach (var id in usedIds) used.Add(id);
            spent[1] = part1; spent[2] = part2;
            lastAt = used.Count == 0 ? double.NegativeInfinity : last;
        }
    }
}

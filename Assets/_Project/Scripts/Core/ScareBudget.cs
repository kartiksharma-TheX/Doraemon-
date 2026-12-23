using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    [Flags]
    public enum SceneContext { None = 0, Dialogue = 1, Cutscene = 2, SideEventPlay = 4, MapOpen = 8 }

    public enum ScareVerdict { Allowed, TooSoon, BudgetSpent, AlreadyUsed, WrongMoment }

    /// <summary>
    /// The hard limit on jumpscares: six per part, twelve in total, ten minutes apart,
    /// and no scare is ever used twice. Callers that are refused must use a quiet beat.
    /// </summary>
    public sealed class ScareBudget
    {
        public const int PerPart = 6;
        public const double MinGapSeconds = 600;

        readonly HashSet<string> used = new HashSet<string>();
        readonly int[] spent = new int[3];
        double lastAt = double.NegativeInfinity;

        public IEnumerable<string> Used => used;
        public int SpentIn(int part) => spent[part];
        public double LastAt => lastAt;

        public ScareVerdict Check(string id, int part, double playedSeconds, SceneContext context)
        {
            if (context != SceneContext.None) return ScareVerdict.WrongMoment;
            if (used.Contains(id)) return ScareVerdict.AlreadyUsed;
            if (spent[part] >= PerPart) return ScareVerdict.BudgetSpent;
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

        public void Restore(IEnumerable<string> usedIds, int part1, int part2, double last)
        {
            used.Clear();
            foreach (var id in usedIds) used.Add(id);
            spent[1] = part1; spent[2] = part2;
            lastAt = used.Count == 0 ? double.NegativeInfinity : last;
        }
    }
}

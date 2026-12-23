using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>
    /// Every story beat and side event, with its gate, read from the story table.
    /// See Docs/DESIGN.md for the story these beats tell.
    /// </summary>
    public static class StoryCatalogue
    {
        const float PlaySeconds = 200, UneaseSeconds = 15;

        static StoryEvent[] main, side;
        static string[] scares1, scares2;

        public static StoryEvent[] Main { get { GameData.Ready(); return main; } }
        public static StoryEvent[] Side { get { GameData.Ready(); return side; } }

        public static IEnumerable<StoryEvent> All
        {
            get { foreach (var e in Main) yield return e; foreach (var e in Side) yield return e; }
        }

        /// <summary>Twelve set-piece scares, six in each part. Each is used once at most.</summary>
        public static string[] ScaresPart1 { get { GameData.Ready(); return scares1; } }
        public static string[] ScaresPart2 { get { GameData.Ready(); return scares2; } }

        // Call after TownPlan.Read: events are placed from their district's centre.
        internal static void Read(GameData data)
        {
            main = Array.ConvertAll(Array.FindAll(data.Events, r => !r.side), r => ToMain(r, data));
            side = Array.ConvertAll(Array.FindAll(data.Events, r => r.side), r => ToSide(r, data));
            scares1 = data.ScaresPart1;
            scares2 = data.ScaresPart2;
        }

        static StoryEvent ToMain(EventRow r, GameData data)
        {
            var e = Common(r, data);
            e.Objective = data.Fill(r.objective);
            e.Card = data.Fill(r.card);
            e.NotYetHint = data.LineOf("not_yet_main");
            e.GivesFlags = r.givesFlags;
            return e;
        }

        static StoryEvent ToSide(EventRow r, GameData data)
        {
            var e = Common(r, data);
            e.Kind = EventKind.Side;
            e.Objective = e.Title;
            e.NotYetHint = data.LineOf("not_yet_side");
            e.Play = data.Fill(r.play);
            e.Unease = data.Fill(r.unease);
            e.PlaySeconds = PlaySeconds;
            e.UneaseSeconds = UneaseSeconds;
            e.IsPromise = r.isPromise;
            e.GivesFlags = r.isPromise ? new[] { r.id + "_done", "promise_" + r.id } : new[] { r.id + "_done" };
            return e;
        }

        static StoryEvent Common(EventRow r, GameData data)
        {
            var d = TownPlan.Find(r.district);
            return new StoryEvent
            {
                Id = r.id, Title = data.Fill(r.title), District = r.district, X = d.X + r.x, Z = d.Z + r.z,
                Gate = new TriggerGate
                {
                    MinChapter = r.needsChapter, Met = r.needsMet, Items = r.needsItems, Flags = r.needsFlags,
                    Sky = string.IsNullOrEmpty(r.needsSky) ? (SkyPhase?)null : (SkyPhase)Enum.Parse(typeof(SkyPhase), r.needsSky)
                },
                GivesMet = r.givesMet, GivesItems = r.givesItems, GivesChapter = r.givesChapter
            };
        }
    }

    public enum Ending { Delivered, Miscounted, Counted }

    public static class EndingRules
    {
        public const int PromisesNeeded = 4;

        /// <summary>
        /// Delivered: four or more promises kept. Miscounted: the ledger is burned instead.
        /// Counted: anything else, or running out of time.
        /// </summary>
        public static Ending Resolve(StoryState s, bool burnedLedger, bool outOfTime)
        {
            if (outOfTime || !s.Flags.Contains("finale")) return Ending.Counted;
            if (burnedLedger) return Ending.Miscounted;
            int kept = 0;
            foreach (var f in s.Flags) if (f.StartsWith("promise_", System.StringComparison.Ordinal)) kept++;
            return kept >= PromisesNeeded ? Ending.Delivered : Ending.Counted;
        }
    }
}

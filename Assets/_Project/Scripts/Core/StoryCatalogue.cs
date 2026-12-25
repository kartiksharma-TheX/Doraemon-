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

        static StoryEvent[] main, side, opening;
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

        /// <summary>The flag the first main event sets once the opening is over. Saves list it; it is a key and must not change.</summary>
        public const string OpeningFlag = "opening_done";

        /// <summary>The scenes a new game opens with, in order.</summary>
        public static string[] OpeningScenes { get { GameData.Ready(); return GameData.Current.OpeningScenes ?? Array.Empty<string>(); } }
        /// <summary>True once the opening's scenes have been named and its own event found.</summary>
        public static bool OpeningIsKnown { get { GameData.Ready(); return opening != null && opening.Length > 0; } }

        /// <summary>
        /// The story table has been made anew without GameData.Use, as some tests do. What is read from it besides the catalogue (which event a scene carries on from)
        /// is then read again, so that it never belongs to a table that is gone.
        /// </summary>
        internal static void ReadIfMadeFromElsewhere()
        {
            if (madeFrom != main) { CutscenePlaces.Read(GameData.Current); madeFrom = main; }
        }
        static StoryEvent[] madeFrom;

        /// <summary>The events that wait for a scene of the opening. The first of them, in the order of the story table, is the one that opens the story.</summary>
        public static StoryEvent[] OpeningEvents { get { GameData.Ready(); return opening; } }

        /// <summary>True for an event of the opening: one that waits for a scene of it. The first of them opens the story.</summary>
        public static bool IsOpening(string id)
        {
            if (!OpeningIsKnown || string.IsNullOrEmpty(id)) return false;
            foreach (var e in opening) if (e.Id == id) return true;
            return false;
        }

        /// <summary>
        /// Makes a story told of the scenes watched to the end on this machine, as a new game is told of them. A save does not list them, and neither does a save made in the town:
        /// the town begins with the first beat. So in a story whose opening scenes are over, the first beat has happened, whether a save lists it or not, and all that it gives is held.
        /// A story told of nothing has watched none of them, so there the first beat is still to come, whatever is in hand. It happens without being announced:
        /// it is no news. The caller that then loads a save says so, with firstBeatHasHappened in GateBoard.Restore: nothing of it is kept here.
        /// Says whether it made the first beat happen.
        /// </summary>
        public static bool TownBeginsWithTheFirstBeat(StoryState s)
        {
            if (s == null || !OpeningIsKnown) return false;
            bool madeItHappen = false;
            foreach (var e in OpeningEvents)
            {
                if (e.Gate.ScenesOver.Length == 0 || !e.FiresAnywhere || !GateBoard.ScenesAreOver(e.Gate, s) || !e.Gate.IsOpen(s)) continue;
                if (e.AlreadyGiven(s)) continue; // in hand already, and not by this: it was not given twice
                e.Grant(s);
                madeItHappen = true;
            }
            return madeItHappen;
        }

        /// <summary>The main event that a cutscene carries on from, as the story table has it, or null.</summary>
        public static StoryEvent EventOf(string scene) => CutscenePlaces.EventOf(scene);

        /// <summary>
        /// True when the story is in its first moments and may be begun again without losing a step: no main beat has fired yet, and all that stands between the player
        /// and the first is the end of a cutscene of the opening. The game then offers "Start again" in its pause menu.
        /// </summary>
        public static bool MayStartAgain(GateBoard board, StoryState s)
        {
            if (board == null || s == null || !OpeningIsKnown) return false;
            var first = OpeningEvents[0];
            if (board.Has(first.Id) && board.StatusOf(first.Id) == GateStatus.Fired) return false;
            foreach (var e in Main) if (board.Has(e.Id) && board.StatusOf(e.Id) == GateStatus.Fired) return false;
            return first.WaitingForItsScene(s);
        }

        /// <summary>The last main beat, whose card asks for a choice.</summary>
        public static bool IsFinal(string id) { var m = Main; return m.Length > 0 && m[m.Length - 1].Id == id; }

        /// <summary>
        /// <summary>
        /// True when the player may start the game again from here without losing a step: no main beat has fired yet, and what stands between them and the first
        /// is only the end of a cutscene of the opening. Then the story may begin anew, with the opening watched again.
        /// </summary>

        /// <summary>
        /// True when the player may start the game again from here without losing a step: no main beat has fired yet, and what stands between them and the first
        /// is only the end of a cutscene of the opening. Then the story may begin anew, with the opening watched again.
        /// </summary>
        public static bool MayStartAgain(GateBoard board, StoryState s)
        {
            if (board == null || s == null || !OpeningIsKnown) return false;
            if (board.StatusOf(OpeningEvents[0].Id) == GateStatus.Fired) return false;
            foreach (var e in Main) if (board.Has(e.Id) && board.StatusOf(e.Id) == GateStatus.Fired) return false;
            return OpeningEvents[0].WaitingForItsScene(s);
        }

        /// <summary>What the HUD asks for now: the objective of the last main beat that has fired. Before any has, what the line first says.</summary>
        public static string Objective(GateBoard board)
        {
            string text = GameData.Line("first_objective");
            foreach (var e in Main) if (board.Has(e.Id) && board.StatusOf(e.Id) == GateStatus.Fired && e.Objective.Length > 0) text = e.Objective;
            return text;
        }

        // Call after TownPlan.Read: events are placed from their district's centre.
        internal static void Read(GameData data)
        {
            main = Array.ConvertAll(Array.FindAll(data.Events, r => !r.side), r => ToMain(r, data));
            side = Array.ConvertAll(Array.FindAll(data.Events, r => r.side), r => ToSide(r, data));
            scares1 = data.ScaresPart1;
            scares2 = data.ScaresPart2;
            // The events the opening is: everything that waits for one of its scenes, or must have one watched, and anything carried on from one. The first of them opens the story.
            var tied = new List<StoryEvent>();
            foreach (var e in main) if (WaitsFor(data, e.Gate) || CarriesOnFrom(data, e.Scene)) tied.Add(e);
            var order = new Dictionary<string, int>();
            for (int i = 0; i < data.Events.Length; i++) order[data.Events[i].id] = i;
            tied.Sort((a, b) => order[a.Id].CompareTo(order[b.Id])); // in the order of the story table
            opening = tied.ToArray();
            CutscenePlaces.Read(data); // which event carries on from which scene, and after which the game saves
        }

        static bool WaitsFor(GameData data, TriggerGate gate)
        {
            if (data.OpeningScenes == null) return false;
            foreach (var s in gate.ScenesOver) if (Array.IndexOf(data.OpeningScenes, s) >= 0) return true;
            foreach (var s in gate.Watched) if (Array.IndexOf(data.OpeningScenes, s) >= 0) return true;
            return false;
        }

        /// <summary>True when a main event carries on from this cutscene: the scene is over, so the event has fired, however it ended.</summary>
        public static bool CarriesOnFrom(string scene) => !string.IsNullOrEmpty(scene) && EventOf(scene) != null;

        static StoryEvent Find(string id) => Array.Find(main, e => e.Id == id);

        static StoryEvent ToMain(EventRow r, GameData data)
        {
            var e = Common(r, data);
            e.Objective = data.Fill(r.objective);
            e.Card = data.Fill(r.card);
            e.NotYetHint = data.LineOf("not_yet_main");
            e.GivesFlags = r.givesFlags;
            e.FiresAnywhere = r.firesAnywhere;
            e.Scene = r.scene ?? "";
            e.AutosaveAfter = r.autosaveAfter;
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
                    Sky = string.IsNullOrEmpty(r.needsSky) ? (SkyPhase?)null : (SkyPhase)Enum.Parse(typeof(SkyPhase), r.needsSky),
                    Watched = r.needsSeen, ScenesOver = r.needsSeenOver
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

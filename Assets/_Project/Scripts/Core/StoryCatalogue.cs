using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>
    /// Every story beat and side event, with its gate. Text is original to this game.
    /// See Docs/DESIGN.md for the story these beats tell.
    /// </summary>
    public static class StoryCatalogue
    {
        public static readonly StoryEvent[] Main =
        {
            M("M01", "The Last Car Down", "D01", 0, 0, "Find the lamp in the winding house", G(1),
                items: A("satchel")),
            M("M02", "Carbide Lamp", "D01", -16, 30, "Follow the wires down to Weir Row", G(1, items: A("satchel")),
                items: A("lamp")),
            M("M03", "A Telephone in the Street", "D02", 0, 0, "Answer it. Then find Posting Square", G(1, items: A("lamp")),
                met: A("odile"), flags: A("line_open")),
            M("M04", "He Is Counting", "D00", 0, 0, "Do not let him finish the count", G(1, met: A("odile")),
                met: A("tallyman"), chapter: 2),
            M("M05", "First Letter: The Pruner", "D03", 0, 0, "Deliver the letter to the Cherry Terraces", G(2, met: A("tallyman")),
                met: A("corin"), flags: A("letter_1")),
            M("M06", "Three Lamps for the Ferry", "D08", 0, 0, "Light the ferry lamps", G(2, flags: A("letter_1")),
                met: A("wenna"), items: A("lamp_oil"), chapter: 3),
            M("M07", "Second Letter: The Miller's Son", "D04", -24, 24, "Deliver the letter to the Millrace", G(3, items: A("lamp_oil")),
                met: A("tobit"), flags: A("letter_2")),
            M("M08", "The Halt Is Gone", "D01", 14, 14, "Go back to the funicular", G(3, flags: A("letter_1", "letter_2")),
                flags: A("part_one_done"), chapter: 4),
            M("M09", "What the Chapel Hears", "D09", 0, 0, "Ask who built the count", G(4, flags: A("part_one_done")),
                met: A("sister_hale"), items: A("tuning_fork")),
            M("M10", "Third Letter: The Attendant", "D07", 0, 0, "Deliver the letter to Bathhouse Lane", G(4, items: A("tuning_fork")),
                met: A("bas"), flags: A("letter_3"), chapter: 5),
            M("M11", "Odile's Chair", "D10", 0, 0, "Climb to the Exchange and find her", G(5, met: A("odile"), flags: A("letter_3")),
                flags: A("odile_truth"), items: A("exchange_key")),
            M("M12", "Fourth Letter: No Address", "D11", 0, 0, "Read the name on the last envelope", G(5, items: A("exchange_key")),
                flags: A("letter_4"), chapter: 6),
            M("M13", "The Water Comes Back", "D12", 0, 0, "Reach the Dam Gate before 03:30",
                new TriggerGate { MinChapter = 6, Flags = A("letter_1", "letter_2", "letter_3", "letter_4"), Sky = SkyPhase.RedWater },
                flags: A("finale")),
        };

        public static readonly StoryEvent[] Side =
        {
            S("S01", "Paper Regatta", "D04", 30, -30, G(2, items: A("lamp")), true,
                "Fold a boat from a blank telegram and race it down the millrace against six others, steering with the sluice handles.",
                "Seven boats set off. Eight cross the line, and the eighth is dry."),
            S("S02", "The Sorting Rush", "D00", 22, 22, G(2, met: A("odile")), false,
                "Throw parcels into the right pigeonholes as the belt speeds up. Odile keeps score and heckles.",
                "The last parcel is addressed to you, in the handwriting you had when you were six."),
            S("S03", "Blossom Shaking", "D03", 60, -40, G(2, met: A("corin")), true,
                "Corin shakes the branches. Catch falling cherries in your hat; the gold ones count double.",
                "Corin thanks you and climbs down. The branch goes on shaking."),
            S("S04", "Eel Tickling", "D08", -10, 30, G(3, met: A("wenna")), true,
                "Wenna teaches you to catch eels by hand: stay low, move slowly, grab on the third ripple.",
                "Every eel turns to point upstream, towards the dam, and holds still."),
            S("S05", "Window Band", "D02", 20, 14, G(2, flags: A("line_open")), false,
                "Tap on seven lit windows to play a tune. Get it right and the whole row joins in.",
                "The row plays the tune back with one extra note, from a house with no windows."),
            S("S06", "Biggest Marrow", "D05", 0, 34, G(3), false,
                "Haul absurd vegetables on to the scales and stack them to beat the standing record.",
                "Step on the scale yourself. It gives your weight, then slowly begins to count down."),
            S("S07", "Funicular Bell Code", "D01", 30, 10, G(2, items: A("lamp")), false,
                "Learn the brakeman's bell signals and send a toy car up and down the slope without spilling its tea.",
                "The top station rings back. Nobody has lived up there since the flood."),
            S("S08", "Bandstand Waltz", "D03", 34, 40, G(3, flags: A("letter_1")), true,
                "Wind the gramophone and learn four dance steps from the painted footprints on the boards.",
                "When the record ends there are two sets of wet footprints. You were alone."),
            S("S09", "Rope Swing", "D06", 0, 0, G(4), false,
                "Ride the rope walk's trolley from end to end, ducking and grabbing brass tags for speed.",
                "The trolley rolls back on its own, slowed by the weight of a passenger."),
            S("S10", "Soap Boat Derby", "D07", -30, 24, G(5, met: A("bas")), true,
                "Pilot a soap dish across the great bath through steam, jets and rubber ducks.",
                "The steam clears. The tide mark on the wall is far above your head, and still wet."),
            S("S11", "Echo Quarry", "D11", -40, -30, G(5), false,
                "Shout into the quarry and time the echoes to knock tin cans off the ledges.",
                "The final echo arrives before you shout."),
            S("S12", "Wrong Numbers", "D10", 30, -20, G(5, met: A("odile")), true,
                "Run the switchboard for a minute: plug callers together and listen to them bicker.",
                "One line has been open since 1961. On it, someone is breathing in time with you."),
            S("S13", "Moth Lanterns", "D09", 30, -30, G(4, met: A("sister_hale")), true,
                "Lead a cloud of pale moths from lamp to lamp to light the chapel path.",
                "They settle on the wall in the shape of a doorway. It has a handle."),
            S("S14", "Shadow Theatre", "D05", -20, -30, G(4), false,
                "Put on a puppet show against the glasshouse with your lamp and whatever is on the bench.",
                "The audience claps. There is one shadow more than there are puppets."),
            S("S15", "Kite off the Gantry", "D06", -40, -24, G(4, flags: A("letter_3")), false,
                "Fly a tarred-paper kite off the loading gantry and thread it through the wire hoops.",
                "The string goes slack, but the kite stays up. Something is holding it."),
            S("S16", "A Letter to Yourself", "D00", -30, -10, G(4, flags: A("part_one_done")), true,
                "Write a short letter and post it. It is read aloud in the ending.",
                "The box is already full. The top envelope is yours, and it has been opened."),
        };

        public static IEnumerable<StoryEvent> All
        {
            get { foreach (var e in Main) yield return e; foreach (var e in Side) yield return e; }
        }

        /// <summary>Twelve set-piece scares, six in each part. Each is used once at most.</summary>
        public static readonly string[] ScaresPart1 = { "lamp_dies", "window_face", "under_ferry", "mill_wheel", "telephone_breath", "funicular_fall" };
        public static readonly string[] ScaresPart2 = { "tower_drop", "steam_hands", "rope_walk_run", "exchange_chair", "quarry_echo", "dam_ledger" };

        static string[] A(params string[] s) => s;

        static TriggerGate G(int chapter, string[] met = null, string[] items = null, string[] flags = null)
            => new TriggerGate { MinChapter = chapter, Met = met ?? A(), Items = items ?? A(), Flags = flags ?? A() };

        static StoryEvent M(string id, string title, string district, float x, float z, string objective, TriggerGate gate,
            string[] met = null, string[] items = null, string[] flags = null, int chapter = 0)
        {
            var d = TownPlan.Get(district);
            return new StoryEvent
            {
                Id = id, Title = title, District = district, X = d.X + x, Z = d.Z + z, Objective = objective, Gate = gate,
                NotYetHint = "Nothing here will answer to you yet.",
                GivesMet = met ?? A(), GivesItems = items ?? A(), GivesFlags = flags ?? A(), GivesChapter = chapter
            };
        }

        static StoryEvent S(string id, string title, string district, float x, float z, TriggerGate gate, bool promise, string play, string unease)
        {
            var d = TownPlan.Get(district);
            return new StoryEvent
            {
                Id = id, Title = title, Kind = EventKind.Side, District = district, X = d.X + x, Z = d.Z + z, Gate = gate,
                Objective = title, NotYetHint = "Someone should be here. Not yet.",
                Play = play, Unease = unease, PlaySeconds = 200, UneaseSeconds = 15, IsPromise = promise,
                GivesFlags = promise ? A(id + "_done", "promise_" + id) : A(id + "_done")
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

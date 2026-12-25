using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    /// <summary>
    /// How a new game reaches the town: the opening, its gates, the way out of a scene, and what a save remembers of it.
    /// Written after the opening was found to be doing a story event's job that no gate guarded.
    /// </summary>
    public class OpeningTests
    {
        static readonly string[] Opening = { "cs00", "cs01" };

        // Each test begins with the tables as they are on disk, whatever the test before did to them. The game never reads them again like this.
        // What was watched to the end on this machine is told to a story when it is made, as GameRoot does it in a new game. A story that is told nothing has nothing watched.

        static StoryEvent[] OpeningEvents() { GameData.Reload(); return StoryCatalogue.OpeningEvents; }

        static GateBoard Board() { GameData.Reload(); return new GateBoard(StoryCatalogue.All); }

        static IEnumerable<StoryEvent> Tied() => OpeningEvents();

        /// <summary>A whole scene as the game needs it: four shots with their four points, one in which the player looks round, a line, a sound, a figure, black at both ends.</summary>
        static CutPlan PlainScene(bool anytime) => new CutPlan
        {
            id = "t", seconds = 40, skipAnytime = anytime,
            shots = new[]
            {
                Shot(1, 0, 10, 0), Shot(2, 10, 20, 100), Shot(3, 20, 30, 0), Shot(4, 30, 40, 0)
            },
            captions = new[] { new CutCaption { line = "a", at = 4, until = 8 } },
            sounds = new[] { new CutSound { clip = "x", at = 22.5f, until = 23 } },
            figures = new[] { new CutFigure { model = "m", at = new[] { 0f, 0f, 0f }, from = 32.5f, until = 35, turnAt = 32.5f, turnSeconds = 1 } },
            moves = new CutMove[0],
            blackTimes = new[] { 0f, 1f, 39f, 40f }, blackValues = new[] { 1f, 0f, 0f, 1f }
        };

        /// <summary>A whole scene. A test that wants to see its own failure hands in another way of making one, through FreshScene, and takes it away again afterwards.</summary>
        public static Func<bool, CutPlan> FreshScene;

        static CutPlan Scene(bool anytime = false) => (FreshScene ?? PlainScene)(anytime);

        /// <summary>The same whole scene, but the player looks round in none of its shots, so that a test can say where a finger may look round and where it may be still.</summary>
        static CutPlan SceneWithoutALookRound(bool anytime) { var plan = PlainScene(anytime); plan.shots[1].look = 0; return plan; }
        static CutPlan SceneWithNoLookRound(bool anytime = false) => (FreshScene ?? SceneWithoutALookRound)(anytime); // a scene in which the player never looks round

        static CutShot Shot(int shot, float start, float end, float look)
            => new CutShot { shot = shot, start = start, end = end, look = look, from = Points(0, 1, -1), to = Points(0, 1, 0), lookFrom = Points(0, 1, 2), lookTo = Points(0, 1, 2) };

        static float[] Points(float x, float y, float z) => new[] { x, y, z };

        /// <summary>A new game: the scenes watched to the end on this machine are remembered in its story, as GameRoot does it. A story that is told nothing has nothing watched.</summary>
        static StoryState ToldOfWhatWasWatched() { var s = new StoryState(); s.Seen.UnionWith(Opening); foreach (var scene in Opening) s.SeenFor[scene] = 43; return s; }

        string savesDir;
        SaveStore saves;
        SaveStore Store => saves ?? (saves = new SaveStore(savesDir, new SystemCodec()));

        [SetUp] public void FreshTables()
        {
            GameData.Reload(); FreshScene = null;
            savesDir = Path.Combine(Path.GetTempPath(), "np_open_" + Guid.NewGuid().ToString("N")); saves = null;
        }

        [TearDown] public void PutTheSavesAway() { if (savesDir != null && Directory.Exists(savesDir)) Directory.Delete(savesDir, true); }

        /// <summary>
        /// A story as a save leaves it, put in by the same door the game uses. machineHasWatched: the opening's scenes were watched to the end on this machine,
        /// as they have been on every machine that has a save of the town. news: what opened by itself on loading, for a card each.
        /// </summary>
        StoryState Loaded(SaveData save, out GateBoard board, List<StoryEvent> news = null, bool machineHasWatched = false)
        {
            var s = new StoryState(); board = Board();
            if (machineHasWatched) Watch(s);
            Store.Restore(save, s, board, new ScareBudget(), news);
            return s;
        }

        /// <summary>The machine's memory, told to a story as a new game is told it: every scene of the opening was watched to the end.</summary>
        static void Watch(StoryState s) { s.Seen.UnionWith(Opening); foreach (var scene in Opening) s.SeenFor[scene] = 43; }

        // ---- the data ----

        [Test]
        public void TheOpeningIsNamedInTheDataAndEverySceneHasItsOwnFile()
        {
            Assert.IsNotEmpty(StoryCatalogue.OpeningScenes);
            Assert.AreEqual(Opening, StoryCatalogue.OpeningScenes);
            foreach (string scene in StoryCatalogue.OpeningScenes)
            {
                // The scenes' own files lie beside the data tables. The offline check reads them from disk; in the game Unity finds them by name.
                if (GameData.SourceFolder == null) continue;
                Check.That(File.Exists(Path.Combine(GameData.SourceFolder, "../Cutscenes", scene + ".json")), scene + " is named in the story table and has its own file");
            }
        }

        [Test]
        public void OnlyAnEventTiedToTheOpeningCanEndIt()
        {
            var tied = Tied().Select(e => e.Id).ToArray();
            Assert.IsNotEmpty(tied);
            Assert.AreEqual(tied[0], "M01", "the first event of the story table that waits for a scene of the opening is the one that opens the story");
            foreach (var e in StoryCatalogue.All)
                if (e.Gate.ScenesOver.Length > 0 || e.Gate.Watched.Length > 0) Assert.Contains(e.Id, new List<string>(tied));
            foreach (var e in Tied())
            {
                Assert.IsFalse(e.SideEvent, e.Id);
                var scenes = e.Gate.ScenesOver.Concat(e.Gate.Watched).ToArray();
                Check.That(scenes.Length > 0, e.Id + " names the scenes it waits for");
                Check.That(scenes.All(s => Opening.Contains(s)), e.Id + " waits only for the opening's own scenes");
            }
            Check.That(StoryCatalogue.IsFinal(StoryCatalogue.Main[StoryCatalogue.Main.Length - 1].Id));
            Assert.IsFalse(StoryCatalogue.IsFinal("M01"));
            // The first beat arrives by the car: when the ride down is over, watched or skipped, it fires by itself, wherever the player is.
            var first = Tied().First();
            Assert.AreEqual(StoryCatalogue.Main[0].Id, first.Id, "it is the first beat of the story");
            Check.That(first.Gate.ScenesOver.Contains("cs01"), "and waits for the ride down to be over");
            Check.That(first.Gate.OpensWhenTheyAreOver, "it asks for nothing else");
            Assert.IsFalse(first.Gate.AsksForAnythingElse);
            Check.That(first.FiresAnywhere, "and fires without the player standing anywhere");
            Assert.IsFalse(first.Gate.IsOpen(new StoryState()), "before the scenes it is closed");
            foreach (bool skipped in new[] { false, true }) // and once they are over it is open, whether they were watched or skipped
            {
                var scenes = new StoryState();
                if (skipped) scenes.Skipped.UnionWith(Opening); else scenes.Seen.UnionWith(Opening);
                Check.That(first.Gate.IsOpen(scenes), "nothing but the scenes is asked of it" + (skipped ? ", nor that they were watched" : ""));
            }
        }

        // ---- the gates ----

        [Test]
        public void TheOpeningIsSkippableExactlyWhenItsOwnGatesAreOpen()
        {
            var s = new StoryState();
            var board = Board();
            var tied = Tied().ToArray();
            Check.That(tied.Length > 0, "something is tied to the opening");
            // Nothing has fired and nothing is in hand, so the opening may be skipped. Before the scenes are over, each of them stands in the way of the first beat.
            foreach (var e in tied) Assert.AreEqual(GateStatus.Untouched, board.StatusOf(e.Id), e.Id);
            Check.That(StoryCatalogue.MaySkipOpening(board), "a new game may skip the opening");
            board.Arrive("M01", s);
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"), "nor is it marked as reached by standing at its place");
            Check.That(StoryCatalogue.MaySkipOpening(board), "and still may");
            foreach (var scene in tied[0].Gate.ScenesOver)
            {
                Assert.AreEqual("seen:" + scene, tied[0].Gate.Blocker(s), "until " + scene + " is over");
                s.Seen.Add(scene); // in the order they are watched
            }
            s.Seen.Clear();
            foreach (bool skipped in new[] { false, true }) // and once the scenes are over, nothing else is asked of it
            {
                var over = new StoryState();
                if (skipped) over.Skipped.UnionWith(Opening); else over.Seen.UnionWith(Opening);
                foreach (var e in tied) Check.That(e.Gate.IsOpen(over), e.Id + " asks for nothing besides the scenes, so the opening may be skipped");
            }
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"), "and nothing has fired");
            // An event that also asks for something else is not open, so the opening cannot be skipped past it.
            var strict = new StoryEvent { Id = "late", Gate = new TriggerGate { Flags = new[] { "letter_1" }, ScenesOver = new[] { "cs01" } } };
            Assert.IsFalse(strict.Gate.IsOpen(s), "a scene that comes later in the story cannot be skipped to");
            var strictBoard = new GateBoard(new[] { strict });
            Check.That(!StoryCatalogue.MaySkipOpening(strictBoard), "an event that asks for more than the scenes is not a way out of the opening");

            // Once the opening is over it is not skippable again: its own event has fired.
            var first = new StoryState(); var mine = Board();
            foreach (string scene in Opening) first.Skipped.Add(scene);
            Assert.AreEqual(1, mine.SceneOver(Opening[Opening.Length - 1], first), "the last scene fires the first beat");
            Assert.AreEqual(GateStatus.Fired, mine.StatusOf("M01"), "the opening's event has fired");
            Check.That(!StoryCatalogue.MaySkipOpening(mine), "and the opening cannot be skipped a second time");
            Assert.IsFalse(mine.Arrive("M01", first), "nor does arriving fire it again");
            Assert.AreEqual(0, mine.SceneOver(Opening[Opening.Length - 1], first), "nor does a scene");
        }

        [Test]
        public void TheWayOutOfTheOpeningClosesWhenTheStoryHasBegun()
        {
            // The title asks this question before it offers to skip the opening, so it must be no once the story has begun, and when there is no story to ask.
            Check.That(!StoryCatalogue.MaySkipOpening(null), "no board, no way out");
            Check.That(StoryCatalogue.MaySkipOpening(Board()), "a new game, with the opening ahead of it");
            var begun = new StoryState(); var board = Board();
            foreach (string scene in Opening) begun.Seen.Add(scene);
            board.SceneOver(Opening[Opening.Length - 1], begun);
            Check.That(!StoryCatalogue.MaySkipOpening(board), "the opening was watched: it cannot be skipped afterwards");
            Assert.AreEqual(0, board.Refresh(begun), "and refreshing fires nothing more");
            Check.That(!StoryCatalogue.MaySkipOpening(board), "nor afterwards");
            // A save of a later chapter, in the town: the machine has watched the opening, as it has every time a save of the town is loaded.
            var far = new StoryState { Chapter = 2 }; var later = Board();
            far.Seen.UnionWith(Opening);
            var news = new List<StoryEvent>();
            new SaveData { chapter = 2, seenScenes = new List<string>(Opening), items = new List<string> { "satchel", "lamp" } }.Apply(far, later, new ScareBudget(), news);
            Check.That(!StoryCatalogue.MaySkipOpening(later), "nor in a later chapter, after a save");
            Assert.AreEqual(GateStatus.Fired, later.StatusOf("M01"));
        }

        [Test]
        public void WatchingOrSkippingTheOpeningCarriesTheStoryOn()
        {
            // The rules on events made for the purpose, so that each can go wrong one at a time.
            string[] both = { "cs00", "cs01" };
            var first = new StoryEvent { Id = "A1", Gate = new TriggerGate { ScenesOver = both, Watched = new string[0], Flags = new string[0] } };                                        // opens when both scenes are over, and asks for nothing else
            var after = new StoryEvent { Id = "A2", Gate = new TriggerGate { ScenesOver = new[] { "cs01" }, Flags = new[] { "letter_1" } } }; // asks for something else as well
            var other = new StoryEvent { Id = "A3", Gate = new TriggerGate { ScenesOver = new[] { "cs00" } } };                             // the first scene is enough for it
            var board = new GateBoard(new[] { first, after, other });
            var s = new StoryState();
            int fired = 0;
            board.Fired += e => fired++;
            Check.That(first.Gate.OpensWhenTheyAreOver);
            Assert.IsFalse(after.Gate.OpensWhenTheyAreOver, "it asks for a letter as well");
            Assert.IsFalse(new TriggerGate { ScenesOver = both, Watched = new[] { "cs00" } }.OpensWhenTheyAreOver, "and so does one that wants a scene watched");

            Assert.AreEqual(1, board.SceneOver("cs00", s), "the first scene fires the one event it opens");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("A3"));
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("A1"), "the second scene has not been through");
            Assert.IsFalse(s.Seen.Contains("cs00"), "the scene does not count as watched: it was skipped");
            Check.That(s.Skipped.Contains("cs00"), "but it is marked as skipped");

            s.Skipped.Add("cs01");
            Assert.AreEqual(1, board.SceneOver("cs01", s), "a scene that was skipped carries the story on just the same");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("A1"));
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("A2"), "an event whose other condition is not met waits");
            Assert.IsFalse(board.Arrive("A2", s));
            Assert.IsFalse(board.Arrive("A1", s), "and a scene's event does not fire a second time by being arrived at");
            Assert.AreEqual(2, fired);
            Assert.AreEqual(0, board.SceneOver("cs01", s), "a scene does not carry the story on twice");

            // And the game's own first beat, as the game plays it: the scene is over, and the beat fires there and then.
            foreach (bool watched in new[] { false, true })
            {
                GameData.Reload();
                var mine = new StoryState(); var real = new GateBoard(StoryCatalogue.All);
                int count = 0;
                real.Fired += e => count++;
                if (watched) mine.Seen.Add("cs00"); else mine.Skipped.Add("cs00");
                Assert.AreEqual(0, real.SceneOver("cs00", mine), "the night before opens nothing by itself");
                Assert.AreEqual(GateStatus.Untouched, real.StatusOf("M01"));
                if (watched) mine.Seen.Add("cs01"); else mine.Skipped.Add("cs01");
                Assert.AreEqual(1, real.SceneOver("cs01", mine), "the ride down opens the first beat");
                Assert.AreEqual(1, count, "the night before opens nothing; the ride down opens one beat");
                Assert.AreEqual(1, StoryCatalogue.OpeningEvents.Length, "the first beat is the only one that waits for the opening's scenes in the tables as they are");
                Assert.AreEqual(GateStatus.Fired, real.StatusOf("M01"));
                Check.That(mine.Flags.Contains(StoryCatalogue.OpeningFlag));
                Check.That(mine.Items.Contains("satchel"));
                Assert.AreEqual("Find the lamp in the winding house", StoryCatalogue.Objective(real));
                Assert.AreEqual(0, real.Refresh(mine), "and once");
                Assert.AreEqual(0, real.CatchUp(mine), "nor does a save's catch-up fire it again");
                if (watched) Assert.AreEqual(0, mine.Skipped.Count, "a scene watched is not marked as skipped");
                else Assert.AreEqual(2, mine.Skipped.Count);
            }
        }

        [Test]
        public void AnEventThatWaitsForScenesIsNotFiredByArrivingAtItsPlace()
        {
            var s = new StoryState();
            var board = Board();
            int said = 0;
            board.NotYet += (e, why) => said++;
            Assert.IsFalse(board.Arrive("M01", s), "standing where the first beat is marked does nothing while the opening is not over");
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"), "an event that waits for scenes is not marked as reached early: the scenes fire it wherever the player stands");
            Assert.AreEqual(0, said, "so there is nothing to tell the player");
            Assert.IsFalse(board.Arrive("M01", s));
            Assert.AreEqual(0, said, "nor on a second visit");
            Assert.AreEqual(0, board.SceneOver("cs00", s), "the night before is not the one it waits for");
            Assert.AreEqual(1, board.SceneOver("cs01", s));
            Assert.IsFalse(board.Arrive("M01", s), "nothing more happens at its place afterwards either");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"), "it was the scene that fired it, wherever the player stood");
            Assert.AreEqual(0, board.SceneOver("cs01", s), "and it fires once");
        }

        [Test]
        public void ASkippedOpeningCountsAsOverButIsNotRemembered()
        {
            var s = new StoryState();
            var board = Board();
            foreach (string scene in Opening) { s.Skipped.Add(scene); board.SceneOver(scene, s); } // skipped
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"), "skipping the opening is arriving by the car");
            Check.That(s.Flags.Contains(StoryCatalogue.OpeningFlag));
            Assert.AreEqual(0, s.Seen.Count, "a skipped scene was not watched");
            Assert.AreEqual(0, s.SeenFor.Count, "so no seconds are kept for it");
        }

        [Test]
        public void AWatchedSceneCarriesTheStoryOnByItself()
        {
            var s = new StoryState();
            var board = Board();
            int fired = 0;
            board.Fired += e => fired++;
            // In the order the game does it: a scene is watched to the end, then it is over.
            s.Seen.Add("cs00");
            Assert.AreEqual(0, board.SceneOver("cs00", s));
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"));
            s.Seen.Add("cs01");
            Assert.AreEqual(1, board.SceneOver("cs01", s));
            Assert.AreEqual(1, fired);
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"));
            Check.That(s.Items.Contains("satchel"));
            Assert.AreEqual(0, s.Skipped.Count, "watched, not skipped");
            Assert.AreEqual("Find the lamp in the winding house", StoryCatalogue.Objective(board));
        }

        [Test]
        public void ASaveFromBeforeTheOpeningWasWrittenStillLoads()
        {
            GameData.Reload(); // the tables as they are on disk: what an earlier test's saves made happen is forgotten with them
            // Saved after the first beat had fired, as every save was until 25 December. The machine has watched the opening, as it has every time a save of the town is loaded.
            var old = new SaveData();
            old.fired.Add("M01");
            old.flags.Add("opening_done");
            var news = new List<StoryEvent>();
            var s = Loaded(old, out GateBoard board, news, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"));
            Assert.AreEqual(2, s.Seen.Count, "such a save says nothing about scenes, so the machine's memory of them is what says they are over");
            Assert.IsFalse(s.Skipped.Contains("cs01"), "and none is skipped");
            Assert.IsEmpty(board.OpenedByTheSave, "a beat the save lists as fired is not news");
            Assert.IsEmpty(news, "nor is it opened afresh");
            Check.That(!StoryCatalogue.MaySkipOpening(board), "the story has begun in it, so the opening is not skippable");

            // Saved before the first beat, by the first version of the game: the machine has watched nothing either.
            var news2 = new List<StoryEvent>();
            var s2 = Loaded(new SaveData(), out GateBoard board2, news2);
            Assert.AreEqual(GateStatus.Untouched, board2.StatusOf("M01"), "a save in which nothing was watched does not know the first beat");
            Assert.AreEqual(0, s2.Seen.Count, "nothing has been watched");
            Assert.IsEmpty(news2, "and nothing opens: the town begins with nothing yet");
            Assert.IsEmpty(board2.OpenedByTheSave, "and nothing is news");
            Check.That(StoryCatalogue.MaySkipOpening(board2), "in it the opening can still be skipped");

            // A save made in the town was made after the opening's scenes. The scenes are not listed in it, and neither is the first beat, because the town begins with it.
            var inTown = new SaveData { chapter = 1, seenScenes = new List<string> { "cs00", "cs01" }, items = new List<string> { "satchel" }, flags = new List<string> { "opening_done" } };
            var newsTown = new List<StoryEvent>();
            var sTown = Loaded(inTown, out GateBoard boardTown, newsTown, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardTown.StatusOf("M01"), "so the first beat is known to have happened");
            Check.That(sTown.Seen.Contains("cs01") && !sTown.Skipped.Contains("cs01"), "a save made in the town was made after the opening's scenes");
            Assert.IsEmpty(boardTown.OpenedByTheSave, "and it is no news: it is what the town begins with");
            Assert.IsEmpty(newsTown, "so there is no card for it either");
            Check.That(sTown.Items.Contains("satchel"), "and what it gave was given, as the first game gave it");
            Check.That(!StoryCatalogue.MaySkipOpening(boardTown), "in the town the opening is behind the player");

            // The same town, in a save from before the flag was written: the first beat has happened all the same, and the save says nothing of it.
            var town = new SaveData { chapter = 1, seenScenes = new List<string> { "cs00", "cs01" }, items = new List<string> { "satchel" } };
            var newsAgain = new List<StoryEvent>();
            var sAgain = Loaded(town, out GateBoard boardAgain, newsAgain, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardAgain.StatusOf("M01"), "the town begins with the first beat, so it has happened");
            Check.That(sAgain.Items.Contains("satchel"), "what it gives is in hand");
            Check.That(sAgain.Flags.Contains(StoryCatalogue.OpeningFlag), "and its flag, so that nothing it gives is given a second time later");
            Assert.IsEmpty(boardAgain.OpenedByTheSave, "and it is no news: it is what the town begins with");
            Assert.IsEmpty(newsAgain, "so there is no card for it either");
            boardAgain.SceneOver("cs01", sAgain);
            Check.That(sAgain.Items.Count(x => x == "satchel") == 1, "and once the ride down is over it is not given a second time");

            // A town save with no scenes written in it at all: the machine's memory is what says the scenes are over, and so it is a save in the town.
            var earlier = new SaveData { chapter = 1, items = new List<string> { "satchel" } };
            var sEarlier = Loaded(earlier, out GateBoard boardEarlier, null, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardEarlier.StatusOf("M01"), "a save in which the scenes are over, by the machine's memory, knows the first beat");
            Check.That(sEarlier.Seen.Count == 2, "and remembers them as watched");
            Assert.AreEqual("Find the lamp in the winding house", StoryCatalogue.Objective(boardEarlier), "and asks what the first beat asks");

            // A save of a new game in which the satchel is listed, but not the scenes, on a machine that has watched nothing: the opening was never watched, so the first beat has not happened.
            var noScenes = new SaveData { chapter = 1, items = new List<string> { "satchel" } };
            var newsNone = new List<StoryEvent>();
            var sNone = Loaded(noScenes, out GateBoard boardNone, newsNone);
            Assert.AreEqual(GateStatus.Untouched, boardNone.StatusOf("M01"), "with the scenes not over the first beat has not happened");
            Check.That(sNone.Items.Contains("satchel"), "what the save held is held still");
            Assert.IsFalse(sNone.Flags.Contains(StoryCatalogue.OpeningFlag), "but its flag is not added: it did not happen");
            Assert.IsEmpty(newsNone);
            Assert.IsEmpty(boardNone.OpenedByTheSave);
            Check.That(StoryCatalogue.MaySkipOpening(boardNone), "and the opening is still ahead of the player");

            // A save further on than the first beat, from before its flag was written: the player is past it, so it has happened.
            var later = new SaveData { chapter = 2, seenScenes = new List<string> { "cs00", "cs01" }, items = new List<string> { "satchel", "lamp" } };
            var sLater = Loaded(later, out GateBoard boardLater, null, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardLater.StatusOf("M01"), "in a later chapter the first beat is behind the player");
            Check.That(sLater.Flags.Contains(StoryCatalogue.OpeningFlag) && sLater.Items.Contains("satchel"), "with all it gives");
            Check.That(sLater.Items.Contains("lamp"), "and nothing of what the save held is taken away");
            // And a save that lists the beat without what it gives has been changed by hand: what it gives is given.
            var bare = new SaveData { chapter = 1, fired = new List<string> { "M01" }, seenScenes = new List<string> { "cs00", "cs01" } };
            var sBare = Loaded(bare, out GateBoard boardBare, null, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardBare.StatusOf("M01"));
            Check.That(sBare.Items.Contains("satchel") && sBare.Flags.Contains(StoryCatalogue.OpeningFlag));
            Assert.IsEmpty(boardBare.OpenedByTheSave, "a beat the save lists as fired is not news");

            // Saved after the opening was skipped with the new rules: the scenes are skipped, not watched, even on a machine that had watched them once.
            var skipped = new SaveData();
            skipped.fired.Add("M01"); skipped.flags.Add("opening_done");
            skipped.seenScenes.AddRange(Opening); skipped.skippedScenes.AddRange(Opening);
            var s3 = Loaded(skipped, out GateBoard board3, null, machineHasWatched: true);
            Assert.AreEqual(0, s3.Seen.Count, "a skip in a save is not a scene watched");
            Assert.AreEqual(2, s3.Skipped.Count);
            Assert.AreEqual(GateStatus.Fired, board3.StatusOf("M01"));
        }

        [Test]
        public void WhatTheSaveSaysOfASceneStandsAboveWhatTheMachineRemembers()
        {
            GameData.Reload();
            // The machine's memory says the ride down was watched. The save says it was skipped. The save is the newer of the two, so it is what stands.
            var skippedInTheSave = new SaveData { seenScenes = new List<string> { "cs00", "cs01" }, skippedScenes = new List<string> { "cs01" } };
            var s = Loaded(skippedInTheSave, out _);
            Check.That(s.Skipped.Contains("cs01") && !s.Seen.Contains("cs01"), "a save can say a scene was skipped, and then it was skipped");
            Check.That(s.Seen.Contains("cs00"), "what the save lists as watched was watched");

            // The other way round: the save says it was watched, half way through, and nothing was ever remembered of it.
            var mixed = new SaveData { chapter = 1, seenScenes = new List<string> { "cs00", "cs01" }, sceneSeconds = new List<SeenScene> { new SeenScene { id = "cs01", seconds = 30 } } };
            mixed.Apply(s, Board(), new ScareBudget());
            Check.That(s.Seen.Contains("cs01") && !s.Skipped.Contains("cs01") && s.SeenForScene("cs01") == 30f, "what the save says of a scene stands above what the story held before");

            // And a save that says nothing of scenes leaves what the story was told alone.
            var kept = ToldOfWhatWasWatched(); kept.SeenFor["cs01"] = 30;
            new SaveData().Apply(kept, Board(), new ScareBudget());
            Check.That(kept.Seen.Count == 2 && kept.SeenForScene("cs01") == 30f, "a save that says nothing of scenes leaves what was watched alone");
        }

        [Test]
        public void AStoryThatIsToldOfTheScenesWatchedBeginsInTheTownAndOneThatIsNotDoesNot()
        {
            // The town begins with the first beat. A save made there does not list the scenes, and need not list the beat: in a story whose opening is over it has happened.
            var s = new StoryState(); Watch(s); var board = Board(); var news = new List<StoryEvent>();
            int told = 0; board.Fired += e => told++;
            var town = new SaveData { chapter = 1, items = new List<string> { "satchel" } };
            Store.Restore(town, s, board, new ScareBudget(), news);
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"), "the opening is over, so the first beat has happened");
            Check.That(s.Items.Contains("satchel") && s.Flags.Contains(StoryCatalogue.OpeningFlag), "with all it gives");
            Assert.AreEqual(0, told, "no firing is announced: it is no news");
            Assert.IsEmpty(news, "and nothing is left to show as news");
            Assert.IsEmpty(board.OpenedByTheSave, "nor is it news in the board");
            Assert.AreEqual("Find the lamp in the winding house", StoryCatalogue.Objective(board), "and the game asks what the first beat asks");

            // The same save, into a story that was told of nothing, as when nothing was ever watched on this machine.
            var empty = new StoryState(); var board2 = Board(); var news2 = new List<StoryEvent>();
            Store.Restore(town, empty, board2, new ScareBudget(), news2);
            Assert.AreEqual(GateStatus.Untouched, board2.StatusOf("M01"), "a save by itself does not know the first beat: whoever loads it must say which scenes are over");
            Assert.AreEqual(0, empty.Seen.Count, "nothing has been watched");
            Assert.IsEmpty(news2);
            Check.That(empty.Items.Contains("satchel"), "what the save held is held still");
            Assert.IsFalse(empty.Flags.Contains(StoryCatalogue.OpeningFlag), "but its flag is not added: it did not happen");
            Check.That(StoryCatalogue.MaySkipOpening(board2), "and the opening is still ahead of the player");
        }

        [Test]
        public void TheMachineRemembersTheScenesWatchedToTheEndBesidesTheSaves()
        {
            // Two stores on one folder, as the game is started once and then again.
            var first = Store;
            first.WriteSeen(ToldOfWhatWasWatched().SeenFor);
            Check.That(first.HasSeen, "the memory has a file once something has been written in it");
            var again = new SaveStore(savesDir, new SystemCodec());
            var kept = again.ReadSeen();
            Assert.AreEqual(2, kept.Count, "the next start of the game knows both scenes");
            Assert.AreEqual(43f, kept.Single(x => x.id == "cs01").seconds, 0.01f, "and how much of it was watched");
            again.ForgetSeen();
            Assert.IsFalse(again.HasSeen, "forgotten");
            Assert.AreEqual(0, again.ReadSeen().Count);
        }

        [Test]
        public void ASaveOfANewGameOnAMachineThatHasWatchedTheOpeningIsASaveInTheTown()
        {
            GameData.Reload();
            // A save of a new game says nothing of scenes, and lists no events. On a machine that has watched the opening, the game can be played again and again,
            // so the town begins with the first beat there too: nothing is asked of the save itself.
            var news = new List<StoryEvent>();
            var s = Loaded(new SaveData(), out GateBoard board, news, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"));
            Check.That(s.Items.Contains("satchel") && s.Flags.Contains(StoryCatalogue.OpeningFlag), "with all it gives");
            Assert.IsEmpty(news, "and no card for it");
            Assert.IsEmpty(board.OpenedByTheSave, "nor is it news");
            Assert.AreEqual("Find the lamp in the winding house", StoryCatalogue.Objective(board));
        }

        [Test]
        public void WhatWasWatchedSurvivesASaveAndTheMachineRemembersItToo()
        {
            string dir = Path.Combine(Path.GetTempPath(), "np_open_" + Guid.NewGuid().ToString("N"));
            var store = new SaveStore(dir, new SystemCodec());
            try
            {
                var s = new StoryState(); var board = Board();
                s.Seen.Add("cs00"); s.Seen.Add("cs01"); s.Skipped.Add("cs02");
                board.SceneOver("cs00", s); board.SceneOver("cs01", s);
                s.SeenFor["cs00"] = 43; s.SeenFor["cs01"] = 30; // the ride down was stopped half way
                var saved = SaveData.Capture(s, board, new ScareBudget(), new[] { "cs00", "cs01" });
                foreach (var kv in s.SeenFor) saved.sceneSeconds.Add(new SeenScene { id = kv.Key, seconds = kv.Value });
                saved.skippedScenes = new List<string>(s.Skipped);
                store.Write(SaveStore.AutoSlot, saved);
                store.WriteSeen(s.SeenFor);

                // Loaded into a story that was told of what this machine has watched to the end, as the game does it: there the town begins with the first beat.
                var s2 = new StoryState(); var board2 = Board();
                foreach (var scene in store.ReadSeen()) { s2.Seen.Add(scene.id); s2.SeenFor[scene.id] = scene.seconds; }
                store.Read(SaveStore.AutoSlot, out bool backup).Apply(s2, board2, new ScareBudget());
                Assert.IsFalse(backup);
                Assert.AreEqual(new[] { "cs00", "cs01" }, s2.Seen.OrderBy(x => x, StringComparer.Ordinal).ToArray(), "both scenes are remembered as seen");
                Assert.AreEqual(30f, s2.SeenForScene("cs01"), 0.01f);
                Assert.AreEqual(43f, s2.SeenForScene("cs00"), 0.01f);
                Check.That(s2.Skipped.Contains("cs02"), "and the skip is still a skip");
                Assert.IsFalse(s2.Seen.Contains("cs02"));
                Assert.AreEqual(GateStatus.Fired, board2.StatusOf("M01"));
                Check.That(s2.Items.Contains("satchel"), "and what it gave is still in the satchel");
                Assert.AreEqual(float.MaxValue, s2.SeenForScene("cs99"), "a scene never watched has no seconds");

                var kept = store.ReadSeen();
                Assert.AreEqual(2, kept.Count);
                Assert.AreEqual(30f, kept.Single(x => x.id == "cs01").seconds, 0.01f);
                store.ForgetSeen();
                Assert.AreEqual(0, store.ReadSeen().Count);
                Assert.IsNotNull(store.Read(SaveStore.AutoSlot, out _), "forgetting the scenes leaves the saves alone");
                store.DeleteAll();
                Assert.IsNull(store.Read(SaveStore.AutoSlot, out _));
            }
            finally { if (Directory.Exists(dir)) Directory.Delete(dir, true); }
        }

        [Test]
        public void ASkippedSceneIsNeverRememberedAsWatched()
        {
            string dir = Path.Combine(Path.GetTempPath(), "np_open_" + Guid.NewGuid().ToString("N"));
            var store = new SaveStore(dir, new SystemCodec());
            try
            {
                var s = new StoryState(); var board = Board();
                foreach (string scene in Opening) { s.Skipped.Add(scene); board.SceneOver(scene, s); }
                var saved = SaveData.Capture(s, board, new ScareBudget(), new string[0]);
                saved.skippedScenes = new List<string>(s.Skipped);
                store.Write(SaveStore.AutoSlot, saved);
                var s2 = new StoryState(); var board2 = Board();
                store.Read(SaveStore.AutoSlot, out _).Apply(s2, board2, new ScareBudget());
                Assert.AreEqual(0, s2.Seen.Count);
                Assert.AreEqual(GateStatus.Fired, board2.StatusOf("M01"), "yet the story knows the opening is over");
                Assert.AreEqual(0, store.ReadSeen().Count, "nothing was written beside the saves");
                Check.That(s2.Skipped.Contains("cs01"));
            }
            finally { if (Directory.Exists(dir)) Directory.Delete(dir, true); }
        }

        // ---- a scene watched before, and the way out of any scene ----

        [Test]
        public void ASceneWatchedBeforeBeginsAgainAtItsStartAndAStrictOneWhereItWasLeft()
        {
            var open = Scene(true); // may be skipped at any time, as the opening's scenes are
            Assert.AreEqual(0f, open.StartFor(30f), "the Bible: it is skipped by the player, from its first picture");
            Assert.AreEqual(0f, open.StartFor(0f));
            Assert.AreEqual(0f, open.StartFor(float.MaxValue));

            var strict = Scene(false); // may only be skipped once it has been seen, as the Bible asks of every other scene
            Assert.AreEqual(0f, strict.StartFor(0f), "never begun: from the start");
            Assert.AreEqual(0f, strict.StartFor(40f), "watched to the end: from the start");
            Assert.AreEqual(0f, strict.StartFor(float.MaxValue), "known to have been watched, without the seconds");
            Assert.AreEqual(22.5f, strict.StartFor(20.5f), 0.001f, "stopped at 20.5 s: the sound at 22.5 was never heard");
            Assert.AreEqual(4f, strict.StartFor(0.5f), 0.001f, "stopped in the black: the first line was never read");
            Assert.AreEqual(32.5f, strict.StartFor(30f), 0.001f, "stopped at 30 s: the figure that comes at 32.5 was never seen");
            Assert.AreEqual(0f, strict.StartFor(33f), 0.001f, "after that nothing new is left, so it begins again at the start");
        }

        [Test]
        public void NothingButTheScenesIsAskedOfAnEventTheyCarryOnFrom()
        {
            var gate = new TriggerGate { ScenesOver = new[] { "cs00", "cs01" } };
            var s = new StoryState();
            Assert.AreEqual("seen:cs00", gate.Blocker(s));
            s.Skipped.Add("cs00");
            Assert.AreEqual("seen:cs01", gate.Blocker(s), "a scene skipped by the player is over as well as one watched");
            s.Seen.Add("cs01");
            Check.That(gate.IsOpen(s));
            Assert.IsFalse(s.Seen.Contains("cs00"), "and it does not count as watched");
            // An event that merely follows on from a scene must have it watched: a skip does not stand in for it.
            var strict = new TriggerGate { Watched = new[] { "cs00" }, ScenesOver = new string[0] };
            Assert.AreEqual("seen:cs00", strict.Blocker(s), "a scene that was skipped does not open an event that needs it watched");
            Assert.IsFalse(strict.OpensWhenTheyAreOver, "nor does such an event open by itself");
            s.Seen.Add("cs00");
            Check.That(strict.IsOpen(s));
            Assert.IsFalse(new TriggerGate { ScenesOver = new[] { "cs00" }, MinChapter = 2 }.OpensWhenTheyAreOver, "an event of a later chapter is not opened by a scene alone");
        }

        [Test]
        public void ASceneSaysWhetherItMayBeSkippedAndWhen()
        {
            // A whole scene: every shot has its four points, as the game needs them.
            var plan = Scene();
            Check.That(plan.Problems(true).Count == 0, "a plain scene has nothing wrong with it: " + string.Join(" | ", plan.Problems(true)));
            Assert.IsFalse(plan.SkippableFromTheStart, "a scene that may only be skipped once seen is not skippable from the start");
            Assert.IsFalse(plan.SkippableAnytime);

            plan.skipAnytime = true;
            Assert.AreEqual(1f, plan.FirstPictureAt(), 0.001f, "its black lifts a second in");
            Assert.AreEqual(1f, plan.SkipAfter, 0.001f, "a scene may be skipped from its first second");
            Check.That(plan.SkippableFromTheStart, "and from one second it may be skipped, when the picture is up (first picture at " + plan.FirstPictureAt() + ", skip after " + plan.SkipAfter + ")");
            // (The message of an assertion is only text, so the reason a list is what it is has to be part of the condition.)
            var notAllowed = plan.Problems();
            Check.That(notAllowed.Count == 1 && notAllowed[0].Contains("data tables allow it"), "it is the data table, and nothing else, that has to allow it: " + string.Join(" | ", notAllowed));

            // A scene that holds its first picture back longer, for the line in the dark, says from when it may be skipped.
            plan.blackTimes = new[] { 0f, 9f, 10.6f, 38f, 40f }; plan.blackValues = new[] { 1f, 1f, 0f, 1f, 1f };
            plan.SkipAfter = 10.6f;
            Assert.AreEqual(10.6f, plan.FirstPictureAt(), 0.001f, "there is no picture before ten and a half seconds");
            Check.That(plan.SkippableFromTheStart, "from ten seconds in it may be skipped, and the picture is there then");
            Check.That(plan.Problems(true).Count == 0, "allowed by the data, and its first picture can be seen: " + string.Join(" | ", plan.Problems(true)));
            Check.That(plan.MaySkipAt(10.6f), "it may be skipped once there is a picture");
            Check.That(plan.MaySkipAt(11f), "and after");
            Assert.IsFalse(plan.MaySkipAt(10.5f), "and not while there is none");
            Assert.IsFalse(plan.MaySkipAt(39.5f), "the black at the end is not a picture to skip");
            Check.That(plan.MaySkipAt(37.99f), "up to the moment it begins to come down");
            Assert.IsFalse(plan.MaySkipAt(0f), "nor is the black at the very start");
            Check.That(plan.MaySkipAt(20f), "in between it may be skipped all the way");
            plan.FirstAndLastPicture(out float first, out float last);
            Assert.AreEqual(10.6f, first, 0.001f, "the first picture, as a time");
            Assert.AreEqual(38f, last, 0.001f, "and the last: the moment the black at the end begins to come down");
            plan.SkipAfter = 5; // it says it may be skipped from five seconds, but there is no picture then
            Assert.IsFalse(plan.SkippableFromTheStart);
            var noPicture = plan.Problems(true);
            Check.That(noPicture.Exists(x => x.Contains("first picture")), string.Join(" | ", noPicture));

            // The Bible's rule for every other scene: skipped once it has been seen. A finger that skips whenever it likes needs the data's leave.
            // The plain scene lets the player look round in its second shot. Here is the same scene, and the player looks round in none of the shots.
            var strict = SceneWithNoLookRound();
            Check.That(strict.Problems(true).Count == 0, "a plain scene has nothing wrong with it: " + string.Join(" | ", strict.Problems(true)));
            strict.skipByHoldingAFinger = true; // a finger held still is to skip it, whenever the player likes
            var early = strict.Problems(true);
            Check.That(early.Contains("t: lets a finger skip it whenever the player likes, so it must say it may be skipped at any time"), string.Join(" | ", early));
            strict.skipAnytime = true;
            var noLook = strict.Problems(true);
            Check.That(noLook.Contains("t: says a finger held still may skip it, but has no shot where the player looks round"), string.Join(" | ", noLook));
            strict.shots[0].look = 100; strict.shots[1].look = 100; strict.shots[2].look = 100; strict.shots[3].look = 100; // and in every shot the finger is what looks round: there is no holding it still without also looking round
            var always = strict.Problems(true);
            Check.That(always.Contains("t: says a finger held still may skip it, but looks round in every shot, so a finger is always busy"), string.Join(" | ", always));
            strict.shots[3].look = 0; // now there is one shot where a finger can be held still
            Check.That(strict.Problems(true).Count == 0, "one shot to look round in, one where a finger can be held still: " + string.Join(" | ", strict.Problems(true)));
            strict.SkipAfter = 40;
            Check.That(strict.Problems(true).Contains("t: may be skipped only while it is still playing"), string.Join(" | ", strict.Problems(true)));

            // A scene with no curve of black is a picture from its first moment to its last, and can still say from when it may be skipped.
            var plain = Scene(true);
            plain.blackTimes = new float[0]; plain.blackValues = new float[0];
            plain.SkipAfter = 2f;
            plain.FirstAndLastPicture(out first, out last);
            Assert.AreEqual(0f, first, 0.001f, "no black anywhere: the first picture is at the start");
            Assert.AreEqual(plain.seconds, last, 0.001f, "and the last is at the end");
            Check.That(!plain.MaySkipAt(1.9f), "not before the moment it names");
            Check.That(plain.MaySkipAt(2f) && plain.MaySkipAt(plain.seconds - 0.01f), "and after it to the end");
            plain.blackTimes = null; plain.blackValues = null;
            Check.That(plain.MaySkipAt(5f), "and it is the same with no curve at all");
        }

        [Test]
        public void ThePressThatBeganASceneIsStillHeldAndCountsForNothing()
        {
            // The player chose a scene that was watched before, and the way out is open at once. The press that chose it is still down as the scene starts:
            // it must not skip the scene the player has just asked to see.
            var plan = Scene(true);
            var watch = new CutPlan.SkipWatch();
            watch.Begin();
            Check.That(watch.Open(plan, 1.1f, true), "open at once");
            Assert.IsFalse(watch.Feed(plan, 1.1f, true, true, false), "the press that began the scene does nothing");
            Assert.IsFalse(watch.Feed(plan, 1.2f, true, true, false), "nor does holding on");
            Assert.IsFalse(watch.Feed(plan, 1.3f, true, false, false), "let go");
            Check.That(watch.Feed(plan, 1.4f, true, true, false), "a fresh press skips it");
            // A press that came while the scene was still being built has been let go by its first frame: it counts no more than a held one.
            var quick = new CutPlan.SkipWatch();
            quick.Begin();
            Assert.IsFalse(quick.Feed(plan, 1.1f, true, false, false));
            Check.That(quick.Feed(plan, 1.2f, true, true, false));
            // A scene that may not be skipped is not skipped by any of it.
            var shut = new CutPlan.SkipWatch();
            shut.Begin();
            Assert.IsFalse(shut.Feed(plan, 1.1f, false, false, false));
            Assert.IsFalse(shut.Feed(plan, 1.2f, false, true, false));
        }

        [Test]
        public void APressSkipsOnlyOnceTheWayOutIsOpen()
        {
            var plan = Scene(true); // the way out opens at 1 s
            var watch = new CutPlan.SkipWatch();
            Assert.IsFalse(watch.Feed(plan, 0.2f, true, false, false));
            Assert.IsFalse(watch.Open(plan, 0.5f, true), "still black: nothing to skip yet");
            Assert.IsFalse(watch.Feed(plan, 0.5f, true, true, false), "a press while the picture is black does nothing");
            Assert.IsFalse(watch.Feed(plan, 0.8f, true, false, false));
            Assert.IsFalse(watch.Feed(plan, 1.0f, true, true, false), "a press that is held as the way out opens does nothing");
            Assert.IsFalse(watch.Feed(plan, 1.1f, true, true, false), "holding on does not count as a press, so nothing is skipped under the thumb of someone who was still reading");
            Assert.IsFalse(watch.Feed(plan, 1.15f, true, false, false));
            Check.That(watch.Open(plan, 1.2f, true));
            Assert.IsFalse(watch.Feed(plan, 1.4f, true, false, false));
            Check.That(watch.Feed(plan, 1.6f, true, true, false), "a fresh press, and the scene is skipped");
            Assert.IsFalse(watch.Feed(plan, 1.8f, true, true, false), "once: the press is over");

            // A finger that is drawn across the screen is looking round, not skipping.
            var look = new CutPlan.SkipWatch();
            look.Feed(plan, 2f, true, false, false);
            Assert.IsFalse(look.Feed(plan, 2.1f, true, true, true), "a finger drawn across the screen looks round");
            Assert.IsFalse(look.Feed(plan, 2.2f, true, true, true));
            Assert.IsFalse(look.Feed(plan, 2.3f, true, false, false));
            Check.That(look.Feed(plan, 2.4f, true, true, false), "a finger that is put down and held still is a tap");
        }

        [Test]
        public void ASceneThatIsOnlyBegunCanBeSkippedAtOnce()
        {
            // A scene watched half way and left begins at the first thing that was never heard out. The player has seen that much already, so its way out must be open from the first moment,
            // not again once the time it names for a first viewing has passed.
            var plan = Scene();
            float half = plan.seconds / 2f;
            float begun = plan.StartFor(half);
            Assert.GreaterOrEqual(begun, half, "it does not begin before the moment the watching stopped");
            Assert.Less(begun, plan.seconds - 5f, "nor at its very end");
            Assert.IsTrue(plan.MaySkipAt(begun + 0.1f), "its way out is open from that moment");
            plan.SkipAfter = begun + 1f; // a scene that holds its way out back longer, past where it is begun
            Assert.IsFalse(plan.MaySkipAt(begun + 0.5f), "unless it names a later moment");
            plan.SkipAfter = 1f;
            var watch = new CutPlan.SkipWatch();
            watch.Begin();
            Assert.IsTrue(watch.Open(plan, begun, true), "open at once");
            Assert.IsFalse(watch.Feed(plan, begun, true, true, false), "the press that began the scene is still held, and does nothing");
            Assert.IsFalse(watch.Feed(plan, begun + 0.1f, true, true, false), "nor does holding on");
            Assert.IsFalse(watch.Feed(plan, begun + 0.2f, true, false, false), "let go");
            Assert.IsTrue(watch.Feed(plan, begun + 0.3f, true, true, false), "a fresh press a moment later skips it");
            Assert.IsFalse(plan.MaySkipAt(plan.seconds), "and not at its very end");
            // A scene that may only be skipped once it has been watched to the end, begun half way, is still not skippable by someone who has not.
            var strict = Scene();
            Assert.IsFalse(new CutPlan.SkipWatch().Open(strict, strict.StartFor(strict.seconds / 2f) + 1f, false), "a scene not watched to the end before has no way out, begun or not");
        }

        [Test]
        public void ASceneNotSeenBeforeHasNoWayOutUntilItHasBeen()
        {
            var plan = Scene(true);
            var watch = new CutPlan.SkipWatch();
            watch.Feed(plan, 5f, false, false, false);
            Assert.IsFalse(watch.Open(plan, 5f, false), "not skippable: the player has not watched it before, and it does not allow it");
            Assert.IsFalse(watch.Feed(plan, 5.1f, false, true, false));
            Assert.IsFalse(watch.Feed(plan, 5.2f, false, false, false));
            Assert.IsFalse(watch.Feed(plan, 5.3f, false, true, false), "pressing does nothing all the way through");
            Assert.IsFalse(watch.Feed(plan, 30f, false, false, false));
            Assert.IsFalse(watch.Feed(plan, 30.1f, false, true, false));

            // A scene that may be skipped only once seen, when it has been: skippable is set, and its first picture comes a second in.
            var strict = Scene();
            var again = new CutPlan.SkipWatch();
            Assert.IsFalse(again.Open(strict, 0.5f, true), "a press while the picture is black does nothing there either");
            Assert.IsFalse(again.Feed(strict, 0.5f, true, true, false));
            Assert.IsFalse(again.Feed(strict, 1.0f, true, true, false), "held across the moment the picture comes up");
            Assert.IsFalse(again.Feed(strict, 1.2f, true, false, false));
            Check.That(again.Feed(strict, 1.4f, true, true, false));
        }

        [Test]
        public void TheWayOutIsWrittenForTheDeviceItIsPlayedOn()
        {
            Assert.AreEqual("", CutPlan.SkipHintKey(false, false, false, false), "nothing while there is no way out");
            Assert.AreEqual("", CutPlan.SkipHintKey(false, true, false, true));
            Assert.AreEqual("cut_skip_key", CutPlan.SkipHintKey(true, false, false, false), "a keyboard is told to press a key");
            Assert.AreEqual("cut_skip_key", CutPlan.SkipHintKey(true, false, true, false), "even where the player looks round: a key still skips");
            Assert.AreEqual("cut_skip_tap", CutPlan.SkipHintKey(true, true, false, true), "a phone is told to tap");
            Assert.AreEqual("cut_skip_tap", CutPlan.SkipHintKey(true, true, true, true), "unless the data lets a finger skip even where the player looks round");
            Assert.AreEqual("cut_skip_look_touch", CutPlan.SkipHintKey(true, true, true, false), "where a finger only looks round, a phone is told that instead");
            Assert.AreEqual("cut_skip_tap", CutPlan.SkipHintKey(true, true, false, false));
        }

        /// <summary>Writes the two lists a scene's memory is kept in, in plain text.</summary>
        sealed class SystemCodec : ISaveCodec
        {
            public string Encode(SaveData d) => string.Join(";", d.seenScenes) + "#" + string.Join(";", d.skippedScenes) + "#" + string.Join(";", d.sceneSeconds.Select(x => x.id + "=" + x.seconds.ToString(System.Globalization.CultureInfo.InvariantCulture)));
            public SaveData Decode(string t)
            {
                var p = t.Split('#');
                var d = new SaveData();
                foreach (var x in p[0].Split(';')) if (x.Length > 0) d.seenScenes.Add(x);
                if (p.Length > 1) foreach (var x in p[1].Split(';')) if (x.Length > 0) d.skippedScenes.Add(x);
                if (p.Length > 2) foreach (var x in p[2].Split(';')) { var kv = x.Split('='); if (kv.Length == 2) d.sceneSeconds.Add(new SeenScene { id = kv[0], seconds = float.Parse(kv[1], System.Globalization.CultureInfo.InvariantCulture) }); }
                return d;
            }
        }
    }

    /// <summary>Every condition a test checks. When one does not hold, the failure says which line it was, so that a test with a dozen of them tells where it stopped.</summary>
    static class Check
    {
        public static void That(bool ok, string why = "", [System.Runtime.CompilerServices.CallerLineNumber] int line = 0) { Assert.IsTrue(ok, "line " + line + ": " + why); }
    }
}

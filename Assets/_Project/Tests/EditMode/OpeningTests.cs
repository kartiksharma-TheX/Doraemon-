using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    /// <summary>
    /// How a new game reaches the town, under the owner's cutscene law of 25 December: in a cutscene the player watches and has no control; the first time there is no way out,
    /// only a pause; once a scene has been watched to the end on this machine it may be left; the autosave goes only at the end of a cutscene.
    /// Current-run Seen history and earlier DeviceSeen memory are separate; only the explicit legacy-save migration uses device memory as opening progress.
    /// </summary>
    public class OpeningTests
    {
        static readonly string[] Opening = { "cs00", "cs01" };

        // Each test begins with the tables as they are on disk, whatever the test before did to them. The game never reads them again like this.
        // Device memory grants skip permission; it is not current-run progress. A story that is told nothing has nothing watched.

        static StoryEvent[] OpeningEvents() { GameData.Reload(); return StoryCatalogue.OpeningEvents; }

        static GateBoard Board() { GameData.Reload(); return new GateBoard(StoryCatalogue.All); }

        static IEnumerable<StoryEvent> Tied() => OpeningEvents();

        /// <summary>A whole scene as the game needs it: four shots with their four points, one in which the player looks round, a line, a sound, a figure, black at both ends,
        /// and the words of its corner named.</summary>
        static CutPlan PlainScene() => new CutPlan
        {
            id = "t", seconds = 40, skip = "onceWatched",
            skipHint = "h", skipKey = "k", skipTap = "t", pauseHint = "p", paused = "q",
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
        public static Func<CutPlan> FreshScene;

        static CutPlan Scene() => (FreshScene ?? PlainScene)();

        static CutShot Shot(int shot, float start, float end, float look)
            => new CutShot { shot = shot, start = start, end = end, look = look, from = Points(0, 1, -1), to = Points(0, 1, 0), lookFrom = Points(0, 1, 2), lookTo = Points(0, 1, 2) };

        static float[] Points(float x, float y, float z) => new[] { x, y, z };

        /// <summary>A current-run watched history, used when a test writes the device's memory file.</summary>
        static StoryState ToldOfWhatWasWatched() { var s = new StoryState(); s.Seen.UnionWith(Opening); foreach (var scene in Opening) s.SeenFor[scene] = 43; return s; }

        /// <summary>An earlier device viewing, not progress in the current run.</summary>
        static void RememberOnDevice(StoryState s) { s.DeviceSeen.UnionWith(Opening); }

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
            if (machineHasWatched) RememberOnDevice(s);
            Store.Restore(save, s, board, new ScareBudget(), news);
            return s;
        }

        /// <summary>Current-run watched progress, used by the gate tests rather than the device-memory tests.</summary>
        static void Watch(StoryState s) { s.Seen.UnionWith(Opening); foreach (var scene in Opening) s.SeenFor[scene] = 43; }

        /// <summary>The scene files of the opening, as the game plays them. Empty where there are no files to read, as inside the engine, which has its own way in.</summary>
        static CutPlan[] Plans()
        {
            if (GameData.SourceFolder == null) return new CutPlan[0];
            var all = CutPlan.ReadEveryFileIn(Path.Combine(GameData.SourceFolder, "..", "Cutscenes"));
            var plans = all.Where(p => Opening.Contains(p.id)).ToArray();
            Assert.AreEqual(Opening, plans.Select(p => p.id).ToArray(), "the scene files of the opening");
            return plans;
        }

        /// <summary>How many [Test] methods this file holds.</summary>
        static int HowManyTests { get { int n = 0; foreach (var m in typeof(OpeningTests).GetMethods()) foreach (var a in m.GetCustomAttributes(typeof(TestAttribute), true)) n++; return n; } }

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
            // The first beat arrives by the car: when the ride down is over, watched to the end or left after a first viewing, it fires by itself, wherever the player is.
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

        // ---- the gates: what the end of a scene does, and what a save says of it ----

        [Test]
        public void ANewGameHasNoWayOutOfItsOpening()
        {
            var s = new StoryState();
            var board = Board();
            var tied = Tied().ToArray();
            Check.That(tied.Length > 0, "something is tied to the opening");
            foreach (var e in tied) Assert.AreEqual(GateStatus.Untouched, board.StatusOf(e.Id), e.Id);
            Assert.IsFalse(StoryCatalogue.MayStartAgain(board, s), "nothing has happened yet, so there is nothing to start again");
            Assert.IsFalse(StoryCatalogue.MayStartAgain(null, s), "no board");
            Assert.IsFalse(StoryCatalogue.MayStartAgain(board, null), "no story");
            Assert.IsFalse(StoryCatalogue.MayStartAgain(new GateBoard(new[] { new StoryEvent { Id = "late", Gate = new TriggerGate { Flags = new[] { "letter_1" }, ScenesOver = new[] { "cs01" } } } }), s),
                "an event that asks for more than its scene is not waited for");

            // Standing where the first beat is marked does nothing while its scene is not over.
            board.Arrive("M01", s);
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"), "nor is it marked as reached by standing at its place");
            foreach (var scene in tied[0].Gate.ScenesOver)
            {
                Assert.AreEqual("seen:" + scene, tied[0].Gate.Blocker(s), "until " + scene + " is over");
                s.Seen.Add(scene); // in the order they are watched
            }
            s.Seen.Clear();
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"), "and nothing has fired");

            foreach (bool skipped in new[] { false, true }) // once the scenes are over, nothing else is asked of the first beat
            {
                var over = new StoryState();
                if (skipped) over.Skipped.UnionWith(Opening); else over.Seen.UnionWith(Opening);
                foreach (var e in tied) Check.That(e.Gate.IsOpen(over), e.Id + " asks for nothing besides the scenes");
            }

            // Once the opening is over there is nothing to begin again: its own event has fired.
            var first = new StoryState(); var mine = Board();
            foreach (string scene in Opening) first.Skipped.Add(scene);
            Assert.AreEqual(1, mine.SceneOver(Opening[Opening.Length - 1], first), "the last scene fires the first beat");
            Assert.AreEqual(GateStatus.Fired, mine.StatusOf("M01"), "the opening's event has fired");
            Check.That(!StoryCatalogue.MayStartAgain(mine, first), "and the story has begun, so there is no starting again");
            Assert.IsFalse(mine.Arrive("M01", first), "nor does arriving fire it again");
            Assert.AreEqual(0, mine.SceneOver(Opening[Opening.Length - 1], first), "nor does a scene");
        }

        [Test]
        public void ThePlayerMayBeginAgainOnlyBeforeAnythingHasHappened()
        {
            // The story was told of both scenes, and nothing has fired: the player has watched the opening and stands in its first moments.
            var s = new StoryState(); Watch(s); var board = Board();
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"));
            Check.That(StoryCatalogue.MayStartAgain(board, s), "watched, and the first beat not yet fired: it may be begun again");
            Assert.IsFalse(board.Arrive("M01", s), "standing where it is marked does not fire it");
            Check.That(StoryCatalogue.MayStartAgain(board, s), "and still it may");

            // One scene short of the two: the player is still in the opening, and has no use for it.
            var half = new StoryState(); half.Seen.Add("cs00");
            Assert.IsFalse(StoryCatalogue.MayStartAgain(Board(), half), "the ride down is not over");

            // The first beat has fired: the story has begun, and nothing of it may be undone by starting again.
            Assert.AreEqual(1, board.CutsceneOver("cs01", s), "the end of the ride down fires the first beat");
            Check.That(!StoryCatalogue.MayStartAgain(board, s), "the story has begun: no starting again");

            // A save of a later chapter, in the town: the machine has watched the opening, as it has every time a save of the town is loaded.
            var far = new StoryState { Chapter = 2 }; var later = Board();
            far.Seen.UnionWith(Opening);
            var news = new List<StoryEvent>();
            new SaveData { chapter = 2, seenScenes = new List<string>(Opening), items = new List<string> { "satchel", "lamp" } }.Apply(far, later, new ScareBudget(), news);
            Check.That(!StoryCatalogue.MayStartAgain(later, far), "nor in a later chapter, after a save");
            Assert.AreEqual(GateStatus.Fired, later.StatusOf("M01"));

            // The first beat happened, and the opening's own event has somehow not fired: a later beat has fired, so the story has begun all the same.
            var later2 = new StoryState(); Watch(later2); var board2 = Board();
            board2.Restore(new[] { "M02" }, new string[0], later2);
            Assert.AreEqual(GateStatus.Fired, board2.StatusOf("M02"));
            Check.That(!StoryCatalogue.MayStartAgain(board2, later2), "a beat after the first has fired, so the story has begun");
        }

        [Test]
        public void TheEndOfACutsceneCarriesTheStoryOnWhetherItWasWatchedOrSkipped()
        {
            // The rules on events made for the purpose, so that each can go wrong one at a time.
            string[] both = { "cs00", "cs01" };
            var first = new StoryEvent { Id = "A1", Gate = new TriggerGate { ScenesOver = both, Watched = new string[0], Flags = new string[0] } };   // opens when both are over
            var after = new StoryEvent { Id = "A2", Gate = new TriggerGate { ScenesOver = new[] { "cs01" }, Flags = new[] { "letter_1" } } };      // asks for something else as well
            var other = new StoryEvent { Id = "A3", Gate = new TriggerGate { ScenesOver = new[] { "cs00" } } };                                 // the first scene is enough for it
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
            Assert.IsFalse(s.Seen.Contains("cs00"), "the scene does not count as watched: it was left by the way out");
            Check.That(s.Skipped.Contains("cs00"), "but it is marked as skipped");

            s.Skipped.Add("cs01");
            Assert.AreEqual(1, board.SceneOver("cs01", s), "a scene that was skipped carries the story on just the same");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("A1"));
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("A2"), "an event whose other condition is not met waits");
            Assert.IsFalse(board.Arrive("A2", s));
            Assert.IsFalse(board.Arrive("A1", s), "and a scene's event does not fire a second time by being arrived at");
            Assert.AreEqual(2, fired);
            Assert.AreEqual(0, board.SceneOver("cs01", s), "a scene does not carry the story on twice");

            // And the game's own first beat, as the game plays it: a scene ends, and the beat fires there and then, watched or skipped.
            foreach (bool watched in new[] { false, true })
            {
                GameData.Reload();
                var mine = new StoryState(); var real = new GateBoard(StoryCatalogue.All);
                int count = 0;
                real.Fired += e => count++;
                if (watched) mine.Seen.Add("cs00"); else mine.Skipped.Add("cs00");
                Assert.AreEqual(0, real.CutsceneOver("cs00", mine), "the night before opens nothing by itself");
                Assert.AreEqual(GateStatus.Untouched, real.StatusOf("M01"));
                if (watched) mine.Seen.Add("cs01"); else mine.Skipped.Add("cs01");
                Assert.AreEqual(1, real.CutsceneOver("cs01", mine), "the ride down opens the first beat");
                Assert.AreEqual(1, count, "the night before opens nothing; the ride down opens one beat");
                Assert.AreEqual(1, StoryCatalogue.OpeningEvents.Length, "the first beat is the only one that waits for the opening's scenes in the tables as they are");
                Assert.AreEqual(GateStatus.Fired, real.StatusOf("M01"));
                Check.That(mine.Flags.Contains(StoryCatalogue.OpeningFlag));
                Check.That(mine.Items.Contains("satchel"));
                Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(real));
                Assert.AreEqual(0, real.Refresh(mine), "and once");
                Assert.AreEqual(0, real.CatchUp(mine), "nor does a save's catch-up fire it again");
                if (watched) Assert.AreEqual(0, mine.Skipped.Count, "a scene watched to the end is not marked as skipped");
                else Assert.AreEqual(2, mine.Skipped.Count);
            }
        }

        [Test]
        public void AnEventThatCarriesOnFromASceneHasFiredOnceTheSceneIsOverHoweverItStandsOtherwise()
        {
            // An event whose own gate asks for something besides its scene still fires when the scene ends: the scene is its trigger, and the gate is not asked again.
            GameData.Reload();
            var mine = new StoryState(); var board = Board();
            Assert.AreEqual("M01", CutscenePlaces.EventOf("cs01").Id, "the ride down carries on from the first beat");
            Assert.IsNull(CutscenePlaces.EventOf("cs00"), "the night before carries on from nothing: it comes first");
            Assert.IsFalse(CutscenePlaces.SavesWhenOver("cs00"), "the game does not save after the night before");
            Assert.IsTrue(CutscenePlaces.SavesWhenOver("cs01"), "it saves once the ride down is over");

            // The story is in a later chapter already: the first beat's own gate would say "past it", and it fires all the same.
            mine.Chapter = 3;
            Assert.IsFalse(StoryCatalogue.EventOf("cs01").Gate.IsOpen(mine), "its own gate is not open");
            Assert.AreEqual(1, board.CutsceneOver("cs01", mine), "and still the end of the scene fires it");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"));
            Check.That(mine.Skipped.Contains("cs01"), "it was not watched to the end, so it counts as skipped, not as watched");
            Assert.IsFalse(mine.Seen.Contains("cs01"));

            // A scene nobody has heard of fires nothing and breaks nothing.
            Assert.AreEqual(0, board.CutsceneOver("cs99", mine));
            Assert.AreEqual(0, board.CutsceneOver(null, mine));
            Assert.AreEqual(0, board.CutsceneOver("", mine));
            Assert.AreEqual(0, board.CutsceneOver("cs99", null));
        }

        /// <summary>Left by the way out, after a first viewing, is not watched: the story goes on, and the machine remembers nothing of it.</summary>
        void AnOpeningLeftByTheWayOutCountsAsOverButIsNotRemembered()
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
            Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(board));
        }
        

        [Test]
        public void WatchingTheOpeningCarriesTheStoryOn()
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
            Assert.AreEqual(0, s.Skipped.Count, "watched to the end, not left by the way out");
            Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(board));
        }

        [Test]
        public void TheAutosaveOfTheGameIsWhereTheStoryTableSaysACutsceneEndsAndNowhereElse()
        {
            // The owner's law: the autosave goes only at the end of a cutscene. The story table says which cutscene; the game asks it, and saves nowhere else.
            GameData.Reload();
            foreach (var scene in Opening)
            {
                var own = CutscenePlaces.EventOf(scene);
                if (!CutscenePlaces.SavesWhenOver(scene)) continue;
                Check.That(own != null && own.AutosaveAfter, scene + ": the story table says both that it carries on from " + (own == null ? "nothing" : own.Id) + " and that the game saves after it");
            }
            int saves = 0;
            foreach (var e in StoryCatalogue.Main)
            {
                if (!e.AutosaveAfter) continue;
                saves++;
                Check.That(!string.IsNullOrEmpty(e.Scene), e.Id + " says the game saves after it, and names no cutscene: the autosave goes only at the end of a cutscene");
                Assert.IsTrue(CutscenePlaces.SavesWhenOver(e.Scene), e.Id + ": and the game knows to save once " + e.Scene + " is over");
            }
            Assert.IsTrue(saves > 0, "the opening and any later cutscene-end saves remain data-driven");
            Assert.IsTrue(StoryCatalogue.Main[0].AutosaveAfter, "and the first beat keeps its opening autosave");

            if (GameData.SourceFolder == null) return;
            string game = File.ReadAllText(Path.Combine(GameData.SourceFolder, "..", "..", "Scripts", "Game", "GameRoot.cs"));
            int calls = 0, ends = 0;
            foreach (var line in game.Split('\n'))
            {
                if (!line.Contains("Save(SaveStore.AutoSlot)")) continue;
                calls++;
                if (line.Contains("after a cutscene")) ends++;
            }
            Assert.IsTrue(calls > 0 && calls == ends, (calls - ends) + " places in the game save without being the end of a cutscene");
            Assert.AreEqual(0, System.Text.RegularExpressions.Regex.Matches(game, @"Save\(SaveStore\.AutoSlot[^)]").Count, "a place in the game saves without being the end of a cutscene");
        }

        [Test]
        public void WhatWasWatchedToTheEndIsRememberedForTheNextTimeOnThisMachine()
        {
            // The game writes it down when a scene is watched to the end, and nowhere else. A skipped scene is never written.
            Store.RememberWatched("cs00", 43);
            Store.RememberWatched("cs01", 90);
            Check.That(Store.HasSeen, "the memory has a file once something has been written in it");
            var again = new SaveStore(savesDir, new SystemCodec()); // the next start of the game
            var kept = again.ReadSeen();
            Assert.AreEqual(2, kept.Count, "the next start of the game knows both scenes");
            Assert.AreEqual(43f, kept.Single(x => x.id == "cs00").seconds, 0.01f);
            Assert.AreEqual(90f, kept.Single(x => x.id == "cs01").seconds, 0.01f);

            again.RememberWatched("cs01", 20); // watched again, and less of it this time: what was remembered whole stays
            again.RememberWatched("cs01", 90); // watched whole again: the longer time is kept
            again.RememberWatched("", 5);
            var merged = again.ReadSeen();
            Assert.AreEqual(2, merged.Count, "a scene remembered again is not there twice");
            Assert.AreEqual(90f, merged.Single(x => x.id == "cs01").seconds, 0.01f);
            Assert.AreEqual(43f, merged.Single(x => x.id == "cs00").seconds, 0.01f, "and nothing else in the file is lost by it");

            again.ForgetSeen();
            Assert.IsFalse(again.HasSeen, "forgotten");
            Assert.AreEqual(0, again.ReadSeen().Count);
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
        public void ASaveFromBeforeTheOpeningWasWrittenStillLoads()
        {
            GameData.Reload(); // the tables as they are on disk: what an earlier test's saves made happen is forgotten with them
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
            Check.That(!StoryCatalogue.MayStartAgain(board, s), "the story has begun in it, so there is no starting again");

            // Saved before the first beat, by the first version of the game: the machine has watched nothing either.
            var news2 = new List<StoryEvent>();
            var s2 = Loaded(new SaveData(), out GateBoard board2, news2);
            Assert.AreEqual(GateStatus.Untouched, board2.StatusOf("M01"), "a save in which nothing was watched does not know the first beat");
            Assert.AreEqual(0, s2.Seen.Count, "nothing has been watched");
            Assert.IsEmpty(news2, "and nothing opens: the town begins with nothing yet");
            Assert.IsEmpty(board2.OpenedByTheSave, "and nothing is news");
            Check.That(StoryCatalogue.MayStartAgain(board2, s2), "in it the opening is still ahead of the player");

            // A save made in the town was made after the opening's scenes. The scenes are not listed in it, and neither is the first beat, because the town begins with it.
            var inTown = new SaveData { chapter = 1, seenScenes = new List<string> { "cs00", "cs01" }, items = new List<string> { "satchel" }, flags = new List<string> { "opening_done" } };
            var newsTown = new List<StoryEvent>();
            var sTown = Loaded(inTown, out GateBoard boardTown, newsTown, machineHasWatched: true);
            Assert.AreEqual(GateStatus.Fired, boardTown.StatusOf("M01"), "so the first beat is known to have happened");
            Check.That(sTown.Seen.Contains("cs01") && !sTown.Skipped.Contains("cs01"), "a save made in the town was made after the opening's scenes");
            Assert.IsEmpty(boardTown.OpenedByTheSave, "and it is no news: it is what the town begins with");
            Assert.IsEmpty(newsTown, "so there is no card for it either");
            Check.That(sTown.Items.Contains("satchel"), "and what it gave was given, as the first game gave it");
            Check.That(!StoryCatalogue.MayStartAgain(boardTown, sTown), "in the town the opening is behind the player");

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
            Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(boardEarlier), "and asks what the first beat asks");

            // A save of a new game in which the satchel is listed, but not the scenes, on a machine that has watched nothing: the opening was never watched, so the first beat has not happened.
            var noScenes = new SaveData { chapter = 1, items = new List<string> { "satchel" } };
            var newsNone = new List<StoryEvent>();
            var sNone = Loaded(noScenes, out GateBoard boardNone, newsNone);
            Assert.AreEqual(GateStatus.Untouched, boardNone.StatusOf("M01"), "with the scenes not over the first beat has not happened");
            Check.That(sNone.Items.Contains("satchel"), "what the save held is held still");
            Assert.IsFalse(sNone.Flags.Contains(StoryCatalogue.OpeningFlag), "but its flag is not added: it did not happen");
            Assert.IsEmpty(newsNone);
            Assert.IsEmpty(boardNone.OpenedByTheSave);
            Check.That(StoryCatalogue.MayStartAgain(boardNone, sNone), "and the opening is still ahead of the player");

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

            // A legacy save with no scene lists migrates the device's opening memory,
            // while stale seconds from the reused run are cleared rather than invented.
            var kept = ToldOfWhatWasWatched(); RememberOnDevice(kept); kept.SeenFor["cs01"] = 30;
            new SaveData().Apply(kept, Board(), new ScareBudget());
            Check.That(kept.Seen.Count == 2 && kept.SeenForScene("cs01") == float.MaxValue,
                "legacy opening memory is migrated without retaining stale run seconds");
        }

        [Test]
        public void AStoryThatIsToldOfTheScenesWatchedBeginsInTheTownAndOneThatIsNotDoesNot()
        {
            // The town begins with the first beat. A legacy save made there does not list
            // the scenes, so the device's earlier opening viewing supplies the migration.
            var s = new StoryState(); RememberOnDevice(s); var board = Board(); var news = new List<StoryEvent>();
            int told = 0; board.Fired += e => told++;
            var town = new SaveData { chapter = 1, items = new List<string> { "satchel" } };
            Store.Restore(town, s, board, new ScareBudget(), news);
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"), "the opening is over, so the first beat has happened");
            Check.That(s.Items.Contains("satchel") && s.Flags.Contains(StoryCatalogue.OpeningFlag), "with all it gives");
            Assert.AreEqual(0, told, "no firing is announced: it is no news");
            Assert.IsEmpty(news, "and nothing is left to show as news");
            Assert.IsEmpty(board.OpenedByTheSave, "nor is it news in the board");
            Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(board), "and the game asks what the first beat asks");

            // The same save, into a story that was told of nothing, as when nothing was ever watched on this machine.
            var empty = new StoryState(); var board2 = Board(); var news2 = new List<StoryEvent>();
            Store.Restore(town, empty, board2, new ScareBudget(), news2);
            Assert.AreEqual(GateStatus.Untouched, board2.StatusOf("M01"), "a save by itself does not know the first beat: whoever loads it must say which scenes are over");
            Assert.AreEqual(0, empty.Seen.Count, "nothing has been watched");
            Assert.IsEmpty(news2);
            Check.That(empty.Items.Contains("satchel"), "what the save held is held still");
            Assert.IsFalse(empty.Flags.Contains(StoryCatalogue.OpeningFlag), "but its flag is not added: it did not happen");
            Check.That(StoryCatalogue.MayStartAgain(board2, empty), "and the opening is still ahead of the player");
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
            Assert.AreEqual("Run to the Wish Door", StoryCatalogue.Objective(board));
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

                // The game keeps earlier viewings as device-only memory. The save's
                // own scene lists remain authoritative when they are present.
                var s2 = new StoryState(); var board2 = Board();
                foreach (var scene in store.ReadSeen()) s2.DeviceSeen.Add(scene.id);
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

        // ---- the rest of what a save says of the opening ----

        [Test]
        public void TheRewrittenTestsAreAllThere() => Assert.AreEqual(29, HowManyTests, "a test of the opening was lost in the rewrite");

        // ---- a cutscene: the player watches, and has no control ----

        [Test]
        public void EverySceneOfTheOpeningIsAWholeSceneWithNothingWrong()
        {
            foreach (var plan in Plans())
            {
                var bad = plan.Problems();
                Check.That(bad.Count == 0, plan.id + ": " + string.Join(" | ", bad));
            }
        }

        [Test]
        public void TheFirstTimeASceneCanOnlyBePaused()
        {
            foreach (var plan in Plans())
            {
                Check.That(plan.skip == "none" || plan.skip == "onceWatched", plan.id + " names no way out the law knows: '" + plan.skip + "'");
                Check.That(!plan.SkippableOnceWatched || plan.skip == "onceWatched");
                // The first time there is no way out, whatever is pressed: not a key, not a tap, not a finger being drawn to look round.
                for (int frame = 0; frame < 3; frame++)
                    foreach (bool looking in new[] { false, true })
                        Assert.IsFalse(CutPlan.LeavesNow(false, true, looking), plan.id + ": the first viewing has a way out in it");
                Assert.IsFalse(CutPlan.LeavesNow(false, false, false), "nor does nothing pressed leave it");
                // The same press, once the scene was watched to the end before, is the way out. A finger being drawn is looking round, and stays in.
                Assert.IsTrue(CutPlan.LeavesNow(true, true, false), "once watched, a fresh press leaves it");
                Assert.IsFalse(CutPlan.LeavesNow(true, true, true), "a finger drawn across the screen looks round, it does not leave");
                Assert.IsFalse(CutPlan.LeavesNow(true, false, false), "and a press that is not fresh leaves nothing");

                // The one thing the player may do the first time is hold it still.
                Assert.IsTrue(CutPlan.PausedThisFrame(true, false), "the pause key pauses it");
                Assert.IsTrue(CutPlan.PausedThisFrame(false, true), "and so does a finger held still");
                Assert.IsFalse(CutPlan.PausedThisFrame(false, false), "and nothing else does");

                // What is written small in the corner the first time says how to pause, and nothing of a way out.
                foreach (bool touch in new[] { false, true })
                {
                    Assert.AreEqual(plan.pauseHint, plan.CornerText(false, touch, false), plan.id + ": the first viewing is told how to pause, and nothing else");
                    Assert.AreEqual(plan.paused, plan.CornerText(false, touch, true), plan.id + ": while paused it says so");
                    Assert.AreEqual(plan.paused, plan.CornerText(true, touch, true), plan.id + ": and so it does on a second viewing");
                    string second = plan.CornerText(true, touch, false);
                    if (plan.SkippableOnceWatched)
                    {
                        Check.That(second.Contains(plan.skipHint), plan.id + ": once watched, it says it may be skipped");
                        Check.That(second.Contains(touch ? plan.skipTap : plan.skipKey), plan.id + ": and how, for " + (touch ? "a finger" : "a key"));
                    }
                    else Assert.AreEqual(plan.pauseHint, second, plan.id + ": a scene with no way out at all says how to pause every time");
                }
            }
        }

        [Test]
        public void ThePressThatBeganASceneCountsForNothingInIt()
        {
            // The button that began the game, and whatever else is pressed as the scene comes up, is still down in its first half second.
            foreach (var plan in Plans())
            {
                Assert.IsFalse(CutPlan.PressCounts(0f), plan.id);
                Assert.IsFalse(CutPlan.PressCounts(CutPlan.PressThatBeginsCountsFor - 0.01f), plan.id + ": a press in the first half second is the one that began it");
                Assert.IsTrue(CutPlan.PressCounts(CutPlan.PressThatBeginsCountsFor), plan.id + ": from half a second in, a press is the player's own");
                Assert.IsTrue(CutPlan.PressCounts(plan.seconds / 2f), plan.id);
            }
            Assert.IsFalse(CutPlan.PressCounts(-1f), "a scene not begun has no press in it");
            Check.That(CutPlan.PressThatBeginsCountsFor >= 0.25f && CutPlan.PressThatBeginsCountsFor <= 1f, "the press that began a scene is given a quarter of a second to a second to be let go");
        }

        [Test]
        public void AHeldSceneStandsWhereItWas()
        {
            var watch = new CutPlan.PauseWatch();
            Assert.IsFalse(watch.Held);
            Assert.AreEqual(new CutPlan.Standing(3f, 12f).Seconds, watch.Feed(3f, 12f).Seconds, 0.001f, "playing: it stands where it is");
            Assert.AreEqual(12f, watch.Now.Turn, 0.001f);
            watch.Held = true; // paused: the time goes on outside, and the scene stays
            var held = watch.Feed(4f, 20f);
            Assert.AreEqual(3f, held.Seconds, 0.001f, "held, it is the same moment as before");
            Assert.AreEqual(12f, held.Turn, 0.001f, "and the head is where it was");
            Assert.AreEqual(3f, watch.Feed(9f, 40f).Seconds, 0.001f, "however long it is held");
            watch.Held = false;
            var on = watch.Feed(4.1f, 13f);
            Assert.AreEqual(4.1f, on.Seconds, 0.001f, "let go, it goes on from where the game's own time is");
            Assert.AreEqual(13f, on.Turn, 0.001f);
            Assert.AreEqual(4.1f, watch.Now.Seconds, 0.001f);
        }

        [Test]
        public void TheWordsOfACutsceneAreInTheTablesAndSayWhatTheyAreFor()
        {
            foreach (var plan in Plans())
            {
                var pause = GameData.FindLine(plan.pauseHint);
                Check.That(!string.IsNullOrEmpty(pause), plan.id + ": the words that say how to pause are in the Names table");
                Check.That(pause.Contains("{pause}"), plan.id + ": they name the pause button of the device the game is played on");
                Check.That(!string.IsNullOrEmpty(GameData.FindLine(plan.paused)), plan.id + ": the words that say it is paused are in the Names table");
                Check.That(!plan.paused.Contains("Escape"), plan.id + ": the words that say it is paused do not name one device's key");
                if (plan.SkippableOnceWatched)
                    foreach (var key in new[] { plan.skipHint, plan.skipKey, plan.skipTap })
                        Check.That(!string.IsNullOrEmpty(GameData.FindLine(key)), plan.id + ": " + key + " is in the Names table");
                // Subtitles are always on: every line a scene shows has its words in the tables.
                Check.That(plan.captions.Length > 0, plan.id + " says something");
                foreach (var c in plan.captions) Check.That(!string.IsNullOrEmpty(GameData.FindLine(c.line)), plan.id + ": subtitle " + c.line + " has its words in the tables");
            }
            Check.That(!string.IsNullOrEmpty(GameData.FindLine("start_again")) && !string.IsNullOrEmpty(GameData.FindLine("start_again_ask")), "the pause menu can say Start again, and ask first");
        }

        [Test]
        public void TheLetterboxOfACutsceneIsTwoPointThreeNineToOne()
        {
            Assert.AreEqual(2.39f, CutPlan.LetterboxAspect, 0.0001f);
            Assert.AreEqual(138f, CutPlan.BarHeight(1920, 1080), 1f, "a full HD screen: a bar above and a bar below");
            Assert.AreEqual(92f, CutPlan.BarHeight(1280, 720), 1f, "a small screen: the same picture, smaller bars");
            Assert.AreEqual(146f, CutPlan.BarHeight(1920, 1080) + 8f, 1f);
            Assert.AreEqual(0f, CutPlan.BarHeight(1000, 400), "a screen wider than the film has no bars");
            Assert.AreEqual(0f, CutPlan.BarHeight(0, 0));
            foreach (var plan in Plans())
            {
                // The film's own picture lies between the bars: no taller than 2.39 to 1 of the width of the screen.
                float height = 1920 / CutPlan.LetterboxAspect;
                Assert.LessOrEqual(height + 2 * CutPlan.BarHeight(1920, 1080), 1080.5f, plan.id);
                Assert.AreEqual(1080f, height + 2 * CutPlan.BarHeight(1920, 1080), 0.01f, "and the bars are what is left over");
            }
        }

        [Test]
        public void EverySceneIsShotInManyShotsAndIsBlackAtBothEnds()
        {
            foreach (var plan in Plans())
            {
                Check.That(plan.shots.Length >= 5, plan.id + " has only " + plan.shots.Length + " shots: a cutscene is filmed in many shots, never from one angle");
                Assert.AreEqual(1f, plan.Black(0f), 0.001f, plan.id + " begins on black");
                Assert.AreEqual(1f, plan.Black(plan.seconds), 0.001f, plan.id + " ends on black");
                Assert.AreEqual(1f, plan.Black(plan.seconds + 5f), 0.001f, plan.id + ": and stays black after its end");
                Assert.AreEqual(0f, plan.Black(plan.seconds / 2f), 0.01f, plan.id + ": in the middle there is a picture");
                Assert.AreEqual(0f, plan.shots[0].start, 0.001f, plan.id + ": the scene begins with its first shot, never in the middle of it");
                Assert.AreEqual(0, plan.Problems().Count, string.Join(" | ", plan.Problems()));
            }
        }

        [Test]
        public void ASceneSaysWhetherItMayBeSkippedAndWhen()
        {
            // A whole scene: every shot has its four points, as the game needs them.
            var plan = Scene();
            Check.That(plan.Problems().Count == 0, "a plain scene has nothing wrong with it: " + string.Join(" | ", plan.Problems()));
            Assert.IsTrue(plan.SkippableOnceWatched, "a scene says it may be left once it was watched to the end");
            Assert.AreEqual("onceWatched", plan.skip);

            // The first time, the words that say how to pause are not optional, and neither are those that say it is paused.
            plan.pauseHint = "";
            Check.That(plan.Problems().Exists(x => x.Contains("can only be paused")), string.Join(" | ", plan.Problems()));
            plan.pauseHint = "p";
            plan.paused = "";
            Check.That(plan.Problems().Exists(x => x.Contains("can only be paused")), string.Join(" | ", plan.Problems()));
            plan.paused = "q";
            Assert.AreEqual(0, plan.Problems().Count);

            // Nor are the words of the way out, for a key and for a finger.
            plan.skipTap = "";
            Check.That(plan.Problems().Exists(x => x.Contains("for a key and for a finger")), string.Join(" | ", plan.Problems()));
            plan.skipTap = "t";
            plan.skipKey = "";
            Check.That(plan.Problems().Exists(x => x.Contains("for a key and for finger") || x.Contains("for a key and for a finger")), string.Join(" | ", plan.Problems()));
            plan.skipKey = "k";
            Assert.AreEqual(0, plan.Problems().Count);

            // There is no way out whenever the player likes: that is not a way out the law knows.
            plan.skip = "anytime";
            Check.That(plan.Problems().Exists(x => x.Contains("not 'anytime'")), string.Join(" | ", plan.Problems()));
            Assert.IsFalse(plan.SkippableOnceWatched, "nor does it count as one");
            plan.skip = "";
            Check.That(plan.Problems().Exists(x => x.Contains("not ''")), string.Join(" | ", plan.Problems()));

            // A scene with no way out at all is allowed. It needs no words for one, and its corner says how to pause on every viewing.
            plan.skip = "none"; plan.skipHint = ""; plan.skipKey = ""; plan.skipTap = "";
            Assert.AreEqual(0, plan.Problems().Count, string.Join(" | ", plan.Problems()));
            Assert.IsFalse(plan.SkippableOnceWatched);
            Assert.AreEqual("p", plan.CornerText(true, true, false));

            // Subtitles are always on: a scene with nothing said in it is not whole.
            plan = Scene();
            plan.captions = new CutCaption[0];
            Check.That(plan.Problems().Exists(x => x.Contains("has no subtitles")), string.Join(" | ", plan.Problems()));
        }

        [Test]
        public void EverySceneFileOfTheGameIsReadAndItsOwnId()
        {
            if (GameData.SourceFolder == null) return;
            var all = CutPlan.ReadEveryFileIn(Path.Combine(GameData.SourceFolder, "..", "Cutscenes"));
            var plans = all.Where(p => Opening.Contains(p.id)).ToArray();

            Assert.AreEqual(Opening, plans.Select(p => p.id).ToArray(), "the scene files of the opening, in their order");
            foreach (var plan in all)
            {
                Assert.AreEqual(1f, plan.Black(0f), 0.001f, plan.id + " begins on black");
                Assert.AreEqual(1f, plan.Black(plan.seconds), 0.001f, plan.id + " ends on black");
                Assert.IsTrue(plan.shots[plan.shots.Length - 1].end <= plan.seconds, plan.id + ": the last shot ends with the scene, not after it");
                Check.That(plan.captions.Length > 0 && plan.captions[0].at < plan.seconds, plan.id + " has subtitles inside its own length");
            }
            // One scene as plain text reads as itself.
            var json = File.ReadAllText(Path.Combine(GameData.SourceFolder, "..", "Cutscenes", "cs01.json"));
            Assert.AreEqual("cs01", CutPlan.Read(json).id);
            Assert.AreEqual(90f, CutPlan.Read(json).seconds, 0.001f);
        }

        [Test]
        public void LockedOpeningHasNoPlayerLookAndEveryCaptionHasASpeaker()
        {
            foreach (var plan in Plans())
            {
                foreach (var shot in plan.shots) Assert.AreEqual(0f, shot.look, plan.id + ": a cutscene camera is not the player's head");
                foreach (var caption in plan.captions)
                {
                    Assert.IsNotEmpty(caption.speaker, plan.id + ": every caption names its speaker");
                    Assert.IsNotEmpty(GameData.Name(caption.speaker), plan.id + ": the speaker is in the data table");
                }
                string model = Path.Combine(GameData.SourceFolder, "..", "Cutscenes", plan.model + ".fbx");
                Assert.IsTrue(File.Exists(model), plan.id + ": the rebuilt model exists");
            }
            if (GameData.SourceFolder == null) return;
            var step = CutPlan.Read(File.ReadAllText(Path.Combine(GameData.SourceFolder, "..", "Cutscenes", "cs01.json")));
            Assert.Greater(step.White(28.5f), 0.99f, "the step through the Door has its white transition");
            Assert.AreEqual(0f, step.White(50f), "the transition does not stay on screen");
        }

        /// <summary>Writes the save version and scene memory in plain text, while reading the older three-part form.</summary>
        sealed class SystemCodec : ISaveCodec
        {
            public string Encode(SaveData d) => d.version + "#" + string.Join(";", d.seenScenes) + "#" + string.Join(";", d.skippedScenes) + "#" + string.Join(";", d.sceneSeconds.Select(x => x.id + "=" + x.seconds.ToString(System.Globalization.CultureInfo.InvariantCulture)));
            public SaveData Decode(string t)
            {
                var p = t.Split('#');
                var d = new SaveData();
                int at = 0, version;
                if (p.Length == 4 && int.TryParse(p[0], out version)) { d.version = version; at = 1; }
                foreach (var x in p[at].Split(';')) if (x.Length > 0) d.seenScenes.Add(x);
                if (p.Length > at + 1) foreach (var x in p[at + 1].Split(';')) if (x.Length > 0) d.skippedScenes.Add(x);
                if (p.Length > at + 2) foreach (var x in p[at + 2].Split(';')) { var kv = x.Split('='); if (kv.Length == 2) d.sceneSeconds.Add(new SeenScene { id = kv[0], seconds = float.Parse(kv[1], System.Globalization.CultureInfo.InvariantCulture) }); }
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

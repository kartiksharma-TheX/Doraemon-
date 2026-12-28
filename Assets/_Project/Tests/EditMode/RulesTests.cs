using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class GateTests
    {
        static StoryEvent Find(string id) => StoryCatalogue.All.First(e => e.Id == id);

        static void SetMinute(StoryState s, double minute)
        {
            int part = minute > NowhereStory.PartOneEndMinute ? 2 : 1;
            if (part == 2) Assert.AreEqual(2, s.Part, "Part 2 must be entered by the 00:30 boundary");
            double start = part == 1 ? StoryClock.StartMinute : StoryClock.PartTwoMinute;
            double end = part == 1 ? StoryClock.PartTwoMinute : StoryClock.EndMinute;
            s.SecondsIntoPart = (minute - start) / (end - start) * StoryClock.PartSeconds;
        }

        static void CompleteCanonicalBeat(GateBoard board, StoryState s, StoryEvent e)
        {
            if (board.StatusOf(e.Id) == GateStatus.Fired) return;
            if (e.Gate.MinMinute >= 0) SetMinute(s, e.Gate.MinMinute);
            // B is an ordinary Core choice; the True ending's four-Heart-Event
            // quota is tested separately rather than fabricated in this flow.
            if (e.Id == "M12") Assert.IsTrue(NowhereStory.TryChooseCore(s, "B", out _));
            Assert.AreEqual(null, e.Gate.Blocker(s), e.Id);
            if (!string.IsNullOrEmpty(e.Scene))
            {
                s.Seen.Add(e.Scene); // simulate a completed viewing; skipping is covered by opening tests
                board.CutsceneOver(e.Scene, s);
            }
            else Assert.IsTrue(board.Arrive(e.Id, s) || board.StatusOf(e.Id) == GateStatus.Fired, e.Id);
        }

        static void FinishCanonicalStory(GateBoard board, StoryState s)
        {
            foreach (var e in StoryCatalogue.Main) CompleteCanonicalBeat(board, s, e);
        }

        [Test]
        public void NothingButTheFirstBeatIsOpenAtTheStart()
        {
            var s = new StoryState();
            var open = StoryCatalogue.All.Where(e => e.Gate.IsOpen(s)).Select(e => e.Id).ToArray();
            Assert.AreEqual(new string[0], open, "the first beat waits for the opening to be over");
        }

        /// <summary>The state of someone who has watched or skipped the opening.</summary>
        public static StoryState OpeningDone() { var s = new StoryState(); s.Seen.UnionWith(StoryCatalogue.OpeningScenes); return s; }

        [Test]
        public void TheFirstBeatOpensWhenTheOpeningIsOver()
        {
            var s = new StoryState();
            var first = Find("M01");
            foreach (var scene in StoryCatalogue.OpeningScenes)
            {
                Assert.Contains(scene, first.Gate.ScenesOver, "the first beat waits for " + scene + " to be over");
                Assert.AreEqual("seen:" + scene, first.Gate.Blocker(s));
                s.Seen.Add(scene);
            }
            Assert.AreEqual(null, first.Gate.Blocker(s));
            Assert.IsTrue(first.GivesFlags.Contains(StoryCatalogue.OpeningFlag), "it says that the opening is over");
            Assert.IsTrue(Find("M02").Gate.Flags.Contains(StoryCatalogue.OpeningFlag), "and the next beat cannot come before it");
        }

        [Test]
        public void ArrivingEarlyIsPendingAndHintsOnce()
        {
            var s = new StoryState();
            var board = new GateBoard(StoryCatalogue.All);
            int hints = 0, fired = 0;
            board.NotYet += (e, why) => hints++;
            board.Fired += e => fired++;
            s.Seen.UnionWith(StoryCatalogue.OpeningScenes); // the opening is over, and M05 itself is not
            Assert.IsFalse(board.Arrive("M05", s));
            Assert.IsFalse(board.Arrive("M05", s));
            Assert.AreEqual(GateStatus.Pending, board.StatusOf("M05"));
            Assert.AreEqual(1, hints);
            Assert.AreEqual(0, fired);
            Assert.IsFalse(s.Flags.Contains("letter_1"));
        }

        [Test]
        public void PendingFiresWhenTheLastConditionIsMet()
        {
            var s = new StoryState();
            var here = new StoryEvent { Id = "here", Gate = new TriggerGate { Flags = new[] { "a", "b" } } };
            var any = new StoryEvent { Id = "any", FiresAnywhere = true, Gate = new TriggerGate { Flags = new[] { "a", "b" } } };
            var board = new GateBoard(new[] { here, any });
            board.Arrive("here", s); board.Arrive("any", s);
            s.Flags.Add("a");
            Assert.AreEqual(0, board.Refresh(s));
            s.Flags.Add("b");
            Assert.AreEqual(1, board.Refresh(s));
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("any"));
            Assert.AreEqual(GateStatus.Pending, board.StatusOf("here"));
            Assert.IsTrue(board.Arrive("here", s));
            Assert.IsFalse(board.Arrive("here", s), "events fire once");
        }

        [Test]
        public void TheWholeStoryCanBeFinishedInOrder()
        {
            var s = OpeningDone();
            var board = new GateBoard(StoryCatalogue.All);
            var order = new List<string>();
            board.Fired += e => order.Add(e.Id);
            board.CatchUp(s); // the opening is over, so the first beat has fired as it does in the game
            FinishCanonicalStory(board, s);
            Assert.AreEqual(StoryCatalogue.Main.Select(e => e.Id).ToArray(), order.Take(StoryCatalogue.Main.Length).ToArray());
            Assert.AreEqual(StoryCatalogue.Main.Length, order.Count);
            Assert.AreEqual(6, s.Chapter);
            foreach (var e in StoryCatalogue.Side) Assert.IsTrue(board.Arrive(e.Id, s), e.Id + " is unreachable");
        }

        [Test]
        public void MainBeatsCannotBeSkipped()
        {
            // Visiting every marker early cannot bypass a scene, a fixed time,
            // or the 00:30 boundary. Only the canonical sequence may fire.
            var s = OpeningDone();
            var board = new GateBoard(StoryCatalogue.Main);
            var order = new List<string>();
            board.Fired += e => order.Add(e.Id);
            board.CatchUp(s);
            foreach (var e in StoryCatalogue.Main.Reverse()) board.Arrive(e.Id, s);
            Assert.AreEqual(1, order.Count, "only the opening beat may fire before its successors");
            FinishCanonicalStory(board, s);
            Assert.AreEqual(StoryCatalogue.Main.Select(e => e.Id).ToArray(), order.ToArray());
        }

        [Test]
        public void PartOneNeverSendsThePlayerToAPartTwoDistrict()
        {
            foreach (var e in StoryCatalogue.Main.Take(8)) Assert.AreEqual(1, TownPlan.Get(e.District).Part, e.Id);
            foreach (var e in StoryCatalogue.Side.Take(8)) Assert.AreEqual(1, TownPlan.Get(e.District).Part, e.Id);
            Assert.AreEqual(8, StoryCatalogue.Side.Count(e => e.Gate.MinChapter <= 3));
        }

        [Test]
        public void SideEventsAreFunFirstWithOneUneasyDetailLast()
        {
            Assert.AreEqual(16, StoryCatalogue.Side.Length);
            foreach (var e in StoryCatalogue.Side)
            {
                Assert.IsNotEmpty(e.Play); Assert.IsNotEmpty(e.Unease);
                Assert.GreaterOrEqual(e.PlaySeconds / (e.PlaySeconds + e.UneaseSeconds), 2f / 3f, e.Id);
            }
            Assert.GreaterOrEqual(StoryCatalogue.Side.Count(e => e.IsPromise), EndingRules.PromisesNeeded);
        }
    }

    public class ScareTests
    {
        [Test]
        public void AllTwelveFitWithTenMinutesBetweenThem()
        {
            var b = new ScareBudget();
            double t = 300;
            foreach (var id in StoryCatalogue.ScaresPart1) { Assert.AreEqual(ScareVerdict.Allowed, b.TrySpend(id, 1, t, SceneContext.None)); t += 600; }
            Assert.LessOrEqual(t - 600, 3600);
            foreach (var id in StoryCatalogue.ScaresPart2) { Assert.AreEqual(ScareVerdict.Allowed, b.TrySpend(id, 2, t, SceneContext.None)); t += 600; }
            Assert.LessOrEqual(t - 600, 7200);
            Assert.AreEqual(12, b.Used.Count());
        }

        [Test]
        public void RefusesRepeatsCrowdingOverspendAndBadMoments()
        {
            var b = new ScareBudget();
            Assert.AreEqual(ScareVerdict.WrongMoment, b.TrySpend("a", 1, 0, SceneContext.SideEventPlay));
            Assert.AreEqual(ScareVerdict.WrongMoment, b.TrySpend("a", 1, 0, SceneContext.Dialogue | SceneContext.MapOpen));
            Assert.AreEqual(ScareVerdict.Allowed, b.TrySpend("a", 1, 0, SceneContext.None));
            Assert.AreEqual(ScareVerdict.TooSoon, b.TrySpend("b", 1, 599, SceneContext.None));
            Assert.AreEqual(ScareVerdict.TooSoon, b.TrySpend("b", 2, 599, SceneContext.None), "the gap also spans the two parts");
            Assert.AreEqual(ScareVerdict.AlreadyUsed, b.TrySpend("a", 2, 9000, SceneContext.None));
            for (int i = 1; i < 6; i++) b.TrySpend("x" + i, 1, i * 600, SceneContext.None);
            Assert.AreEqual(ScareVerdict.BudgetSpent, b.TrySpend("z", 1, 99999, SceneContext.None));
        }
    }

    public class ClockTests
    {
        [Test]
        public void PartsMeetAtHalfPastMidnight()
        {
            Assert.AreEqual("22:47", StoryClock.Label(StoryClock.MinuteAt(1, 0)), "the last car goes down at 22:47, and time does not run backwards");
            Assert.AreEqual("00:30", StoryClock.Label(StoryClock.MinuteAt(1, 3600)));
            Assert.AreEqual("00:30", StoryClock.Label(StoryClock.MinuteAt(2, 0)));
            Assert.AreEqual("03:33", StoryClock.Label(StoryClock.MinuteAt(2, 9999)));
            Assert.AreEqual(SkyPhase.RoseDusk, StoryClock.PhaseAt(StoryClock.MinuteAt(1, 1800)));
            Assert.AreEqual(SkyPhase.DeepBlue, StoryClock.PhaseAt(StoryClock.MinuteAt(2, 60)));
            Assert.AreEqual(SkyPhase.RedWater, StoryClock.PhaseAt(StoryClock.MinuteAt(2, 3000)));
        }

        [Test]
        public void EndingsFollowTheRules()
        {
            var s = new StoryState();
            s.Flags.Add("finale");
            Assert.AreEqual(Ending.Counted, EndingRules.Resolve(s, false, false));
            Assert.AreEqual(Ending.Miscounted, EndingRules.Resolve(s, true, false));
            for (int i = 0; i < 4; i++) s.Flags.Add("promise_" + i);
            Assert.AreEqual(Ending.Delivered, EndingRules.Resolve(s, false, false));
            Assert.AreEqual(Ending.Counted, EndingRules.Resolve(s, false, true));
        }

        [Test]
        public void FourGigabytePhonesStartOnMedium()
        {
            var q = QualityPolicy.Pick(3700, 1024, true);
            Assert.AreEqual(QualityTier.Medium, q.Tier);
            Assert.AreEqual(1500, q.PetalCap);
        }

        [Test]
        public void EveryTierAsksMoreOfAPhoneThanTheOneBelowIt()
        {
            var tiers = new[] { QualityTier.Low, QualityTier.Medium, QualityTier.High };
            for (int i = 1; i < tiers.Length; i++)
            {
                var less = QualityPolicy.For(tiers[i - 1]); var more = QualityPolicy.For(tiers[i]);
                Assert.Greater(more.PhoneScale, less.PhoneScale);
                Assert.Greater(more.PhoneShadowMetres, less.PhoneShadowMetres);
                Assert.Greater(more.PhoneLamps, less.PhoneLamps);
            }
            Assert.AreEqual(0, QualityPolicy.For(QualityTier.Medium).PhoneLampShadows, "each lamp that casts is six shadow passes, too many for 4 GB phones");
        }
    }

    public class SaveTests
    {
        sealed class FakeCodec : ISaveCodec
        {
            public string Encode(SaveData d) => d.version + "|" + d.chapter + "|" + d.playedSeconds + "|" + string.Join(",", d.flags) + "|" + string.Join(",", d.fired) + "|" + string.Join(",", d.scares) + "|" + d.scaresPart1 + "|" + d.lastScareAt;
            public SaveData Decode(string t)
            {
                var p = t.Split('|');
                if (p.Length == 7) return new SaveData { chapter = int.Parse(p[0]), playedSeconds = double.Parse(p[1]), flags = L(p[2]), fired = L(p[3]), scares = L(p[4]), scaresPart1 = int.Parse(p[5]), lastScareAt = double.Parse(p[6]) };
                return new SaveData { version = int.Parse(p[0]), chapter = int.Parse(p[1]), playedSeconds = double.Parse(p[2]), flags = L(p[3]), fired = L(p[4]), scares = L(p[5]), scaresPart1 = int.Parse(p[6]), lastScareAt = double.Parse(p[7]) };
            }
            static List<string> L(string s) => s.Length == 0 ? new List<string>() : s.Split(',').ToList();
        }

        string dir;
        SaveStore store;

        [SetUp] public void Up() { dir = Path.Combine(Path.GetTempPath(), "np_" + Guid.NewGuid().ToString("N")); store = new SaveStore(dir, new FakeCodec()); }
        [TearDown] public void Down() { if (Directory.Exists(dir)) Directory.Delete(dir, true); }

        [Test]
        public void StoryGatesAndScaresSurviveASave()
        {
            var s = new StoryState(); var board = new GateBoard(StoryCatalogue.All); var scares = new ScareBudget();
            s.Seen.UnionWith(StoryCatalogue.OpeningScenes); // the opening is over
            board.SceneOver(StoryCatalogue.OpeningScenes[StoryCatalogue.OpeningScenes.Length - 1], s); // and its last scene opens the first beat
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"));
            s.Seen.Add("cs02");
            board.CutsceneOver("cs02", s); // the first street is carried by its scene
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M02"));
            s.PlayedSeconds = 700; scares.TrySpend("lamp_dies", 1, 650, SceneContext.None);
            store.Write(SaveStore.AutoSlot, SaveData.Capture(s, board, scares));

            var s2 = new StoryState(); var board2 = new GateBoard(StoryCatalogue.All); var scares2 = new ScareBudget();
            store.Restore(store.Read(SaveStore.AutoSlot, out bool backup), s2, board2, scares2);
            Assert.IsFalse(backup);
            Assert.AreEqual(GateStatus.Fired, board2.StatusOf("M02"));
            Assert.AreEqual(ScareVerdict.AlreadyUsed, scares2.Check("lamp_dies", 1, 9999, SceneContext.None));
            Assert.AreEqual(ScareVerdict.TooSoon, scares2.Check("window_face", 1, 1249, SceneContext.None));
        }

        [Test]
        public void ADamagedSaveFallsBackAndNeverPoisonsTheBackup()
        {
            store.Write(1, new SaveData { chapter = 2 });
            store.Write(1, new SaveData { chapter = 3 });
            File.WriteAllText(store.PathOf(1), "NP1 0000\ngarbage");
            Assert.AreEqual(2, store.Read(1, out bool backup).chapter);
            Assert.IsTrue(backup);
            store.Write(1, new SaveData { chapter = 4 });
            File.Delete(store.PathOf(1));
            Assert.AreEqual(2, store.Read(1, out _).chapter, "backup must still be the last good file");
        }

        [Test]
        public void EmptySlotsReadAsNullAndBadSlotsThrow()
        {
            Assert.IsNull(store.Read(3, out _));
            Assert.Throws<ArgumentOutOfRangeException>(() => store.PathOf(4));
        }

        // ---- render resolution ----

        [Test]
        public void ResolutionDropsWhenSlowAndRecoversWhenCalm()
        {
            var g = new ResolutionGovernor();
            for (int i = 0; i < 20; i++) g.Feed(0.050f, 1 / 30f);
            Assert.AreEqual(ResolutionGovernor.Lowest, g.Scale, 0.001f);
            for (int i = 0; i < 400; i++) g.Feed(1 / 30f, 1 / 30f);
            Assert.AreEqual(1f, g.Scale, 0.001f);
        }

        [Test]
        public void ResolutionDoesNotPulseWhenFullSizeIsTooSlow()
        {
            // A phone that holds 30 fps at 0.9 but not above it.
            var g = new ResolutionGovernor();
            int changes = 0;
            for (int i = 0; i < 600; i++)
            {
                float was = g.Scale;
                if (g.Feed(g.Scale > 0.91f ? 0.042f : 1 / 30f, 1 / 30f) != was) changes++;
            }
            Assert.Less(changes, 45); // ten minutes; without the growing wait this is over 200
        }
    }
}

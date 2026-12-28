using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class StoryExpansionTests
    {
        [Test]
        public void Drive21RowsAreDataDrivenAndComplete()
        {
            Assert.AreEqual(7, StoryExpansion.Twists.Length);
            Assert.AreEqual(0, StoryExpansion.ValidateRows().Count, string.Join("; ", StoryExpansion.ValidateRows()));
            Assert.IsNotEmpty(StoryExpansion.Chapters);
            Assert.IsNotEmpty(StoryExpansion.Episodes);
            Assert.IsNotNull(StoryExpansion.FindTwist("T7"));
        }

        [Test]
        public void ATwistNeedsTwoHintsAndAWatchedCutscene()
        {
            var twist = new TwistRow { id = "T", title = "Test", cutscene = "cs-test", foreshadowFlags = new[] { "h1", "h2" } };
            var state = new StoryState();
            state.Flags.Add("h1");
            state.Seen.Add("cs-test");
            var row = StoryExpansion.ReportFor(new[] { twist }, state, DifficultyTier.NOWHERE)[0];
            Assert.AreEqual(1, row.foreshadowingCount);
            Assert.IsTrue(row.cutscenePlayed);
            Assert.IsFalse(row.delivered);
            state.Flags.Add("h2");
            row = StoryExpansion.ReportFor(new[] { twist }, state, DifficultyTier.NOWHERE)[0];
            Assert.IsTrue(row.delivered);
            state.Seen.Remove("cs-test");
            state.Skipped.Add("cs-test");
            Assert.IsFalse(StoryExpansion.ReportFor(new[] { twist }, state, DifficultyTier.NOWHERE)[0].delivered, "a skip is not a watched twist cutscene");
        }

        [Test]
        public void NgPlusAndEveryDifficultyUseTheSameStoryReport()
        {
            var twist = new TwistRow { id = "T7", title = "Remembered", cutscene = "cs00", ngPlusOnly = true, foreshadowFlags = new[] { "h1", "h2" } };
            var state = new StoryState();
            state.Flags.Add("h1"); state.Flags.Add("h2"); state.Seen.Add("cs00");
            Assert.IsFalse(StoryExpansion.ReportFor(new[] { twist }, state, DifficultyTier.NOWHERE)[0].delivered);
            state.Flags.Add("ng_plus");
            foreach (DifficultyTier tier in new[] { DifficultyTier.NOWHERE, DifficultyTier.HARD, DifficultyTier.STORY })
                Assert.IsTrue(StoryExpansion.ReportFor(new[] { twist }, state, tier)[0].delivered, tier.ToString());
        }

        [Test]
        public void TheExpansionClockEndsAtTheLockedDoorTime()
        {
            double finalEnd = 0;
            foreach (var chapter in StoryExpansion.Chapters) finalEnd = Math.Max(finalEnd, chapter.endMinute);
            Assert.AreEqual(StoryClock.EndMinute, finalEnd);
            Assert.AreEqual(0, StoryExpansion.ValidateRows().Count, string.Join("; ", StoryExpansion.ValidateRows()));
        }

        [Test]
        public void ExpansionHintsAreRealOneTimeInteractions()
        {
            GameData.Reload();
            var row = StoryExpansion.Hints.Single(h => h.id == "X01");
            var state = new StoryState();
            state.AdvanceTo(2);
            var district = TownPlan.Get(row.district);
            var near = StoryExpansion.NearestHint(StoryExpansion.Hints, state, district.X + row.x, district.Z + row.z);
            Assert.AreEqual(row.id, near.id);
            Assert.IsTrue(StoryExpansion.Use(near, state));
            Assert.IsTrue(state.Flags.Contains("twist_T1_hint_1"));
            Assert.IsFalse(StoryExpansion.Use(near, state), "a hint cannot be farmed for delivery credit");
            Assert.IsNull(StoryExpansion.NearestHint(StoryExpansion.Hints, state, district.X + row.x, district.Z + row.z));
        }

        [Test]
        public void TheHomeRevealNeedsBothHintsAndTwoEatenFutures()
        {
            GameData.Reload();
            var row = StoryExpansion.Hints.Single(h => h.id == "X15");
            var state = new StoryState();
            state.AdvanceTo(2);
            Assert.IsFalse(StoryExpansion.CanUse(row, state));
            state.Flags.Add("twist_T5_hint_1"); state.Flags.Add("twist_T5_hint_2");
            Assert.IsFalse(StoryExpansion.CanUse(row, state), "the scene is not delivered before the second future is eaten");
            Assert.IsTrue(state.EatYumeMochi("future-one"));
            Assert.IsTrue(state.EatYumeMochi("future-two"));
            Assert.IsTrue(StoryExpansion.CanUse(row, state));
            Assert.IsTrue(StoryExpansion.Use(row, state));
            state.Seen.Add("cs03b");
            var twist = StoryExpansion.FindTwist("T5");
            Assert.IsTrue(StoryExpansion.ReportFor(new[] { twist }, state, DifficultyTier.HARD)[0].delivered);
        }

        [Test]
        public void EatingAWorldYumeMochiDeletesItsFutureOnlyOnce()
        {
            GameData.Reload();
            var row = StoryExpansion.Hints.Single(h => h.id == "X20");
            var state = new StoryState();
            Assert.IsTrue(StoryExpansion.Use(row, state));
            Assert.AreEqual(1, state.Hardcore.yumeMochiEaten);
            Assert.IsTrue(state.Hardcore.deletedFutureObjects.Contains("future-first"));
            Assert.IsFalse(StoryExpansion.Use(row, state));
            Assert.AreEqual(1, state.Hardcore.yumeMochiEaten);
            var restored = state.Hardcore.Snapshot();
            state.Hardcore.Restore(restored);
            Assert.IsFalse(StoryExpansion.CanUse(row, state), "an older snapshot cannot recreate the eaten world object");
        }

        [Test]
        public void ThePlainReaderKeepsAnimatedSceneData()
        {
            var plan = CutPlan.Read("{\"id\":\"test\",\"lights\":[{\"name\":\"lamp\",\"shots\":[1,2],\"at\":[1,2,3],\"colour\":[1,0.5,0.25],\"power\":4,\"size\":0.5,\"shadow\":true}],\"moves\":[{\"node\":\"Door\",\"what\":\"yaw\",\"times\":[0,2],\"values\":[0,30]}],\"figures\":[{\"model\":\"Tallyman\",\"clip\":\"idle\",\"turnClip\":\"turn\",\"at\":[0,0,0],\"from\":1,\"until\":5,\"turnAt\":2,\"turnSeconds\":1}],\"sounds\":[{\"clip\":\"breath\",\"at\":1,\"until\":3,\"volume\":0.4,\"fadeIn\":0.2,\"fadeOut\":0.2}]}");
            Assert.AreEqual(1, plan.lights.Length);
            Assert.AreEqual(2, plan.lights[0].shots.Length);
            Assert.IsTrue(plan.lights[0].shadow);
            Assert.AreEqual(30, plan.moves[0].values[1], 0.001);
            Assert.AreEqual("Tallyman", plan.figures[0].model);
            Assert.AreEqual(0.4f, plan.sounds[0].volume, 0.001);
            if (GameData.SourceFolder == null) return;
            var folder = Path.Combine(GameData.SourceFolder, "..", "Cutscenes");
            var scenes = CutPlan.ReadEveryFileIn(folder).Where(p => p.id == "cs03b" || p.id == "cs05b").ToArray();
            Assert.AreEqual(2, scenes.Length);
            foreach (var scene in scenes)
            {
                Assert.AreEqual(0, scene.Problems().Count, scene.id + ": " + string.Join(" | ", scene.Problems()));
                Assert.IsTrue(File.Exists(Path.Combine(folder, scene.model + ".fbx")), scene.id + " model");
            }
        }
    }
}

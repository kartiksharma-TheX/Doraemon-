using System;
using System.Collections.Generic;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class HardcoreTests
    {
        [Test]
        public void NowhereIsTheDefaultAndStoryDoesNotChangeTheDoorRules()
        {
            var state = new StoryState();
            Assert.AreEqual(DifficultyTier.NOWHERE, state.Difficulty);
            var nowhere = HardcoreRules.For(DifficultyTier.NOWHERE);
            var story = HardcoreRules.For(DifficultyTier.STORY);
            Assert.AreEqual(4, nowhere.deathClockMinutes);
            Assert.AreEqual(0.5f, nowhere.batterySpawnMultiplier);
            Assert.AreEqual(1.4f, nowhere.sanityDrainMultiplier);
            Assert.AreEqual(2, nowhere.maxHealingItems);
            Assert.AreEqual(1, nowhere.callBoxUsesPerChapter);
            Assert.AreEqual(3, story.callBoxUsesPerChapter);
            Assert.AreEqual(nowhere.deathClockMinutes, story.deathClockMinutes);
        }

        [Test]
        public void DeathClockDreadAndYumeMochiCostsArePersistentAndCapped()
        {
            var p = new HardcoreProgress();
            var rules = HardcoreRules.For(DifficultyTier.NOWHERE);
            for (int i = 0; i < 12; i++) p.RegisterDeath(rules);
            Assert.AreEqual(12, p.deaths);
            Assert.AreEqual(48, p.doorClockPenaltyMinutes);
            Assert.AreEqual(10, p.dreadLevel);
            for (int i = 0; i < 8; i++) Assert.IsTrue(p.EatYumeMochi("future_" + i, rules));
            Assert.IsFalse(p.EatYumeMochi("future_0", rules));
            Assert.AreEqual(8, p.yumeMochiEaten);
            Assert.AreEqual(8, p.deletedFutureObjects.Count);
            Assert.AreEqual(0.20f, p.YumeMochiSpeedBonus(DifficultyTier.NOWHERE), 0.0001f);
            Assert.AreEqual(0.20f, HardcoreRules.YumeMochiSpeedBonus(DifficultyTier.STORY, 8), 0.0001f);
        }

        [Test]
        public void CallBoxScarcityIsPerChapterAndStoryKeepsAccessibility()
        {
            var p = new HardcoreProgress();
            var nowhere = HardcoreRules.For(DifficultyTier.NOWHERE);
            Assert.IsTrue(p.TryUseCallBox(DifficultyTier.NOWHERE, 2, nowhere));
            Assert.IsFalse(p.TryUseCallBox(DifficultyTier.NOWHERE, 2, nowhere));
            Assert.IsTrue(p.TryUseCallBox(DifficultyTier.NOWHERE, 3, nowhere));
            var story = new HardcoreProgress();
            var accessible = HardcoreRules.For(DifficultyTier.STORY);
            for (int i = 0; i < 3; i++) Assert.IsTrue(story.TryUseCallBox(DifficultyTier.STORY, 2, accessible));
            Assert.IsFalse(story.TryUseCallBox(DifficultyTier.STORY, 2, accessible));
        }

        [Test]
        public void HallucinationLayerIsLocalRareAndFair()
        {
            Assert.AreEqual(15, HardcoreRules.MapDriftDegrees(DifficultyTier.NOWHERE, 24), 0.001f);
            Assert.AreEqual(0, HardcoreRules.MapDriftDegrees(DifficultyTier.NOWHERE, 25), 0.001f);
            Assert.AreEqual(0, HardcoreRules.MapDriftDegrees(DifficultyTier.STORY, 1), 0.001f);
            Assert.AreEqual(10, HardcoreRules.MapDriftSeconds(DifficultyTier.NOWHERE, 10), 0.001f);
            Assert.IsTrue(HardcoreRules.FakeCallBoxDue(DifficultyTier.NOWHERE, 2, 1, 30));
            Assert.IsFalse(HardcoreRules.FakeCallBoxDue(DifficultyTier.NOWHERE, 2, 2, 30));
            Assert.AreEqual(0.5f, HardcoreRules.FootstepEchoSeconds(DifficultyTier.NOWHERE, 20, true), 0.001f);
            Assert.AreEqual(0, HardcoreRules.FootstepEchoSeconds(DifficultyTier.NOWHERE, 20, false), 0.001f);
            Assert.AreEqual("sorry room", HardcoreRules.GarbleSubtitle(DifficultyTier.NOWHERE, 10, "safe room"));
            Assert.AreEqual("safe room", HardcoreRules.GarbleSubtitle(DifficultyTier.NOWHERE, 15, "safe room"));
            Assert.IsTrue(HardcoreRules.FairEscapeRoute(25, 5.6f, 6));
            Assert.IsFalse(HardcoreRules.FairEscapeRoute(26, 5.6f, 6));
            Assert.IsFalse(HardcoreRules.FairEscapeRoute(10, 0, 6));
        }

        [Test]
        public void DifficultyNeverChangesTheScareBudget()
        {
            var a = new ScareBudget();
            var b = new ScareBudget();
            Assert.AreEqual(a.TrySpend("same", 1, 100, SceneContext.None), b.TrySpend("same", 1, 100, SceneContext.None));
            Assert.AreEqual(ScareVerdict.TooSoon, b.TrySpend("other", 1, 699, SceneContext.None));
        }

        [Test]
        public void LoadingSaveKeepsEatenFuturesWhenCounterIsMissing()
        {
            GameData.Reload();
            var save = new SaveData();
            save.deletedFutureObjects.Add("future_0");
            save.deletedFutureObjects.Add("future_1");
            var state = new StoryState();
            save.Apply(state, new GateBoard(new StoryEvent[0]), new ScareBudget());
            Assert.AreEqual(2, state.Hardcore.yumeMochiEaten);
        }
    }
}

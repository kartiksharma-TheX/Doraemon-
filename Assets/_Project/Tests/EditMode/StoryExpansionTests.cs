using System;
using System.Collections.Generic;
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
    }
}

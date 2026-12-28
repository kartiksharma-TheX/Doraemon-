using System;
using System.IO;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class NowhereStoryTests
    {
        [Test]
        public void Drive24ScheduleIsLocked()
        {
            Assert.AreEqual(0, NowhereStory.ValidateRows().Count, string.Join("; ", NowhereStory.ValidateRows()));
            Assert.AreEqual(NowhereStory.SchoolGateMinute, NowhereStory.Find("CS-04").minute);
            Assert.AreEqual(80, NowhereStory.Find("CS-04").seconds);
            Assert.AreEqual(NowhereStory.PartOneEndMinute, NowhereStory.Find("PART-1-END").minute);
            Assert.AreEqual(NowhereStory.CoreGateMinute, NowhereStory.Find("CS-07").minute);
            Assert.AreEqual(120, NowhereStory.Find("CS-07").seconds);
            Assert.AreEqual(NowhereStory.DoorCloseMinute, NowhereStory.Find("CS-08").minute);
            Assert.AreEqual(60, NowhereStory.Find("CS-08").seconds);
        }

        [Test]
        public void SchoolGateCannotOpenBeforeFourFortyFive()
        {
            Assert.IsFalse(NowhereStory.SchoolGateIsDue(NowhereStory.SchoolGateMinute - 0.01));
            Assert.IsTrue(NowhereStory.SchoolGateIsDue(NowhereStory.SchoolGateMinute));
            Assert.IsTrue(NowhereStory.SchoolGateIsExact(NowhereStory.SchoolGateMinute));
            Assert.IsFalse(NowhereStory.SchoolGateIsExact(NowhereStory.SchoolGateMinute + 1));
        }

        [Test]
        public void EndingsAreChoiceDrivenAndTheSecretIsNgPlusOnly()
        {
            var state = new StoryState();
            foreach (string choice in new[] { "A", "B", "C" })
            {
                Assert.IsTrue(NowhereStory.TryResolveEnding(state, choice, out _), choice);
            }
            Assert.IsFalse(NowhereStory.TryResolveEnding(state, "D", out _));
            Assert.IsFalse(NowhereStory.TryResolveEnding(state, "TOGETHER", out _));
            state.Flags.Add("ng_plus");
            Assert.IsTrue(NowhereStory.TryResolveEnding(state, "TOGETHER", out NowhereEnding ending));
            Assert.AreEqual(NowhereEnding.D, ending);
            Assert.AreEqual(NowhereEnding.D, NowhereStory.ResolveEnding(state, "D"));
            Assert.IsFalse(NowhereStory.TryResolveEnding(state, "NOT-A-CHOICE", out _));
        }

        [Test]
        public void EveryTwistHasTwoDistinctEarlierForeshadows()
        {
            var flags = StoryExpansion.Hints.Select(h => h.flag).Where(f => !string.IsNullOrEmpty(f)).ToArray();
            foreach (var twist in StoryExpansion.Twists)
            {
                Assert.GreaterOrEqual((twist.foreshadowFlags ?? Array.Empty<string>()).Distinct().Count(), 2, twist.id);
                foreach (string flag in twist.foreshadowFlags) Assert.Contains(flag, flags, twist.id + " names a missing hint");
            }
        }

        [Test]
        public void EveryCutscenePlanIsWholeAndHasItsOwnWords()
        {
            if (GameData.SourceFolder == null) return;
            string folder = Path.Combine(GameData.SourceFolder, "..", "Cutscenes");
            var plans = CutPlan.ReadEveryFileIn(folder);
            // Drive 18 permits a part-boundary sequence in addition to CS-00…CS-08.
            // Check the scene set against the schedule instead of freezing the old
            // eleven-file count or treating the boundary as an unapproved extra.
            var scheduled = NowhereStory.Triggers
                .Where(row => row != null && !string.IsNullOrEmpty(row.scene))
                .Select(row => row.scene).Distinct().OrderBy(id => id, StringComparer.Ordinal).ToArray();
            Assert.AreEqual(scheduled, plans.Select(plan => plan.id).OrderBy(id => id, StringComparer.Ordinal).ToArray(),
                "every scheduled scene, including the boundary sequence, has exactly one plan");
            foreach (var plan in plans)
            {
                Assert.AreEqual(0, plan.Problems().Count, plan.id + ": " + string.Join(" | ", plan.Problems()));
                Assert.IsTrue(File.Exists(Path.Combine(folder, plan.model + ".fbx")), plan.id + " model");
                foreach (var caption in plan.captions)
                {
                    Assert.IsNotEmpty(GameData.FindLine(caption.line), plan.id + " caption " + caption.line);
                    Assert.IsNotEmpty(GameData.Name(caption.speaker), plan.id + " speaker " + caption.speaker);
                }
            }
        }
    }
}

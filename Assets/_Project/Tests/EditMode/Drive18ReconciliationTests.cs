using System;
using System.Collections.Generic;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    /// <summary>Offline checks for the Drive 18 boundary, expansion activation,
    /// per-run save semantics, and locked ending choices. These are not Unity
    /// playback, visual-review, or owner-canon approvals.</summary>
    public class Drive18ReconciliationTests
    {
        [Test]
        public void DeviceMemoryDoesNotBecomeRunProgress()
        {
            GameData.Reload();
            var state = new StoryState();
            state.DeviceSeen.UnionWith(StoryCatalogue.OpeningScenes);
            var board = new GateBoard(StoryCatalogue.All);

            Assert.IsFalse(state.Seen.Contains("cs01"), "device memory is not a watched scene in this run");
            Assert.AreEqual(GateStatus.Untouched, board.StatusOf("M01"));
            Assert.AreEqual(0, board.Refresh(state), "an earlier run must not fire this run's opening beat");

            var currentSave = SaveData.Capture(new StoryState(), new GateBoard(StoryCatalogue.All), new ScareBudget(), Array.Empty<string>());
            var currentState = new StoryState();
            currentState.DeviceSeen.UnionWith(StoryCatalogue.OpeningScenes);
            currentSave.Apply(currentState, new GateBoard(StoryCatalogue.All), new ScareBudget());
            Assert.AreEqual(0, currentState.Seen.Count, "an explicitly empty current save does not migrate legacy opening progress");
        }

        [Test]
        public void LegacySaveWithoutSceneListsMigratesOnlyOpeningDeviceMemory()
        {
            GameData.Reload();
            var state = new StoryState();
            state.DeviceSeen.UnionWith(StoryCatalogue.OpeningScenes);
            state.DeviceSeen.Add("cs07");
            var board = new GateBoard(StoryCatalogue.All);

            new SaveData().Apply(state, board, new ScareBudget());

            Assert.AreEqual(2, state.Seen.Count);
            Assert.IsTrue(StoryCatalogue.OpeningScenes.All(state.Seen.Contains));
            Assert.IsFalse(state.Seen.Contains("cs07"), "later device memory is not current-run progress");
            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M01"), "the legacy town save keeps its opening handoff");
            Assert.IsTrue(state.DeviceSeen.Contains("cs07"), "device memory itself is not erased");
        }

        [Test]
        public void SavedSkipOverridesDeviceAndSceneMemory()
        {
            GameData.Reload();
            var state = new StoryState();
            state.DeviceSeen.Add("cs01");
            var save = new SaveData
            {
                seenScenes = new List<string> { "cs00", "cs01" },
                skippedScenes = new List<string> { "cs01" },
                sceneSeconds = new List<SeenScene> { new SeenScene { id = "cs01", seconds = 90 } }
            };
            var board = new GateBoard(StoryCatalogue.All);

            save.Apply(state, board, new ScareBudget());

            Assert.IsTrue(state.Skipped.Contains("cs01"));
            Assert.IsFalse(state.Seen.Contains("cs01"));
            Assert.IsFalse(state.SeenFor.ContainsKey("cs01"), "a skipped scene keeps no watched seconds");
        }

        [Test]
        public void SaveRestoreReplacesRunSceneHistoryWithoutErasingDeviceMemory()
        {
            GameData.Reload();
            var state = new StoryState();
            state.DeviceSeen.Add("device_only");
            state.Seen.Add("cs00");
            state.SeenFor["cs00"] = 40;
            state.Skipped.Add("cs02");
            var save = new SaveData
            {
                seenScenes = new List<string> { "cs01" },
                skippedScenes = new List<string> { "cs02" },
                sceneSeconds = new List<SeenScene> { new SeenScene { id = "cs01", seconds = 90 } }
            };

            save.Apply(state, new GateBoard(StoryCatalogue.All), new ScareBudget());

            Assert.IsTrue(state.Seen.Contains("cs01"));
            Assert.IsFalse(state.Seen.Contains("cs00"), "old run progress must not survive a new save");
            Assert.IsFalse(state.Seen.Contains("cs02"));
            Assert.IsFalse(state.SeenFor.ContainsKey("cs00"));
            Assert.IsTrue(state.DeviceSeen.Contains("device_only"), "device skip permission is separate");
        }

        [Test]
        public void SceneOverRejectsMissingSceneOrState()
        {
            GameData.Reload();
            var board = new GateBoard(StoryCatalogue.All);
            Assert.AreEqual(0, board.SceneOver(null, new StoryState()));
            Assert.AreEqual(0, board.SceneOver("cs01", null));
        }

        [Test]
        public void RadioRevealUsesItsActivationFlagAndRunsOnce()
        {
            GameData.Reload();
            var state = new StoryState();
            state.AdvanceTo(4);
            state.Flags.Add("part_one_done");
            state.Flags.Add("school_done");
            state.Flags.Add("twist_T6_hint_1");
            state.Flags.Add("twist_T6_hint_2");
            var radio = StoryExpansion.Hints.Single(h => h.id == "X16");
            var radioDistrict = TownPlan.Get(radio.district);
            Assert.IsNotNull(StoryExpansion.NearestHint(new[] { radio }, state, radioDistrict.X, radioDistrict.Z),
                "the radio interaction is available before its reveal is due");

            Assert.IsNull(NowhereStory.NextDue(state), "the radio has not been activated");
            state.Flags.Add("radio_activated");
            var due = NowhereStory.NextDue(state);
            Assert.IsNotNull(due);
            Assert.AreEqual("CS-05B", due.id);

            NowhereStory.MarkTriggered(state, due);
            Assert.IsNull(NowhereStory.NextDue(state), "the activated reveal cannot fire twice");
            Assert.IsNull(StoryExpansion.NearestHint(new[] { radio }, state, radioDistrict.X, radioDistrict.Z),
                "a completed radio reveal is not offered as another interaction");
        }

        [Test]
        public void HomeRevealIsEntryTriggeredAfterSecondFuture()
        {
            GameData.Reload();
            var state = new StoryState();
            state.AdvanceTo(2);
            state.Flags.Add("twist_T5_hint_1");
            state.Flags.Add("twist_T5_hint_2");
            state.Hardcore.yumeMochiEaten = 1;
            var home = StoryExpansion.Hints.Single(h => h.id == "X15");
            var district = TownPlan.Get(home.district);

            Assert.IsFalse(NowhereStory.NextDue(state)?.id == "CS-03B", "the first future is not enough");
            state.Hardcore.yumeMochiEaten = 2;
            Assert.IsTrue(StoryExpansion.CanUse(home, state), "the second memory makes the home reveal available");
            Assert.IsTrue(StoryExpansion.EntryContains(home, district.X, district.Z));
            Assert.IsFalse(StoryExpansion.EntryContains(home, district.X + district.SizeX, district.Z));
            Assert.IsNull(StoryExpansion.NearestHint(new[] { home }, state, district.X, district.Z),
                "an entry reveal is not an ordinary interaction");
            var elsewhere = NowhereStory.NextDue(state, district.X + district.SizeX * 2, district.Z);
            Assert.IsFalse(elsewhere?.id == "CS-03B", "a pending entry reveal must not block scenes elsewhere");
            var due = NowhereStory.NextDue(state, district.X, district.Z);
            Assert.IsNotNull(due);
            Assert.AreEqual("CS-03B", due.id);

            NowhereStory.MarkTriggered(state, due);
            Assert.IsNull(NowhereStory.NextDue(state), "the entry reveal cannot fire twice");
        }

        [Test]
        public void InterruptedPlaybackIsNotAViewingOrSkip()
        {
            Assert.AreEqual(CutscenePlaybackResult.Interrupted, CutscenePlayback.Resolve(false, 12, 60));
            Assert.AreEqual(CutscenePlaybackResult.Completed, CutscenePlayback.Resolve(false, 60, 60));
            Assert.AreEqual(CutscenePlaybackResult.Skipped, CutscenePlayback.Resolve(true, 12, 60));
            Assert.AreEqual(CutscenePlaybackResult.Interrupted, CutscenePlayback.Resolve(false, double.NaN, 60));
        }

        [Test]
        public void BoundaryHasOneTriggerOwnedCutsceneEndAutosave()
        {
            GameData.Reload();
            var boundary = NowhereStory.Find("PART-1-END");
            Assert.IsNotNull(boundary);
            Assert.AreEqual(NowhereStory.PartOneEndMinute, boundary.minute);
            Assert.AreEqual("cs00b", boundary.scene);
            Assert.IsTrue(boundary.autosaveAfter, "the boundary trigger owns the checkpoint save");
            Assert.IsTrue(CutscenePlaces.SavesWhenOver("cs00b"));
            Assert.AreEqual("M08", CutscenePlaces.EventOf("cs00b").Id);
            Assert.IsTrue(NowhereStory.LinkedEvent(boundary).FiresAnywhere,
                "the Door boundary must be able to fire away from its marker");
            Assert.IsFalse(StoryCatalogue.Main.Single(e => e.Id == "M08").AutosaveAfter,
                "the legacy event row must not request a second save for the same scene");
        }

        [Test]
        public void CoreChoiceRequiresTheCoreAndTrueEndingNeedsFourHeartEvents()
        {
            GameData.Reload();
            var state = new StoryState();
            Assert.IsFalse(NowhereStory.TryChooseCore(state, "B", out _), "a choice before the Core is not legal");

            // M11 grants this as an item, not as a flag.
            state.Items.Add("exchange_key");
            Assert.IsTrue(NowhereStory.ReachedCore(state), "the actual Core reward proves arrival");
            Assert.IsFalse(NowhereStory.TryChooseCore(state, "A", out _), "the True ending needs four Heart Events");
            for (int i = 0; i < EndingRules.PromisesNeeded; i++) state.Flags.Add("promise_test_" + i);

            Assert.IsTrue(NowhereStory.TryChooseCore(state, "A", out NowhereEnding ending));
            Assert.AreEqual(NowhereEnding.A, ending);
            Assert.AreEqual("A", NowhereStory.Choice(state));
            Assert.IsFalse(NowhereStory.TryChooseCore(state, "B", out _), "a stored Core choice cannot be replaced");
            Assert.AreEqual("A", NowhereStory.Choice(state));
            Assert.IsTrue(NowhereStory.TryChooseCore(state, "A", out _), "delivering the same choice is idempotent");
        }

        [Test]
        public void CoreSceneCompletionUsesTheItemReward()
        {
            GameData.Reload();
            var state = new StoryState { Chapter = 5 };
            state.Met.Add("odile");
            state.Flags.Add("part_one_done");
            state.Flags.Add("gadgets_done");
            state.Flags.Add("letter_3");
            state.SecondsIntoPart = (NowhereStory.CoreGateMinute - StoryClock.PartTwoMinute)
                / (StoryClock.EndMinute - StoryClock.PartTwoMinute) * StoryClock.PartSeconds;
            var board = new GateBoard(StoryCatalogue.All);
            state.Seen.Add("cs07");

            board.CutsceneOver("cs07", state);

            Assert.AreEqual(GateStatus.Fired, board.StatusOf("M11"));
            Assert.IsTrue(state.Items.Contains("exchange_key"));
            Assert.IsTrue(state.Flags.Contains("odile_truth"));
            Assert.IsTrue(NowhereStory.ReachedCore(state));
            Assert.IsTrue(NowhereStory.TryChooseCore(state, "B", out _));
            Assert.AreEqual("B", NowhereStory.Choice(state));
            Assert.IsFalse(NowhereStory.TryChooseCore(state, "C", out _));
        }

        [Test]
        public void StoredCoreChoiceSurvivesSaveRestore()
        {
            GameData.Reload();
            var state = new StoryState { Chapter = 5 };
            state.Items.Add("exchange_key");
            Assert.IsTrue(NowhereStory.TryChooseCore(state, "B", out _));
            var board = new GateBoard(StoryCatalogue.All);
            var save = SaveData.Capture(state, board, new ScareBudget(), new[] { "cs07" });
            var restored = new StoryState();

            save.Apply(restored, new GateBoard(StoryCatalogue.All), new ScareBudget());

            Assert.AreEqual("B", NowhereStory.Choice(restored));
            Assert.IsFalse(NowhereStory.TryChooseCore(restored, "C", out _));
            Assert.AreEqual("B", NowhereStory.Choice(restored));
        }

        [Test]
        public void SecretEndingRemainsNgPlusOnly()
        {
            GameData.Reload();
            var state = new StoryState();
            state.Flags.Add("exchange_key");
            state.Flags.Add("odile_truth");

            Assert.IsFalse(NowhereStory.TryChooseCore(state, "TOGETHER", out _));
            state.Flags.Add("ng_plus");
            Assert.IsTrue(NowhereStory.TryChooseCore(state, "TOGETHER", out NowhereEnding ending));
            Assert.AreEqual(NowhereEnding.D, ending);
            Assert.AreEqual("D", NowhereStory.Choice(state));
        }

        [Test]
        public void LegacySaveBeyondHandoffDoesNotReplayRecap()
        {
            GameData.Reload();
            var state = new StoryState { Chapter = 5 };
            state.Flags.Add("school_done");
            var fired = new List<string> { "M05" };

            NowhereStory.MigrateLegacySave(state, fired);

            Assert.IsTrue(state.Flags.Contains("part_one_done"));
            Assert.IsTrue(state.Flags.Contains("part_two_started"));
            Assert.IsTrue(state.Flags.Contains("part_two_recap_seen"));
            Assert.IsTrue(fired.Contains("M08"), "the migrated save retains the boundary event");
        }
    }
}

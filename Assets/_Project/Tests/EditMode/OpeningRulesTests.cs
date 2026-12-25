using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    /// <summary>
    /// The owner's cutscene law of 25 December, in the order's own words: the player watches and has no control (the first time no way out, only a pause),
    /// a letterbox of 2.39 to 1, subtitles always on, a camera in many shots, and an autosave only at the end of a cutscene.
    /// The locks that carry it out belong to the owner (Drive 18); these tests hold what the order itself says.
    /// </summary>
    public class OpeningRulesTests
    {
        static string Folder => GameData.SourceFolder;
        static string JsonOf(string id) => File.ReadAllText(Path.Combine(Folder, "..", "Cutscenes", id + ".json"));
        static bool Said(string json, string key) => Regex.IsMatch(json, "\"" + key + "\"\\s*:\\s*true");

        static readonly string[] Scenes = { "cs00", "cs01" };

        [Test]
        public void TheOpeningIsNotSkippableOnItsFirstViewing()
        {
            var tables = GameData.Current;
            Assert.IsFalse(tables.OpeningSkippableAnytime, "the story table says the opening may be skipped whenever the player likes");
            foreach (var id in tables.OpeningScenes) Assert.IsFalse(Said(JsonOf(id), "skipAnytime"), id + " may be skipped whenever the player likes");
            foreach (var id in Scenes)
            {
                Assert.IsFalse(Said(JsonOf(id), "skipByHoldingAFinger"), id + " lets a finger skip it whenever the player likes");
                Assert.IsFalse(Said(JsonOf(id), "skipInALookRound"), id + " may be skipped in a shot where the player turns the head");
            }
        }

        [Test]
        public void TheOpeningCannotBeSkippedFromTheTitleBeforeItIsOver()
        {
            GameData.Reload();
            var board = new GateBoard(StoryCatalogue.All);
            Assert.IsFalse(StoryCatalogue.MaySkipOpening(board), "a new game may be skipped from the title");
        }

        [Test]
        public void EachSceneOfTheOpeningSaysItMayBeSkippedOnlyOnceWatched()
        {
            foreach (var id in Scenes)
                Assert.IsTrue(Regex.IsMatch(JsonOf(id), "\"skip\"\\s*:\\s*\"onceWatched\""), id + " does not say that it may be skipped only after its first viewing");
        }

        [Test]
        public void TheWayOutIsWrittenForAPlayerWhoHasWatchedTheSceneBefore()
        {
            foreach (var id in Scenes)
                Assert.IsTrue(GameData.Line(Regex.Match(JsonOf(id), "\"skipHint\"\\s*:\\s*\"(\\w+)\"").Groups[1].Value).Length > 0, id + ": the words of its way out are not in the tables");
        }

        [Test]
        public void WhatThePlayerWatchedIsRememberedForTheNextTime()
        {
            string game = File.ReadAllText(Path.Combine(Folder, "..", "..", "Scripts", "Game", "GameRoot.cs"));
            Assert.IsTrue(game.Contains("Saves.WriteSeen("), "the game does not remember which scenes were watched to the end");
            Assert.IsTrue(game.Contains("Saves.ReadSeen()"), "a new game is not told which scenes this machine has watched");
        }

        [Test]
        public void ASkippedSceneIsNeverRememberedAsWatched()
        {
            var s = new StoryState();
            var board = new GateBoard(StoryCatalogue.All);
            board.SceneOver("cs00", s);
            Assert.IsTrue(s.Skipped.Contains("cs00") && !s.Seen.Contains("cs00"));
        }

        [Test]
        public void TheLetterboxOfACutsceneIsTwoPointThreeNineToOne()
        {
            string ui = File.ReadAllText(Path.Combine(Folder, "..", "..", "Scripts", "Game", "GameUi.cs"));
            Assert.IsTrue(ui.Contains("(h - w / 2.39f) / 2"), "the bars of the cutscene screen are not 2.39 to 1");
        }

        [Test]
        public void SubtitlesAreAlwaysOnAndHaveNoSwitch()
        {
            foreach (var id in Scenes)
            {
                var captions = Regex.Matches(JsonOf(id), "\"line\"\\s*:\\s*\"([\\w.\\d]+)\"");
                Assert.IsTrue(captions.Count > 0, id + " has no subtitles at all");
                foreach (Match c in captions) Assert.IsTrue(GameData.Line(c.Groups[1].Value).Length > 0, id + ": subtitle " + c.Groups[1].Value + " has no text");
            }
            string prefs = File.ReadAllText(Path.Combine(Folder, "..", "..", "Scripts", "Game", "Prefs.cs"));
            Assert.IsFalse(Regex.IsMatch(prefs, "(subtitle|caption)[A-Za-z]*\\s*=", RegexOptions.IgnoreCase), "there is a switch for subtitles");
        }

        [Test]
        public void EverySceneOfTheOpeningIsShotInManyShots()
        {
            foreach (var id in Scenes)
                Assert.IsTrue(Regex.Matches(JsonOf(id), "\"shot\"\\s*:\\s*\\d").Count >= 5, id + " is not shot in many shots");
        }

        [Test]
        public void TheGameSavesOnlyAtTheEndOfACutscene()
        {
            string game = File.ReadAllText(Path.Combine(Folder, "..", "..", "Scripts", "Game", "GameRoot.cs"));
            int saves = 0, ends = 0;
            foreach (var line in game.Split('\n'))
            {
                if (!line.Contains("Save(SaveStore.AutoSlot)")) continue;
                saves++;
                if (line.Contains("after a cutscene")) ends++;
            }
            Assert.IsTrue(saves > 0 && saves == ends, (saves - ends) + " places in the game save without being the end of a cutscene");
            Assert.IsTrue(Regex.Matches(game, "Save\\(SaveStore\\.AutoSlot[^)]").Count == 0, "a place in the game saves without being the end of a cutscene");
        }

        [Test]
        public void ASceneThatIsOverHasItsAutosaveInTheStoryTable()
        {
            GameData.Reload();
            var events = StoryCatalogue.OpeningEvents;
            Assert.IsTrue(events.Length > 0);
            foreach (var e in events) Assert.IsTrue(Regex.Matches(File.ReadAllText(Path.Combine(Folder, "Story.asset")), "autosaveAfter:\\s*1").Count >= events.Length, "the story table does not say where the autosave goes after " + e.Id);
        }

        [Test]
        public void TheLaunchScriptsWaitForTheWholeOpeningAndPressNothingInIt()
        {
            foreach (var file in new[] { "launch-check.sh", "launch-check.ps1" })
            {
                string script = File.ReadAllText(Path.Combine(Folder, "..", "..", "..", "..", "Tools", file));
                Assert.IsTrue(script.Contains("cs01 END"), file + " does not wait for the end of the last scene");
                Assert.IsFalse(Regex.IsMatch(script, "(skip|Skip|SKIP)"), file + " knows a way to skip");
            }
        }
    }
}

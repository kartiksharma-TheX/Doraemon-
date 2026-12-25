using System;
using System.Collections.Generic;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class TableTests
    {
        static readonly string[] Lines =
        {
            "tagline", "waking", "loading_tip", "first_objective", "arriving", "travelling", "use_call_box", "map_help", "travel_line_dead", "travel_unknown",
            "travel_hunted", "travel_no_box", "travel_wait", "caught", "woken", "river", "choice_deliver", "choice_burn",
            "howto_1", "howto_2", "howto_3", "howto_4", "howto_5", "howto_6", "howto_7",
            "cut_skip", "cut_skip_keys", "cut_skip_key", "cut_skip_tap", "cut_skip_look_touch", "cut_seen_skip",
            "title_notice", "opening_skip", "opening_skip_ask", "opening_skipped", "cut_ends"
        };

        [TearDown]
        public void PutTheRealTablesBack() => GameData.Use(GameData.Source());

        static IEnumerable<string> EventText() => StoryCatalogue.All.SelectMany(e => new[] { e.Title, e.Objective, e.NotYetHint, e.Card, e.Play, e.Unease }).Where(t => t != null);

        [Test]
        public void EveryLineTheGameAsksForIsInTheTables()
        {
            Assert.IsNotEmpty(GameData.Name("title"));
            foreach (string key in Lines) Assert.IsNotEmpty(GameData.Line(key), key);
            foreach (Ending e in Enum.GetValues(typeof(Ending)))
            {
                string key = "ending_" + e.ToString().ToLowerInvariant();
                Assert.IsNotEmpty(GameData.Line(key), key);
                Assert.IsNotEmpty(GameData.Line(key + "_title"), key);
            }
            foreach (var e in StoryCatalogue.Main) Assert.IsNotEmpty(e.Card, e.Id);
            foreach (var e in StoryCatalogue.Side) { Assert.IsNotEmpty(e.Play, e.Id); Assert.IsNotEmpty(e.Unease, e.Id); }
        }

        [Test]
        public void ARenameInTheTablesReachesAllTheText()
        {
            var data = GameData.Source();
            var old = data.Names.Where(n => n.key != "bas").Select(n => n.text).Concat(new[] { data.Districts[0].name, data.Districts[2].name }).ToArray(); // "Bas" is part of other words
            foreach (var n in data.Names) n.text = "New " + n.key;
            foreach (var d in data.Districts) d.name = "Place " + d.id;
            GameData.Use(data);
            var all = EventText().Concat(Lines.Select(GameData.Line)).ToArray();
            foreach (string t in all) foreach (string name in old) Assert.IsFalse(t.Contains(name), name + " is written out in: " + t);
            Assert.IsTrue(all.Any(t => t.Contains("New odile")));
            Assert.AreEqual("Place D02", TownPlan.Get("D02").Name);
        }

        [Test]
        public void AMistakeInTheTablesIsReported()
        {
            var data = GameData.Source();
            data.Events[0].district = "D99";
            Assert.Throws<ArgumentException>(() => GameData.Use(data));
            data = GameData.Source();
            data.Events[0].card = "{nobody} waves.";
            Assert.Throws<KeyNotFoundException>(() => GameData.Use(data));
        }
    }
}

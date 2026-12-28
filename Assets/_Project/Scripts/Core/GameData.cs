using System;
using System.Collections.Generic;
using System.Text.RegularExpressions;

namespace Nightpost.Core
{
    // The rows of the data tables. The tables themselves are ScriptableObjects in Resources/Data.
    // Names, districts and events live there and nowhere else, so a reskin only changes data.

    [Serializable] public sealed class TextRow { public string key = "", text = ""; }

    [Serializable] public sealed class RoadRow { public string from = "", to = ""; }

    [Serializable]
    public sealed class LandmarkRow
    {
        public string name = "";
        public bool isTree;
        public float x, z, sizeX, sizeZ, height;
    }

    [Serializable]
    public sealed class DistrictRow
    {
        public string id = "", name = "", chunk = "";
        public int part;
        public float x, z, sizeX, sizeZ, ground;
        public float stopX, stopZ; // where travellers arrive, from the centre
        public bool orchard;
        public LandmarkRow[] landmarks = Array.Empty<LandmarkRow>();
    }

    [Serializable]
    public sealed class EventRow
    {
        public string id = "", title = "";
        public bool side;
        public string district = "";
        public float x, z; // from the district's centre
        public string objective = "", card = "", play = "", unease = "";
        public bool isPromise;
        public int needsChapter;
        public string[] needsMet = Array.Empty<string>(), needsItems = Array.Empty<string>(), needsFlags = Array.Empty<string>();
        public string needsSky = "";
        /// <summary>Earliest Door-clock minute at which this event may fire. Negative means no additional time gate.</summary>
        public float minMinute = -1;
        public string[] givesMet = Array.Empty<string>(), givesItems = Array.Empty<string>(), givesFlags = Array.Empty<string>();
        public int givesChapter;
        /// <summary>The cutscene the event belongs to, or "" for none. When that scene is over, watched or skipped, this event has fired, wherever the player is.</summary>
        public string scene = "";
        /// <summary>True when the game makes its autosave once this event has fired, as the story table says. The autosave of a cutscene goes at its end, and nowhere else.</summary>
        public bool autosaveAfter;
        /// <summary>Scenes that must have been watched to the end before this event may fire. A skip does not stand in for them.</summary>
        public string[] needsSeen = Array.Empty<string>();
        /// <summary>Scenes that must have been watched to the end, or skipped by the player, before this event may fire. They are what opens it.</summary>
        public string[] needsSeenOver = Array.Empty<string>();
        /// <summary>True when it fires wherever the player is, once its conditions hold, without their going to its place.</summary>
        public bool firesAnywhere;
    }

    /// <summary>A locked cutscene trigger. Fixed rows use story-clock minutes after midnight; expansion rows use -1.</summary>
    [Serializable]
    public sealed class CutsceneTriggerRow
    {
        public string id = "", scene = "", title = "", district = "";
        /// <summary>The main event completed by this scene, or empty for a pure presentation/boundary row.</summary>
        public string eventId = "";
        /// <summary>Optional expansion interaction that owns a presentation scene (CS-03B/CS-05B).</summary>
        public string hintId = "";
        public float minute = -1;
        public int part;
        public float seconds;
        public bool automatic;
        /// <summary>Whether this scene writes the autosave when its playback ends.</summary>
        public bool autosaveAfter;
        public string[] requiresFlags = Array.Empty<string>(), choices = Array.Empty<string>();
        public string ending = "";
    }

    /// <summary>
    /// Everything the data tables hold. Text may name things as {odile}, {D02} or {town};
    /// the name is filled in here, so changing it in one place changes it everywhere.
    /// </summary>
    public sealed class GameData
    {
        public DistrictRow[] Districts;
        public RoadRow[] Roads;
        public EventRow[] Events;
        /// <summary>Drive 21 expansion rows live in the same data table as the locked story.</summary>
        public ChapterRow[] Chapters = Array.Empty<ChapterRow>();
        public TwistRow[] Twists = Array.Empty<TwistRow>();
        public EpisodeRow[] Episodes = Array.Empty<EpisodeRow>();
        /// <summary>Optional interactable foreshadowing/reveal beats; separate from locked events.</summary>
        public ExpansionHintRow[] Hints = Array.Empty<ExpansionHintRow>();
        /// <summary>Drive 24's locked cutscene schedule, kept separate from the legacy event gates.</summary>
        public CutsceneTriggerRow[] CutsceneTriggers = Array.Empty<CutsceneTriggerRow>();
        public string[] ScaresPart1, ScaresPart2;
        /// <summary>The scenes a new game opens with, in order. A missing or invalid scene aborts the opening instead of being marked complete.</summary>
        public string[] OpeningScenes = Array.Empty<string>();
        public TextRow[] Names, Lines;
        /// <summary>A line by its key, or null when the tables have none. For text that is part of a sentence which may name an objective or a hint.</summary>

        /// <summary>Where to read the tables from when nobody has called Use yet.</summary>
        public static Func<GameData> Source;

        /// <summary>The folder the tables were read from, or null in the game, where Unity finds everything by name. Tools and tests use it to look beside the tables.</summary>
        public static string SourceFolder;

        static GameData current;
        /// <summary>Goes up by one each time tables are put in use. What is made from the tables remembers the number it was made under.</summary>
        internal static int StoryVersion { get; private set; }

        /// <summary>The tables in use now. Callers that reach this through Ready() know there are some.</summary>
        public static GameData Current => current;
        Dictionary<string, string> names, lines;

        /// <summary>Reads the tables from Source again and uses them, so that nothing a test changed can reach the next one. The game never needs this.</summary>
        public static void Reload() { if (Source != null) Use(Source()); }

        internal static void Ready()
        {
            if (current == null) Use(Source?.Invoke());
        }

        public static void Use(GameData data)
        {
            if (data == null) throw new InvalidOperationException("The data tables are missing. They belong in Assets/_Project/Resources/Data.");
            data.names = new Dictionary<string, string>();
            foreach (var n in data.Names) data.names.Add(n.key, n.text);
            foreach (var d in data.Districts) data.names.Add(d.id, d.name);
            data.lines = new Dictionary<string, string>();
            foreach (var l in data.Lines) data.lines.Add(l.key, data.Fill(l.text));
            TownPlan.Read(data);
            StoryCatalogue.Read(data); // which also tells CutscenePlaces, from the same table
            current = data;
            StoryVersion++;
        }

        /// <summary>A name by its key, such as "title", "town" or "odile".</summary>
        public static string Name(string key) { Ready(); return Find(current.names, key); }

        /// <summary>A line of game text by its key, with names filled in.</summary>
        public static string Line(string key) { Ready(); return Find(current.lines, key); }

        /// <summary>A line by its key, or null when the tables have none. Never throws: for callers that ask whether something is there.</summary>
        public static string FindLine(string key) { Ready(); return current.lines.TryGetValue(key ?? "", out string s) ? s : null; }

        internal string LineOf(string key) => Find(lines, key);

        /// <summary>
        /// Puts the names into a text of the tables. A token the names do not know, such as {pause}, which is the button of the device the game is played on, is left as it is
        /// for whoever shows the text to fill in.
        /// </summary>
        internal string Fill(string text) => Regex.Replace(text, @"\{(\w+)\}", m =>
            m.Groups[1].Value == "pause" && !names.ContainsKey("pause") ? m.Value : Find(names, m.Groups[1].Value));

        static string Find(Dictionary<string, string> from, string key)
            => from.TryGetValue(key, out string s) ? s : throw new KeyNotFoundException("The data tables have no text for '" + key + "'.");
    }
}

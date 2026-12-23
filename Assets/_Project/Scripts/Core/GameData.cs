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
        public string[] givesMet = Array.Empty<string>(), givesItems = Array.Empty<string>(), givesFlags = Array.Empty<string>();
        public int givesChapter;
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
        public string[] ScaresPart1, ScaresPart2;
        public TextRow[] Names, Lines;

        /// <summary>Where to read the tables from when nobody has called Use yet.</summary>
        public static Func<GameData> Source;

        static GameData current;
        Dictionary<string, string> names, lines;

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
            StoryCatalogue.Read(data);
            current = data;
        }

        /// <summary>A name by its key, such as "title", "town" or "odile".</summary>
        public static string Name(string key) { Ready(); return Find(current.names, key); }

        /// <summary>A line of game text by its key, with names filled in.</summary>
        public static string Line(string key) { Ready(); return Find(current.lines, key); }

        internal string LineOf(string key) => Find(lines, key);

        internal string Fill(string text) => Regex.Replace(text, @"\{(\w+)\}", m => Find(names, m.Groups[1].Value));

        static string Find(Dictionary<string, string> from, string key)
            => from.TryGetValue(key, out string s) ? s : throw new KeyNotFoundException("The data tables have no text for '" + key + "'.");
    }
}

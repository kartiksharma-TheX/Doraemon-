using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Nightpost.Core;

/// <summary>
/// Reads the data tables without Unity. Understands only what Unity writes for a plain ScriptableObject:
/// maps, lists, and text that may be quoted and wrapped over several lines.
/// </summary>
sealed class AssetReader
{
    readonly List<string> lines;
    int at;

    AssetReader(string path) => lines = File.ReadAllLines(path).SkipWhile(l => l != "MonoBehaviour:").Skip(1)
        .Where(l => l.Trim().Length > 0 && !l.TrimStart().StartsWith("#", StringComparison.Ordinal)).ToList();

    public static GameData ReadAll(string dir)
    {
        var data = new GameData();
        GameData.SourceFolder = dir;
        foreach (string name in new[] { "Town", "Story", "Names" }) new AssetReader(Path.Combine(dir, name + ".asset")).Map(data, 2, true);
        data.OpeningScenes ??= Array.Empty<string>();
        data.Hints ??= Array.Empty<ExpansionHintRow>();
        foreach (var h in data.Hints)
        {
            h.needsFlags ??= Array.Empty<string>(); h.needsItems ??= Array.Empty<string>();
        }
        foreach (var e in data.Events)
        {
            e.needsSeen ??= Array.Empty<string>(); e.needsSeenOver ??= Array.Empty<string>(); e.needsMet ??= Array.Empty<string>(); e.needsItems ??= Array.Empty<string>();
            e.needsFlags ??= Array.Empty<string>(); e.givesMet ??= Array.Empty<string>(); e.givesItems ??= Array.Empty<string>();
            e.givesFlags ??= Array.Empty<string>();
        }
        foreach (var trigger in data.CutsceneTriggers ?? Array.Empty<CutsceneTriggerRow>())
        {
            trigger.requiresFlags ??= Array.Empty<string>(); trigger.choices ??= Array.Empty<string>();
        }
        return data;
    }

    int ticks;
    static int Indent(string l) => l.Length - l.TrimStart(' ').Length;
    bool More(int indent) => at < lines.Count && Indent(lines[at]) == indent;

    // At the top, keys that GameData does not have belong to Unity and are skipped.
    void Map(object into, int indent, bool top)
    {
        while (More(indent) && !(lines[at].TrimStart().StartsWith("- ") && !top))
        {
            if (++ticks > 5000) throw new InvalidOperationException("reader runaway at line " + at + ": " + lines[at].Trim().Substring(0, Math.Min(60, lines[at].Trim().Length)));
            string line = lines[at++].Trim();
            int colon = line.IndexOf(':');
            string key = line.Substring(0, colon), rest = line.Substring(colon + 1).Trim();
            var field = into.GetType().GetFields().FirstOrDefault(f => string.Equals(f.Name, key, top ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal));
            if (field == null)
            {
                if (top) continue;
                throw new FormatException("Unknown field '" + key + "' in a " + into.GetType().Name);
            }
            field.SetValue(into, field.FieldType.IsArray ? List(field.FieldType.GetElementType(), rest, indent) : Scalar(field.FieldType, rest, indent));
        }
    }

    Array List(Type type, string rest, int indent)
    {
        var items = new ArrayList();
        if (rest != "[]")
            while (More(indent) && lines[at].TrimStart().StartsWith("- "))
            {
                string l = lines[at];
                if (type == typeof(string)) { at++; items.Add(Scalar(type, l.Substring(indent + 2), indent)); continue; }
                lines[at] = new string(' ', indent + 2) + l.Substring(indent + 2);
                object row = Activator.CreateInstance(type);
                Map(row, indent + 2, false);
                items.Add(row);
            }
        return items.ToArray(type);
    }

    object Scalar(Type type, string s, int indent)
    {
        while (at < lines.Count && Indent(lines[at]) > indent) { if (++ticks > 5000) throw new InvalidOperationException("scalar runaway at line " + at + ": " + lines[at].Trim().Substring(0, Math.Min(60, lines[at].Trim().Length))); s += " " + lines[at++].Trim(); }
        if (type == typeof(bool)) return s == "1";
        if (type == typeof(int)) return int.Parse(s, CultureInfo.InvariantCulture);
        if (type == typeof(float)) return float.Parse(s, CultureInfo.InvariantCulture);
        if (s.StartsWith("'")) return s.Substring(1, s.Length - 2).Replace("''", "'");
        if (!s.StartsWith("\"")) return s;
        var text = new StringBuilder();
        for (int i = 1; i < s.Length - 1; i++) text.Append(s[i] != '\\' ? s[i] : s[++i] == 'n' ? '\n' : s[i]);
        return text.ToString();
    }
}

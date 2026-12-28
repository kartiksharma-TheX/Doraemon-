using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

namespace Nightpost.Core
{
    /// <summary>How one cutscene playback ended. An interruption is not a skip or a viewing.</summary>
    public enum CutscenePlaybackResult { Interrupted, Completed, Skipped }

    /// <summary>Pure outcome rule shared by Unity playback and offline rule tests.</summary>
    public static class CutscenePlayback
    {
        public static CutscenePlaybackResult Resolve(bool skipped, double seconds, double duration)
        {
            if (skipped) return CutscenePlaybackResult.Skipped;
            bool reachedEnd = duration > 0 && !double.IsNaN(duration) && !double.IsInfinity(duration)
                && !double.IsNaN(seconds) && !double.IsInfinity(seconds) && seconds >= duration - 0.02;
            return reachedEnd ? CutscenePlaybackResult.Completed : CutscenePlaybackResult.Interrupted;
        }
    }

    [Serializable] public sealed class CutShot
    {
        public int shot;
        public float start, end, fovFrom, fovTo, dutchFrom, dutchTo;
        public float[] from, to, lookFrom, lookTo;
        /// <summary>How far the player may turn the head to each side in this shot, in degrees. 0 means the camera is not theirs.</summary>
        public float look;
        /// <summary>How much the camera shivers, in metres, for a moving car.</summary>
        public float shake;
    }
    [Serializable] public sealed class CutLight { public string name; public int[] shots; public float[] at, colour; public float power, size; public bool shadow; }
    [Serializable] public sealed class CutMove
    {
        public string node, what;
        public float[] times, values;
        /// <summary>Seconds after which it starts over, for things that pass by again and again. 0 means it moves once.</summary>
        public float every;

        public float At(float t, bool soft) => CutPlan.Sample(times, values, every > 0 && t > times[0] ? times[0] + (t - times[0]) % every : t, soft);
    }
    /// <summary>Someone who stands in the scene. He changes from one of his movements to the other at turnAt, over turnSeconds, and stops turnHold seconds into it.</summary>
    [Serializable] public sealed class CutFigure { public string model, clip, turnClip; public float[] at; public float yaw, from, until, turnAt, turnSeconds, turnHold; }
    [Serializable] public sealed class CutSound { public string clip; public float at, until, volume, fadeIn, fadeOut; }
    [Serializable] public sealed class CutCaption { public string line, speaker, style, ending; public float at, until; }

    /// <summary>One cutscene as data: Resources/Cutscenes/*.json. The game plays it and Tools/models draws its storyboard from the same file.</summary>
    [Serializable]
    public sealed class CutPlan
    {
        public string id, model, ending;
        public float seconds;
        /// <summary>How far the eye reaches through the haze, in metres. 0 leaves the night as it is.</summary>
        public float fogMetres;
        /// <summary>
        /// Where in the scene the way out is: "none" (the first time, the only way out is to pause) or "onceWatched" (the player has watched it to the end before).
        /// The owner's cutscene law of 25 December (Drive 18, quoted in the master order) wins over the Bible's older "after first viewing" read as "at any time".
        /// </summary>
        public string skip = "onceWatched";
        /// <summary>
        /// The words of the way out, by their key in the Names table. Whether a key is said at all is in the file: the words only say it.
        /// skipHint: that it may be skipped. skipKey, skipTap: how, for a key and for a finger. pauseHint: how to pause it. paused: while it is paused.
        /// </summary>
        public string skipHint = "", pauseHint = "", paused = "", skipKey = "", skipTap = "";
        public CutShot[] shots;
        public CutLight[] lights;
        public CutMove[] moves;
        public CutFigure[] figures;
        public CutSound[] sounds;
        public CutCaption[] captions;
        public float[] blackTimes, blackValues, whiteTimes, whiteValues;

        /// <summary>The shot on screen, or the nearest one while the picture is black.</summary>
        public CutShot ShotAt(float t)
        {
            foreach (var s in shots) if (t < s.end) return s;
            return shots[shots.Length - 1];
        }

        /// <summary>Moves that shift a thing. The others turn it.</summary>
        public static readonly string[] Slides = { "up", "along", "across" };

        /// <summary>True when the player may leave the scene once they have watched it to the end before. Nobody may leave it the first time.</summary>
        public bool SkippableOnceWatched => skip == "onceWatched";

        /// <summary>The longest time the player can do nothing at all, counted from a number of seconds already spent like that.</summary>
        public float LongestWithoutControl(float already, out float leftOver)
        {
            float longest = 0, since = -already;
            foreach (var s in shots)
            {
                if (s.look <= 0) continue;
                longest = Math.Max(longest, s.start - since);
                since = s.end;
            }
            leftOver = seconds - since;
            return Math.Max(longest, leftOver);
        }

        /// <summary>How black the picture is at a moment, 0 to 1, from the scene's own curve.</summary>
        public float Black(float t) => blackTimes != null && blackTimes.Length > 0 ? Sample(blackTimes, blackValues, t, false) : 0;

        /// <summary>A scripted white transition, such as the step through the Door. It is presentation, not player control.</summary>
        public float White(float t) => whiteTimes != null && whiteTimes.Length > 0 ? Sample(whiteTimes, whiteValues, t, false) : 0;

        public CutCaption CaptionAt(float t)
        {
            if (captions == null) return null;
            foreach (var c in captions) if (t >= c.at && t < c.until) return c;
            return null;
        }

        /// <summary>
        /// The CS-08 plan for one stored Core choice. The scene and its 60-second
        /// timeline stay shared; only the ending's own caption is delivered.
        /// </summary>
        public CutPlan ForEnding(string choice)
        {
            if (id != "cs08" || string.IsNullOrWhiteSpace(choice)) return null;
            string word = choice.Trim().ToUpperInvariant();
            if (word == "TOGETHER") word = "D";
            if (word == "DESTROY") word = "A";
            if (word == "GIVE") word = "B";
            if (word == "EAT") word = "C";
            if (word != "A" && word != "B" && word != "C" && word != "D") return null;
            var selected = (CutPlan)MemberwiseClone();
            selected.id = id + "." + word.ToLowerInvariant();
            selected.ending = word;
            var lines = new List<CutCaption>();
            foreach (var caption in captions ?? new CutCaption[0])
            {
                // New plans tag each variant explicitly. The key fallback keeps
                // older cs08 JSON readable without guessing from a filename.
                string captionEnding = caption.ending ?? "";
                if (captionEnding.Length == 0 && caption.line != null && caption.line.Length == "cs08.x".Length
                    && caption.line.StartsWith("cs08.", StringComparison.Ordinal)
                    && "abcd".IndexOf(char.ToLowerInvariant(caption.line[caption.line.Length - 1])) >= 0)
                    captionEnding = char.ToUpperInvariant(caption.line[caption.line.Length - 1]).ToString();
                if (captionEnding.Length == 0 || captionEnding.Equals(word, StringComparison.OrdinalIgnoreCase)) lines.Add(caption);
            }
            selected.captions = lines.ToArray();
            return selected;
        }

        /// <summary>The height of each letterbox bar, in pixels of a screen of the given size: the picture between the bars is 2.39 to 1. The owner's number of 25 December.</summary>
        public const float LetterboxAspect = 2.39f;
        public static float BarHeight(float width, float height) => width > 0 && height > 0 ? Math.Max(0, (height - width / LetterboxAspect) / 2) : 0;

        /// <summary>
        /// What is written small in the corner. The first time: how to pause. After the first viewing: that it may be skipped, and how, for a key or for a finger.
        /// While it is paused: that it is. Empty when the file gives no words for it.
        /// </summary>
        public string CornerText(bool seenBefore, bool touch, bool isPaused)
        {
            if (isPaused) return paused ?? "";
            if (!SkippableOnceWatched || !seenBefore) return pauseHint ?? "";
            return (skipHint ?? "") + "  " + (touch ? skipTap ?? "" : skipKey ?? "");
        }

        /// <summary>Is the scene held still this frame? The first time, the player may pause it and may do nothing else; afterwards they may skip it, and pause it.</summary>
        public static bool PausedThisFrame(bool pausePressed, bool held) => pausePressed || held;

        /// <summary>The scene stands where it was: how far into it, and how far the head had been turned.</summary>
        public struct Standing
        {
            public float Seconds, Turn;
            public Standing(float seconds, float turn) { Seconds = seconds; Turn = turn; }
        }

        /// <summary>Where the scene stands at each frame, and where it is while it is held: the same moment, and the head as it was.</summary>
        public sealed class PauseWatch
        {
            public bool Held;
            Standing before;

            public Standing Feed(float seconds, float turn)
            {
                if (!Held) { before = new Standing(seconds, turn); return before; }
                return before;
            }

            public Standing Now => before;
        }

        /// <summary>The game is begun or started again from a menu. A button is pressed as the first cutscene begins, and that press must not count in it, neither to pause it nor to leave it.</summary>
        public const float PressThatBeginsCountsFor = 0.5f;

        /// <summary>
        /// Is this press of the player's one that counts, with the scene having stood this many seconds? Not in its first half second: that is the press that began it.
        /// </summary>
        public static bool PressCounts(float sceneSeconds) => sceneSeconds >= PressThatBeginsCountsFor;

        /// <summary>
        /// One frame of the way out. Returns true on the frame the player leaves: they have watched the scene to the end before, and a fresh press of a key, a button or a finger
        /// that is not being drawn to look round. The press that began the scene counts for nothing, and the first time there is no way out at all.
        /// </summary>
        public static bool LeavesNow(bool seenBefore, bool freshPress, bool lookingRound) => seenBefore && freshPress && !lookingRound;

        /// <summary>The scene's data file, read as plain text, for tests that run without the game. The game reads it with Unity's own reader.</summary>
        public static CutPlan Read(string json)
        {
            var plan = new CutPlan();
            ReadInto(plan, json);
            return plan;
        }

        /// <summary>
        /// Every scene file in a folder of scene files, in the order of their ids. For tests that run without the game: the game finds a scene by its name.
        /// </summary>
        public static CutPlan[] ReadEveryFileIn(string folder)
        {
            var list = new List<CutPlan>();
            foreach (string path in System.IO.Directory.GetFiles(folder, "*.json"))
                if (System.IO.Path.GetFileNameWithoutExtension(path).StartsWith("cs", StringComparison.Ordinal))
                    list.AddRange(ReadAll(System.IO.File.ReadAllText(path, System.Text.Encoding.UTF8)));
            return list.OrderBy(p => p.id, StringComparer.Ordinal).ToArray();
        }

        // One scene file, read as plain text. It holds one scene. (An array of scenes, as earlier drafts were written, would give one plan for each.)
        static List<CutPlan> ReadAll(string json)
        {
            var plans = new List<CutPlan>();
            foreach (string piece in json.TrimStart().StartsWith("[", StringComparison.Ordinal) ? TopLevelPieces(json) : new List<string> { json })
            {
                var plan = new CutPlan();
                ReadInto(plan, piece);
                plans.Add(plan);
            }
            return plans;
        }

        static void ReadInto(CutPlan plan, string json)
        {
            plan.id = Word(json, "id"); plan.model = Word(json, "model"); plan.ending = Word(json, "ending"); plan.skip = Word(json, "skip");
            plan.skipHint = Word(json, "skipHint"); plan.pauseHint = Word(json, "pauseHint"); plan.paused = Word(json, "paused");
            plan.skipKey = Word(json, "skipKey"); plan.skipTap = Word(json, "skipTap");
            plan.seconds = Number(json, "seconds"); plan.fogMetres = Number(json, "fogMetres");
            plan.shots = Pieces(json, "shots").Select(p => new CutShot
            {
                shot = (int)Number(p, "shot"), start = Number(p, "start"), end = Number(p, "end"), fovFrom = Number(p, "fovFrom"), fovTo = Number(p, "fovTo"),
                dutchFrom = Number(p, "dutchFrom"), dutchTo = Number(p, "dutchTo"), from = Numbers(p, "from"), to = Numbers(p, "to"), lookFrom = Numbers(p, "lookFrom"), lookTo = Numbers(p, "lookTo"),
                look = Number(p, "look"), shake = Number(p, "shake")
            }).ToArray();
            plan.captions = Pieces(json, "captions").Select(p => new CutCaption { line = Word(p, "line"), speaker = Word(p, "speaker"), style = Word(p, "style"), ending = Word(p, "ending"), at = Number(p, "at"), until = Number(p, "until") }).ToArray();
            // Read the animated set as well as the cameras. The offline reader and Unity's
            // JsonUtility must see the same scene, otherwise a scene can look valid while
            // its lights, moving props, figures and sounds are silently absent.
            plan.lights = Pieces(json, "lights").Select(p => new CutLight
            {
                name = Word(p, "name"), shots = Integers(p, "shots"), at = Numbers(p, "at"), colour = Numbers(p, "colour"),
                power = Number(p, "power"), size = Number(p, "size"), shadow = Boolean(p, "shadow")
            }).ToArray();
            plan.moves = Pieces(json, "moves").Select(p => new CutMove
            {
                node = Word(p, "node"), what = Word(p, "what"), times = Numbers(p, "times"), values = Numbers(p, "values"), every = Number(p, "every")
            }).ToArray();
            plan.figures = Pieces(json, "figures").Select(p => new CutFigure
            {
                model = Word(p, "model"), clip = Word(p, "clip"), turnClip = Word(p, "turnClip"), at = Numbers(p, "at"),
                yaw = Number(p, "yaw"), from = Number(p, "from"), until = Number(p, "until"), turnAt = Number(p, "turnAt"),
                turnSeconds = Number(p, "turnSeconds"), turnHold = Number(p, "turnHold")
            }).ToArray();
            plan.sounds = Pieces(json, "sounds").Select(p => new CutSound
            {
                clip = Word(p, "clip"), at = Number(p, "at"), until = Number(p, "until"), volume = Number(p, "volume"),
                fadeIn = Number(p, "fadeIn"), fadeOut = Number(p, "fadeOut")
            }).ToArray();
            plan.blackTimes = Numbers(json, "blackTimes"); plan.blackValues = Numbers(json, "blackValues");
            plan.whiteTimes = Numbers(json, "whiteTimes"); plan.whiteValues = Numbers(json, "whiteValues");
        }

        static string Word(string json, string key)
        {
            var m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*\"([^\"]*)\"");
            return m.Success ? m.Groups[1].Value : "";
        }

        static float Number(string json, string key)
        {
            var m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*(-?[0-9.]+)");
            return m.Success ? float.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture) : 0;
        }

        static float[] Numbers(string json, string key)
        {
            var m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*\\[([^\\]]*)\\]");
            if (!m.Success) return new float[0];
            var list = new List<float>();
            foreach (var part in m.Groups[1].Value.Split(',')) { float v; if (float.TryParse(part.Trim(), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out v)) list.Add(v); }
            return list.ToArray();
        }

        static int[] Integers(string json, string key)
        {
            return Numbers(json, key).Select(v => (int)v).ToArray();
        }

        static bool Boolean(string json, string key)
        {
            var m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*(true|false)");
            return m.Success && m.Groups[1].Value == "true";
        }

        // The objects of a file that begins with an array: each as the text between its own braces.
        static List<string> TopLevelPieces(string json)
        {
            var list = new List<string>();
            foreach (Match piece in Regex.Matches(json, "\\{[^{}]*\\}")) list.Add(piece.Value);
            return list;
        }

        // The objects of a named array, each as the text between its own braces. A caption or a shot is written on one line, with nothing nested.
        static List<string> Pieces(string json, string key)
        {
            var list = new List<string>();
            var m = Regex.Match(json, "\"" + key + "\"\\s*:\\s*\\[");
            if (!m.Success) return list;
            int at = m.Index + m.Length, depth = 1;
            bool quoted = false, escaped = false;
            for (int i = at; i < json.Length; i++)
            {
                char c = json[i];
                if (quoted)
                {
                    if (escaped) escaped = false;
                    else if (c == '\\') escaped = true;
                    else if (c == '"') quoted = false;
                    continue;
                }
                if (c == '"') { quoted = true; continue; }
                if (c == '[') depth++;
                else if (c == ']' && --depth == 0)
                {
                    foreach (Match piece in Regex.Matches(json.Substring(at, i - at), "\\{[^{}]*\\}")) list.Add(piece.Value);
                    return list;
                }
            }
            return list;
        }

        /// <summary>How loud a sound that runs until a set time is now, 0 to its volume. Other sounds just play once.</summary>
        public static float Volume(CutSound s, float t)
        {
            if (t < s.at || t >= s.until) return 0;
            float v = s.volume;
            if (s.fadeIn > 0) v *= Math.Min(1, (t - s.at) / s.fadeIn);
            if (s.fadeOut > 0) v *= Math.Min(1, (s.until - t) / s.fadeOut);
            return v;
        }

        /// <summary>The value between two keys; soft starts and stops as things with weight do.</summary>
        public static float Sample(float[] times, float[] values, float t, bool soft)
        {
            if (t <= times[0]) return values[0];
            for (int i = 1; i < times.Length; i++)
            {
                if (t >= times[i]) continue;
                float k = (t - times[i - 1]) / (times[i] - times[i - 1]);
                if (soft) k = k * k * (3 - 2 * k);
                return values[i - 1] + (values[i] - values[i - 1]) * k;
            }
            return values[values.Length - 1];
        }

        /// <summary>Everything wrong with the plan that can be seen without a picture. Empty when it is fine.</summary>
        public List<string> Problems()
        {
            var bad = new List<string>();
            void Check(bool ok, string text) { if (!ok) bad.Add(id + ": " + text); }
            Check(shots != null && shots.Length > 0, "no shots");
            if (bad.Count > 0) return bad;
            // The owner's law: the first time there is no way out but the pause; afterwards there may be one. The words for it are named here and written in the tables.
            Check(skip == "none" || skip == "onceWatched", "the way out is none or onceWatched, not '" + skip + "'");
            if (skip == "onceWatched") Check(skipHint.Length > 0 && skipKey.Length > 0 && skipTap.Length > 0, "may be skipped once watched, so it must name the words that say so, for a key and for a finger");
            Check(pauseHint.Length > 0 && paused.Length > 0, "the first time it can only be paused, so it must name the words that say how, and that it is paused");
            for (int i = 0; i < shots.Length; i++)
            {
                var s = shots[i];
                Check(s.end > s.start, "shot " + s.shot + " has no length");
                if (i > 0) Check(Math.Abs(s.start - shots[i - 1].end) < 0.001f, "gap before shot " + s.shot);
                foreach (var p in new[] { s.from, s.to, s.lookFrom, s.lookTo }) Check(p != null && p.Length == 3, "shot " + s.shot + " needs three numbers for each point");
            }
            Check(shots[shots.Length - 1].end <= seconds, "the last shot runs past the end");
            Curve("black", blackTimes, blackValues, Check);
            if ((whiteTimes != null && whiteTimes.Length > 0) || (whiteValues != null && whiteValues.Length > 0)) Curve("white", whiteTimes, whiteValues, Check);
            Check(Black(0) == 1 && Black(seconds) == 1, "must start and end on black, so that the hand-off is hidden");
            // Subtitles are always on, so a scene is never a picture with nothing said in it.
            Check(captions != null && captions.Length > 0, "has no subtitles, and subtitles are always on");
            foreach (var m in moves ?? new CutMove[0])
            {
                Curve(m.node, m.times, m.values, Check);
                Check(Array.IndexOf(Slides, m.what) >= 0 || m.what == "yaw" || m.what == "pitch" || m.what == "roll", "unknown move " + m.what);
                Check(m.every == 0 || m.every >= m.times[m.times.Length - 1] - m.times[0], m.node + " starts over before it is done");
            }
            foreach (var f in figures ?? new CutFigure[0]) Check(f.at != null && f.at.Length == 3 && f.until > f.from && f.turnAt >= f.from && f.turnSeconds > 0, "the figure " + f.model + " is not set up");
            foreach (var c in captions ?? new CutCaption[0])
            {
                Check(c.until - c.at >= 1.5f && c.until <= seconds, "caption " + c.line + " is too short or too late");
                Check(string.IsNullOrEmpty(c.ending) || c.ending == "A" || c.ending == "B" || c.ending == "C" || c.ending == "D", "caption " + c.line + " has an unknown ending");
            }
            foreach (var s in sounds ?? new CutSound[0]) Check(s.at < seconds && (s.until == 0 || s.until > s.at), "sound " + s.clip + " never plays");
            return bad;
        }

        static void Curve(string name, float[] times, float[] values, Action<bool, string> check)
        {
            check(times != null && values != null && times.Length == values.Length && times.Length > 0, name + " needs one value for each time");
            for (int i = 1; times != null && i < times.Length; i++) check(times[i] > times[i - 1], name + " has times out of order");
        }
    }
}

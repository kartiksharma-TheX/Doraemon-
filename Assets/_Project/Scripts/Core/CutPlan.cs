using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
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
    [Serializable] public sealed class CutCaption { public string line, style; public float at, until; }

    /// <summary>One cutscene as data: Resources/Cutscenes/*.json. The game plays it and Tools/models draws its storyboard from the same file.</summary>
    [Serializable]
    public sealed class CutPlan
    {
        public string id, model;
        public float seconds;
        /// <summary>How far the eye reaches through the haze, in metres. 0 leaves the night as it is.</summary>
        public float fogMetres;
        public CutShot[] shots;
        public CutLight[] lights;
        public CutMove[] moves;
        public CutFigure[] figures;
        public CutSound[] sounds;
        public CutCaption[] captions;
        public float[] blackTimes, blackValues;

        /// <summary>The shot on screen, or the nearest one while the picture is black.</summary>
        public CutShot ShotAt(float t)
        {
            foreach (var s in shots) if (t < s.end) return s;
            return shots[shots.Length - 1];
        }

        /// <summary>Moves that shift a thing. The others turn it.</summary>
        public static readonly string[] Slides = { "up", "along", "across" };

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

        public CutCaption CaptionAt(float t)
        {
            foreach (var c in captions) if (t >= c.at && t < c.until) return c;
            return null;
        }

        public float Black(float t) => Sample(blackTimes, blackValues, t, false);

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
            for (int i = 0; i < shots.Length; i++)
            {
                var s = shots[i];
                Check(s.end > s.start, "shot " + s.shot + " has no length");
                if (i > 0) Check(Math.Abs(s.start - shots[i - 1].end) < 0.001f, "gap before shot " + s.shot);
                foreach (var p in new[] { s.from, s.to, s.lookFrom, s.lookTo }) Check(p != null && p.Length == 3, "shot " + s.shot + " needs three numbers for each point");
            }
            Check(shots[shots.Length - 1].end <= seconds, "the last shot runs past the end");
            Curve("black", blackTimes, blackValues, Check);
            Check(Black(0) == 1 && Black(seconds) == 1, "must start and end on black, so that the hand-off is hidden");
            foreach (var m in moves)
            {
                Curve(m.node, m.times, m.values, Check);
                Check(Array.IndexOf(Slides, m.what) >= 0 || m.what == "yaw" || m.what == "pitch" || m.what == "roll", "unknown move " + m.what);
                Check(m.every == 0 || m.every >= m.times[m.times.Length - 1] - m.times[0], m.node + " starts over before it is done");
            }
            foreach (var f in figures ?? new CutFigure[0]) Check(f.at != null && f.at.Length == 3 && f.until > f.from && f.turnAt >= f.from && f.turnSeconds > 0, "the figure " + f.model + " is not set up");
            foreach (var c in captions) Check(c.until - c.at >= 1.5f && c.until <= seconds, "caption " + c.line + " is too short or too late");
            foreach (var s in sounds) Check(s.at < seconds && (s.until == 0 || s.until > s.at), "sound " + s.clip + " never plays");
            return bad;
        }

        static void Curve(string name, float[] times, float[] values, Action<bool, string> check)
        {
            check(times != null && values != null && times.Length == values.Length && times.Length > 0, name + " needs one value for each time");
            for (int i = 1; times != null && i < times.Length; i++) check(times[i] > times[i - 1], name + " has times out of order");
        }
    }
}

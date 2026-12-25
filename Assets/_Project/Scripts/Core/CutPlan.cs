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
        /// <summary>Where in the scene it may be skipped. The Bible says "after first viewing"; the opening was made skippable at any time (Docs/DECISIONS.md).</summary>
        public bool skipAnytime;
        /// <summary>In a shot where the player may look round: may a finger held still skip? No, unless this is set. In CS-01 the finger is what looks round.</summary>
        public bool skipByHoldingAFinger;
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

        /// <summary>
        /// Where a scene watched before begins. The Bible lets a scene be skipped after first viewing, and it is skipped by the player, from its first picture.
        /// It begins at the start unless something was never watched to its end, and then at the first such moment. Only a scene that cannot be skipped has that.
        /// </summary>
        public float StartFor(float watchedUntil)
        {
            if (skipAnytime || watchedUntil <= 0 || watchedUntil >= seconds) return 0;
            float next = seconds;
            foreach (var s in shots) if (s.start > watchedUntil && s.start < next) next = s.start;
            foreach (var c in captions) if (c.at > watchedUntil && c.at < next) next = c.at;
            foreach (var s in sounds) if (s.at > watchedUntil && s.at < next) next = s.at;
            foreach (var f in figures ?? new CutFigure[0]) if (f.from > watchedUntil && f.from < next) next = f.from;
            return next >= seconds ? 0 : next;
        }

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

        /// <summary>The moment after which the player can see something they could skip. A scene can hold its first picture back longer than usual, for the line in the dark.</summary>
        public float SkipAfter = 1f;
        /// <summary>False for a scene that may only be skipped once it has been watched to the end, as the Bible asks. True when the data table lets it be skipped whenever the player likes, as the opening's are.</summary>
        public bool SkippableAnytime => skipAnytime;

        /// <summary>
        /// The first moment of the scene when the picture is not black. Its length if it never is.
        /// The black at the very start is there so that the set can be built behind it, so it is looked past. A picture that comes up later,
        /// for a line in the dark or a pause in the telling, is not the first one.
        /// </summary>
        public float FirstPictureAt()
        {
            float from = 0;
            if (NoBlackCurve || Black(from) < 0.5f) return from;
            for (int i = 0; i < blackTimes.Length; i++)
                if (blackTimes[i] > from && blackValues[i] < 0.5f) return blackTimes[i];
            return seconds;
        }

        /// <summary>True when a scene that may be skipped at any time can be skipped as soon as it has begun: there is a picture the moment it may be skipped.</summary>
        public bool SkippableFromTheStart => skipAnytime && FirstPictureAt() <= SkipAfter;

        public float Black(float t) => NoBlackCurve ? 0f : Sample(blackTimes, blackValues, t, false);

        /// <summary>True when the plan has no curve of black at all, or one that cannot be read. The scene is then a picture from its first moment to its last.</summary>
        bool NoBlackCurve => blackTimes == null || blackValues == null || blackTimes.Length == 0 || blackTimes.Length != blackValues.Length;

        /// <summary>The first moment of the scene when the picture is not black, and the last, as times. Its length and 0 if it never shows anything.</summary>
        public void FirstAndLastPicture(out float first, out float last)
        {
            first = FirstPictureAt();
            last = 0;
            if (first >= seconds) return;
            // Where the black at the end starts: the last moment of picture, before the black begins to come down.
            float[] times = blackTimes, values = blackValues;
            if (NoBlackCurve) { last = seconds; return; }
            last = seconds;
            if (Black(seconds) < 0.5f) return; // it does not end on black, so there is a picture all the way
            for (int i = times.Length - 1; i > 0; i--)
                if (times[i] > first && values[i] >= 0.5f) { last = Math.Max(times[i - 1], first); break; }
        }

        /// <summary>May the scene be skipped now? Only while there is a picture to skip: from SkipAfter, once something is to be seen, and not once it has gone black for good.</summary>
        public bool MaySkipAt(float t)
        {
            if (t < SkipAfter || t > seconds) return false;
            FirstAndLastPicture(out float first, out float last);
            return first <= t && t < last;
        }

        /// <summary>Which words tell the player the way out, or "" when it is not written: none before it opens; the finger does not skip in a shot where the player looks round.</summary>
        public static string SkipHintKey(bool open, bool touch, bool looksRound, bool fingerSkips) // fingerSkips: a finger held still may skip, even in a shot where the player looks round
            => !open ? "" : touch ? (looksRound && !fingerSkips ? "cut_skip_look_touch" : "cut_skip_tap") : "cut_skip_key";

        /// <summary>The whole of the way out of a scene. Until the way out opens a press does nothing. After it, a press of a key or a button, or of a finger that is not looking round, is enough.</summary>
        public sealed class SkipWatch
        {
            bool armed, wasDown;
            float nextPressFrom;

            /// <summary>
            /// Call before a scene plays. Whatever was pressed before, the press that skips is one that begins after this: the press that chose the scene,
            /// or that began it again, is let go first and counts for nothing. So there is nothing to remember of where the scene began.
            /// </summary>
            public void Begin() { armed = false; wasDown = true; nextPressFrom = float.NegativeInfinity; }

            /// <summary>
            /// One frame. down: a key, a button or a finger is pressed this frame. lookingRound: the finger is being drawn across the screen to look round. Returns true on the frame the player skips.
            /// A finger is down for several frames, and a slow machine shows each of them: the press is taken once, so the next one that counts begins a fifth of a second later.
            /// </summary>
            public bool Feed(CutPlan plan, float t, bool skippable, bool down, bool lookingRound)
            {
                bool press = down && !wasDown && !lookingRound && t >= nextPressFrom;
                wasDown = down;
                if (!skippable) { armed = false; return false; }
                if (!plan.MaySkipAt(t)) return false;
                if (!armed) { armed = true; return false; } // whatever was pressed as the way out opened does not count
                if (press) nextPressFrom = t + 0.2f;
                return press;
            }

            /// <summary>Is the way out open now?</summary>
            public bool Open(CutPlan plan, float t, bool skippable) => skippable && plan.MaySkipAt(t);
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
        public List<string> Problems(bool skipAnytimeAllowed = false)
        {
            var bad = new List<string>();
            void Check(bool ok, string text) { if (!ok) bad.Add(id + ": " + text); }
            Check(shots != null && shots.Length > 0, "no shots");
            if (bad.Count > 0) return bad;
            Check(!skipAnytime || skipAnytimeAllowed, "may be skipped at any time only if the data tables allow it");
            Check(SkipAfter >= 0 && SkipAfter < seconds, "may be skipped only while it is still playing");
            if (skipAnytime) Check(SkippableFromTheStart, "may be skipped from its first picture, so its first picture must be there once it may be skipped");
            // A finger held still skips only in a scene that may be skipped at any time, and only if there is one shot to look round in and one where the finger can be still.
            bool someLooks = false, someStill = false;
            foreach (var s in shots) { if (s.look > 0) someLooks = true; else someStill = true; }
            if (skipByHoldingAFinger && !skipAnytime) bad.Add(id + ": lets a finger skip it whenever the player likes, so it must say it may be skipped at any time");
            else if (skipByHoldingAFinger && !someLooks) bad.Add(id + ": says a finger held still may skip it, but has no shot where the player looks round");
            else if (skipByHoldingAFinger && !someStill) bad.Add(id + ": says a finger held still may skip it, but looks round in every shot, so a finger is always busy");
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
            foreach (var m in moves ?? new CutMove[0])
            {
                Curve(m.node, m.times, m.values, Check);
                Check(Array.IndexOf(Slides, m.what) >= 0 || m.what == "yaw" || m.what == "pitch" || m.what == "roll", "unknown move " + m.what);
                Check(m.every == 0 || m.every >= m.times[m.times.Length - 1] - m.times[0], m.node + " starts over before it is done");
            }
            foreach (var f in figures ?? new CutFigure[0]) Check(f.at != null && f.at.Length == 3 && f.until > f.from && f.turnAt >= f.from && f.turnSeconds > 0, "the figure " + f.model + " is not set up");
            foreach (var c in captions ?? new CutCaption[0]) Check(c.until - c.at >= 1.5f && c.until <= seconds, "caption " + c.line + " is too short or too late");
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

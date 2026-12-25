using System;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class MusicTests
    {
        static MusicSenses Calm => new MusicSenses { Playing = true, HisDistance = 999, Nerve = 100, Chapter = 1 };

        [Test]
        public void TheMusicStopsWhenHeIsNear()
        {
            var s = Calm; s.HisDistance = 15; s.Stalked = true;
            var m = MusicMix.For(s);
            Assert.AreEqual(0, m.Piano + m.Heart + m.Drone + m.Chase);
            Assert.Greater(m.Breath, 0);
        }

        [Test]
        public void AHuntBeatsSilenceAndComesInFast()
        {
            var s = Calm; s.HisDistance = 5; s.Hunted = true;
            var m = MusicMix.For(s);
            Assert.AreEqual(1, m.Chase);
            Assert.AreEqual(0, m.Piano);
            Assert.Less(m.FadeSeconds, 0.5f);
        }

        [Test]
        public void ChaseMusicPlaysOnlyInAHunt()
        {
            for (int nerve = 0; nerve <= 100; nerve += 10)
                for (int him = 1; him < 100; him += 7)
                {
                    var s = Calm; s.Nerve = nerve; s.HisDistance = him; s.Stalked = him % 2 == 0;
                    Assert.AreEqual(0, MusicMix.For(s).Chase);
                }
        }

        [Test]
        public void CalmMusicLeavesHalfTheTimeToTheTown()
        {
            int playing = 0;
            for (int loop = 0; loop < 8; loop++) { var s = Calm; s.MusicSeconds = (loop + 0.5) * MusicMix.LoopSeconds; if (MusicMix.For(s).Piano > 0) playing++; }
            Assert.AreEqual(4, playing);
        }

        [Test]
        public void NoLayerIsAskedToPassFullVolume()
        {
            foreach (bool hunted in new[] { false, true })
                foreach (float him in new[] { 5f, 50f, 999f })
                    foreach (float nerve in new[] { 10f, 90f })
                    {
                        var m = MusicMix.For(new MusicSenses { Playing = true, Hunted = hunted, HisDistance = him, Nerve = nerve, Chapter = 6 });
                        foreach (float v in new[] { m.Piano, m.Heart, m.Drone, m.Chase, m.Wind, m.Breath }) Assert.That(v, Is.InRange(0f, 1f));
                    }
        }
        // The loudness meter. The loud catch was measured at -34 dB on an emulator that measured it at -14 dB every other time (run 51677429988).
        static float[] Block(int seconds, float level) { var b = new float[seconds]; for (int i = 0; i < b.Length; i++) b[i] = level; return b; }
        static float[] AsItIs(int block) { return null; }

        [Test]
        public void TheMeterHearsFiftyMillisecondsOfSoundInABlockOfSilence()
        {
            var meter = new LoudnessMeter();
            var block = new float[4096]; // about 85 ms of stereo sound: nothing, then the slam of the loud catch, then nothing again
            for (int i = 800; i < 1820; i++) block[i] = 0.2f;
            meter.Hear(block);
            Assert.AreEqual(0.2f, meter.Take(), 0.02f, "the meter heard the whole block as one, so a silence beside a sound made the sound small");
        }

        [Test]
        public void TheMeterKeepsTheLoudestUntilItIsAskedAndThenBeginsAgain()
        {
            var meter = new LoudnessMeter();
            Assert.AreEqual(0, meter.Take());
            meter.Hear(Block(1024, 0.05f));
            meter.Hear(Block(1024, 0.3f));
            meter.Hear(Block(1024, 0.1f));
            Assert.AreEqual(0.3f, meter.Take(), 0.01f);
            Assert.AreEqual(0, meter.Take(), "what was taken is not taken twice");
            meter.Hear(Block(1024, 0.1f));
            meter.Hear(null); meter.Hear(new float[0]);
            Assert.AreEqual(0.1f, meter.Take(), 0.01f);
            for (int v = 0; v <= 10; v++)
            {
                meter.Hear(Block(2048, v / 10f));
                Assert.AreEqual(v / 10f, meter.Take(), 0.002f, "the level of a plain tone is read as itself, and never above full scale");
            }
        }

        [Test]
        public void TheMeterHearsOnTheSoundThreadWhileTheGameAsksOnItsOwn()
        {
            var meter = new LoudnessMeter();
            var done = false; float most = 0;
            var heard = new System.Threading.Thread(() => { var loud = Block(2048, 0.5f); for (int i = 0; i < 4000; i++) meter.Hear(loud); done = true; });
            heard.Start();
            while (!done) most = Math.Max(most, meter.Take());
            heard.Join();
            Assert.AreEqual(0.5f, most, 0.02f);
        }
        [Test]
        public void TheQuietCatchIsWellBelowTheLoudOneAndBothAreHeardOnTheSlowestMachine()
        {
            // Run 51686620455 and run 51677429988: the loud catch was measured as loud as the quiet ones ([-14, -20, -22] and [-34, -25, -24] dB).
            // So the catch is played here as the game plays it: the levels and shapes of the real recordings, blocks of sound as the sound thread hands them in, the first blocks late.
            var tones = new System.Collections.Generic.Dictionary<string, float[]> { { "sting_claim", Sting() }, { "breath", Breath() }, { "chalk_count", Chalk() } };
            var meter = new LoudnessMeter();
            float loudMost = -999, loudLeast = 999, quietLeast = 999, quietMost = -999, leastGap = 999, mostGap = -999, plainLoud = 0, plainQuiet = 0, plainQuietOld = 0, plainGapLeast = 999, plainGapMost = -999;
            float quietBreath = MusicMix.QuietBreath, quietChalk = MusicMix.QuietChalk; // as it was: 0.8 and 0.6 of full volume
            for (int n = 0; n < 12; n++) // the twelve ways he can be there
                for (int late = 0; late <= 3; late++) // how many frames the sound thread is behind: 0 to 0.3 s
                {
                    float staged = Staging.Of(n).Seconds;
                    float loud = CaughtHeard(true, staged, meter, tones, late);
                    float quiet = CaughtHeard(false, staged, meter, tones, late);
                    if (late == 0) { plainLoud = Math.Max(plainLoud, loud); plainQuiet = Math.Max(plainQuiet, quiet); MusicMix.QuietBreath = 0.8f; MusicMix.QuietChalk = 0.6f; plainQuietOld = Math.Max(plainQuietOld, CaughtHeard(false, staged, meter, tones, late)); MusicMix.QuietBreath = quietBreath; MusicMix.QuietChalk = quietChalk; }
                    loudMost = Math.Max(loudMost, loud); loudLeast = Math.Min(loudLeast, loud); quietMost = Math.Max(quietMost, quiet); quietLeast = Math.Min(quietLeast, quiet);
                    leastGap = Math.Min(leastGap, loud / quiet); mostGap = Math.Max(mostGap, loud / quiet); if (late == 0) { plainGapLeast = Math.Min(plainGapLeast, loud / quiet); plainGapMost = Math.Max(plainGapMost, loud / quiet); }
                }
            Assert.That(Decibels(plainLoud), Is.InRange(-18f, -15f), "with nothing late, the loud catch is heard at -16.4 dB here; measured from the files it is -11.6, and on the emulator -14");
            Assert.That(Decibels(plainQuietOld), Is.InRange(-27f, -24.5f), "and the quiet catch as it was made (full recordings) at -25.9 dB here; measured from the files it is -21.3");
            Assert.That(Decibels(plainQuiet), Is.InRange(-31f, -28.5f), "and as it is made now, turned down a little, at -29.7 dB here; measured from the files it is -25.2");
            Assert.Greater(Decibels(loudMost), -19f, "however short the staging and however late the sound thread, the loud catch is heard at -19 dB or more");
            Assert.Greater(Decibels(quietLeast), -31f, "and a quiet catch, when it is heard, is heard above -31 dB: nowhere near the -60 dB that the launch check calls silence");
            Assert.Greater(Decibels(leastGap), 6f, "a quiet catch is more than 6 dB below the loud one, as the launch check asks; the least, with the sound thread late, was " + Decibels(leastGap) + " dB");
            Assert.Greater(Decibels(plainGapLeast), 12f, "with nothing late it is at least 12 dB below, whatever the staging: " + Decibels(plainGapLeast) + " to " + Decibels(plainGapMost) + " dB");
            Assert.Less(Decibels(mostGap), 22f, "and the loud one is no further above the quiet than it must be, " + Decibels(mostGap) + " dB: still heard on a phone whose wind and river are at -25 dB");
        }

        [Test]
        public void TheLoudCatchLastsAsLongAsTheShortestStagingAndThenSome()
        {
            Assert.Greater(Staging.Shortest, 0.5f);
            Assert.Greater(MusicMix.LoudListen, Staging.Shortest + 0.29f, "a slow machine may be a few frames late with the first sound");
            for (int n = 0; n < 12; n++) Assert.LessOrEqual(Staging.Of(n).Seconds, 1.5f, "he is never there long enough for a loud catch to drag");
        }

        static float Decibels(float v) => (float)(20 * Math.Log10(v));

        // The real recordings, by the numbers measured from the files on 25 December (Docs/bugs/2026-12-25-hunt-escape-and-loudness.log):
        // the level of the loudest 50 ms of each stretch, in tenths of a second from the start of the file.
        static float[] Sting() => Recording(26, Stretch(0, -13.3f, 3), Stretch(3, -14.7f, 12), Stretch(15, -15.5f, 11));   // 2.6 s; -13.3 dB in its first 0.3 s, -14.7 to 1.5 s, then -15.5
        static float[] Breath() => Recording(10, Stretch(1, -23.2f, 4), Stretch(5, -25.7f, 4));                             // 1.0 s; -23.2 dB from 0.1 s to 0.5 s, then -25.7
        static float[] Chalk() => Recording(54, Stretch(0, -21.3f, 6), Stretch(6, -30.7f, 6), Stretch(12, -20.4f, 6), Stretch(18, -20.4f, 36)); // 5.4 s; about -20 dB, measured as it is heard at the player (26 m off and at 0.6 of full volume)

        /// <summary>One steady tone of a recording: it starts this many tenths of a second in, is this many dB loud, and lasts this many tenths.</summary>
        static (int From, float Db, int Tenths) Stretch(int from, float db, int tenths) { return (from, db, tenths); }

        /// <summary>A recording of this many tenths of a second, made of these steady tones. 4410 samples to a tenth. A sine wave is 3 dB above its own root mean square, so each is turned down by that.</summary>
        static float[] Recording(int tenths, params (int From, float Db, int Tenths)[] stretches)
        {
            var t = new float[4410 * tenths];
            foreach (var (from, db, length) in stretches) // the tone is a sine wave, which is 3 dB above its own root mean square, so it is turned down by that
            {
                float level = (float)Math.Pow(10, (db - 3) / 20); // 3 dB down
                Assert.LessOrEqual(from + length, tenths, "a stretch must lie inside the recording");
                for (int i = 4410 * from; i < 4410 * (from + length); i++) t[i] = level * (float)Math.Sin(2 * Math.PI * 220 * i / 44100);
            }
            return t;
        }

        /// <summary>
        /// Plays a catch the way Tallyman.Take does, on a clock of 0.1 s frames and blocks of 4096 samples (85 ms) that the sound thread hands in.
        /// late: how many frames the sound thread is behind, so the new sound is missing from the first blocks. Returns what "heard at" would say, as a plain number.
        /// </summary>
        static float CaughtHeard(bool loud, float staged, LoudnessMeter meter, System.Collections.Generic.Dictionary<string, float[]> tones, int late)
        {
            const int Rate = 44100, BlockSamples = 4096, Frame = Rate / 10; // 85 ms of sound, 100 ms
            var playing = new System.Collections.Generic.List<(float[] Sound, int At, float Volume)>(); // one sample per step; a block is handed in when its last sample is due
            var claim = MusicMix.Claim(loud, staged);
            int now = 0, blocks = 0, from = 0; float peak = 0;
            void Until(int samples)
            {
                while (now < samples)
                {
                    now = Math.Min(samples, now + Frame);
                    while (now >= (blocks + 1) * BlockSamples)
                    {
                        // The sound thread runs beside the game: a block is handed in when its last sample is due. The first late frames of the newest sound are not in it yet.
                        int of = blocks * BlockSamples;
                        var block = new float[BlockSamples];
                        for (int s = 0; s < playing.Count; s++)
                        {
                            var (sound, began, volume) = playing[s];
                            long k = of - began; bool newest = s == playing.Count - 1;
                            for (int i = 0; i < BlockSamples; i++)
                            {
                                long j = k + i;
                                if (j < 0 || j >= sound.Length || (newest && j < late * Frame)) continue;
                                block[i] += sound[j] * volume;
                            }
                        }
                        meter.Hear(block); blocks++;
                    }
                    if (blocks > from + late) peak = Math.Max(peak, meter.Take()); // the game asks once a frame; what came before, and the late part of the new sound, is not counted
                }
            }
            meter.Take(); // what came before does not count
            if (loud) playing.Add((tones["sting_claim"], now, claim.Sting));
            else playing.Add((tones["breath"], now, claim.Breath));
            from = blocks;
            Until(now + Frame); // the frame the sound began in
            if (loud) Until(now + (int)(claim.Seconds * Rate) - Frame);
            else { Until(now + Rate / 2 - Frame); playing.Add((tones["chalk_count"], now, claim.Chalk)); Until(now + (int)((claim.Seconds - 0.5f) * Rate)); }
            return peak;
        }

    }
}

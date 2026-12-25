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
    }
}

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
    }
}

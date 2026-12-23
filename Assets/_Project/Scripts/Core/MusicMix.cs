using System;

namespace Nightpost.Core
{
    /// <summary>What the sound has to react to this frame.</summary>
    public struct MusicSenses
    {
        public bool Playing;        // false in menus, cards and travel
        public bool Hunted;         // he is running at the player
        public bool Stalked;        // he is following, listening or searching
        public float HisDistance;   // metres, 999 when he is not there
        public float Nerve;         // 0..100
        public int Chapter;
        public double MusicSeconds; // time since the music clock started
    }

    /// <summary>Volume of each layer, 0..1. Tools/make-audio.py measures its loudness with these same numbers.</summary>
    public struct MusicLevels
    {
        public float Piano, Heart, Drone, Chase, Wind, Breath, HeartbeatGap; // the gap is in seconds, 0 for none
        public float FadeSeconds;
    }

    /// <summary>
    /// The music rules. Four layers share one 32 second clock, so any of them can fade in at any moment and still be in time.
    /// When he is close but not hunting, the music stops: silence is the warning.
    /// </summary>
    public static class MusicMix
    {
        public const double LoopSeconds = 32;
        public const float NearMetres = 20;

        public static MusicLevels For(in MusicSenses s)
        {
            if (!s.Playing) return new MusicLevels { Piano = 0.35f, Wind = 0.35f, FadeSeconds = 1.5f };
            if (s.Hunted) return new MusicLevels { Heart = 0.8f, Chase = 1, Wind = 0.65f, HeartbeatGap = 0.6f, FadeSeconds = 0.35f };
            if (s.HisDistance < NearMetres) return new MusicLevels { Wind = 0.6f, Breath = 0.7f, HeartbeatGap = 1.2f, FadeSeconds = 1.2f };
            if (s.Stalked || s.Nerve < 55) return new MusicLevels { Piano = 0.5f, Heart = 0.9f, Drone = 1, Wind = 1, HeartbeatGap = s.Nerve < 30 ? 1.1f : 0, FadeSeconds = 5 };
            // Calm: two loops of piano, then two with none, so the town can be heard. From chapter 5 the drone never quite leaves.
            bool rest = (long)Math.Floor(s.MusicSeconds / LoopSeconds) % 4 >= 2;
            return new MusicLevels { Piano = rest ? 0 : 1, Heart = rest ? 0 : 0.5f, Drone = s.Chapter >= 5 ? 0.35f : 0, Wind = 1, FadeSeconds = 6 };
        }
    }
}

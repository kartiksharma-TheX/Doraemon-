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

    /// <summary>What a catch sounds like, and for how long it is listened to.</summary>
    public struct ClaimSound
    {
        /// <summary>The one loud moment: he is there, and the full sting hits with him. 0 for a quiet catch.</summary>
        public float Sting;
        /// <summary>The dark, the closed eyes, the breath, and the chalk.</summary>
        public float Breath, Chalk;
        public float Seconds;
    }

    /// <summary>
    /// The music rules. Four layers share one 32 second clock, so any of them can fade in at any moment and still be in time.
    /// When he is close but not hunting, the music stops: silence is the warning.
    /// </summary>
    public static class MusicMix
    {
        public const double LoopSeconds = 32;
        public const float NearMetres = 20;
        /// <summary>
        /// What the quiet catch is made of, of full volume. With the full recordings (0.8 and 0.6), measured from the files, a quiet catch is heard at -21 dB against a loud one of -12.
        /// Turned down, it is heard at -25 dB against -12, and still far above the silence the launch check calls -60.
        /// </summary>
        public static float QuietBreath = 0.5f, QuietChalk = 0.4f; // settable so that a test can play the old levels beside the new
        /// <summary>How long the quiet catch is listened to after the chalk begins.</summary>
        public const float QuietListen = 1.4f;
        /// <summary>The least time the loud catch is listened to: the sound outlasts even the shortest staging ("too close", 0.6 s), so a slow machine cannot miss the hit.</summary>
        public const float LoudListen = 0.9f;

        /// <summary>
        /// What is heard when he has the player. The loud one lasts as long as the staging of that catch shows him, and its sound
        /// runs a little longer than the shortest staging, so that the hit is heard even on the slowest machine.
        /// </summary>
        public static ClaimSound Claim(bool loud, float stagedSeconds)
            => loud ? new ClaimSound { Sting = 1, Seconds = Math.Max(stagedSeconds, LoudListen) }
                    : new ClaimSound { Breath = QuietBreath, Chalk = QuietChalk, Seconds = 0.5f + QuietListen };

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

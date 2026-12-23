using System;

namespace Nightpost.Core
{
    public enum TallyState { Absent, Tallying, Shadowing, Listening, Searching, Pursuing, Claiming, Withdrawing }

    public struct TallySenses
    {
        public float Distance;         // metres to the player
        public bool SeesPlayer;        // clear line of sight inside his view
        public bool PlayerWatchesHim;  // he is on the player's screen, unobstructed
        public float NoiseRadius;      // how far the player's last sound carries
        public float Light;            // 0 dark .. 1 fully lit
        public bool Crouched;
        public bool Hidden;            // inside a hiding place
        public bool Truce;             // dialogue, cutscene, play phase or map grace
    }

    /// <summary>
    /// Decides what the Tallyman does; the Unity agent only carries it out. He is frightening
    /// because he is patient: most of his time goes to counting from a distance.
    /// </summary>
    public sealed class TallymanBrain
    {
        public const float ClaimRange = 1.6f, SightRange = 24f, LoseSightSeconds = 6f, MinSpawnDistance = 12f;

        public TallyState State { get; private set; } = TallyState.Absent;
        public float Suspicion { get; private set; }
        public float NerveDrainPerSecond { get; private set; }
        /// <summary>A chalk scrape. Always plays at least WarnSeconds before he can pursue.</summary>
        public event Action Warned;
        public const float WarnSeconds = 1.5f;

        float inState, unseen, watched;
        bool warned;

        public float Speed(int chapter)
        {
            switch (State)
            {
                case TallyState.Tallying: return 1.1f;
                case TallyState.Shadowing: return 1.6f;
                case TallyState.Searching: return 2.4f;
                case TallyState.Pursuing: return 4.6f + 0.2f * Math.Min(6, chapter);
                default: return 0;
            }
        }

        public void Wake() { if (State == TallyState.Absent) Go(TallyState.Tallying); }
        public void Banish() => Go(TallyState.Withdrawing);

        void Go(TallyState s)
        {
            State = s; inState = 0; unseen = 0; watched = 0;
            if (s != TallyState.Listening && s != TallyState.Pursuing) warned = false;
        }

        public TallyState Tick(float dt, in TallySenses n, int chapter)
        {
            inState += dt;
            NerveDrainPerSecond = 0;
            if (State == TallyState.Absent) return State;

            if (n.Truce)
            {
                Suspicion = Math.Max(0, Suspicion - dt);
                if (State == TallyState.Pursuing || State == TallyState.Searching || State == TallyState.Listening)
                    Go(TallyState.Tallying);
                return State;
            }

            bool sees = n.SeesPlayer && !n.Hidden && n.Distance <= SightRange;
            bool hears = n.NoiseRadius >= n.Distance;
            float gain = 0;
            if (sees)
                gain = (1.2f - n.Distance / SightRange) * (0.35f + 0.65f * n.Light)
                     * (n.Crouched ? 0.5f : 1f) * (0.45f + 0.08f * chapter);
            if (hears) gain += 0.35f;
            Suspicion = Clamp01(Suspicion + (gain > 0 ? gain : -0.12f) * dt);

            if (n.PlayerWatchesHim && !n.Hidden)
            {
                watched += dt;
                NerveDrainPerSecond = watched > 3f ? 9f : 2f;
            }
            else watched = 0;

            switch (State)
            {
                case TallyState.Tallying:
                    if (Suspicion > 0.55f) BeginListening();
                    else if (inState > 20f && n.Distance < 60f && !n.PlayerWatchesHim) Go(TallyState.Shadowing);
                    break;
                case TallyState.Shadowing:
                    if (watched > 3f) Go(TallyState.Withdrawing);
                    else if (Suspicion > 0.6f) BeginListening();
                    else if (inState > 45f) Go(TallyState.Tallying);
                    break;
                case TallyState.Listening:
                    if (inState >= WarnSeconds)
                    {
                        if (Suspicion >= 0.9f && sees) Go(TallyState.Pursuing);
                        else if (inState > 4f) Go(Suspicion > 0.35f ? TallyState.Searching : TallyState.Tallying);
                    }
                    break;
                case TallyState.Searching:
                    if (Suspicion >= 0.9f && sees) BeginListening();
                    else if (inState > 18f && Suspicion < 0.3f) Go(TallyState.Tallying);
                    break;
                case TallyState.Pursuing:
                    unseen = sees ? 0 : unseen + dt;
                    if (n.Distance <= ClaimRange && !n.Hidden) Go(TallyState.Claiming);
                    else if (unseen >= LoseSightSeconds) { Suspicion = 0.5f; Go(TallyState.Searching); }
                    break;
                case TallyState.Claiming:
                    if (inState > 1.2f) Go(TallyState.Withdrawing);
                    break;
                case TallyState.Withdrawing:
                    Suspicion = 0;
                    if (inState > 25f) Go(TallyState.Tallying);
                    break;
            }
            return State;
        }

        void BeginListening()
        {
            Go(TallyState.Listening);
            if (!warned) { warned = true; Warned?.Invoke(); }
        }

        static float Clamp01(float v) => v < 0 ? 0 : v > 1 ? 1 : v;
    }
}

using System;

namespace Nightpost.Core
{
    /// <summary>
    /// Dormant: only a sound, until the story wakes him. Wander: walks the roads. Stalk: stands or follows at the edge of sight, back turned.
    /// Listen: stops, head tilted, after a chalk scrape. Hunt: searches where he last knew the player was. Chase: runs. Jumpscare: has the player.
    /// Vanish: gone at once. Reset: waits far away.
    /// </summary>
    public enum TallyState { Dormant, Wander, Stalk, Listen, Hunt, Chase, Jumpscare, Vanish, Reset }

    public struct TallySenses
    {
        public float Distance;         // metres to the player, 999 while he is nowhere
        public bool SeesPlayer;        // clear line of sight inside his view
        public bool EasySeen;          // the player's lamp is on, or the player runs: seen from further away
        public bool PlayerWatchesHim;  // he is in the middle of the player's screen, unobstructed
        public float Noise;            // how far the player's last sound carries, less what the walls took
        public float Light;            // on the player, 0 dark .. 1 fully lit
        public float Nerve;            // 0 brings him
        public bool Crouched;
        public bool Hidden;            // inside a hiding place
        public bool LampOnHim;         // slows his search, and gives the player away
        public bool Truce;             // dialogue, cutscene, travel, map, and the grace period after them
    }

    /// <summary>
    /// Decides what the Tallyman does; the Unity agent only carries it out. He is frightening because he is patient:
    /// most of his time goes to walking and watching. The promises to the player are kept here, where tests can attack them:
    /// a warning at least WarnSeconds before every chase and every catch, never in a truce, and a rest after each escape and each catch.
    /// </summary>
    public sealed class TallymanBrain
    {
        public const float ClaimRange = 1.6f, SightRange = 18, EasySightRange = 25, StalkDistance = 10;
        public const float WarnSeconds = 1.5f, LoseSightSeconds = 6, StareSeconds = 3, CatchRest = 20, EscapeRest = 15;
        /// <summary>Whoever goes behind a wall in front of his eyes, nearer than this, has not hidden.</summary>
        public const float SeesHidingWithin = 9;
        /// <summary>Half the angle he sees, as the cosine Unity's dot product gives. 100 degrees in all.</summary>
        public const float ViewCosine = 0.643f;

        public TallyState State { get; private set; } = TallyState.Dormant;
        public float Suspicion { get; private set; }
        public float NerveDrainPerSecond { get; private set; }
        /// <summary>He has no body right now.</summary>
        public bool Gone => State == TallyState.Dormant || State == TallyState.Vanish || State == TallyState.Reset;
        /// <summary>How near the player he may next appear. Far after a catch, and never close.</summary>
        public float AppearFrom => sinceCatch < CatchRest + 40 ? 60 : Mix(48, 28, pressure);

        /// <summary>The chalk scrape.</summary>
        public event Action Warned;
        /// <summary>He has the player. Call Release when that is over.</summary>
        public event Action Caught;

        float inState, unseen, watched, sinceWarn = 999, sinceCatch = 999, sinceEscape = 999, pressure;
        bool coming; // the player's nerve is gone, so he comes from wherever he is

        /// <summary>How hard he pushes, 0 to 1: later chapters, and later in the hour.</summary>
        public static float Pressure(int chapter, double secondsIntoPart) => Clamp01((chapter - 1) * 0.14f + 0.3f * Clamp01((float)(secondsIntoPart / StoryClock.PartSeconds)));

        public static float ChaseSpeed(int chapter) => 5.42f + 0.13f * Math.Min(6, chapter);

        /// <summary>The locked escalation, shared by runtime movement and route planning.</summary>
        public static float ChaseSpeed(int chapter, DifficultyTier tier, int yumeMochiEaten)
        {
            float baseSpeed = ChaseSpeed(1) * HardcoreRules.ChaseSpeedMultiplier(tier, chapter);
            return baseSpeed * (1 + HardcoreRules.YumeMochiSpeedBonus(tier, yumeMochiEaten));
        }

        public float Speed(int chapter)
        {
            switch (State)
            {
                case TallyState.Wander: return 1.4f;
                case TallyState.Stalk: return 1.8f;
                case TallyState.Hunt: return slowed ? 2.1f : 2.7f;
                case TallyState.Chase: return ChaseSpeed(chapter);
                default: return 0;
            }
        }

        /// <summary>Drive 23 chase curve plus the permanent yume-mochi cost; the legacy Speed(chapter) remains for old callers.</summary>
        public float Speed(int chapter, DifficultyTier tier, int yumeMochiEaten)
        {
            if (State != TallyState.Chase) return Speed(chapter);
            return ChaseSpeed(chapter, tier, yumeMochiEaten);
        }
        bool slowed;

        public void Wake() { if (State == TallyState.Dormant) Go(TallyState.Wander); }

        /// <summary>He leaves at once: after a catch, when the player travels, and after loading.</summary>
        public void Release() { if (State != TallyState.Dormant) { Suspicion = 0; Go(TallyState.Vanish); } }

        /// <summary>Back to the beginning, for a new game or a loaded one.</summary>
        public void Forget() { Suspicion = 0; Go(TallyState.Dormant); sinceWarn = sinceCatch = sinceEscape = 999; }

        void Go(TallyState s) { State = s; inState = 0; unseen = 0; watched = 0; if (s != TallyState.Listen) coming = false; }

        public TallyState Tick(float dt, in TallySenses n, int chapter, double secondsIntoPart)
            => TickCore(dt, in n, chapter, secondsIntoPart, DifficultyTier.STORY, false);

        /// <summary>Hardcore tick: pressure changes here, never the story or twist delivery.</summary>
        public TallyState Tick(float dt, in TallySenses n, int chapter, double secondsIntoPart, DifficultyTier tier)
            => TickCore(dt, in n, chapter, secondsIntoPart, tier, true);

        TallyState TickCore(float dt, in TallySenses n, int chapter, double secondsIntoPart, DifficultyTier tier, bool hardcore)
        {
            NerveDrainPerSecond = 0;
            if (State == TallyState.Dormant || State == TallyState.Jumpscare) return State;
            inState += dt; sinceWarn += dt; sinceCatch += dt; sinceEscape += dt;
            pressure = Pressure(chapter, secondsIntoPart);
            slowed = n.LampOnHim;
            float listenSeconds = hardcore ? HardcoreRules.ListenSeconds(tier, chapter) : 3.5f;
            float huntSeconds = hardcore ? HardcoreRules.HuntWindowSeconds(tier, chapter, secondsIntoPart) : 40;

            if (n.Truce)
            {
                Suspicion = Math.Max(0, Suspicion - dt);
                if (!Gone && State != TallyState.Wander) Go(TallyState.Wander);
                else if (State == TallyState.Wander) inState = 0; // he does not start to stalk the moment a letter is closed
                return State;
            }
            if (State == TallyState.Vanish) { if (inState >= 1.5f) Go(TallyState.Reset); return State; }
            if (State == TallyState.Reset) { if (inState >= 8 && sinceCatch >= CatchRest) Go(TallyState.Wander); return State; }

            bool sees = Notice(dt, n, chapter);
            bool mayTake = sinceCatch >= CatchRest && sinceEscape >= EscapeRest;

            if (n.PlayerWatchesHim && !n.Hidden)
            {
                watched += dt;
                NerveDrainPerSecond = watched > StareSeconds ? 20 : 2;
            }
            else watched = 0;

            if (n.Nerve <= 0 && mayTake && State != TallyState.Listen && State != TallyState.Chase) { Listen(); coming = true; }

            switch (State)
            {
                case TallyState.Wander:
                    if (Suspicion > 0.55f) Listen();
                    else if (inState > Mix(40, 15, pressure) && n.Distance < 70 && !n.PlayerWatchesHim) Go(TallyState.Stalk);
                    break;
                case TallyState.Stalk:
                    if (watched > StareSeconds + 0.5f) { Suspicion = 0; Go(TallyState.Vanish); }
                    else if (Suspicion > 0.6f) Listen();
                    else if (inState > 45) Go(TallyState.Wander);
                    break;
                case TallyState.Listen:
                    if (sinceWarn < WarnSeconds) break;
                    if (coming)
                    {
                        if (n.Nerve <= 0) Catch(); else Go(TallyState.Hunt);
                    }
                    else if (Suspicion >= 0.9f && sees && mayTake) Go(TallyState.Chase);
                    else if (inState > listenSeconds) Go(Suspicion > 0.35f ? TallyState.Hunt : TallyState.Wander);
                    break;
                case TallyState.Hunt:
                    if (Suspicion >= 0.9f && sees && mayTake) Listen();
                    else if (inState > huntSeconds || (inState > 14 && Suspicion < 0.3f)) { Suspicion = Math.Min(Suspicion, 0.3f); Go(TallyState.Wander); }
                    break;
                case TallyState.Chase:
                    unseen = sees ? 0 : unseen + dt;
                    if (n.Distance <= ClaimRange && !n.Hidden) Catch();
                    else if (unseen >= LoseSightSeconds) { Suspicion = 0.5f; sinceEscape = 0; Go(TallyState.Hunt); }
                    break;
            }
            return State;
        }

        // Returns whether he sees the player now, and moves his suspicion.
        bool Notice(float dt, in TallySenses n, int chapter)
        {
            if (State == TallyState.Stalk && n.Noise < n.Distance) { Suspicion = Math.Max(0, Suspicion - 0.12f * dt); return false; } // his back is turned
            float range = State == TallyState.Chase ? 60 : n.EasySeen ? EasySightRange : SightRange;
            bool sees = State != TallyState.Stalk && n.SeesPlayer && !n.Hidden && n.Distance <= range;
            float gain = 0;
            if (sees)
                gain = (1.2f - n.Distance / range) * (0.35f + 0.65f * n.Light) * (n.Crouched ? 0.5f : 1)
                     * (0.45f + 0.08f * chapter) * (1 + 0.4f * pressure);
            if (n.Noise >= n.Distance) gain += 0.35f;
            if (n.LampOnHim && n.Distance <= EasySightRange) gain += 0.2f;
            Suspicion = Clamp01(Suspicion + (gain > 0 ? gain : State == TallyState.Listen ? -0.03f : -0.12f) * dt); // what stopped him he goes to look for, even if it is quiet now
            return sees;
        }

        void Listen()
        {
            Go(TallyState.Listen);
            sinceWarn = 0;
            Warned?.Invoke();
        }

        void Catch()
        {
            Go(TallyState.Jumpscare);
            Suspicion = 0; sinceCatch = 0;
            Caught?.Invoke();
        }

        static float Clamp01(float v) => v < 0 ? 0 : v > 1 ? 1 : v;
        static float Mix(float a, float b, float k) => a + (b - a) * k;
    }

    /// <summary>How fast the player goes. In Core because the chase is only fair if these and the Tallyman's speed fit together.</summary>
    public static class Gait
    {
        public const float Walk = 2.6f, Run = 5.6f, Burst = 7, Crouch = 1.4f, BurstSeconds = 2, RunTire = 11;
        public const float MaxEscapeRouteMetres = 25;

        /// <summary>A route is fair only inside the Drive 23 distance floor and with enough lead to hide unseen.</summary>
        public static bool IsFairEscapeRoute(float metres, float lead)
            => metres > 0 && metres <= MaxEscapeRouteMetres && lead > TallymanBrain.SeesHidingWithin
               && !float.IsNaN(metres) && !float.IsInfinity(metres)
               && !float.IsNaN(lead) && !float.IsInfinity(lead);

        /// <summary>The first two seconds of a chase give the player a burst of speed.</summary>
        public static float Speed(bool running, bool crouched, bool walking, float sinceChase, bool winded)
            => crouched ? Crouch : !running || winded ? Walk : sinceChase < BurstSeconds ? Burst : Run;

        /// <summary>
        /// The least distance he can be away when a chased player has run this many metres to a hiding place that lies hisWay metres from him,
        /// whatever corners he cuts. A twentieth of the way is lost in bends.
        /// </summary>
        public static float LeadOnArrival(float metres, float hisWay, float hisSpeed)
        {
            float burst = Burst * BurstSeconds, way = metres * 1.05f;
            float seconds = way <= burst ? way / Burst : BurstSeconds + (way - burst) / Run;
            return hisWay - hisSpeed * seconds;
        }
    }

    /// <summary>Where he walks when nothing has caught his attention: from one stretch of road to the next.</summary>
    public static class Patrol
    {
        public const float Near = 26, Far = 60;
        const float Every = 20;
        static (float X, float Z)[] posts;
        static object from;

        static (float X, float Z)[] Posts
        {
            get
            {
                var roads = TownPlan.Roads;
                if (posts != null && ReferenceEquals(from, roads)) return posts;
                from = roads;
                var all = new System.Collections.Generic.List<(float, float)>();
                foreach (var r in roads)
                {
                    float dx = r.B.X - r.A.X, dz = r.B.Z - r.A.Z;
                    int n = Math.Max(1, (int)(Math.Sqrt(dx * dx + dz * dz) / Every));
                    for (int i = 0; i <= n; i++) all.Add((r.A.X + dx * i / n, r.A.Z + dz * i / n));
                }
                return posts = all.ToArray();
            }
        }

        /// <summary>The next post: between near and far metres from the player, and not a long walk from him. pick(n) gives 0 to n-1.</summary>
        public static bool Next(float playerX, float playerZ, float hisX, float hisZ, float near, float far, Func<int, int> pick, out float x, out float z)
        {
            x = z = 0; float best = float.MaxValue;
            var all = Posts;
            for (int i = 0; i < all.Length; i++)
            {
                float d = Gap(all[i].X, all[i].Z, playerX, playerZ);
                if (d < near || d > far + 40) continue;
                float walk = Gap(all[i].X, all[i].Z, hisX, hisZ);
                float cost = Math.Abs(walk - 25) + (d > far ? (d - far) * 3 : 0) + pick(30); // about 25 m at a time, so that he goes somewhere
                if (cost < best) { best = cost; x = all[i].X; z = all[i].Z; }
            }
            return best < float.MaxValue;
        }

        static float Gap(float ax, float az, float bx, float bz) => (float)Math.Sqrt((ax - bx) * (ax - bx) + (az - bz) * (az - bz));
    }

    /// <summary>One way for him to be suddenly there. No two are alike, so none becomes routine.</summary>
    public readonly struct Staging
    {
        public readonly string Name;
        /// <summary>From: degrees round from where the player looked. Height: of the slate against the eyes. Lean: roll of the picture. Near: metres.</summary>
        public readonly float From, Height, Lean, Near, Seconds;

        Staging(string name, float from, float height, float lean, float near, float seconds) { Name = name; From = from; Height = height; Lean = lean; Near = near; Seconds = seconds; }

        static readonly Staging[] all =
        {
            new Staging("in front", 0, 0, 0, 0.54f, 0.9f), new Staging("behind", 180, 0, -4, 0.5f, 1.1f), new Staging("from above", 10, 0.45f, 0, 0.5f, 0.9f),
            new Staging("over the left shoulder", -120, 0.1f, 9, 0.47f, 1), new Staging("from below", 0, -0.5f, 0, 0.54f, 1), new Staging("the slow turn", 180, 0.15f, 0, 0.8f, 1.4f),
            new Staging("over the right shoulder", 120, 0.1f, -9, 0.48f, 1), new Staging("too close", 0, 0.05f, 3, 0.45f, 0.6f), new Staging("the stoop", -35, 0.35f, 14, 0.52f, 1.1f),
            new Staging("beside", 90, 0, 0, 0.49f, 0.8f), new Staging("the reach", 25, -0.2f, -14, 0.72f, 1.2f), new Staging("the last count", 180, 0.3f, 6, 0.46f, 1.3f)
        };

        /// <summary>The shortest time he is shown: "too close".</summary>
        public static float Shortest { get { float s = 99; foreach (var one in all) s = Math.Min(s, one.Seconds); return s; } }

        public static Staging Of(int n) => all[n % all.Length];
    }
}

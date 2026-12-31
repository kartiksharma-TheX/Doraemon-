using System.Collections;
using System.Collections.Generic;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.AI;

namespace Nightpost.Game
{
    /// <summary>
    /// The Tallyman's body: a very tall clerk in a long coat, with a slate where a face should be. Tools/models/tallyman.py makes him.
    /// TallymanBrain decides; this class senses, walks, moves the bones and stages the moment he catches the player.
    /// </summary>
    public sealed class Tallyman : MonoBehaviour
    {
        // The speed each clip was made for. Played at the speed he really moves, his feet do not slide.
        public const float WalkClip = 1.4f, SearchClip = 2.6f, RunClip = 6;
        const float NoiseThroughWall = 3, NearestAppearance = 8;
        const int RunSeed = 1961;

        public readonly TallymanBrain Brain = new TallymanBrain();
        public bool Hunting => Brain.State == TallyState.Chase || Brain.State == TallyState.Jumpscare;
        public bool Present => figure != null && figure.activeSelf;
        /// <summary>Since the last chase began; it gives the player a short burst of speed.</summary>
        public float ChaseSeconds => Brain.State == TallyState.Chase ? Time.time - chaseFrom : 999;
        /// <summary>The launch check reads what he does from the log.</summary>
        public System.Action<string> Tell;

        GameRoot game;
        NavMeshAgent agent;
        AudioSource voice;
        GameObject figure;
        Transform face;
        Animation body;
        Light glare;
        readonly Dictionary<string, AnimationState> clips = new Dictionary<string, AnimationState>();
        readonly RaycastHit[] walls = new RaycastHit[16];
        Vector3 lastKnown, stareAt;
        float nextPlan, chaseFrom, pauseUntil, lastWarned = -99, lastSaw = -99, stepPhase;
        bool seenHiding, wasHidden;
        TallyState last;
        string playing;
        System.Random rng = new System.Random(RunSeed);
        bool touring;

        public void Setup(GameRoot root)
        {
            game = root;
            figure = Instantiate(Resources.Load<GameObject>("Characters/Tallyman"), transform, false);
            figure.name = "Figure";
            foreach (var t in figure.GetComponentsInChildren<Transform>()) t.gameObject.layer = 2; // sight checks pass through him
            var skin = figure.GetComponentInChildren<SkinnedMeshRenderer>();
            var paints = skin.sharedMaterials;
            for (int i = 0; i < paints.Length; i++) paints[i] = game.World.Paint(paints[i].name);
            skin.sharedMaterials = paints;
            skin.updateWhenOffscreen = true; // his arms reach further than the box he was made in
            body = figure.GetComponent<Animation>();
            body.playAutomatically = false;
            foreach (AnimationState s in body)
            {
                string name = s.name.Substring(s.name.LastIndexOf('|') + 1);
                s.wrapMode = name == "Reach" ? WrapMode.ClampForever : WrapMode.Loop;
                clips[name] = s;
            }
            face = new GameObject("Face").transform;
            face.position = transform.TransformPoint(0, 2.195f, 0.19f);
            face.SetParent(System.Array.Find(skin.bones, b => b.name == "Head"), true);

            glare = Atmosphere.Current.AddLight(new GameObject("Glare"), LightType.Spot, 34, 4, new Color(1f, 0.86f, 0.68f));
            glare.transform.SetParent(transform, false);
            glare.spotAngle = 110; glare.innerSpotAngle = 40; glare.shadows = LightShadows.None; glare.enabled = false;

            voice = Sfx.Speaker(gameObject, 5, 70);
            Brain.Warned += () => { lastWarned = Time.time; voice.PlayOneShot(Sfx.Clip("chalk_warn")); };
            Brain.Caught += () => StartCoroutine(Take());
            figure.SetActive(false);
        }

        /// <summary>Sends him away: used after travel.</summary>
        public void Dismiss() { Brain.Release(); Hide(); }

        /// <summary>For a new game or a loaded one: he waits until the story has him walk again.</summary>
        public void Forget() { Brain.Forget(); Hide(); }

        void Hide()
        {
            figure.SetActive(false); playing = null; glare.enabled = false;
            if (agent != null) agent.enabled = false;
        }

        // ---- what he notices ----

        void Update()
        {
            if (game == null) return;
            // Tour.Run sets Touring before its first frame. Reset only on that edge: loading a save must not restart the run's random sequence.
            if (game.Touring && !touring) rng = new System.Random(RunSeed);
            touring = game.Touring;
            if (posed || staged) return;
            if (game.Mode != GameMode.Playing) { if (agent != null && agent.enabled && agent.isOnNavMesh) agent.isStopped = true; return; }
            if (game.Story.Met.Contains("tallyman")) Brain.Wake();
            if (Brain.State == TallyState.Dormant) return;

            var player = game.Player;
            var eye = player.View.transform.position;
            var at = Present ? face.position : transform.position;
            bool present = Present;
            float distance = present ? World.Flat(transform.position, player.transform.position) : 999;
            bool clear = present && distance < 70 && !Physics.Linecast(at, eye);
            var toPlayer = (eye - at).normalized;
            float onScreen = Vector3.Dot(player.View.transform.forward, -toPlayer);
            bool sees = clear && Vector3.Dot(transform.forward, new Vector3(toPlayer.x, 0, toPlayer.z).normalized) > TallymanBrain.ViewCosine;
            bool watched = clear && onScreen > 0.86f;

            // Going behind a crate in front of his eyes is no hiding place.
            if (player.Hidden && !wasHidden) seenHiding = Brain.State == TallyState.Chase && Time.time - lastSaw < 0.6f && distance < TallymanBrain.SeesHidingWithin;
            wasHidden = player.Hidden;

            float noise = player.Noise;
            if (noise > 0 && present && distance < noise)
            {
                int n = Physics.RaycastNonAlloc(eye, -toPlayer, walls, Vector3.Distance(eye, at));
                noise -= n * NoiseThroughWall;
            }
            bool hidden = player.Hidden && !seenHiding;
            var state = Brain.Tick(Time.deltaTime, new TallySenses
            {
                Distance = distance, SeesPlayer = sees, EasySeen = player.LampOn || player.Running, PlayerWatchesHim = watched,
                Noise = noise, Light = player.LightOnMe(), Nerve = game.Story.Vitals.Nerve, Crouched = player.Crouched, Hidden = hidden,
                LampOnHim = player.LampOn && clear && distance < 25 && onScreen > 0.83f, Truce = game.Truce
            }, game.Story.Chapter, game.Story.SecondsIntoPart, game.Story.Difficulty);
            if (Brain.NerveDrainPerSecond > 0) game.Story.Vitals.Unnerve(Brain.NerveDrainPerSecond * Time.deltaTime);
            if (sees && !hidden) lastSaw = Time.time;
            if (sees && !hidden || noise >= distance) lastKnown = player.transform.position;

            if (state != last)
            {
                Tell?.Invoke(last + " > " + state + " at " + distance.ToString("0.0") + " m, warned " + (Time.time - lastWarned).ToString("0.00") + " s ago, ground " + (present ? OffGround() : 0).ToString("0.00"));
                last = state; nextPlan = 0; pauseUntil = 0;
                if (state == TallyState.Chase) { chaseFrom = Time.time; lastKnown = player.transform.position; }
            }
            if (state == TallyState.Jumpscare) return; // Take has it
            if (Brain.Gone)
            {
                if (present) { if (clear && onScreen > 0.4f) game.Ui.Blink(); Hide(); }
                return;
            }
            if (!present || distance > 85 || !agent.isOnNavMesh) { TryAppear(player); return; }
            Walk(state, player, distance, watched);
        }

        // How far his soles are from the ground beneath him.
        float OffGround() => Physics.Raycast(transform.position + Vector3.up, Vector3.down, out var hit, 6) ? transform.position.y - hit.point.y : 9;

        // ---- where he goes ----

        void Walk(TallyState state, PlayerRig player, float distance, bool watched)
        {
            agent.isStopped = false;
            agent.speed = Brain.Speed(game.Story.Chapter, game.Story.Difficulty, game.Story.Hardcore.yumeMochiEaten) * (state == TallyState.Stalk && !watched ? 1.6f : 1); // he gains ground while nobody looks
            if (Time.time >= nextPlan) { nextPlan = Time.time + (state == TallyState.Chase ? 0.2f : 1); Plan(state, player.transform.position, player.Yaw, distance); }

            float speed = agent.velocity.magnitude;
            if (speed < 0.15f)
            {
                var way = state == TallyState.Stalk ? transform.position - player.transform.position // his back to the player
                        : state == TallyState.Listen || state == TallyState.Hunt || state == TallyState.Chase ? lastKnown - transform.position : stareAt - transform.position;
                way.y = 0;
                if (way.sqrMagnitude > 0.1f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(way), (state == TallyState.Listen ? 150 : 70) * Time.deltaTime);
                Play(state == TallyState.Listen ? "Listen" : state == TallyState.Stalk || state == TallyState.Wander ? "Count" : "Stand", 1);
                return;
            }
            if (state == TallyState.Chase) Play("Run", speed / RunClip);
            else if (state == TallyState.Hunt) Play("Search", speed / SearchClip);
            else Play("Walk", speed / WalkClip);
            float phase = Mathf.Repeat(clips[playing].normalizedTime * 2, 1);
            if (phase < stepPhase) voice.PlayOneShot(Sfx.Step(game.World.GroundUnder(transform.position)), state == TallyState.Chase ? 0.9f : 0.45f);
            stepPhase = phase;
        }

        void Plan(TallyState state, Vector3 player, float yaw, float distance)
        {
            bool there = !agent.pathPending && agent.remainingDistance < 1.2f;
            switch (state)
            {
                case TallyState.Listen: agent.ResetPath(); return; // he stops dead
                case TallyState.Chase: Go(lastKnown); return;
                case TallyState.Hunt:
                    if (there || !agent.hasPath) { var r = InsideUnitCircle() * 9; Go(lastKnown + (there ? new Vector3(r.x, 0, r.y) : Vector3.zero)); }
                    return;
                case TallyState.Stalk:
                    // A place at the edge of what the player sees, never nearer than StalkDistance. He moves only when it has been left behind.
                    if (distance >= TallymanBrain.StalkDistance && distance < 20 && agent.hasPath == false) return;
                    if (agent.hasPath && !there) return;
                    if (distance >= TallymanBrain.StalkDistance && distance < 20) { agent.ResetPath(); return; }
                    float side = NextValue < 0.5f ? -1 : 1;
                    for (int i = 0; i < 6; i++)
                    {
                        var spot = player + Quaternion.Euler(0, yaw + side * NextRange(42f, 70f), 0) * Vector3.forward * NextRange(TallymanBrain.StalkDistance + 1, 16);
                        if (Go(spot)) return;
                        side = -side;
                    }
                    return;
                default:
                    if (agent.hasPath && !there) return;
                    if (pauseUntil == 0) { pauseUntil = Time.time + NextRange(4f, 9f); stareAt = transform.position + InsideUnitSphere() * 9; agent.ResetPath(); return; }
                    if (Time.time < pauseUntil) return;
                    pauseUntil = 0;
                    if (Patrol.Next(player.x, player.z, transform.position.x, transform.position.z, Patrol.Near, Patrol.Far, n => NextRange(0, n), out float x, out float z))
                        Go(new Vector3(x, game.World.Surface(x, z), z));
                    return;
            }
        }

        bool Go(Vector3 goal) => NavMesh.SamplePosition(goal, out var hit, 6, NavMesh.AllAreas) && agent.SetDestination(hit.position);

        float NextValue => (float)rng.NextDouble();
        float NextRange(float min, float max) => min + (float)rng.NextDouble() * (max - min);
        int NextRange(int min, int max) => rng.Next(min, max);

        Vector2 InsideUnitCircle()
        {
            float angle = NextRange(0f, Mathf.PI * 2), radius = Mathf.Sqrt(NextValue);
            return new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * radius;
        }

        Vector3 InsideUnitSphere()
        {
            float z = NextRange(-1f, 1f), angle = NextRange(0f, Mathf.PI * 2), radius = Mathf.Sqrt(NextValue);
            float ring = Mathf.Sqrt(Mathf.Max(0f, 1f - z * z));
            return new Vector3(ring * Mathf.Cos(angle) * radius, ring * Mathf.Sin(angle) * radius, z * radius);
        }

        // Only ever somewhere the player cannot see at that moment, and never close.
        void TryAppear(PlayerRig player)
        {
            if (Time.time < nextPlan) return;
            nextPlan = Time.time + 1;
            if (game.Truce) return;
            var p = player.transform.position;
            float from = Brain.AppearFrom;
            var near = p + Quaternion.Euler(0, NextRange(0f, 360f), 0) * Vector3.forward * from;
            Vector3 want;
            if (NextValue < 0.6f && Patrol.Next(p.x, p.z, near.x, near.z, from, from + 20, n => NextRange(0, n), out float x, out float z)) want = new Vector3(x, game.World.Surface(x, z), z);
            else { want = near; want.y = game.World.Surface(want.x, want.z); }
            if (!NavMesh.SamplePosition(want, out var hit, 6, NavMesh.AllAreas)) return;
            float distance = World.Flat(hit.position, p);
            if (distance < NearestAppearance || distance < from - 8) return;
            var eye = player.View.transform.position;
            var head = hit.position + Vector3.up * 2.2f;
            if (Vector3.Dot(player.View.transform.forward, (head - eye).normalized) > 0.4f && !Physics.Linecast(head, eye)) return;
            if (NavMesh.SamplePosition(p, out var mine, 3, NavMesh.AllAreas) && !CanWalk(hit.position, mine.position)) return; // inside a locked house, or over the river
            if (!Stand(hit.position)) return;
            transform.rotation = Quaternion.LookRotation(Quaternion.Euler(0, NextRange(0f, 360f), 0) * Vector3.forward);
            lastKnown = p; stareAt = transform.position + transform.forward; pauseUntil = 0;
            Tell?.Invoke("appears at " + distance.ToString("0.0") + " m");
        }

        /// <summary>Whether a whole path leads from one place to another. The NavMesh also has ground inside every house, with no way out.</summary>
        public static bool CanWalk(Vector3 from, Vector3 to)
        {
            var path = new NavMeshPath();
            return NavMesh.CalculatePath(from, to, NavMesh.AllAreas, path) && path.status == NavMeshPathStatus.PathComplete;
        }

        bool Stand(Vector3 at)
        {
            transform.position = at;
            if (agent == null)
            {
                // The agent is added only once there is a NavMesh to stand on.
                agent = gameObject.AddComponent<NavMeshAgent>();
                agent.radius = 0.4f; agent.height = 2.2f; agent.angularSpeed = 260; agent.acceleration = 14; agent.stoppingDistance = 0.6f;
            }
            agent.enabled = true;
            if (!agent.Warp(at)) return false;
            figure.SetActive(true);
            return true;
        }

        void Play(string name, float speed)
        {
            clips[name].speed = Mathf.Max(0.05f, speed);
            if (playing == name) return;
            bool first = playing == null;
            playing = name; stepPhase = 0;
            if (first) body.Play(clips[name].name); else body.CrossFade(clips[name].name, name == "Run" ? 0.15f : 0.35f);
        }

        // ---- when he has the player ----

        bool staged, posed;
        Staging how;
        float stagedAt, bearing;

        // Loud and close if the budget allows it, and otherwise the dark, the chalk, and nothing to see.
        IEnumerator Take()
        {
            game.SetMode(GameMode.Caught);
            peak = 0;
            bool loud = FindRoom(Staging.Of(game.Scares.NextStaging)) && game.Scares.MayStartle(game.Story.Part, game.Story.PlayedSeconds);
            Tell?.Invoke("caught, " + (loud ? "loud, " + how.Name : "quiet"));
            // Both are measured from before their first sound, so that a slow machine cannot hand the meter a silent first block (Docs/bugs, 25 December).
            var sound = MusicMix.Claim(loud, how.Seconds);
            game.Sound.HearFromNow();
            if (loud)
            {
                Sfx.Play("sting_claim", sound.Sting);
                Stage();
                yield return Hear(sound.Seconds);
            }
            else
            {
                Sfx.Play("breath", sound.Breath);
                yield return Hear(0.5f);
                Sfx.Play("chalk_count", sound.Chalk);
                yield return Hear(sound.Seconds - 0.5f);
            }
            game.Ui.Lids(true);
            staged = false; Hide();
            Tell?.Invoke("heard at " + AudioDirector.Decibels(peak) + " dB");
            yield return new WaitForSeconds(0.7f);
            Brain.Release();
            game.Claimed();
            game.Ui.Lids(false);
        }

        float peak;

        // The loudest heard for this long. What sounded in the frame the sound began in does not count: it was heard before it was played.
        IEnumerator Hear(float seconds)
        {
            for (float until = Time.time + seconds, first = Time.time + Time.deltaTime * 0.5f; Time.time < until;)
            {
                float now = game.Sound.Loudness();
                if (Time.time >= first) peak = Mathf.Max(peak, now);
                yield return null;
            }
        }

        // Turns the staging until no wall stands between him and the player.
        bool FindRoom(Staging s)
        {
            how = s;
            var eye = game.Player.View.transform.position;
            foreach (int turn in new[] { 0, 40, -40, 80, -80, 130, -130, 180 })
            {
                bearing = game.Player.Yaw + s.From + turn;
                if (!Physics.Raycast(eye, Quaternion.Euler(0, bearing, 0) * Vector3.forward, 1.7f)) return true;
            }
            return false;
        }

        void Stage()
        {
            if (agent != null) agent.enabled = false;
            staged = true; stagedAt = Time.time;
            figure.SetActive(true);
            body.Stop(); playing = "Reach";
            clips["Reach"].speed = 1; clips["Reach"].time = 0.3f;
            body.Play(clips["Reach"].name);
            glare.enabled = true;
        }

        /// <summary>For the launch check: hold one of the twelve ways he can be there, until Release.</summary>
        public void Hold(int staging) { game.SetMode(GameMode.Caught); FindRoom(Staging.Of(staging)); Stage(); }

        /// <summary>For the launch check: stand here in the middle of a movement.</summary>
        public void Pose(string clip, float part, Vector3 at, float yaw)
        {
            if (agent != null) agent.enabled = false;
            posed = true;
            transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            figure.SetActive(true);
            body.Stop(); playing = clip;
            clips[clip].speed = 0; clips[clip].normalizedTime = part;
            body.Play(clips[clip].name);
        }

        public void Release() { staged = posed = false; Hide(); }

        // After the bones have moved, so the slate is exactly where the staging wants it.
        void LateUpdate()
        {
            if (!staged) return;
            var view = game.Player.View.transform;
            float t = Time.time - stagedAt;
            var way = Quaternion.Euler(0, bearing, 0) * Vector3.forward;
            float turned = how.Name == "the slow turn" ? 180 * (1 - Mathf.SmoothStep(0, 1, t / (how.Seconds * 0.5f))) : 0;
            transform.rotation = Quaternion.LookRotation(-way) * Quaternion.Euler(0, turned, 0);
            transform.position += view.position + way * how.Near + Vector3.up * how.Height * 0.5f - face.position;
            var look = Quaternion.LookRotation(face.position - view.position) * Quaternion.Euler(0, 0, how.Lean);
            float shake = 0.9f * Mathf.Clamp01(1 - t);
            look *= Quaternion.Euler((Mathf.PerlinNoise(t * 21, 0) - 0.5f) * shake, (Mathf.PerlinNoise(0, t * 21) - 0.5f) * shake, 0);
            view.rotation = Quaternion.Slerp(view.rotation, look, 1 - Mathf.Exp(-22 * Time.deltaTime));
            glare.transform.SetPositionAndRotation(view.position + Vector3.down * 0.25f + view.right * 0.18f, Quaternion.LookRotation(face.position - view.position));
        }
    }
}

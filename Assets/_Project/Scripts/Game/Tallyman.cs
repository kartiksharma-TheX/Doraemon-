using Nightpost.Core;
using UnityEngine;
using UnityEngine.AI;

namespace Nightpost.Game
{
    /// <summary>
    /// The Tallyman's body: a very tall figure in a long coat, carrying a slate instead of having a face.
    /// TallymanBrain decides; this class senses, walks and makes the warning sound.
    /// </summary>
    public sealed class Tallyman : MonoBehaviour
    {
        public readonly TallymanBrain Brain = new TallymanBrain();
        public bool Hunting => Brain.State == TallyState.Pursuing || Brain.State == TallyState.Claiming;

        public bool Present => figure != null && figure.activeSelf;

        GameRoot game;
        NavMeshAgent agent;
        AudioSource voice;
        GameObject figure;
        Vector3 lastSeen;
        float nextPlan;
        TallyState last;
        bool claimed;

        public void Setup(GameRoot root)
        {
            game = root;
            figure = new GameObject("Figure");
            figure.transform.SetParent(transform, false);
            Part(PrimitiveType.Capsule, new Vector3(0, 1.25f, 0), new Vector3(0.55f, 1.25f, 0.4f), "Coat");
            Part(PrimitiveType.Cylinder, new Vector3(0, 2.42f, 0), new Vector3(0.62f, 0.03f, 0.62f), "Coat"); // hat brim
            Part(PrimitiveType.Cube, new Vector3(0, 2.16f, 0.17f), new Vector3(0.34f, 0.46f, 0.04f), "Slate"); // slate for a face
            for (int i = 0; i < 4; i++) Part(PrimitiveType.Cube, new Vector3(-0.09f + i * 0.06f, 2.16f, 0.2f), new Vector3(0.012f, 0.24f, 0.01f), "Chalk");
            Part(PrimitiveType.Cube, new Vector3(-0.42f, 0.95f, 0.1f), new Vector3(0.09f, 1.3f, 0.09f), "Coat"); // arms reach his knees
            Part(PrimitiveType.Cube, new Vector3(0.42f, 0.95f, 0.1f), new Vector3(0.09f, 1.3f, 0.09f), "Coat");

            voice = Sfx.Speaker(gameObject, 5, 70);
            Brain.Warned += () => voice.PlayOneShot(Sfx.Clip("chalk_warn"));
            figure.SetActive(false);
        }

        void Part(PrimitiveType type, Vector3 at, Vector3 size, string paint)
        {
            var go = GameObject.CreatePrimitive(type);
            Destroy(go.GetComponent<Collider>());
            go.layer = 2;
            go.transform.SetParent(figure.transform, false);
            go.transform.localPosition = at; go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = game.World.Paint(paint);
        }

        /// <summary>Sends him away: used after travel and after loading a save.</summary>
        public void Dismiss() { if (Brain.State != TallyState.Absent) Brain.Banish(); figure.SetActive(false); }

        void Update()
        {
            if (game == null || game.Mode != GameMode.Playing) { if (agent != null && agent.isOnNavMesh) agent.isStopped = true; return; }
            if (game.Story.Met.Contains("tallyman")) Brain.Wake();
            if (Brain.State == TallyState.Absent) return;

            var player = game.Player;
            var eye = player.View.transform.position;
            var head = transform.position + Vector3.up * 2.1f;
            float distance = Vector3.Distance(transform.position, player.transform.position);
            bool present = figure.activeSelf, clear = present && distance < 70 && !Physics.Linecast(head, eye);
            var toPlayer = (eye - head).normalized;

            var state = Brain.Tick(Time.deltaTime, new TallySenses
            {
                Distance = present ? distance : 999,
                SeesPlayer = clear && (Hunting || Vector3.Dot(transform.forward, toPlayer) > 0.25f),
                PlayerWatchesHim = clear && Vector3.Dot(player.View.transform.forward, -toPlayer) > 0.86f,
                NoiseRadius = player.Noise,
                Light = player.LightOnMe(),
                Crouched = player.Crouched,
                Hidden = player.Hidden,
                Truce = game.Truce
            }, game.Story.Chapter);
            if (Brain.NerveDrainPerSecond > 0) game.Story.Vitals.Unnerve(Brain.NerveDrainPerSecond * Time.deltaTime);

            if (state != last) { nextPlan = 0; if (state == TallyState.Claiming) claimed = false; last = state; }
            if (state == TallyState.Withdrawing)
            {
                // He is simply not there the next time the player looks away.
                if (present && (!clear || Vector3.Dot(player.View.transform.forward, -toPlayer) < 0.5f)) figure.SetActive(false);
                return;
            }
            if (state == TallyState.Claiming) { if (!claimed) { claimed = true; Sfx.Play("sting_claim"); game.Claimed(); } return; }
            if (!present || distance > 85 || agent == null || !agent.isOnNavMesh) { TryAppear(player); return; }

            agent.isStopped = false;
            agent.speed = Brain.Speed(game.Story.Chapter);
            if (clear || state == TallyState.Shadowing) lastSeen = player.transform.position;
            if (Time.time >= nextPlan) { nextPlan = Time.time + (state == TallyState.Pursuing ? 0.2f : 2.5f); Plan(state, player.transform.position); }
            if (agent.velocity.sqrMagnitude < 0.05f)
            {
                var face = player.transform.position - transform.position; face.y = 0;
                if (face.sqrMagnitude > 0.1f) transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(face), 40 * Time.deltaTime);
            }
        }

        void Plan(TallyState state, Vector3 player)
        {
            var away = transform.position - player; away.y = 0; away.Normalize();
            Vector3 goal;
            switch (state)
            {
                case TallyState.Pursuing: goal = lastSeen; break;
                case TallyState.Searching: goal = lastSeen + Random.insideUnitSphere * 9; break;
                case TallyState.Shadowing: goal = player + away * 15; break;
                case TallyState.Tallying: goal = player + Quaternion.Euler(0, Random.Range(-25f, 25f), 0) * away * Random.Range(26f, 38f); break;
                default: agent.ResetPath(); return; // Listening: he stops dead
            }
            if (NavMesh.SamplePosition(goal, out var hit, 8, NavMesh.AllAreas)) agent.SetDestination(hit.position);
        }

        void TryAppear(PlayerRig player)
        {
            if (Time.time < nextPlan) return;
            nextPlan = Time.time + 1;
            if (game.Truce) return;
            var back = Quaternion.Euler(0, player.Yaw + 180 + Random.Range(-70f, 70f), 0) * Vector3.forward;
            var want = player.transform.position + back * Random.Range(34f, 48f);
            if (!NavMesh.SamplePosition(want, out var hit, 10, NavMesh.AllAreas)) return;
            if (Vector3.Distance(hit.position, player.transform.position) < TallymanBrain.MinSpawnDistance) return;
            if (agent == null)
            {
                // The agent is added only once there is a NavMesh to stand on.
                transform.position = hit.position;
                agent = gameObject.AddComponent<NavMeshAgent>();
                agent.radius = 0.4f; agent.height = 2.4f; agent.angularSpeed = 220; agent.acceleration = 14; agent.stoppingDistance = 0.6f;
            }
            if (agent.Warp(hit.position)) { figure.SetActive(true); lastSeen = player.transform.position; }
        }
    }
}

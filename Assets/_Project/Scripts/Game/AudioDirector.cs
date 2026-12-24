using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>
    /// Runs the music layers, the wind and river, the player's heart and breath, and far-off sounds.
    /// MusicMix decides how loud everything is; this class only fades towards it.
    /// </summary>
    public sealed class AudioDirector : MonoBehaviour
    {
        GameRoot game;
        AudioSource piano, heart, drone, chase, wind, river;
        MusicLevels want;
        double startedAt;
        float nextBeat, nextBreath, nextFar, nextCount;
        bool wasHunting;
        readonly float[] samples = new float[1024];

        /// <summary>How loud the game is right now, as heard. The launch check logs it to prove there is sound.</summary>
        public float Loudness()
        {
            AudioListener.GetOutputData(samples, 0);
            float sum = 0;
            foreach (float v in samples) sum += v * v;
            return Mathf.Sqrt(sum / samples.Length);
        }

        public static string Decibels(float loudness) => (20 * Mathf.Log10(Mathf.Max(loudness, 1e-6f))).ToString("0"); // -120 is silence

        public void Setup(GameRoot root)
        {
            game = root;
            startedAt = AudioSettings.dspTime + 0.5;
            // One start time for all four, so they stay in step for as long as the game runs.
            piano = Loop("mus_piano"); heart = Loop("mus_heart"); drone = Loop("mus_drone"); chase = Loop("mus_chase");
            wind = Loop("amb_wind");
            river = Sfx.Speaker(new GameObject("River sound"), 7, 70);
            river.transform.SetParent(transform, false);
            river.clip = Sfx.Clip("amb_river"); river.loop = true; river.volume = 0.8f; river.Play();
            game.Tallyman.Brain.Warned += () => nextCount = Time.time + 20;
        }

        AudioSource Loop(string name)
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.clip = Sfx.Clip(name); s.loop = true; s.volume = 0; s.spatialBlend = 0; s.priority = 0; s.playOnAwake = false;
            s.PlayScheduled(startedAt);
            return s;
        }

        void Update()
        {
            if (game == null || game.Player == null) return;
            var him = game.Tallyman;
            var player = game.Player;
            var p = player.transform.position;
            bool playing = game.Mode == GameMode.Playing;
            float distance = him.Present ? Vector3.Distance(him.transform.position, p) : 999;
            var state = him.Brain.State;
            want = MusicMix.For(new MusicSenses
            {
                Playing = playing,
                Hunted = him.Hunting,
                Stalked = him.Present && (state == TallyState.Shadowing || state == TallyState.Listening || state == TallyState.Searching),
                HisDistance = distance,
                Nerve = game.Story.Vitals.Nerve,
                Chapter = game.Story.Chapter,
                MusicSeconds = AudioSettings.dspTime - startedAt
            });
            if (game.Silent) want = new MusicLevels { FadeSeconds = 0.4f };
            float step = Time.unscaledDeltaTime / Mathf.Max(0.05f, want.FadeSeconds);
            Fade(piano, want.Piano, step); Fade(heart, want.Heart, step); Fade(drone, want.Drone, step); Fade(chase, want.Chase, step); Fade(wind, want.Wind, step);
            Fade(river, game.Silent ? 0 : 0.8f, step);
            river.transform.position = new Vector3(TownPlan.RiverX(p.z), TownPlan.WaterLevel(p.z), p.z);
            if (!playing || game.Silent) { wasHunting = him.Hunting; return; }

            Hunt(him);
            Body(player);
            Far(p);
            if (him.Present && state == TallyState.Tallying && Time.time >= nextCount)
            {
                nextCount = Time.time + Random.Range(25f, 45f);
                Sfx.At("chalk_count", him.transform.position + Vector3.up * 2, 0.8f, 80); // he counts where he stands
            }
        }

        static void Fade(AudioSource s, float to, float step) => s.volume = Mathf.MoveTowards(s.volume, to, step);

        // The loud hit when a hunt begins is a jumpscare, so it has to be paid for. Without budget the music carries it alone.
        void Hunt(Tallyman him)
        {
            if (him.Hunting && !wasHunting)
            {
                var story = game.Story;
                if (game.Scares.TrySpend("hunt_ch" + story.Chapter, story.Part, story.PlayedSeconds, SceneContext.None) == ScareVerdict.Allowed) Sfx.Play("sting_hunt");
            }
            wasHunting = him.Hunting;
        }

        void Body(PlayerRig player)
        {
            if (want.HeartbeatGap > 0 && Time.time >= nextBeat) { nextBeat = Time.time + want.HeartbeatGap; Sfx.Play("heartbeat", game.Tallyman.Hunting ? 0.7f : 0.35f); }
            float breath = Mathf.Max(want.Breath, player.Winded ? 0.8f : 0);
            if (breath > 0 && Time.time >= nextBreath) { nextBreath = Time.time + (player.Winded ? 2.2f : 4); Sfx.Play("breath", breath); }
        }

        void Far(Vector3 p)
        {
            if (Time.time < nextFar) return;
            if (nextFar > 0 && want.Chase == 0)
            {
                var way = Quaternion.Euler(0, Random.Range(0f, 360f), 0) * Vector3.forward;
                var sky = game.Story.Sky;
                if (sky == SkyPhase.RedWater && Random.value < 0.5f) Sfx.Play("thunder", 0.5f);
                else Sfx.At(Random.value < 0.6f ? "owl" : "crow", p + way * Random.Range(25f, 45f) + Vector3.up * 8, 0.9f, 120);
            }
            nextFar = Time.time + Random.Range(28f, 70f);
        }
    }
}

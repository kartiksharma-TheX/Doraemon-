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
        readonly LoudnessMeter meter = new LoudnessMeter();

        /// <summary>The loudest the game has been, as heard, since this was last asked. The launch check logs it to prove there is sound. Safe to ask before Setup.</summary>
        public float Loudness() => meter.Take();

        /// <summary>Forgets what has sounded so far, so that the next Loudness() begins from here.</summary>
        public void HearFromNow() => meter.Take();

        /// <summary>Hands every block that goes out to the meter. Asking once per picture would miss short sounds on a slow machine.</summary>
        sealed class Hears : MonoBehaviour
        {
            LoudnessMeter meter;
            public void Setup(LoudnessMeter m) => meter = m;
            void OnAudioFilterRead(float[] data, int channels) => meter?.Hear(data); // on the sound thread
        }

        public static string Decibels(float loudness) => (20 * Mathf.Log10(Mathf.Max(loudness, 1e-6f))).ToString("0"); // -120 is silence

        public void Setup(GameRoot root)
        {
            game = root;
            // The meter is beside the listener, on the camera, so it hears the whole mix.
            root.Player.View.gameObject.AddComponent<Hears>().Setup(meter);
            startedAt = AudioSettings.dspTime + 0.5;
            // One start time for all four, so they stay in step for as long as the game runs.
            piano = Loop("mus_piano"); heart = Loop("mus_heart"); drone = Loop("mus_drone"); chase = Loop("mus_chase");
            wind = Loop("amb_wind");
            river = Sfx.Speaker(new GameObject("River sound"), 7, 70);
            river.transform.SetParent(transform, false);
            river.clip = Sfx.Clip("amb_river"); river.loop = true; river.volume = 0.8f; river.Play();
            game.Tallyman.Brain.Warned += () => nextCount = Time.time + 20;
            Sfx.Warm(); // so that no sound is read from storage for the first time at the moment it is needed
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
                Stalked = him.Present && (state == TallyState.Stalk || state == TallyState.Listen || state == TallyState.Hunt),
                HisDistance = distance,
                Nerve = game.Story.Vitals.Nerve,
                Chapter = game.Story.Chapter,
                MusicSeconds = AudioSettings.dspTime - startedAt
            });
            if (game.Silent || game.Mode == GameMode.Caught) want = new MusicLevels { FadeSeconds = 0.4f };
            float step = Time.unscaledDeltaTime / Mathf.Max(0.05f, want.FadeSeconds);
            Fade(piano, want.Piano, step); Fade(heart, want.Heart, step); Fade(drone, want.Drone, step); Fade(chase, want.Chase, step); Fade(wind, want.Wind, step);
            Fade(river, game.Silent ? 0 : 0.8f, step);
            river.transform.position = new Vector3(TownPlan.RiverX(p.z), TownPlan.WaterLevel(p.z), p.z);
            if (!playing || game.Silent) { wasHunting = him.Hunting; return; }

            Hunt(him);
            Body(player);
            Far(p);
            if (him.Present && (state == TallyState.Wander || state == TallyState.Stalk) && Time.time >= nextCount)
            {
                nextCount = Time.time + Random.Range(25f, 45f);
                Sfx.At("chalk_count", him.transform.position + Vector3.up * 2, 0.8f, 80); // he counts as he goes
            }
        }

        static void Fade(AudioSource s, float to, float step) => s.volume = Mathf.MoveTowards(s.volume, to, step);

        // A chase is announced by the chalk scrape, so this hit is an accent and no jumpscare. The one loud moment is kept for being caught.
        void Hunt(Tallyman him)
        {
            if (him.Hunting && !wasHunting) Sfx.Play("sting_hunt", 0.3f);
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
                if (game.Tallyman.Brain.State == TallyState.Dormant && Random.value < 0.3f) Sfx.At("chalk_count", p + way * 30 + Vector3.up * 2, 0.7f, 90); // before he walks, he is only heard
                else if (sky == SkyPhase.RedWater && Random.value < 0.5f) Sfx.Play("thunder", 0.5f);
                else Sfx.At(Random.value < 0.6f ? "owl" : "crow", p + way * Random.Range(25f, 45f) + Vector3.up * 8, 0.9f, 120);
            }
            nextFar = Time.time + Random.Range(28f, 70f);
        }
    }
}

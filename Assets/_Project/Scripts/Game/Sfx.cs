using System.Collections.Generic;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>The sound files in Resources/Audio, by name. Tools/make-audio.py makes them; Docs/SOUND.md lists where each comes from.</summary>
    public static class Sfx
    {
        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        static readonly Dictionary<string, int> stepCounts = new Dictionary<string, int> { { "stone", 3 }, { "dirt", 5 }, { "grass", 5 }, { "wood", 4 } };
        static AudioSource flat;
        static int lastStep;

        public static AudioClip Clip(string name)
        {
            if (clips.TryGetValue(name, out var c)) return c;
            c = Resources.Load<AudioClip>("Audio/" + name);
            if (c == null) Debug.LogError("The sound " + name + " is missing.");
            return clips[name] = c;
        }

        /// <summary>
        /// Reads into memory, now, the sounds that must never come late. On a slow phone a catch once reached the mix too late to be measured (see Docs/bugs, 25 December).
        /// </summary>
        public static void Warm()
        {
            foreach (string name in new[] { "sting_claim", "breath", "chalk_count", "chalk_warn", "sting_hunt" })
            {
                var c = Clip(name);
                if (c != null && c.loadState == AudioDataLoadState.Unloaded) c.LoadAudioData();
            }
        }

        /// <summary>A step on this ground, never the same recording twice in a row.</summary>
        public static AudioClip Step(string ground)
        {
            int n = stepCounts[ground], i = Random.Range(1, n + 1);
            if (i == lastStep) i = i % n + 1;
            lastStep = i;
            return Clip("step_" + ground + "_" + i);
        }

        /// <summary>Plays a sound that has no place in the world: menus, letters, the player's own body.</summary>
        public static void Play(string name, float volume = 1)
        {
            if (flat == null)
            {
                flat = new GameObject("Flat sounds").AddComponent<AudioSource>();
                flat.spatialBlend = 0; flat.ignoreListenerPause = true;
            }
            var c = Clip(name);
            if (c != null) flat.PlayOneShot(c, volume);
        }

        /// <summary>Plays a sound at a place and tidies up after itself.</summary>
        public static void At(string name, Vector3 place, float volume = 1, float reach = 60)
        {
            var c = Clip(name);
            if (c == null) return;
            var s = Speaker(new GameObject("Sound " + name), 3, reach);
            s.transform.position = place;
            s.clip = c; s.volume = volume; s.Play();
            Object.Destroy(s.gameObject, c.length + 0.2f);
        }

        public static AudioSource Speaker(GameObject on, float near, float reach)
        {
            var s = on.AddComponent<AudioSource>();
            s.playOnAwake = false; s.spatialBlend = 1; s.dopplerLevel = 0;
            s.rolloffMode = AudioRolloffMode.Logarithmic; s.minDistance = near; s.maxDistance = reach;
            return s;
        }
    }
}

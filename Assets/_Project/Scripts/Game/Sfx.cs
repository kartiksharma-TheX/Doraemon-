using System;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Placeholder sounds made in code, so the greybox needs no downloaded audio.</summary>
    public static class Sfx
    {
        const int Rate = 22050;
        static AudioClip step, chalk, wind, bell;

        public static AudioClip Step => step != null ? step : step = Make("Step", 0.12f, (t, n) => n * Mathf.Exp(-t * 45) * 0.5f, 0.75f);
        public static AudioClip Bell => bell != null ? bell : bell = Make("Bell", 1.6f, (t, n) =>
            (Mathf.Sin(t * 2 * Mathf.PI * 1180) + 0.6f * Mathf.Sin(t * 2 * Mathf.PI * 1493)) * Mathf.Exp(-t * 2.2f) * (Mathf.Repeat(t * 22, 1) < 0.5f ? 0.3f : 0.12f), 0);
        /// <summary>The Tallyman's warning: three dry strokes on slate.</summary>
        public static AudioClip Chalk => chalk != null ? chalk : chalk = Make("Chalk", 1.4f, (t, n) =>
        {
            float s = Mathf.Repeat(t, 0.45f);
            return s > 0.24f ? 0 : n * Mathf.Sin(s / 0.24f * Mathf.PI) * (0.35f + 0.3f * Mathf.Sin(t * 2 * Mathf.PI * 2300));
        }, 0.1f);
        public static AudioClip Wind => wind != null ? wind : wind = Make("Wind", 8f, (t, n) =>
            n * (0.55f + 0.45f * Mathf.Sin(t / 8f * 2 * Mathf.PI)) * Mathf.Clamp01(Mathf.Min(t, 8 - t) * 4), 0.97f);

        static AudioClip Make(string name, float seconds, Func<float, float, float> wave, float smooth)
        {
            var rng = new System.Random(name.Length * 7919);
            var data = new float[(int)(seconds * Rate)];
            float low = 0, gain = 1 / Mathf.Sqrt(1 - smooth * smooth + 1e-6f) * (1 - smooth);
            for (int i = 0; i < data.Length; i++)
            {
                low = Mathf.Lerp((float)rng.NextDouble() * 2 - 1, low, smooth);
                data[i] = Mathf.Clamp(wave(i / (float)Rate, low / Mathf.Max(gain, 0.1f)), -1, 1);
            }
            var clip = AudioClip.Create(name, data.Length, 1, Rate, false);
            clip.SetData(data, 0);
            return clip;
        }
    }
}

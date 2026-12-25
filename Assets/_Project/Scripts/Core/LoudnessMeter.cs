using System;

namespace Nightpost.Core
{
    /// <summary>
    /// The loudness of the whole mix, as heard, kept between the game's frames. The sound thread hands in each block of samples
    /// (OnAudioFilterRead) and a frame takes the loudest since it last asked. Asking once per frame would miss short sounds on a slow machine,
    /// and so would taking the root mean square of a whole block: a loud part of one can sit beside a silence.
    /// </summary>
    public sealed class LoudnessMeter
    {
        /// <summary>The stretch of sound that is measured as one: a twentieth of the block, which is 50 ms of a block of 2048 stereo samples.</summary>
        public const int WindowsPerBlock = 20;
        /// <summary>What the meter reads for sound at full scale.</summary>
        public const int Full = 65536;

        // The loudest is held as a whole number, so that the sound thread writes and reads nothing that another thread touches.
        readonly object door = new object();
        int loudest;

        /// <summary>A block of the mix. On the sound thread, so it may be called while another thread asks.</summary>
        public void Hear(float[] samples)
        {
            int peak = Size(samples);
            lock (door) if (peak > loudest) loudest = peak;
        }

        /// <summary>
        /// The loudest stretch of a block, in steps of 1/Full. Whole numbers, and floating point only inside the stretch and the root:
        /// this runs on the sound thread, where a throw would silence the meter for good, and where two threads must not touch one variable.
        /// </summary>
        public static int Size(float[] samples)
        {
            if (samples == null || samples.Length == 0) return 0;
            int window = Math.Max(1, samples.Length / WindowsPerBlock), peak = 0;
            for (int from = 0; from < samples.Length; from += window)
            {
                int n = Math.Min(window, samples.Length - from);
                float sum = 0;
                for (int i = from; i < from + n; i++) sum += samples[i] * samples[i];
                float root = (float)Math.Sqrt(sum / n);
                int now = (int)(root * Full);
                if (now > peak) peak = now;
            }
            return peak;
        }

        /// <summary>The loudest heard since this was last asked, and it begins again from nothing.</summary>
        public float Take()
        {
            lock (door) { float v = loudest / (float)Full; loudest = 0; return v; }
        }
    }
}

using System;

namespace Nightpost.Core
{
    /// <summary>
    /// Lowers the render resolution when frames run late and raises it again when they do not.
    /// If a raise makes frames late, the next raise waits twice as long, so the picture does not pulse.
    /// </summary>
    public sealed class ResolutionGovernor
    {
        public const float Lowest = 0.7f;
        const int ShortWait = 4, LongWait = 64;

        public float Scale { get; private set; } = 1;
        int calm, sinceRaise = LongWait, wait = ShortWait;

        /// <summary>Call about once a second with the average frame time. Returns the scale to use.</summary>
        public float Feed(float averageSeconds, float targetSeconds)
        {
            sinceRaise++;
            if (averageSeconds > targetSeconds * 1.15f)
            {
                if (sinceRaise <= ShortWait) wait = Math.Min(wait * 2, LongWait);
                Scale = Math.Max(Lowest, Scale - 0.1f);
                calm = 0;
            }
            else if (averageSeconds < targetSeconds * 1.05f && Scale < 1 && ++calm >= wait)
            {
                Scale = Math.Min(1, Scale + 0.05f);
                calm = 0; sinceRaise = 0;
            }
            return Scale;
        }
    }
}

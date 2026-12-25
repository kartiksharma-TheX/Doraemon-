using System;

namespace Nightpost.Core
{
    public enum SkyPhase { RoseDusk = 0, DeepBlue = 1, RedWater = 2 }

    /// <summary>
    /// Story time runs 22:47 to 03:33, as locked by Drive 18. Each part takes one hour of play,
    /// so story minutes pass at a different rate in each part. Death penalties add Door-clock minutes.
    /// </summary>
    public static class StoryClock
    {
        public const double PartSeconds = 3600.0;
        public const int StartMinute = 22 * 60 + 47;
        public const int PartTwoMinute = 24 * 60 + 30;
        public const int RedWaterMinute = 24 * 60 + 135;
        public const int EndMinute = 24 * 60 + 213;

        public static double MinuteAt(int part, double secondsIntoPart)
        {
            double t = Math.Max(0, Math.Min(1, secondsIntoPart / PartSeconds));
            return part <= 1
                ? StartMinute + (PartTwoMinute - StartMinute) * t
                : PartTwoMinute + (EndMinute - PartTwoMinute) * t;
        }

        public static SkyPhase PhaseAt(double minute)
        {
            if (minute < PartTwoMinute) return SkyPhase.RoseDusk;
            return minute < RedWaterMinute ? SkyPhase.DeepBlue : SkyPhase.RedWater;
        }

        public static string Label(double minute)
        {
            int m = (int)Math.Floor(minute) % (24 * 60);
            return (m / 60).ToString("00") + ":" + (m % 60).ToString("00");
        }
    }
}

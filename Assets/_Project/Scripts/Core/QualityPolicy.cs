namespace Nightpost.Core
{
    public enum QualityTier { Low, Medium, High, Ultra }

    public struct QualitySettingsPlan
    {
        public QualityTier Tier;
        public int PetalCap, ShadowLights;
        /// <summary>Phones only: street lamps that light, and how many of those also cast shadows. One that casts costs six shadow passes.</summary>
        public int PhoneLamps, PhoneLampShadows;
        /// <summary>Phones only: share of the screen's resolution, and how far shadows reach.</summary>
        public float PhoneScale, PhoneShadowMetres;
        public float ChunkLoadMetres, ChunkUnloadMetres, LodBias;
    }

    /// <summary>Chooses a starting tier from hardware. 4 GB phones start on Medium.</summary>
    public static class QualityPolicy
    {
        public static QualitySettingsPlan Pick(int systemRamMb, int gpuRamMb, bool mobile)
        {
            QualityTier t;
            if (mobile) t = systemRamMb < 3400 ? QualityTier.Low : systemRamMb < 5600 ? QualityTier.Medium : QualityTier.High;
            else t = gpuRamMb >= 11000 ? QualityTier.Ultra : gpuRamMb >= 5500 ? QualityTier.High : QualityTier.Medium;
            return For(t);
        }

        public static QualitySettingsPlan For(QualityTier t)
        {
            switch (t)
            {
                case QualityTier.Low: return Plan(t, 700, 1, 220, 340, 0.7f, 4, 0, 0.7f, 20);
                // Medium is set for 4 GB phones: shadow passes and pixels are what they run out of first, so only the moon and the player's own lamp cast.
                case QualityTier.Medium: return Plan(t, 1500, 2, 300, 460, 1f, 6, 0, 0.75f, 28);
                case QualityTier.High: return Plan(t, 3000, 4, 350, 550, 1.5f, 12, 1, 0.9f, 45);
                default: return Plan(t, 12000, 8, 500, 750, 2f, 16, 1, 1, 60);
            }
        }

        static QualitySettingsPlan Plan(QualityTier t, int petals, int lights, float load, float unload, float lod, int lamps, int casting, float scale, float shadows)
            => new QualitySettingsPlan { Tier = t, PetalCap = petals, ShadowLights = lights, ChunkLoadMetres = load, ChunkUnloadMetres = unload, LodBias = lod, PhoneLamps = lamps, PhoneLampShadows = casting, PhoneScale = scale, PhoneShadowMetres = shadows };
    }
}

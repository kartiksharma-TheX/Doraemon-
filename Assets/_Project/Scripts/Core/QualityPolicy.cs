namespace Nightpost.Core
{
    public enum QualityTier { Low, Medium, High, Ultra }

    public struct QualitySettingsPlan
    {
        public QualityTier Tier;
        public int PetalCap, ShadowLights;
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
                case QualityTier.Low: return Plan(t, 700, 1, 220, 340, 0.7f);
                case QualityTier.Medium: return Plan(t, 1500, 2, 300, 460, 1f);
                case QualityTier.High: return Plan(t, 3000, 4, 350, 550, 1.5f);
                default: return Plan(t, 12000, 8, 500, 750, 2f);
            }
        }

        static QualitySettingsPlan Plan(QualityTier t, int petals, int lights, float load, float unload, float lod)
            => new QualitySettingsPlan { Tier = t, PetalCap = petals, ShadowLights = lights, ChunkLoadMetres = load, ChunkUnloadMetres = unload, LodBias = lod };
    }
}

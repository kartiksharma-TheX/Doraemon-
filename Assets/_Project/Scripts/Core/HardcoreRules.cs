using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>The three story-safe difficulty tiers from Drive 23. NOWHERE is the first-boot default.</summary>
    public enum DifficultyTier { NOWHERE = 0, HARD = 1, STORY = 2 }

    /// <summary>Tunable numbers, not story rules. A tier may change pressure, never twist delivery.</summary>
    [Serializable]
    public sealed class DifficultyRules
    {
        public float deathClockMinutes = 4;
        public float batterySpawnMultiplier = 0.5f;
        public float batteryWarningPercent = 20;
        public float sanityDrainMultiplier = 1.4f;
        public int maxHealingItems = 2;
        public int callBoxUsesPerChapter = 1;
        public float yumeMochiSpeedStep = 0.05f;
        public float yumeMochiSpeedCap = 0.20f;
        public float chaseSpeedPerChapter = 0.08f;
        public float listenBaseSeconds = 3.5f;
        public float listenSecondsPerChapter = 0.75f;
        public float huntWindowSeconds = 40;
        public float huntWindowMinimumSeconds = 12;
        public float huntWindowMultiplier = 1;
        public float mapDriftDegrees = 15;
        public float mapDriftSeconds = 10;
        public float footstepEchoSeconds = 0.5f;
    }

    /// <summary>Drive 23's local, data-tunable hardcore rules. No networking or paid service is involved.</summary>
    public static class HardcoreRules
    {
        public static DifficultyRules For(DifficultyTier tier)
        {
            var r = new DifficultyRules();
            if (tier == DifficultyTier.HARD)
            {
                r.yumeMochiSpeedStep = 0.0375f;
                r.yumeMochiSpeedCap = 0.15f;
                r.chaseSpeedPerChapter = 0.06f;
                r.listenSecondsPerChapter = 0.5f;
                r.huntWindowMultiplier = 1.1f;
            }
            if (tier == DifficultyTier.STORY)
            {
                // Accessibility changes numbers only. The Door, twists, cutscenes and endings stay identical.
                r.batterySpawnMultiplier = 1f;
                r.sanityDrainMultiplier = 1f;
                r.callBoxUsesPerChapter = 3;
                r.yumeMochiSpeedStep = 0.025f;
                r.chaseSpeedPerChapter = 0.04f;
                r.listenSecondsPerChapter = 0.25f;
                r.huntWindowMultiplier = 1.25f;
            }
            return r;
        }

        public static float ChaseSpeedMultiplier(DifficultyTier tier, int chapter)
            => 1 + For(tier).chaseSpeedPerChapter * Math.Max(0, chapter - 1);

        public static float YumeMochiSpeedBonus(DifficultyTier tier, int eaten)
            => Math.Min(For(tier).yumeMochiSpeedCap, Math.Max(0, eaten) * For(tier).yumeMochiSpeedStep);

        public static float ListenSeconds(DifficultyTier tier, int chapter)
        {
            var r = For(tier);
            return r.listenBaseSeconds + r.listenSecondsPerChapter * Math.Max(0, chapter - 1);
        }

        /// <summary>Hunt windows shorten with chapter and the approach of 03:33, but never below the fairness floor.</summary>
        public static float HuntWindowSeconds(DifficultyTier tier, int chapter, double secondsIntoPart)
        {
            var r = For(tier);
            float progress = Clamp01((float)(secondsIntoPart / StoryClock.PartSeconds));
            float seconds = (r.huntWindowSeconds * (1 - 0.25f * progress) - Math.Max(0, chapter - 1) * 1.5f) * r.huntWindowMultiplier;
            return Math.Max(r.huntWindowMinimumSeconds, seconds);
        }

        public static bool CanUseCallBox(DifficultyTier tier, int chapter, IEnumerable<int> usedChapters)
        {
            if (usedChapters == null) return true;
            int uses = 0;
            foreach (int used in usedChapters) if (used == chapter) uses++;
            return uses < For(tier).callBoxUsesPerChapter;
        }

        public static float MapDriftDegrees(DifficultyTier tier, float sanity)
            => tier == DifficultyTier.NOWHERE && sanity < 25 ? For(tier).mapDriftDegrees : 0;

        public static float MapDriftSeconds(DifficultyTier tier, float sanity)
            => MapDriftDegrees(tier, sanity) > 0 ? For(tier).mapDriftSeconds : 0;

        public static bool FakeCallBoxDue(DifficultyTier tier, int chapter, int lastFakeChapter, float sanity)
            => tier == DifficultyTier.NOWHERE && sanity < 40 && lastFakeChapter != chapter;

        public static float FootstepEchoSeconds(DifficultyTier tier, float sanity, bool oppressionZone)
            => tier == DifficultyTier.NOWHERE && oppressionZone && sanity < 40 ? For(tier).footstepEchoSeconds : 0;

        /// <summary>One unsettling substitution, never a random death or a hidden story gate.</summary>
        public static string GarbleSubtitle(DifficultyTier tier, float sanity, string line)
        {
            if (tier != DifficultyTier.NOWHERE || sanity >= 15 || string.IsNullOrEmpty(line)) return line;
            const string safe = "safe";
            int at = line.IndexOf(safe, StringComparison.OrdinalIgnoreCase);
            if (at < 0) return line;
            return line.Substring(0, at) + "sorry" + line.Substring(at + safe.Length);
        }

        /// <summary>The Drive 23 escape-route floor: a real route must be within 25 m and have positive movement speed.</summary>
        public static bool FairEscapeRoute(float nearestEscapeMetres, float playerSpeed, float tallymanSpeed)
            => nearestEscapeMetres >= 0 && nearestEscapeMetres <= 25 && playerSpeed > 0 && tallymanSpeed >= 0
               && !float.IsNaN(nearestEscapeMetres) && !float.IsNaN(playerSpeed) && !float.IsNaN(tallymanSpeed);
        static float Clamp01(float value) => value < 0 ? 0 : value > 1 ? 1 : value;
    }

    /// <summary>Persistent hardcore progress. It is deliberately separate from story flags so old saves can default safely.</summary>
    [Serializable]
    public sealed class HardcoreProgress
    {
        public int deaths, dreadLevel, yumeMochiEaten;
        public double doorClockPenaltyMinutes;
        public List<int> callBoxChapters = new List<int>();
        public List<string> deletedFutureObjects = new List<string>();

        public void RegisterDeath(DifficultyRules rules)
        {
            if (rules == null) throw new ArgumentNullException(nameof(rules));
            deaths++;
            dreadLevel = Math.Min(10, dreadLevel + 1);
            doorClockPenaltyMinutes += rules.deathClockMinutes;
        }

        public bool EatYumeMochi(string futureObject, DifficultyRules rules)
        {
            if (rules == null) throw new ArgumentNullException(nameof(rules));
            if (string.IsNullOrEmpty(futureObject) || deletedFutureObjects.Contains(futureObject)) return false;
            yumeMochiEaten++;
            deletedFutureObjects.Add(futureObject);
            return true;
        }

        public bool TryUseCallBox(DifficultyTier tier, int chapter, DifficultyRules rules)
        {
            if (rules == null) throw new ArgumentNullException(nameof(rules));
            if (!HardcoreRules.CanUseCallBox(tier, chapter, callBoxChapters)) return false;
            callBoxChapters.Add(chapter);
            return true;
        }

        public float YumeMochiSpeedBonus(DifficultyTier tier) => HardcoreRules.YumeMochiSpeedBonus(tier, yumeMochiEaten);
    }
}

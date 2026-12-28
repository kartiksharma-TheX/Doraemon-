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
        public int bellBaseNotes = 3;
        public int nowhereBellBonus = 2;
        public int antiFrustrationFailures = 3;
        public float mapDriftDegrees = 15;
        public float mapDriftSeconds = 10;
        public float footstepEchoSeconds = 0.5f;
        public float batteryDrainPerSecond = 1.2f;
        public float batteryRechargePerSecond = 0.35f;
        public float healingPerSecond = 0.25f;
    }

    /// <summary>Drive 23's local, data-tunable hardcore rules. No networking or paid service is involved.</summary>
    public static class HardcoreRules
    {
        public static DifficultyRules For(DifficultyTier tier)
        {
            var r = new DifficultyRules();
            if (tier == DifficultyTier.HARD)
            {
                r.batterySpawnMultiplier = 0.75f;
                r.sanityDrainMultiplier = 1.2f;
                r.callBoxUsesPerChapter = 2;
                r.yumeMochiSpeedStep = 0.0375f;
                r.yumeMochiSpeedCap = 0.15f;
                r.chaseSpeedPerChapter = 0.06f;
                r.listenSecondsPerChapter = 0.5f;
                r.huntWindowMultiplier = 1.1f;
                r.batteryDrainPerSecond = 1.0f;
                r.batteryRechargePerSecond = 0.5f;
                r.healingPerSecond = 0.5f;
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
                r.batteryDrainPerSecond = 0.5f;
                r.batteryRechargePerSecond = 0.8f;
                r.healingPerSecond = 1.2f;
            }
            return r;
        }

        public static float ChaseSpeedMultiplier(DifficultyTier tier, int chapter)
            => 1 + For(tier).chaseSpeedPerChapter * Math.Max(0, chapter - 1);

        public static float YumeMochiSpeedBonus(DifficultyTier tier, int eaten)
            => Math.Min(For(tier).yumeMochiSpeedCap, Math.Max(0, eaten) * For(tier).yumeMochiSpeedStep);

        public static float BatterySpawnChance(DifficultyTier tier, float baseChance)
            => Clamp01(baseChance * For(tier).batterySpawnMultiplier);

        public static float SanityDrain(DifficultyTier tier, float baseDrain)
            => Math.Max(0, baseDrain) * For(tier).sanityDrainMultiplier;

        public static bool CanHoldHealing(DifficultyTier tier, int held)
            => held >= 0 && held < For(tier).maxHealingItems;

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

        public static int BellPatternLength(DifficultyTier tier, int chapter)
        {
            var r = For(tier);
            return Math.Min(12, r.bellBaseNotes + Math.Max(0, chapter - 1) + (tier == DifficultyTier.NOWHERE ? r.nowhereBellBonus : 0));
        }

        public static bool TimeWindowOpen(double minute, double opens, double closes)
            => !double.IsNaN(minute) && !double.IsNaN(opens) && !double.IsNaN(closes) && minute >= opens && minute < closes;

        /// <summary>A diegetic teaching hint key, not a difficulty softening or a story gate.</summary>
        public static string HintKey(int failures)
            => failures >= new DifficultyRules().antiFrustrationFailures ? "hardcore_hint" : "";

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
        public float battery = 100;
        public int healingItems = 1;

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

        public float DrainBattery(float amount)
        {
            if (amount > 0) battery = Math.Max(0, battery - amount);
            return battery;
        }

        public void RechargeBattery(float amount)
        {
            if (amount > 0) battery = Math.Min(100, battery + amount);
        }

        public bool UseHealing(DifficultyRules rules)
        {
            if (rules == null || healingItems <= 0 || healingItems > rules.maxHealingItems) return false;
            healingItems--;
            return true;
        }

        public bool AddHealing(DifficultyRules rules)
        {
            if (rules == null || healingItems < 0 || healingItems >= rules.maxHealingItems) return false;
            healingItems++;
            return true;
        }

        /// <summary>A death can reload an older autosave without erasing the cost of that death.</summary>
        public HardcoreProgress Snapshot()
        {
            var copy = new HardcoreProgress
            {
                deaths = deaths, dreadLevel = dreadLevel, yumeMochiEaten = yumeMochiEaten,
                doorClockPenaltyMinutes = doorClockPenaltyMinutes, battery = battery, healingItems = healingItems
            };
            copy.callBoxChapters.AddRange(callBoxChapters ?? new List<int>());
            copy.deletedFutureObjects.AddRange(deletedFutureObjects ?? new List<string>());
            return copy;
        }

        /// <summary>
        /// Restores a snapshot without letting an older autosave erase permanent progress.
        /// Death, dread, the Door-clock cost and eaten futures only move forward. Call-box
        /// entries keep the greatest number of uses for each chapter, including STORY-tier
        /// repeat uses. Battery and carried healing are snapshot values, as before.
        /// </summary>
        public void Restore(HardcoreProgress saved)
        {
            if (saved == null) throw new ArgumentNullException(nameof(saved));
            var savedCallBoxes = new List<int>(saved.callBoxChapters ?? new List<int>());
            var savedDeleted = new List<string>(saved.deletedFutureObjects ?? new List<string>());

            deaths = Math.Max(deaths, saved.deaths);
            dreadLevel = Math.Min(10, Math.Max(dreadLevel, saved.dreadLevel));
            yumeMochiEaten = Math.Max(yumeMochiEaten, saved.yumeMochiEaten);
            doorClockPenaltyMinutes = Math.Max(doorClockPenaltyMinutes, saved.doorClockPenaltyMinutes);
            battery = saved.battery; healingItems = saved.healingItems;

            var currentCounts = CountChapters(callBoxChapters);
            var savedCounts = CountChapters(savedCallBoxes);
            foreach (var pair in savedCounts)
                currentCounts[pair.Key] = Math.Max(currentCounts.TryGetValue(pair.Key, out int count) ? count : 0, pair.Value);
            callBoxChapters = new List<int>();
            foreach (var pair in currentCounts)
                for (int i = 0; i < pair.Value; i++) callBoxChapters.Add(pair.Key);

            if (deletedFutureObjects == null) deletedFutureObjects = new List<string>();
            var deleted = new HashSet<string>(deletedFutureObjects, StringComparer.Ordinal);
            foreach (string future in savedDeleted)
                if (!string.IsNullOrEmpty(future) && deleted.Add(future)) deletedFutureObjects.Add(future);
            yumeMochiEaten = Math.Max(yumeMochiEaten, deletedFutureObjects.Count);
        }

        static Dictionary<int, int> CountChapters(IEnumerable<int> chapters)
        {
            var counts = new Dictionary<int, int>();
            foreach (int chapter in chapters ?? new List<int>())
                counts[chapter] = counts.TryGetValue(chapter, out int count) ? count + 1 : 1;
            return counts;
        }
    }
}

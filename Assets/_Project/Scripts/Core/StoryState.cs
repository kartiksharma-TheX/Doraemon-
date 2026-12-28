using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>Everything a gate can ask about. This is the state that gets saved.</summary>
    public sealed class StoryState
    {
        public int Chapter = 1;
        public double PlayedSeconds;
        public double SecondsIntoPart;
        /// <summary>Drive 23 difficulty and persistent hardcore progress. Defaults preserve old saves.</summary>
        public DifficultyTier Difficulty = DifficultyTier.NOWHERE;
        public readonly HardcoreProgress Hardcore = new HardcoreProgress();
        public readonly Vitals Vitals = new Vitals();
        public readonly HashSet<string> Met = new HashSet<string>();
        public readonly HashSet<string> Items = new HashSet<string>();
        public readonly HashSet<string> Flags = new HashSet<string>();
        /// <summary>The cutscenes watched to the end in this run, and for each how many seconds of it were on the screen.</summary>
        public readonly HashSet<string> Seen = new HashSet<string>();
        public readonly Dictionary<string, float> SeenFor = new Dictionary<string, float>();
        /// <summary>Scenes completed on this device in an earlier run. This grants skip permission and is
        /// never current-run progress, except for the explicit legacy-save opening migration in SaveStore.</summary>
        public readonly HashSet<string> DeviceSeen = new HashSet<string>();
        /// <summary>The cutscenes that were skipped rather than watched to the end. A skip gets the story past them and nothing else.</summary>
        public readonly HashSet<string> Skipped = new HashSet<string>();
        /// <summary>True when this story was filled from a save, rather than made for a new game.</summary>
        public bool LoadedFromSave;

        public float SeenForScene(string scene) => SeenFor.TryGetValue(scene, out float seconds) ? seconds : float.MaxValue;


        public int Part => Chapter <= 3 ? 1 : 2;
        public double Minute => Math.Min(StoryClock.EndMinute, StoryClock.MinuteAt(Part, SecondsIntoPart) + Hardcore.doorClockPenaltyMinutes);
        public SkyPhase Sky => StoryClock.PhaseAt(Minute);
        public float YumeMochiSpeedBonus => Hardcore.YumeMochiSpeedBonus(Difficulty);
        public DifficultyRules Rules => HardcoreRules.For(Difficulty);
        public float SanityDrain(float baseDrain) => HardcoreRules.SanityDrain(Difficulty, baseDrain);
        public bool CanUseCallBox(int chapter) => HardcoreRules.CanUseCallBox(Difficulty, chapter, Hardcore.callBoxChapters);
        public bool CanHoldHealing(int held) => HardcoreRules.CanHoldHealing(Difficulty, held);

        public void RegisterDeath() => Hardcore.RegisterDeath(HardcoreRules.For(Difficulty));
        public bool EatYumeMochi(string futureObject) => Hardcore.EatYumeMochi(futureObject, HardcoreRules.For(Difficulty));
        public bool TryUseCallBox(int chapter) => Hardcore.TryUseCallBox(Difficulty, chapter, HardcoreRules.For(Difficulty));

        public void AdvanceTo(int chapter)
        {
            if (chapter <= Chapter) return;
            int before = Part;
            Chapter = chapter;
            if (Part != before) SecondsIntoPart = 0;
        }

        public void Tick(double dt)
        {
            PlayedSeconds += dt;
            SecondsIntoPart = Math.Min(StoryClock.PartSeconds, SecondsIntoPart + dt);
        }
    }

    public sealed class Vitals
    {
        public float Health = 100, Nerve = 100, Stamina = 100;

        public void Hurt(float v) => Health = Clamp(Health - v);
        public void Heal(float v) => Health = Clamp(Health + v);
        public void Unnerve(float v) => Nerve = Clamp(Nerve - v);
        public void Steady(float v) => Nerve = Clamp(Nerve + v);
        public void Tire(float v) => Stamina = Clamp(Stamina - v);
        public void Rest(float v) => Stamina = Clamp(Stamina + v);
        static float Clamp(float v) => v < 0 ? 0 : v > 100 ? 100 : v;
    }
}

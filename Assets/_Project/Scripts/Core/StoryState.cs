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
        public readonly Vitals Vitals = new Vitals();
        public readonly HashSet<string> Met = new HashSet<string>();
        public readonly HashSet<string> Items = new HashSet<string>();
        public readonly HashSet<string> Flags = new HashSet<string>();

        public int Part => Chapter <= 3 ? 1 : 2;
        public double Minute => StoryClock.MinuteAt(Part, SecondsIntoPart);
        public SkyPhase Sky => StoryClock.PhaseAt(Minute);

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

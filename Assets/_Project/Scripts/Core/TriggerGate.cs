using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>The conditions an event needs. Every one must hold before the event may fire.</summary>
    public sealed class TriggerGate
    {
        public int MinChapter = 1;
        public int MaxChapter = 99;
        public string[] Met = Array.Empty<string>();
        public string[] Items = Array.Empty<string>();
        public string[] Flags = Array.Empty<string>();
        public SkyPhase? Sky;
        public float? NerveBelow;

        /// <summary>Null when open; otherwise the first unmet condition.</summary>
        public string Blocker(StoryState s)
        {
            if (s.Chapter < MinChapter) return "chapter:" + MinChapter;
            if (s.Chapter > MaxChapter) return "expired";
            foreach (var m in Met) if (!s.Met.Contains(m)) return "met:" + m;
            foreach (var i in Items) if (!s.Items.Contains(i)) return "item:" + i;
            foreach (var f in Flags) if (!s.Flags.Contains(f)) return "flag:" + f;
            if (Sky.HasValue && s.Sky != Sky.Value) return "sky:" + Sky.Value;
            if (NerveBelow.HasValue && s.Vitals.Nerve >= NerveBelow.Value) return "nerve";
            return null;
        }

        public bool IsOpen(StoryState s) => Blocker(s) == null;
    }

    public enum GateStatus { Untouched, Pending, Fired }

    /// <summary>
    /// Holds every event. Reaching an event early marks it PENDING. It fires once its last
    /// condition is met: at once if it can fire anywhere, or else on the next visit.
    /// </summary>
    public sealed class GateBoard
    {
        readonly Dictionary<string, StoryEvent> events = new Dictionary<string, StoryEvent>();
        readonly Dictionary<string, GateStatus> status = new Dictionary<string, GateStatus>();

        public event Action<StoryEvent> Fired;
        public event Action<StoryEvent, string> NotYet;

        public GateBoard(IEnumerable<StoryEvent> all)
        {
            foreach (var e in all)
            {
                if (events.ContainsKey(e.Id)) throw new ArgumentException("Duplicate event id " + e.Id);
                events[e.Id] = e;
                status[e.Id] = GateStatus.Untouched;
            }
        }

        public IEnumerable<StoryEvent> All => events.Values;
        public GateStatus StatusOf(string id) => status[id];

        /// <summary>Call when the player reaches the event's place.</summary>
        public bool Arrive(string id, StoryState s)
        {
            var e = events[id];
            if (status[id] == GateStatus.Fired) return false;
            string why = e.Gate.Blocker(s);
            if (why == null) { Fire(e, s); return true; }
            if (why == "expired") return false;
            bool first = status[id] != GateStatus.Pending;
            status[id] = GateStatus.Pending;
            if (first) NotYet?.Invoke(e, why);
            return false;
        }

        /// <summary>Call when state changes. Fires pending events that do not need the player in place.</summary>
        public int Refresh(StoryState s)
        {
            var ready = new List<StoryEvent>();
            foreach (var e in events.Values)
                if (e.FiresAnywhere && status[e.Id] == GateStatus.Pending && e.Gate.IsOpen(s)) ready.Add(e);
            foreach (var e in ready) Fire(e, s);
            return ready.Count;
        }

        void Fire(StoryEvent e, StoryState s)
        {
            status[e.Id] = GateStatus.Fired;
            e.Grant(s);
            Fired?.Invoke(e);
        }

        public List<string> IdsWith(GateStatus g)
        {
            var list = new List<string>();
            foreach (var kv in status) if (kv.Value == g) list.Add(kv.Key);
            list.Sort(StringComparer.Ordinal);
            return list;
        }

        public void Restore(IEnumerable<string> fired, IEnumerable<string> pending)
        {
            foreach (var id in new List<string>(status.Keys)) status[id] = GateStatus.Untouched;
            foreach (var id in pending) if (status.ContainsKey(id)) status[id] = GateStatus.Pending;
            foreach (var id in fired) if (status.ContainsKey(id)) status[id] = GateStatus.Fired;
        }
    }

    public enum EventKind { Main, Side }

    public sealed class StoryEvent
    {
        public string Id, Title, Objective, NotYetHint;
        public string Card = ""; // main events only
        public EventKind Kind = EventKind.Main;
        public string District;
        public float X, Z;
        public bool FiresAnywhere;
        public TriggerGate Gate = new TriggerGate();

        public string[] GivesMet = Array.Empty<string>();
        public string[] GivesItems = Array.Empty<string>();
        public string[] GivesFlags = Array.Empty<string>();
        public int GivesChapter;

        // Side events only. Play comes first; one unsettling detail closes the event.
        public string Play, Unease;
        public float PlaySeconds, UneaseSeconds;
        public bool IsPromise;

        public void Grant(StoryState s)
        {
            foreach (var m in GivesMet) s.Met.Add(m);
            foreach (var i in GivesItems) s.Items.Add(i);
            foreach (var f in GivesFlags) s.Flags.Add(f);
            if (GivesChapter > 0) s.AdvanceTo(GivesChapter);
        }
    }
}

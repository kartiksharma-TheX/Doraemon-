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
        /// <summary>Earliest Door-clock minute; -1 leaves the legacy event gates unchanged.</summary>
        public float MinMinute = -1;
        /// <summary>Scenes the player must have watched to the end first. A skip does not stand in for them.</summary>
        public string[] Watched = Array.Empty<string>();
        /// <summary>Scenes that must have been watched to the end, or skipped by the player, before this event may fire.</summary>
        public string[] ScenesOver = Array.Empty<string>();
        /// <summary>True when nothing but those scenes was ever asked of the event: once they are over it opens by itself, wherever the player is.</summary>
        public bool OpensWhenTheyAreOver => ScenesOver.Length > 0 && !AsksForAnythingElse;

        /// <summary>Null when open; otherwise the first unmet condition.</summary>
        public string Blocker(StoryState s)
        {
            if (s.Chapter < MinChapter) return "chapter:" + MinChapter;
            if (s.Chapter > MaxChapter) return "expired";
            if (MinMinute >= 0 && (double.IsNaN(s.Minute) || s.Minute < MinMinute)) return "time:" + MinMinute;
            foreach (var m in Met) if (!s.Met.Contains(m)) return "met:" + m;
            foreach (var i in Items) if (!s.Items.Contains(i)) return "item:" + i;
            foreach (var f in Flags) if (!s.Flags.Contains(f)) return "flag:" + f;
            if (Sky.HasValue && s.Sky != Sky.Value) return "sky:" + Sky.Value;
            if (NerveBelow.HasValue && s.Vitals.Nerve >= NerveBelow.Value) return "nerve";
            // The scenes come last, after every other condition: the opening is what opens the first beat, and only then does it say the opening is over.
            // They are last so that nothing can tell the scenes have been watched by whether a later condition fails.
            foreach (var scene in Watched) if (!s.Seen.Contains(scene)) return "seen:" + scene;
            foreach (var scene in ScenesOver) if (!s.Seen.Contains(scene) && !s.Skipped.Contains(scene)) return "seen:" + scene;
            return null;
        }

        public bool IsOpen(StoryState s) => Blocker(s) == null;

        /// <summary>True when the event asks for something besides its scenes.</summary>
        public bool AsksForAnythingElse => MinChapter > 1 || MaxChapter < 99 || MinMinute >= 0 || Met.Length > 0 || Items.Length > 0 || Flags.Length > 0 || Sky.HasValue || NerveBelow.HasValue || Watched.Length > 0;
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
        readonly int madeUnder = GameData.StoryVersion; // the tables it was made from
        StoryState state;
        /// <summary>What restoring a save has just found to have opened and fired, whether or not the save listed them. The game has their cards to show.</summary>
        List<StoryEvent> opened = new List<StoryEvent>();
        public IEnumerable<StoryEvent> OpenedByTheSave => opened;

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
        /// <summary>
        /// True once the tables have been read again since this board was made, so that its events belong to a story that is no longer open. The game reads the tables once, so a board never gets
        /// here. A test that changes the tables in the middle does, and the board must not go on with half of one reading and half of another.
        /// </summary>
        bool Stale => madeUnder != GameData.StoryVersion;

        public GateStatus StatusOf(string id) => status[id];

        public bool Has(string id) => events.ContainsKey(id);


        /// <summary>Call when the player reaches the event's place. Events that wait for scenes do not fire here: the scenes fire them, wherever the player is.</summary>
        public bool Arrive(string id, StoryState s)
        {
            state = s;
            var e = events[id];
            if (status[id] == GateStatus.Fired) return false;
            string why = e.Gate.OpensWhenTheyAreOver ? "scenes" : e.Gate.Blocker(s);
            // Walking to a scene's marker is not a substitute for watching the
            // scene. The scene itself carries this event when it ends.
            if (why == null && !SceneIsOver(e, s)) why = "scene:" + e.Scene;
            if (why == null) { Fire(e, s); return true; }
            if (why == "expired" || why == "scenes") return false;
            bool first = status[id] != GateStatus.Pending;
            status[id] = GateStatus.Pending;
            if (first) NotYet?.Invoke(e, why);
            return false;
        }

        /// <summary>
        /// Call when state changes. Fires every event that fires anywhere and whose conditions now hold, whether or not the player has been to its place first.
        /// (Only an event that does not wait for scenes used to need a first visit.) Returns how many fired.
        /// </summary>
        /// <summary>True when an event has no scene, or its own scene is watched/skipped.</summary>
        public static bool SceneIsOver(StoryEvent e, StoryState s)
            => e == null || string.IsNullOrEmpty(e.Scene) || s != null && (s.Seen.Contains(e.Scene) || s.Skipped.Contains(e.Scene));

        public int Refresh(StoryState s)
        {
            state = s;
            int count = 0;
            // One beat at a time: what it gives may open the next. So the list is made afresh after each.
            while (true)
            {
                StoryEvent next = null;
                foreach (var e in events.Values)
                    if ((e.FiresAnywhere || !string.IsNullOrEmpty(e.Scene)) && SceneIsOver(e, s) && status[e.Id] != GateStatus.Fired && e.Gate.IsOpen(s) && (next == null || string.CompareOrdinal(e.Id, next.Id) < 0)) next = e;
                if (next == null) return count;
                Fire(next, s);
                count++;
            }
        }

        void Fire(StoryEvent e, StoryState s)
        {
            Fire(e, s, true);
        }

        // told: whether the firing is announced. A save that opens an event says so itself, through the list it hands back.
        void Fire(StoryEvent e, StoryState s, bool told)
        {
            status[e.Id] = GateStatus.Fired;
            e.Grant(s);
            if (told) Fired?.Invoke(e);
        }

        /// <summary>
        /// True when every scene the gate names as over has been watched to the end or skipped. False when it names none.
        /// A save never lists scenes, so this is the only way to know whether the scenes an event waited for are over in it.
        /// </summary>
        public static bool ScenesAreOver(TriggerGate gate, StoryState s)
        {
            if (gate == null || gate.ScenesOver == null || s == null) return false;
            bool named = false, all = true;
            foreach (var scene in gate.ScenesOver)
            {
                if (string.IsNullOrEmpty(scene)) { all = false; continue; }
                named = true;
                if (!(s.Seen.Contains(scene) || s.Skipped.Contains(scene))) all = false;
            }
            return named && all;
        }

        public List<string> IdsWith(GateStatus g)
        {
            var list = new List<string>();
            foreach (var kv in status) if (kv.Value == g) list.Add(kv.Key);
            list.Sort(StringComparer.Ordinal);
            return list;
        }

        /// <summary>
        /// Called when a cutscene is over, watched to the end or skipped. A skip only gets the story past the scene.
        /// Fires every event that the scene opens and that asks for nothing else, wherever the player is: the story has gone on by itself.
        /// Returns how many fired. Their cards are the caller's to show.
        /// </summary>
        public int SceneOver(string scene, StoryState s)
        {
            if (string.IsNullOrEmpty(scene) || s == null) return 0;
            // The scene is over, however it ended. If it was not watched to the end, it was skipped.
            if (!s.Seen.Contains(scene) || s.Skipped.Contains(scene))
            {
                s.Skipped.Add(scene);
                s.Seen.Remove(scene);
                s.SeenFor.Remove(scene);
            }
            state = s;
            var ready = new List<StoryEvent>();
            foreach (var e in events.Values)
                if (status[e.Id] != GateStatus.Fired && e.Gate.OpensWhenTheyAreOver && Array.IndexOf(e.Gate.ScenesOver, scene) >= 0 && e.Gate.IsOpen(s)) ready.Add(e);
            foreach (var e in ready) Fire(e, s);
            return ready.Count;
        }

        /// <summary>
        /// Called when a cutscene is over, watched to the end or skipped. A skip only gets the story past the scene, and a scene skipped is never remembered as watched.
        /// The scene's own event has fired then, however the player stands otherwise, and so has whatever the scene opens. Returns how many fired.
        /// </summary>
        public int CutsceneOver(string scene, StoryState s)
        {
            if (string.IsNullOrEmpty(scene) || s == null) return 0;
            if (!s.Seen.Contains(scene) || s.Skipped.Contains(scene))
            {
                s.Skipped.Add(scene);
                s.Seen.Remove(scene);
                s.SeenFor.Remove(scene);
            }
            state = s;
            int count = SceneOver(scene, s);
            var own = StoryCatalogue.EventOf(scene);
            if (own != null && events.TryGetValue(own.Id, out var e) && status[e.Id] != GateStatus.Fired)
            {
                Fire(e, s);
                count++;
            }
            return count;
        }

        /// <summary>After loading a save: everything the loaded state can fire anywhere does, and whatever its scenes have opened, so that a save is not left without a story. Returns how many fired.</summary>
        public int CatchUp(StoryState s)
        {
            state = s;
            int count = 0;
            while (true) // one beat at a time: what it gives may open the next
            {
                StoryEvent next = null;
                foreach (var e in events.Values)
                    if (status[e.Id] != GateStatus.Fired && SceneIsOver(e, s) && (e.FiresAnywhere || e.Gate.OpensWhenTheyAreOver || !string.IsNullOrEmpty(e.Scene)) && e.Gate.IsOpen(s) && (next == null || string.CompareOrdinal(e.Id, next.Id) < 0)) next = e;
                if (next == null) return count;
                Fire(next, s);
                count++;
            }
        }

        /// <summary>True when the event carries on from its scene and that scene is over, watched or skipped. For such an event nothing else about scenes is asked.</summary>
        static bool CarriesOnItsScene(StoryEvent e, StoryState s)
            => !string.IsNullOrEmpty(e.Scene) && (s.Seen.Contains(e.Scene) || s.Skipped.Contains(e.Scene));

        /// <summary>
        /// After loading a save. The save says which events have fired, and which were pending. The ones that wait for scenes it need not list: see below.
        /// If openingByItself is given, an event that can fire anywhere and whose conditions hold fires now, as it would have in the game, and is listed there
        /// as well as in OpenedByTheSave. firstBeatHasHappened: the story was told that its opening is over before this, as the game tells it on loading a save
        /// (see SaveStore.Restore). The town begins with the first beat, so then it has happened already and is no news here. It has not fired when this is false and the
        /// save does not list it. Either way, an event that opens when its scenes are over, and has fired, is counted as such and is no news here.
        /// </summary>
        public void Restore(IEnumerable<string> fired, IEnumerable<string> pending, StoryState s = null, List<StoryEvent> openingByItself = null, bool firstBeatHasHappened = false)
        {
            state = s;
            opened = new List<StoryEvent>();
            foreach (var id in new List<string>(status.Keys)) status[id] = GateStatus.Untouched;
            if (pending != null) foreach (var id in pending) if (status.ContainsKey(id)) status[id] = GateStatus.Pending;
            if (fired != null) foreach (var id in fired) if (status.ContainsKey(id)) status[id] = GateStatus.Fired;
            if (s == null || Stale) return; // of a story that is no longer open, nothing is made to have happened
            // Events that open when their scenes are over: a save never lists them. So, given the story as it is now, each of them either has fired, in which case
            // what it gives was given, or it has not, in which case what it gives is taken back.
            foreach (var e in events.Values)
            {
                if (!e.Gate.OpensWhenTheyAreOver && string.IsNullOrEmpty(e.Scene)) continue;
                // Its scenes are written in the story table and nowhere in a save. A save without them is from before it waited for them, or from before it existed.
                // An event that carries on from a scene has fired once that scene is over, watched or skipped: its autosave was made then. Whatever else it asks of the player, it is done.
                if (!string.IsNullOrEmpty(e.Scene) && (s.Seen.Contains(e.Scene) || s.Skipped.Contains(e.Scene)) && status[e.Id] != GateStatus.Fired)
                {
                    bool alreadyHappened = firstBeatHasHappened && e.FiresAnywhere && e.Gate.IsOpen(s) && StoryCatalogue.IsOpening(e.Id);
                    if (status[e.Id] != GateStatus.Pending && !alreadyHappened) opened.Add(e);
                    status[e.Id] = GateStatus.Fired;
                    e.Grant(s);
                    continue;
                }
                // An event that carries on from a scene waits for that scene, watched or skipped, and for nothing else about scenes: whatever its gate names besides does not hold it.
                if (!CarriesOnItsScene(e, s) && !ScenesAreOver(e.Gate, s)) continue;
                // It has fired if the save lists it, or if the player is past it (a later chapter, or everything it gives already held), or if its scenes are over, it can fire anywhere and its gate is open now.
                bool firedInTheSave = status[e.Id] == GateStatus.Fired;
                bool past = e.MoreThanWhatItGives(s) || e.AlreadyGiven(s);
                bool firstBeat = firstBeatHasHappened && e.FiresAnywhere && e.Gate.IsOpen(s) && StoryCatalogue.IsOpening(e.Id); // the opening's own way into the story, which opens when its scenes are over
                if (firedInTheSave || past || firstBeat || (e.FiresAnywhere && e.Gate.IsOpen(s)))
                {
                    if (!firedInTheSave && !firstBeat) opened.Add(e); // the save did not say so: it opens now, which is news for the caller to show. The first beat is not: the town began with it.
                    status[e.Id] = GateStatus.Fired;
                    e.Grant(s);
                }
                else { status[e.Id] = GateStatus.Untouched; e.TakeBack(s); } // what it gives is held as the first game left it: given in full, or not at all
            }
            if (openingByItself != null)
            {
                // News as well: whatever else opens by itself now, as it would have in the game.
                // Without the firing being announced: it is news that comes with the save, and it is in the list.
                while (true)
                {
                    StoryEvent next = null;
                    foreach (var e in events.Values)
                        if ((e.FiresAnywhere || !string.IsNullOrEmpty(e.Scene)) && SceneIsOver(e, s) && status[e.Id] != GateStatus.Fired && e.Gate.IsOpen(s) && (next == null || string.CompareOrdinal(e.Id, next.Id) < 0)) next = e;
                    if (next == null) break;
                    Fire(next, s, false);
                    openingByItself.Add(next);
                }
            }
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
        /// <summary>True when it fires wherever the player is, once its conditions hold, without their going to its place. Every event that opens when its scenes are over does, and every event of a scene does.</summary>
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
        /// <summary>The cutscene this event carries on from, or "" for none. It has fired once that scene is over, however it ended.</summary>
        public string Scene = "";
        /// <summary>True when the game makes its autosave once this event has fired.</summary>
        public bool AutosaveAfter;
        public bool SideEvent => Kind == EventKind.Side;

        /// <summary>True when all that stands between the player and this event is the end of its cutscene, and nothing besides them is asked of them.</summary>
        public bool WaitingForItsScene(StoryState s) => !string.IsNullOrEmpty(Scene) && Gate.Blocker(s) == "seen:" + Scene;

        /// <summary>The reverse of Grant, for loading a save in which this event has not happened after all.</summary>
        public void TakeBack(StoryState s)
        {
            foreach (var m in GivesMet) s.Met.Remove(m);
            foreach (var i in GivesItems) s.Items.Remove(i);
            foreach (var f in GivesFlags) s.Flags.Remove(f);
            if (GivesChapter > 0 && s.Chapter == GivesChapter) s.Chapter = GivesChapter - 1;
        }

        /// <summary>True when the state already holds all that the event gives: it has happened, whether or not a save says so.</summary>
        public bool AlreadyGiven(StoryState s)
        {
            bool gives = GivesMet.Length > 0 || GivesItems.Length > 0 || GivesFlags.Length > 0 || GivesChapter > 0;
            if (!gives) return false;
            foreach (var m in GivesMet) if (!s.Met.Contains(m)) return false;
            foreach (var i in GivesItems) if (!s.Items.Contains(i)) return false;
            foreach (var f in GivesFlags) if (!s.Flags.Contains(f)) return false;
            if (GivesChapter > 0 && s.Chapter < GivesChapter) return false;
            return true;
        }

        /// <summary>True when the state already holds more than the event gives: the story is past it, so it has happened.</summary>
        public bool MoreThanWhatItGives(StoryState s) => (GivesChapter > 0 && s.Chapter > GivesChapter) || (GivesChapter == 0 && s.Chapter > Gate.MinChapter);


        public void Grant(StoryState s)
        {
            foreach (var m in GivesMet) s.Met.Add(m);
            foreach (var i in GivesItems) s.Items.Add(i);
            foreach (var f in GivesFlags) s.Flags.Add(f);
            if (GivesChapter > 0) s.AdvanceTo(GivesChapter);
        }
    }
}

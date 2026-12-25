using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace Nightpost.Core
{
    /// <summary>How much of one cutscene has been watched.</summary>
    [Serializable] public sealed class SeenScene { public string id = ""; public float seconds; }

    public sealed class SaveData
    {
        public int version = 1;
        public int chapter = 1;
        public double playedSeconds, secondsIntoPart;
        public float health = 100, nerve = 100, stamina = 100;
        public float x, y, z, yaw;
        public List<string> met = new List<string>(), items = new List<string>(), flags = new List<string>();
        public List<string> fired = new List<string>(), pending = new List<string>(), scares = new List<string>();
        public int scaresPart1, scaresPart2;
        public double lastScareAt;
        /// <summary>How many seconds of each cutscene have been watched to the end. For a scene that cannot be skipped, this is where it begins when it is seen again, so that nothing is missed.</summary>
        public List<SeenScene> sceneSeconds = new List<SeenScene>();
        public string savedAtUtc = "", place = "";
        /// <summary>The cutscenes watched to the end, so that they may be skipped afterwards.</summary>
        public List<string> seenScenes = new List<string>();
        /// <summary>The cutscenes that were skipped. Missing in a save written before the opening could be skipped: then nothing was skipped.</summary>
        public List<string> skippedScenes = new List<string>();

        public static SaveData Capture(StoryState s, GateBoard board, ScareBudget scares, string[] scenesSeen = null)
        {
            return new SaveData
            {
                chapter = s.Chapter, playedSeconds = s.PlayedSeconds, secondsIntoPart = s.SecondsIntoPart,
                health = s.Vitals.Health, nerve = s.Vitals.Nerve, stamina = s.Vitals.Stamina,
                met = new List<string>(s.Met), items = new List<string>(s.Items), flags = new List<string>(s.Flags),
                fired = board.IdsWith(GateStatus.Fired), pending = board.IdsWith(GateStatus.Pending),
                scares = new List<string>(scares.Used),
                scaresPart1 = scares.SpentIn(1), scaresPart2 = scares.SpentIn(2),
                lastScareAt = double.IsInfinity(scares.LastAt) ? 0 : scares.LastAt,
                seenScenes = new List<string>(scenesSeen ?? Array.Empty<string>())
            };
        }

        /// <summary>
        /// Puts the story back as the save has it. If openingByItself is given, whatever opens by itself now, as it would have in the game, is put there for the caller to show.
        /// firstBeatHasHappened: the town begins with the first beat, and the story has been told that its opening is over, so the first beat has happened whatever the save lists. The game says it
        /// through SaveStore.Restore, and so says nothing else.
        /// The caller must have told the story of the scenes watched to the end on this machine before this, as a new game is told of them: the town begins with the first beat.
        /// </summary>
        public void Apply(StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself = null, bool firstBeatHasHappened = false)
        {
            Fill(s, board, budget, openingByItself, firstBeatHasHappened);
        }

        // The save itself laid into the story: scenes first, then everything else, then the events, because whether an event has fired can depend on which scenes were watched or skipped.
        void Fill(StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself, bool firstBeatHasHappened)
        {
            // A save says which scenes were skipped, so what the story was told of skips before is laid aside. A save does not have to say which scenes were watched:
            // it need only list the ones that were watched. So what the story was told of watching is kept, and added to by what the save lists.
            s.Skipped.Clear();
            // A save says which scenes were skipped. A scene it lists and does not call skipped was watched. One it does not list at all was watched whole.
            foreach (var id in skippedScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id)) { s.Skipped.Add(id); s.Seen.Remove(id); }
            var listed = new HashSet<string>();
            foreach (var id in seenScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id) && !s.Skipped.Contains(id)) listed.Add(id);
            foreach (var e in sceneSeconds ?? new List<SeenScene>()) if (!string.IsNullOrEmpty(e.id) && !s.Skipped.Contains(e.id)) { listed.Add(e.id); s.SeenFor[e.id] = e.seconds; }
            foreach (var id in listed) { s.Seen.Add(id); if (!s.SeenFor.ContainsKey(id)) s.SeenFor[id] = float.MaxValue; }
            s.Chapter = chapter; s.PlayedSeconds = playedSeconds; s.SecondsIntoPart = secondsIntoPart;
            s.Vitals.Health = health; s.Vitals.Nerve = nerve; s.Vitals.Stamina = stamina;
            Fill(s.Met, met); Fill(s.Items, items); Fill(s.Flags, flags);
            board.Restore(fired, pending, s, openingByItself, firstBeatHasHappened);
            budget.Restore(scares, scaresPart1, scaresPart2, lastScareAt);
        }

        static void Fill(HashSet<string> to, List<string> from)
        {
            to.Clear();
            foreach (var v in from) to.Add(v);
        }
    }

    public interface ISaveCodec
    {
        string Encode(SaveData data);
        SaveData Decode(string text);
    }

    /// <summary>
    /// Slot 0 is the autosave; slots 1 to 3 are manual. Each file starts with a checksum.
    /// The last good file is kept as .bak and is used if the main file is damaged.
    /// </summary>
    public sealed class SaveStore
    {
        public const int AutoSlot = 0, SlotCount = 4;
        readonly string folder;
        readonly ISaveCodec codec;

        public SaveStore(string folder, ISaveCodec codec) { this.folder = folder; this.codec = codec; }

        /// <summary>
        /// Makes a story of its own from the save. The scenes watched to the end on this machine are told to it first, as GameRoot does it when a new game begins,
        /// because the town begins with the first beat and a save does not list scenes.
        /// If openingByItself is given, whatever the save opens that it does not list, or that opens by itself on loading, as it would have in the game, is put there
        /// for the caller to show. Never more than once each. The first beat is never in it: the town begins with it.
        /// </summary>
        public void Restore(SaveData data, StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself = null)
        {
            if (data == null || s == null || board == null || budget == null) return;
            if (openingByItself != null) openingByItself.Clear();
            // The town begins with the first beat, so in a story whose opening is over the first beat has happened, and the save need not say so. It happens first, so that it is no news.
            bool firstBeatHasHappened = StoryCatalogue.TownBeginsWithTheFirstBeat(s);
            data.Apply(s, board, budget, openingByItself, firstBeatHasHappened);
        }

        /// <summary>The folder the saves are kept in.</summary>
        public string Folder => folder;

        public string PathOf(int slot)
        {
            if (slot < 0 || slot >= SlotCount) throw new ArgumentOutOfRangeException(nameof(slot));
            return Path.Combine(folder, slot == AutoSlot ? "autosave.json" : "slot" + slot + ".json");
        }

        public void Write(int slot, SaveData data)
        {
            Directory.CreateDirectory(folder);
            data.savedAtUtc = DateTime.UtcNow.ToString("o");
            string path = PathOf(slot), temp = path + ".tmp", body = codec.Encode(data);
            File.WriteAllText(temp, "NP1 " + Checksum(body) + "\n" + body, new UTF8Encoding(false));
            // Never let a damaged main file overwrite a good backup.
            if (File.Exists(path) && ReadFile(path) != null) File.Copy(path, path + ".bak", true);
            if (File.Exists(path)) File.Delete(path);
            File.Move(temp, path);
        }

        public SaveData Read(int slot, out bool usedBackup)
        {
            string path = PathOf(slot);
            var data = ReadFile(path);
            usedBackup = false;
            if (data != null) return data;
            data = ReadFile(path + ".bak");
            usedBackup = data != null;
            return data;
        }

        public void Delete(int slot) { File.Delete(PathOf(slot)); File.Delete(PathOf(slot) + ".bak"); }

        /// <summary>Every save gone, the autosave and its backup too.</summary>
        public void DeleteAll() { for (int slot = 0; slot < SlotCount; slot++) Delete(slot); }

        /// <summary>True when the file of scenes watched to the end is there.</summary>
        public bool HasSeen => File.Exists(SeenPath);

        /// <summary>The cutscenes watched to the end on this machine. Kept beside the saves and not with them, because the Bible lets a scene be skipped after first viewing.</summary>
        public const string SeenFile = "seen.json";

        public string SeenPath => Path.Combine(folder, SeenFile);

        public List<SeenScene> ReadSeen()
        {
            try
            {
                if (!File.Exists(SeenPath)) return new List<SeenScene>();
                var seen = codec.Decode(File.ReadAllText(SeenPath))?.sceneSeconds;
                return seen ?? new List<SeenScene>();
            }
            catch (Exception) { return new List<SeenScene>(); }
        }

        public void WriteSeen(IEnumerable<KeyValuePair<string, float>> seen)
        {
            try
            {
                var data = new SaveData();
                foreach (var kv in seen) data.sceneSeconds.Add(new SeenScene { id = kv.Key, seconds = kv.Value });
                Directory.CreateDirectory(folder);
                File.WriteAllText(SeenPath, codec.Encode(data), new UTF8Encoding(false));
            }
            catch (IOException) { } // nothing is lost but the remembering
        }

        public void ForgetSeen() { try { File.Delete(SeenPath); } catch (IOException) { } }

        SaveData ReadFile(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                string text = File.ReadAllText(path);
                int nl = text.IndexOf('\n');
                if (nl < 0 || !text.StartsWith("NP1 ", StringComparison.Ordinal)) return null;
                string body = text.Substring(nl + 1);
                return text.Substring(4, nl - 4) == Checksum(body) ? codec.Decode(body) : null;
            }
            catch (IOException) { return null; }
            catch (UnauthorizedAccessException) { return null; }
        }

        static string Checksum(string s)
        {
            ulong h = 14695981039346656037UL;
            foreach (byte b in Encoding.UTF8.GetBytes(s)) { h ^= b; h *= 1099511628211UL; }
            return h.ToString("x16");
        }
    }
}

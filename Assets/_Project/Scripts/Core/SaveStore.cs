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
        public const int CurrentVersion = 2;
        /// <summary>Version 1 saves without scene entries use the legacy opening migration.</summary>
        public int version = 1;
        public int chapter = 1;
        public double playedSeconds, secondsIntoPart;
        public float health = 100, nerve = 100, stamina = 100;
        public float x, y, z, yaw;
        public List<string> met = new List<string>(), items = new List<string>(), flags = new List<string>();
        public List<string> fired = new List<string>(), pending = new List<string>(), scares = new List<string>();
        public int scaresPart1, scaresPart2;
        public double lastScareAt;
        /// <summary>
        /// How many seconds of each cutscene have been watched to the end in this story. Since the owner's cutscene law of 25 December a scene watched before is played again from
        /// its first picture and may be left by the player, so these seconds say nothing about where it begins. They are kept, and read, so that saves do not lose them.
        /// </summary>
        public List<SeenScene> sceneSeconds = new List<SeenScene>();
        public string savedAtUtc = "", place = "";
        /// <summary>The cutscenes watched to the end in this story. A scene watched before may be left by the player; the first time it may not.</summary>
        public List<string> seenScenes = new List<string>();
        /// <summary>The cutscenes that were skipped. A save written before 25 December does not have the list: then nothing was skipped.</summary>
        public List<string> skippedScenes = new List<string>();
        /// <summary>Drive 23 progress is saved locally with the story; older saves simply use the defaults.</summary>
        public int difficulty = 0, deaths = 0, dreadLevel = 0, yumeMochiEaten = 0;
        public float battery = 100;
        public int healingItems = 1;
        public double doorClockPenaltyMinutes;
        public List<int> callBoxChapters = new List<int>();
        public List<string> deletedFutureObjects = new List<string>();

        public static SaveData Capture(StoryState s, GateBoard board, ScareBudget scares, string[] scenesSeen = null)
        {
            return new SaveData
            {
                version = CurrentVersion,
                chapter = s.Chapter, playedSeconds = s.PlayedSeconds, secondsIntoPart = s.SecondsIntoPart,
                health = s.Vitals.Health, nerve = s.Vitals.Nerve, stamina = s.Vitals.Stamina,
                met = new List<string>(s.Met), items = new List<string>(s.Items), flags = new List<string>(s.Flags),
                fired = board.IdsWith(GateStatus.Fired), pending = board.IdsWith(GateStatus.Pending),
                scares = new List<string>(scares.Used),
                scaresPart1 = scares.SpentIn(1), scaresPart2 = scares.SpentIn(2),
                lastScareAt = double.IsInfinity(scares.LastAt) ? 0 : scares.LastAt,
                difficulty = (int)s.Difficulty, deaths = s.Hardcore.deaths, dreadLevel = s.Hardcore.dreadLevel,
                yumeMochiEaten = s.Hardcore.yumeMochiEaten, doorClockPenaltyMinutes = s.Hardcore.doorClockPenaltyMinutes,
                battery = s.Hardcore.battery, healingItems = s.Hardcore.healingItems,
                callBoxChapters = new List<int>(s.Hardcore.callBoxChapters), deletedFutureObjects = new List<string>(s.Hardcore.deletedFutureObjects),
                seenScenes = new List<string>(scenesSeen ?? Array.Empty<string>())
            };
        }

        /// <summary>
        /// Puts the story back as the save has it. If openingByItself is given, whatever opens by itself now, as it would have in the game, is put there for the caller to show.
        /// firstBeatHasHappened: the town begins with the first beat, and the story has been told that its opening is over, so the first beat has happened whatever the save lists. The game says it
        /// through SaveStore.Restore, and so says nothing else.
        /// Scene history is replaced before the save's other state is applied. A version 1 save with no scene entries is a legacy save: its opening progress is migrated
        /// explicitly from the device's remembered opening scenes, never from stale scenes in the reused run. Current empty lists stay empty.
        /// </summary>
        public void Apply(StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself = null, bool firstBeatHasHappened = false)
        {
            Fill(s, board, budget, openingByItself, firstBeatHasHappened);
        }

        /// <summary>True when this save has the current scene-list schema or any usable scene history.</summary>
        public bool HasSceneHistory()
        {
            if (version >= CurrentVersion) return true;
            foreach (var id in seenScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id)) return true;
            foreach (var e in sceneSeconds ?? new List<SeenScene>()) if (e != null && !string.IsNullOrEmpty(e.id)) return true;
            foreach (var id in skippedScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id)) return true;
            return false;
        }

        /// <summary>
        /// Replaces this run's scene history with the save's history. DeviceSeen is kept as device-only skip permission. Only a version 1 save with no
        /// scene entries uses it to migrate the two opening scenes; current empty lists and later device memories never become current-story progress.
        /// </summary>
        public void RestoreSceneHistory(StoryState s)
        {
            if (s == null) return;
            s.Seen.Clear();
            s.SeenFor.Clear();
            s.Skipped.Clear();
            if (!HasSceneHistory())
            {
                foreach (string id in StoryCatalogue.OpeningScenes)
                    if (s.DeviceSeen.Contains(id)) s.Seen.Add(id); // no seconds are invented for device-only memory
                return;
            }
            foreach (var id in skippedScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id)) { s.Skipped.Add(id); s.Seen.Remove(id); s.SeenFor.Remove(id); }
            var listed = new HashSet<string>();
            foreach (var id in seenScenes ?? new List<string>()) if (!string.IsNullOrEmpty(id) && !s.Skipped.Contains(id)) listed.Add(id);
            foreach (var e in sceneSeconds ?? new List<SeenScene>())
                if (e != null && !string.IsNullOrEmpty(e.id) && !s.Skipped.Contains(e.id)) { listed.Add(e.id); s.SeenFor[e.id] = e.seconds; }
            foreach (var id in listed) { s.Seen.Add(id); if (!s.SeenFor.ContainsKey(id)) s.SeenFor[id] = float.MaxValue; }
        }

        // The save itself laid into the story: scenes first, then everything else, then the events, because whether an event has fired can depend on which scenes were watched or skipped.
        void Fill(StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself, bool firstBeatHasHappened)
        {
            s.LoadedFromSave = true;
            RestoreSceneHistory(s);
            s.Chapter = chapter; s.PlayedSeconds = playedSeconds; s.SecondsIntoPart = secondsIntoPart;
            s.Difficulty = (DifficultyTier)difficulty;
            s.Hardcore.deaths = deaths; s.Hardcore.dreadLevel = dreadLevel; s.Hardcore.yumeMochiEaten = yumeMochiEaten;
            s.Hardcore.doorClockPenaltyMinutes = doorClockPenaltyMinutes;
            s.Hardcore.battery = battery; s.Hardcore.healingItems = healingItems;
            s.Hardcore.callBoxChapters.Clear(); foreach (int chapter in callBoxChapters ?? new List<int>()) s.Hardcore.callBoxChapters.Add(chapter);
            s.Hardcore.deletedFutureObjects.Clear(); foreach (string future in deletedFutureObjects ?? new List<string>()) s.Hardcore.deletedFutureObjects.Add(future);
            // Older saves already record eaten futures here; retain that progress if the counter was renamed.
            s.Hardcore.yumeMochiEaten = Math.Max(s.Hardcore.yumeMochiEaten, s.Hardcore.deletedFutureObjects.Count);
            s.Vitals.Health = health; s.Vitals.Nerve = nerve; s.Vitals.Stamina = stamina;
            Fill(s.Met, met); Fill(s.Items, items); Fill(s.Flags, flags);
            fired ??= new List<string>();
            NowhereStory.MigrateLegacySave(s, fired);
            // The opening is over only after the save and its legacy migration
            // have supplied the state used by this gate. This also prevents a
            // reused run's flags or rewards from deciding the first beat.
            firstBeatHasHappened = firstBeatHasHappened || StoryCatalogue.TownBeginsWithTheFirstBeat(s);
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
        /// Makes a story of its own from the save. Scene history is replaced by SaveData.Apply; a version 1 save without scene entries migrates opening
        /// progress from DeviceSeen, while current empty lists remain authoritative. If openingByItself is given, whatever the save opens that it does not list, or that opens by itself on loading,
        /// is put there for the caller to show. Never more than once each. The first beat is never in it: the town begins with it.
        /// </summary>
        public void Restore(SaveData data, StoryState s, GateBoard board, ScareBudget budget, List<StoryEvent> openingByItself = null)
        {
            if (data == null || s == null || board == null || budget == null) return;
            if (openingByItself != null) openingByItself.Clear();
            data.Apply(s, board, budget, openingByItself);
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

        /// <summary>
        /// Remembers scenes watched to the end, in the same file as those this machine already knows. A skip is never handed in here, so it is never remembered as watched.
        /// A file that cannot be written does not stop the game: the scene is then simply not remembered for the next time.
        /// </summary>
        public void RememberWatched(string scene, float seconds)
        {
            if (string.IsNullOrEmpty(scene)) return;
            var all = new Dictionary<string, float>();
            foreach (var s in ReadSeen()) all[s.id] = s.seconds;
            if (!all.TryGetValue(scene, out float before) || seconds > before) all[scene] = seconds;
            try { Directory.CreateDirectory(folder); WriteSeen(all); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }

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

using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace Nightpost.Core
{
    [Serializable]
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
        public string savedAtUtc = "", place = "";

        public static SaveData Capture(StoryState s, GateBoard board, ScareBudget scares)
        {
            return new SaveData
            {
                chapter = s.Chapter, playedSeconds = s.PlayedSeconds, secondsIntoPart = s.SecondsIntoPart,
                health = s.Vitals.Health, nerve = s.Vitals.Nerve, stamina = s.Vitals.Stamina,
                met = new List<string>(s.Met), items = new List<string>(s.Items), flags = new List<string>(s.Flags),
                fired = board.IdsWith(GateStatus.Fired), pending = board.IdsWith(GateStatus.Pending),
                scares = new List<string>(scares.Used),
                scaresPart1 = scares.SpentIn(1), scaresPart2 = scares.SpentIn(2),
                lastScareAt = double.IsInfinity(scares.LastAt) ? 0 : scares.LastAt
            };
        }

        public void Apply(StoryState s, GateBoard board, ScareBudget budget)
        {
            s.Chapter = chapter; s.PlayedSeconds = playedSeconds; s.SecondsIntoPart = secondsIntoPart;
            s.Vitals.Health = health; s.Vitals.Nerve = nerve; s.Vitals.Stamina = stamina;
            Fill(s.Met, met); Fill(s.Items, items); Fill(s.Flags, flags);
            board.Restore(fired, pending);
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

        public void Delete(int slot)
        {
            File.Delete(PathOf(slot));
            File.Delete(PathOf(slot) + ".bak");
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

using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Nightpost.Core;
using Nightpost.Tests;
using NUnit.Framework;

// Runs the EditMode tests without Unity, against the real data tables, then writes the town plan as raw data for plan.py.
static class Program
{
    // Arguments: the Resources/Data folder, then where to write the plan (optional).
    static int Main(string[] args)
    {
        GameData.Source = () => AssetReader.ReadAll(args[0]);
        int pass = 0, fail = 0;
        foreach (var t in typeof(GateTests).Assembly.GetTypes().OrderBy(t => t.Name))
            foreach (var m in t.GetMethods().Where(m => m.GetCustomAttributes(typeof(TestAttribute), true).Length > 0))
            {
                var o = Activator.CreateInstance(t);
                Exception err = null;
                try { GameData.Reload(); Call(t, o, typeof(SetUpAttribute)); m.Invoke(o, null); } // every test starts from the tables as they are on disk
                catch (TargetInvocationException e) { err = e.InnerException; }
                finally { Call(t, o, typeof(TearDownAttribute)); }
                if (err == null) pass++; else fail++;
                Console.WriteLine((err == null ? "PASS " : "FAIL ") + t.Name + "." + m.Name + (err == null ? "" : "\n     " + err.Message.Trim()));
            }
        Console.WriteLine(pass + " passed, " + fail + " failed");
        if (args.Length > 1) Dump(args[1]);
        return fail == 0 ? 0 : 1;
    }

    static void Call(Type t, object o, Type attribute)
    {
        foreach (var m in t.GetMethods().Where(m => m.GetCustomAttributes(attribute, true).Length > 0)) m.Invoke(o, null);
    }

    static void Dump(string dir)
    {
        Directory.CreateDirectory(dir);
        const int n = 1025;
        using (var w = new BinaryWriter(File.Create(Path.Combine(dir, "height.f32"))))
            for (int j = 0; j < n; j++) for (int i = 0; i < n; i++)
                w.Write(TownPlan.Height(-TownPlan.Half + TownPlan.Size * i / (n - 1), -TownPlan.Half + TownPlan.Size * j / (n - 1)));
        var g = new WalkGrid(4); var s = TownPlan.Get("D01"); g.Flood(s.X, s.Z);
        File.WriteAllBytes(Path.Combine(dir, "walk.u8"), g.Seen.Select(b => (byte)(b ? 1 : 0)).ToArray());
        using (var w = new StreamWriter(Path.Combine(dir, "plan.txt")))
        {
            foreach (var d in TownPlan.Districts)
            {
                w.WriteLine($"D|{d.Id}|{d.Name}|{d.X}|{d.Z}|{d.SizeX}|{d.SizeZ}|{d.Part}");
                foreach (var b in TownPlan.Blocks(d)) w.WriteLine($"B|{b.Kind}|{b.X}|{b.Z}|{b.SizeX}|{b.SizeZ}|{b.Height}");
            }
            foreach (var r in TownPlan.Roads) w.WriteLine($"R|{r.A.X}|{r.A.Z}|{r.B.X}|{r.B.Z}");
            foreach (var b in TownPlan.Bridges()) w.WriteLine($"G|{b.X0}|{b.Z0}|{b.X1}|{b.Z1}");
            foreach (var e in StoryCatalogue.All) w.WriteLine($"E|{e.Id}|{e.X}|{e.Z}|{e.Kind}");
            for (float z = -700; z < TownPlan.RiverHeadZ; z += 5) w.WriteLine($"W|{TownPlan.RiverX(z)}|{z}");
        }
        Console.WriteLine("walkable from the start: " + (100.0 * g.Seen.Count(b => b) / g.Seen.Length).ToString("0.0") + "% of the map; blocks: "
            + TownPlan.Districts.Sum(d => TownPlan.Blocks(d).Count) + "; bridges: " + TownPlan.Bridges().Count);
    }
}

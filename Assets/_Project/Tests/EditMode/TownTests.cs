using System;
using System.Collections.Generic;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class TownTests
    {
        [Test]
        public void ThirteenDistrictsFitTheMapWithoutOverlap()
        {
            Assert.AreEqual(13, TownPlan.Districts.Length);
            foreach (var a in TownPlan.Districts)
            {
                Assert.LessOrEqual(Math.Abs(a.X) + a.SizeX / 2, TownPlan.Half, a.Name);
                Assert.LessOrEqual(Math.Abs(a.Z) + a.SizeZ / 2, TownPlan.Half, a.Name);
                foreach (var b in TownPlan.Districts)
                    if (a != b) Assert.IsFalse(Math.Abs(a.X - b.X) < (a.SizeX + b.SizeX) / 2 && Math.Abs(a.Z - b.Z) < (a.SizeZ + b.SizeZ) / 2, a.Name + " / " + b.Name);
            }
        }

        [Test]
        public void LandmarksStandClearOfRoadsWaterAndEvents()
        {
            var bad = new List<string>();
            foreach (var d in TownPlan.Districts)
                foreach (var b in TownPlan.Blocks(d).Where(b => b.Kind == BlockKind.Landmark))
                {
                    for (float x = b.X - b.SizeX / 2; x <= b.X + b.SizeX / 2; x += 1)
                        for (float z = b.Z - b.SizeZ / 2; z <= b.Z + b.SizeZ / 2; z += 1)
                        {
                            if (TownPlan.Roads.Any(r => TownPlan.RoadDistance(r, x, z, out _) < TownPlan.RoadHalfWidth)) { bad.Add(b.Name + " on a road"); goto next; }
                            if (TownPlan.InWater(x, z)) { bad.Add(b.Name + " in water"); goto next; }
                        }
                    foreach (var e in StoryCatalogue.All)
                        if (Math.Abs(e.X - b.X) < b.SizeX / 2 + 1 && Math.Abs(e.Z - b.Z) < b.SizeZ / 2 + 1) bad.Add(b.Name + " covers " + e.Id);
                    next:;
                }
            Assert.IsEmpty(bad, string.Join(", ", bad.Distinct()));
        }

        [Test]
        public void EveryDistrictAndEventCanBeWalkedTo()
        {
            var walk = new WalkGrid(4f);
            var start = TownPlan.Get("D01");
            walk.Flood(start.X, start.Z);
            var lost = TownPlan.Districts.Where(d => !walk.Reached(d.X, d.Z)).Select(d => d.Name)
                .Concat(StoryCatalogue.All.Where(e => !walk.Reached(e.X, e.Z)).Select(e => e.Id)).ToArray();
            Assert.IsEmpty(lost, "Cut off: " + string.Join(", ", lost));
        }

        /// <summary>The scattered houses come from one roll of the dice. Other rolls must hold too, so a change to the table cannot break the town by luck.</summary>
        [Test]
        public void TheTownStaysWalkableHoweverTheHousesFall()
        {
            var bad = new List<string>();
            var start = TownPlan.Get("D01");
            for (int shuffle = 1; shuffle <= 8; shuffle++)
            {
                var walk = new WalkGrid(4f, shuffle);
                walk.Flood(start.X, start.Z);
                bad.AddRange(TownPlan.Districts.Where(d => !walk.Reached(d.X, d.Z)).Select(d => shuffle + ": " + d.Name));
                bad.AddRange(StoryCatalogue.All.Where(e => !walk.Reached(e.X, e.Z)).Select(e => shuffle + ": " + e.Id));
                foreach (var d in TownPlan.Districts)
                    foreach (var b in TownPlan.Blocks(d, shuffle).Where(b => b.Kind != BlockKind.Landmark))
                        if (TownPlan.InWater(b.X, b.Z) || TownPlan.Roads.Any(r => TownPlan.RoadDistance(r, b.X, b.Z, out _) < TownPlan.RoadHalfWidth)) bad.Add(shuffle + ": " + d.Id + " " + b.Name);
            }
            Assert.IsEmpty(bad, string.Join(", ", bad));
        }

        [Test]
        public void ArrivalPointsAreDryAndClear()
        {
            var walk = new WalkGrid(4f);
            foreach (var d in TownPlan.Districts)
            {
                TownPlan.Stop(d, out float x, out float z);
                Assert.IsTrue(d.Contains(x, z), d.Name);
                Assert.Less(Math.Abs(TownPlan.Height(x, z) - d.Ground), 0.5f, d.Name);
                Assert.IsTrue(z > TownPlan.RiverHeadZ || TownPlan.RiverDistance(x, z) > TownPlan.RiverBank, d.Name);
                foreach (var b in TownPlan.Blocks(d))
                    Assert.IsFalse(Math.Abs(b.X - x) < b.SizeX / 2 + 4 && Math.Abs(b.Z - z) < b.SizeZ / 2 + 4, d.Name + " / " + b.Name);
            }
        }

        [Test]
        public void RoadsAreGentleEnoughToRunOn()
        {
            foreach (var r in TownPlan.Roads)
            {
                float dx = r.B.X - r.A.X, dz = r.B.Z - r.A.Z, len = (float)Math.Sqrt(dx * dx + dz * dz), last = float.NaN;
                for (float s = 0; s <= len; s += 4)
                {
                    TownPlan.RoadDistance(r, r.A.X + dx * s / len, r.A.Z + dz * s / len, out float y);
                    if (!float.IsNaN(last)) Assert.Less(Math.Abs(y - last) / 4, 0.36f, r.A.Name + " to " + r.B.Name);
                    last = y;
                }
            }
        }

        [Test]
        public void ChunksCoverEveryDistrictAndDoNotFlicker()
        {
            foreach (var d in TownPlan.Districts) Assert.Contains(d.Chunk, ChunkPolicy.Chunks);
            foreach (QualityTier t in Enum.GetValues(typeof(QualityTier)))
            {
                var q = QualityPolicy.For(t);
                Assert.Greater(q.ChunkUnloadMetres, q.ChunkLoadMetres + 50);
                foreach (var d in TownPlan.Districts) Assert.IsTrue(ChunkPolicy.ShouldBeLoaded(d.Chunk, false, d.X, d.Z, q));
            }
        }
    }

    /// <summary>A coarse walkability grid: 42 degree slope limit, no wading, no walking through walls, decks count as ground.</summary>
    public sealed class WalkGrid
    {
        public readonly int N; public readonly float Cell;
        public readonly bool[] Blocked, Seen;
        readonly float[] y;

        public WalkGrid(float cell, int shuffle = 0)
        {
            Cell = cell; N = (int)(TownPlan.Size / cell);
            Blocked = new bool[N * N]; Seen = new bool[N * N]; y = new float[N * N];
            for (int j = 0; j < N; j++) for (int i = 0; i < N; i++)
            {
                float x = X(i), z = X(j);
                y[j * N + i] = TownPlan.Height(x, z);
                Blocked[j * N + i] = TownPlan.InWater(x, z);
            }
            foreach (var d in TownPlan.Districts) foreach (var b in TownPlan.Blocks(d, shuffle))
                Cells(b.X - b.SizeX / 2, b.X + b.SizeX / 2, b.Z - b.SizeZ / 2, b.Z + b.SizeZ / 2, (k, x, z) => Blocked[k] = true);
            foreach (var b in TownPlan.Bridges())
            {
                float dx = b.X1 - b.X0, dz = b.Z1 - b.Z0, l2 = dx * dx + dz * dz;
                Cells(Math.Min(b.X0, b.X1) - 5, Math.Max(b.X0, b.X1) + 5, Math.Min(b.Z0, b.Z1) - 5, Math.Max(b.Z0, b.Z1) + 5, (k, x, z) =>
                {
                    float t = Math.Max(0, Math.Min(1, ((x - b.X0) * dx + (z - b.Z0) * dz) / l2));
                    float ex = x - b.X0 - dx * t, ez = z - b.Z0 - dz * t;
                    if (ex * ex + ez * ez > b.Width * b.Width / 4) return;
                    Blocked[k] = false; y[k] = b.Y0 + (b.Y1 - b.Y0) * t;
                });
            }
        }

        float X(int i) => -TownPlan.Half + (i + 0.5f) * Cell;
        int I(float x) => Math.Max(0, Math.Min(N - 1, (int)((x + TownPlan.Half) / Cell)));

        void Cells(float x0, float x1, float z0, float z1, Action<int, float, float> act)
        {
            for (int j = I(z0); j <= I(z1); j++) for (int i = I(x0); i <= I(x1); i++)
                if (X(i) >= x0 && X(i) <= x1 && X(j) >= z0 && X(j) <= z1) act(j * N + i, X(i), X(j));
        }

        public void Flood(float x, float z)
        {
            var q = new Queue<int>();
            int s = I(z) * N + I(x); Seen[s] = true; q.Enqueue(s);
            float step = Cell * (float)Math.Tan(42 * Math.PI / 180);
            while (q.Count > 0)
            {
                int k = q.Dequeue(), i = k % N, j = k / N;
                for (int m = 0; m < 4; m++)
                {
                    int a = i + (m == 0 ? 1 : m == 1 ? -1 : 0), b = j + (m == 2 ? 1 : m == 3 ? -1 : 0);
                    if (a < 0 || b < 0 || a >= N || b >= N) continue;
                    int t = b * N + a;
                    if (Seen[t] || Blocked[t] || Math.Abs(y[t] - y[k]) > step) continue;
                    Seen[t] = true; q.Enqueue(t);
                }
            }
        }

        public bool Reached(float x, float z) => Seen[I(z) * N + I(x)];
    }
}

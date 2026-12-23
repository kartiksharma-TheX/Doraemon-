using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    public sealed class District
    {
        public string Id, Name, Chunk;
        public float X, Z, SizeX, SizeZ, Ground, StopX, StopZ;
        public int Part;
        public bool Orchard;
        internal LandmarkRow[] Landmarks;

        public bool Contains(float x, float z) => Math.Abs(x - X) <= SizeX / 2 && Math.Abs(z - Z) <= SizeZ / 2;
        public float DistanceTo(float x, float z)
        {
            float dx = Math.Max(0, Math.Abs(x - X) - SizeX / 2), dz = Math.Max(0, Math.Abs(z - Z) - SizeZ / 2);
            return (float)Math.Sqrt(dx * dx + dz * dz);
        }
    }

    public struct Road { public District A, B; }

    public struct Bridge { public float X0, Y0, Z0, X1, Y1, Z1, Width; }

    public enum BlockKind { Building, Landmark, Tree, Lamp, Low }

    public struct Block
    {
        public string Name;
        public BlockKind Kind;
        public float X, Z, SizeX, SizeZ, Height;
        public bool IsTree; // a landmark that is grown, not built
        public string Model; // for a built landmark: its district and place in the table, such as "D05_0"
    }

    /// <summary>
    /// The town: 1400 x 1400 m, centred on the origin, +Z north. One hub and twelve districts, read from the town table.
    /// The terrain, the greybox and the offline checks are all built from this one plan.
    /// </summary>
    public static class TownPlan
    {
        public const float Size = 1400, Half = Size / 2, MaxHeight = 140;
        public const float RoadHalfWidth = 4.5f, RiverHalfWidth = 7, RiverBank = 26, RiverHeadZ = 555;

        static District[] districts;
        static Road[] roads;

        public static District[] Districts { get { if (districts == null) GameData.Ready(); return districts; } }
        public static Road[] Roads { get { if (roads == null) GameData.Ready(); return roads; } }

        internal static void Read(GameData data)
        {
            districts = Array.ConvertAll(data.Districts, r => new District
            {
                Id = r.id, Name = r.name, Chunk = r.chunk, Part = r.part, X = r.x, Z = r.z, SizeX = r.sizeX, SizeZ = r.sizeZ,
                Ground = r.ground, StopX = r.stopX, StopZ = r.stopZ, Orchard = r.orchard, Landmarks = r.landmarks
            });
            roads = Array.ConvertAll(data.Roads, r => new Road { A = Find(r.from), B = Find(r.to) });
        }

        public static District Get(string id) { GameData.Ready(); return Find(id); }

        internal static District Find(string id)
        {
            foreach (var d in districts) if (d.Id == id) return d;
            throw new ArgumentException("Unknown district " + id);
        }

        public static float RiverX(float z) => 120 + 70 * (float)Math.Sin(z / 210);
        public static float WaterLevel(float z) => 1 + 12 * (z + Half) / Size;
        public static float RiverDistance(float x, float z) => Math.Abs(x - RiverX(z)) * 0.96f;
        public static bool InWater(float x, float z)
            => (z < RiverHeadZ && RiverDistance(x, z) < RiverHalfWidth) || (z > 655 && Math.Abs(x - 140) < 330);

        /// <summary>Ground height in metres. Order matters: land, then roads, then district pads, then the river cut.</summary>
        public static float Height(float x, float z)
        {
            float edge = Smooth(170, 680, Math.Abs(x - 60));
            float h = 11 + 74 * edge + 34 * Smooth(230, 640, z) * (0.35f + 0.65f * edge)
                    + (Fbm(x / 170, z / 170) - 0.5f) * (6 + 40 * edge);

            float best = float.MaxValue, roadY = 0;
            foreach (var r in Roads)
            {
                float d = RoadDistance(r, x, z, out float y);
                if (d < best) { best = d; roadY = y; }
            }
            h = Lerp(roadY, h, Smooth(RoadHalfWidth + 1.5f, 42, best));

            foreach (var d in Districts)
                h = Lerp(d.Ground, h, Smooth(0, 45, d.DistanceTo(x, z)));

            if (z < RiverHeadZ)
            {
                float bed = WaterLevel(z) - 2.5f;
                h = Math.Min(h, Lerp(bed, h, Smooth(RiverHalfWidth, RiverBank, RiverDistance(x, z))));
            }
            else if (z > 655)
                h = Math.Min(h, Lerp(28, h, Smooth(300, 380, Math.Abs(x - 140)) + 1 - Smooth(655, 672, z)));
            return Math.Max(0.5f, Math.Min(MaxHeight - 1, h));
        }

        /// <summary>Distance to a road's centre line, and the road's own height at the nearest point.</summary>
        public static float RoadDistance(Road r, float x, float z, out float y)
        {
            float dx = r.B.X - r.A.X, dz = r.B.Z - r.A.Z, len2 = dx * dx + dz * dz;
            float t = Clamp01(((x - r.A.X) * dx + (z - r.A.Z) * dz) / len2);
            float px = r.A.X + dx * t, pz = r.A.Z + dz * t;
            y = RoadHeight(r, t);
            return (float)Math.Sqrt((x - px) * (x - px) + (z - pz) * (z - pz));
        }

        static float RoadHeight(Road r, float t)
        {
            float len = Dist(r.A, r.B), a = PadExit(r.A, r.B) / len, b = 1 - PadExit(r.B, r.A) / len;
            return Lerp(r.A.Ground, r.B.Ground, Clamp01((t - a) / Math.Max(0.01f, b - a)));
        }

        // How far along the road we leave the flat pad of district d.
        static float PadExit(District d, District to)
        {
            float len = Dist(d, to), ux = Math.Abs(to.X - d.X) / len, uz = Math.Abs(to.Z - d.Z) / len;
            return Math.Min(ux < 1e-4f ? 1e9f : d.SizeX / 2 / ux, uz < 1e-4f ? 1e9f : d.SizeZ / 2 / uz);
        }

        static float Dist(District a, District b)
            => (float)Math.Sqrt((a.X - b.X) * (a.X - b.X) + (a.Z - b.Z) * (a.Z - b.Z));

        /// <summary>Where a district's call box stands and where travellers arrive. Always dry and on a road.</summary>
        public static void Stop(District d, out float x, out float z)
        {
            x = d.X + d.StopX;
            z = d.Z + d.StopZ;
        }

        /// <summary>A deck wherever a road passes over the river cut.</summary>
        public static List<Bridge> Bridges()
        {
            var list = new List<Bridge>();
            foreach (var r in Roads)
            {
                int n = (int)(Dist(r.A, r.B) / 2);
                int start = -1;
                for (int i = 0; i <= n + 1; i++)
                {
                    float t = Math.Min(1, i / (float)n), x = Lerp(r.A.X, r.B.X, t), z = Lerp(r.A.Z, r.B.Z, t);
                    bool over = i <= n && z < RiverHeadZ && RiverDistance(x, z) < RiverBank + 2;
                    if (over && start < 0) start = i;
                    if (!over && start >= 0)
                    {
                        float t0 = Math.Max(0, (start - 1) / (float)n), t1 = Math.Min(1, i / (float)n);
                        list.Add(new Bridge
                        {
                            X0 = Lerp(r.A.X, r.B.X, t0), Z0 = Lerp(r.A.Z, r.B.Z, t0), Y0 = RoadHeight(r, t0),
                            X1 = Lerp(r.A.X, r.B.X, t1), Z1 = Lerp(r.A.Z, r.B.Z, t1), Y1 = RoadHeight(r, t1), Width = 7
                        });
                        start = -1;
                    }
                }
            }
            return list;
        }

        /// <summary>What stands in one district: landmarks first, then houses, lamps and trees. The game uses shuffle 0; the tests try others.</summary>
        public static List<Block> Blocks(District d, int shuffle = 0)
        {
            var list = new List<Block>();
            foreach (var l in d.Landmarks)
                list.Add(new Block { Name = l.name, Model = d.Id + "_" + list.Count, Kind = BlockKind.Landmark, IsTree = l.isTree, X = d.X + l.x, Z = d.Z + l.z, SizeX = l.sizeX, SizeZ = l.sizeZ, Height = l.height });

            var rng = new Random(d.Id[1] * 31 + d.Id[2] * 977 + shuffle * 7919);
            bool orchard = d.Orchard;
            float step = orchard ? 13 : 22;
            int n = 0;
            for (float x = -d.SizeX / 2 + 9; x <= d.SizeX / 2 - 9; x += step)
                for (float z = -d.SizeZ / 2 + 9; z <= d.SizeZ / 2 - 9; z += step)
                {
                    float jx = (float)(rng.NextDouble() - 0.5) * 4, jz = (float)(rng.NextDouble() - 0.5) * 4;
                    double roll = rng.NextDouble();
                    var b = new Block { X = d.X + x + jx, Z = d.Z + z + jz };
                    if (orchard || roll < 0.2) { b.Kind = BlockKind.Tree; b.Name = "Cherry"; b.SizeX = b.SizeZ = 1; b.Height = 6 + (float)rng.NextDouble() * 3; }
                    else if (roll < 0.42) { b.Kind = BlockKind.Building; b.Name = "House"; b.SizeX = 9 + (float)rng.NextDouble() * 3; b.SizeZ = 8 + (float)rng.NextDouble() * 3; b.Height = 6 + (float)rng.NextDouble() * 3; }
                    else if (roll < 0.55) { b.Kind = BlockKind.Low; b.Name = "Wall"; b.SizeX = 6; b.SizeZ = 0.6f; b.Height = 1.1f; }
                    else if (roll < 0.68) { b.Kind = BlockKind.Lamp; b.Name = "Lamp"; b.SizeX = b.SizeZ = 0.3f; b.Height = 4; }
                    else continue;
                    b.Name += " " + (++n);
                    if (IsClear(b, list)) list.Add(b);
                }
            return list;
        }

        /// <summary>True when a block keeps off roads, water, event sites and its neighbours.</summary>
        public static bool IsClear(Block b, List<Block> others)
        {
            float hx = b.SizeX / 2, hz = b.SizeZ / 2, reach = (float)Math.Sqrt(hx * hx + hz * hz);
            foreach (var r in Roads) if (RoadDistance(r, b.X, b.Z, out _) < RoadHalfWidth + reach) return false;
            if (b.Z < RiverHeadZ + 10 && RiverDistance(b.X, b.Z) < RiverBank + reach) return false;
            foreach (var e in StoryCatalogue.All)
                if (Math.Abs(e.X - b.X) < hx + 3 && Math.Abs(e.Z - b.Z) < hz + 3) return false;
            foreach (var o in others)
                if (Math.Abs(o.X - b.X) < hx + o.SizeX / 2 + 2 && Math.Abs(o.Z - b.Z) < hz + o.SizeZ / 2 + 2) return false;
            return true;
        }

        static float Lerp(float a, float b, float t) => a + (b - a) * Clamp01(t);
        static float Clamp01(float v) => v < 0 ? 0 : v > 1 ? 1 : v;
        static float Smooth(float a, float b, float v) { float t = Clamp01((v - a) / (b - a)); return t * t * (3 - 2 * t); }

        static float Fbm(float x, float z)
        {
            float sum = 0, amp = 0.5f, norm = 0;
            for (int i = 0; i < 4; i++) { sum += Noise(x, z, 1961 + i * 57) * amp; norm += amp; amp *= 0.5f; x *= 2.03f; z *= 2.03f; }
            return sum / norm;
        }

        static float Noise(float x, float z, int seed)
        {
            int xi = (int)Math.Floor(x), zi = (int)Math.Floor(z);
            float fx = x - xi, fz = z - zi;
            fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz);
            return Lerp(Lerp(Hash(xi, zi, seed), Hash(xi + 1, zi, seed), fx), Lerp(Hash(xi, zi + 1, seed), Hash(xi + 1, zi + 1, seed), fx), fz);
        }

        static float Hash(int x, int z, int seed)
        {
            unchecked
            {
                uint h = (uint)(x * 374761393 + z * 668265263 + seed * 1274126177);
                h = (h ^ (h >> 13)) * 1274126177u;
                return ((h ^ (h >> 16)) & 0xffffff) / 16777216f;
            }
        }
    }

    /// <summary>Which chunks should be loaded. The gap between load and unload stops flicker at a border.</summary>
    public static class ChunkPolicy
    {
        public static readonly string[] Chunks = { "Centre", "West", "Terraces", "East", "South", "North" };

        public static float DistanceTo(string chunk, float x, float z)
        {
            float best = float.MaxValue;
            foreach (var d in TownPlan.Districts) if (d.Chunk == chunk) best = Math.Min(best, d.DistanceTo(x, z));
            return best;
        }

        public static bool ShouldBeLoaded(string chunk, bool loaded, float x, float z, QualitySettingsPlan q)
            => DistanceTo(chunk, x, z) < (loaded ? q.ChunkUnloadMetres : q.ChunkLoadMetres);
    }
}

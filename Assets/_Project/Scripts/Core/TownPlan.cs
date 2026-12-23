using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    public sealed class District
    {
        public string Id, Name, Chunk;
        public float X, Z, SizeX, SizeZ, Ground;
        public int Part;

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
    }

    /// <summary>
    /// Hollowmere: 1400 x 1400 m, centred on the origin, +Z north. One hub and twelve districts.
    /// The terrain, the greybox and the offline checks are all built from this one plan.
    /// </summary>
    public static class TownPlan
    {
        public const float Size = 1400, Half = Size / 2, MaxHeight = 140;
        public const float RoadHalfWidth = 4.5f, RiverHalfWidth = 7, RiverBank = 26, RiverHeadZ = 555;

        public static readonly District[] Districts =
        {
            D("D00", "Posting Square",    0,  -20, 150, 150, 12, 1, "Centre"),
            D("D01", "Funicular Halt", -520, -380, 140, 120, 58, 1, "West"),
            D("D02", "Weir Row",       -230, -210, 200, 130, 20, 1, "West"),
            D("D03", "Cherry Terraces",-330,  150, 240, 210, 26, 1, "Terraces"),
            D("D04", "Millrace",        170,  170, 160, 110, 13, 1, "Centre"),
            D("D05", "Glass Market",    340,   10, 180, 150, 16, 1, "East"),
            D("D06", "Ropeworks",       420, -230, 260, 100, 20, 2, "East"),
            D("D07", "Bathhouse Lane",  270, -430, 170, 140, 11, 2, "South"),
            D("D08", "Ferry Reeds",     -90, -560, 190, 130,  6, 1, "South"),
            D("D09", "Listening Chapel",-110, 410, 150, 150, 26, 2, "North"),
            D("D10", "Exchange Hill",  -440,  450, 150, 130, 64, 2, "North"),
            D("D11", "Quarry Steps",    470,  360, 210, 190, 58, 2, "North"),
            D("D12", "Dam Gate",        140,  610, 220,  80, 46, 2, "North"),
        };

        static District D(string id, string name, float x, float z, float sx, float sz, float g, int part, string chunk)
            => new District { Id = id, Name = name, X = x, Z = z, SizeX = sx, SizeZ = sz, Ground = g, Part = part, Chunk = chunk };

        public static District Get(string id)
        {
            foreach (var d in Districts) if (d.Id == id) return d;
            throw new ArgumentException("Unknown district " + id);
        }

        public static readonly Road[] Roads =
        {
            R("D01", "D02"), R("D02", "D00"), R("D00", "D03"), R("D00", "D04"), R("D04", "D05"), R("D00", "D05"),
            R("D05", "D06"), R("D06", "D07"), R("D07", "D08"), R("D08", "D02"), R("D03", "D10"), R("D10", "D09"),
            R("D09", "D12"), R("D12", "D11"), R("D11", "D05"), R("D03", "D09"), R("D04", "D09"),
        };

        static Road R(string a, string b) => new Road { A = Get(a), B = Get(b) };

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
            // The Millrace centre is mid-river, so its stop is by the millhouse.
            x = d.X + (d.Id == "D04" ? -24 : 0);
            z = d.Z + (d.Id == "D04" ? 24 : 0);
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

        // name, offset x, offset z, size x, size z, height
        static readonly Dictionary<string, object[][]> Landmarks = new Dictionary<string, object[][]>
        {
            ["D00"] = new[] { L("Post Office", 4, 44, 34, 20, 13), L("Sorting Clock", -20, 26, 5, 5, 19), L("Hatter's Arcade", -44, -66, 30, 16, 9), L("Fountain", 24, -36, 9, 9, 2) },
            ["D01"] = new[] { L("Winding House", -34, 30, 24, 18, 11), L("Funicular Car", -40, -14, 7, 14, 4), L("Halt Shelter", 26, -32, 16, 7, 4) },
            ["D02"] = new[] { L("Terrace A", -56, 40, 64, 12, 8), L("Terrace B", 12, 50, 60, 12, 8), L("Terrace C", -34, -56, 70, 12, 8), L("Wash House", 66, -44, 18, 14, 5) },
            ["D03"] = new[] { L("Pruner's Hut", -90, 76, 12, 10, 5), L("Bandstand", 30, 62, 14, 14, 5), L("Old Mother Tree", -40, -10, 5, 5, 14) },
            ["D04"] = new[] { L("Millhouse", -60, 22, 26, 18, 14), L("Lock-keeper's Cot", 62, -38, 12, 10, 5) },
            ["D05"] = new[] { L("Great Glasshouse", 46, -42, 26, 66, 12), L("Weigh House", -80, 50, 18, 14, 7), L("Seed Hall", 52, 58, 40, 16, 8) },
            ["D06"] = new[] { L("The Long Walk", 62, 34, 128, 11, 9), L("Tar Shed", -100, 34, 26, 16, 7), L("Loading Gantry", 96, -34, 10, 10, 15) },
            ["D07"] = new[] { L("Bathhouse", 34, -36, 54, 30, 12), L("Boiler Stack", 74, -10, 7, 7, 26), L("Towel Lofts", 4, 54, 44, 14, 9) },
            ["D08"] = new[] { L("Ferry Shed", -40, -34, 24, 16, 7), L("Net Racks", -70, 34, 30, 5, 3), L("Eel Smokery", 34, -46, 10, 10, 8) },
            ["D09"] = new[] { L("Listening Chapel", -34, 44, 22, 36, 15), L("Tower Without a Bell", -58, -34, 9, 9, 30), L("Sexton's House", 44, 56, 14, 12, 7) },
            ["D10"] = new[] { L("Telephone Exchange", -28, 30, 36, 22, 13), L("Wire Mast", -58, -40, 6, 6, 38) },
            ["D11"] = new[] { L("Crane", 60, 56, 9, 9, 24), L("Powder Store", 78, -56, 14, 12, 5), L("Stone Stair", -10, 66, 24, 20, 12) },
            ["D12"] = new[] { L("Gatehouse", -72, 22, 24, 16, 14), L("Valve Tower", 76, 22, 12, 12, 22) },
        };

        static object[] L(string n, float x, float z, float sx, float sz, float h) => new object[] { n, x, z, sx, sz, h };

        /// <summary>Greybox volumes for one district: landmarks first, then houses, lamps and trees.</summary>
        public static List<Block> Blocks(District d)
        {
            var list = new List<Block>();
            foreach (var l in Landmarks[d.Id])
                list.Add(new Block { Name = (string)l[0], Kind = BlockKind.Landmark, X = d.X + (float)l[1], Z = d.Z + (float)l[2], SizeX = (float)l[3], SizeZ = (float)l[4], Height = (float)l[5] });

            var rng = new Random(d.Id[1] * 31 + d.Id[2] * 977);
            bool orchard = d.Id == "D03";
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

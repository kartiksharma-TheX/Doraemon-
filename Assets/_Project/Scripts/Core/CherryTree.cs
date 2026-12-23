using System;
using System.Collections.Generic;

namespace Nightpost.Core
{
    /// <summary>Plain mesh data: three floats per position and normal, two per UV, and separate triangles for wood and blossom.</summary>
    public sealed class TreeShape
    {
        public readonly List<float> Positions = new List<float>(), Normals = new List<float>(), Uvs = new List<float>();
        public readonly List<int> Wood = new List<int>(), Blossom = new List<int>();
        public int Vertices => Positions.Count / 3;
        public int Triangles => (Wood.Count + Blossom.Count) / 3;
    }

    /// <summary>
    /// Grows a cherry tree one metre tall, so callers scale it to the height they want. A short leaning trunk
    /// splits into wide arching limbs, and blossom cards gather along the outer twigs.
    /// </summary>
    public static class CherryTree
    {
        struct V
        {
            public double X, Y, Z;
            public V(double x, double y, double z) { X = x; Y = y; Z = z; }
            public static V operator +(V a, V b) => new V(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
            public static V operator -(V a, V b) => new V(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
            public static V operator *(V a, double k) => new V(a.X * k, a.Y * k, a.Z * k);
            public double Length => Math.Sqrt(X * X + Y * Y + Z * Z);
            public V Unit => Length < 1e-9 ? new V(0, 1, 0) : this * (1 / Length);
            public static V Cross(V a, V b) => new V(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X);
        }

        /// <param name="detail">0 is close up, 1 is middle distance, 2 is far away.</param>
        public static TreeShape Grow(int seed, int detail)
        {
            var g = new Grower { Rng = new Random(seed), Out = new TreeShape(), Detail = detail };
            double lean = g.Range(-0.16, 0.16), turn = g.Range(0, Math.PI * 2);
            var up = new V(Math.Cos(turn) * lean, 1, Math.Sin(turn) * lean).Unit;
            var fork = g.Limb(new V(0, -0.03, 0), up, 0.24, 0.032, 0.024, 4, 0.07);
            int limbs = g.Rng.Next(4, 6);
            for (int i = 0; i < limbs; i++)
            {
                double a = turn + Math.PI * 2 * (i + g.Range(-0.22, 0.22)) / limbs, rise = g.Range(0.75, 1.25);
                g.Branch(fork.at, new V(Math.Cos(a), rise, Math.Sin(a)).Unit, g.Range(0.24, 0.31), 0.019, 2);
            }
            g.Branch(fork.at, (fork.dir + new V(g.Range(-0.2, 0.2), 0.6, g.Range(-0.2, 0.2))).Unit, 0.27, 0.018, 2);
            Fit(g.Out, (float)g.Top);
            return g.Out;
        }

        // Growth is random, so scale the finished tree to one metre. The highest twig is the same at every
        // detail level, so a tree keeps its size when its level changes.
        static void Fit(TreeShape t, float top)
        {
            for (int i = 0; i < t.Positions.Count; i++) t.Positions[i] /= top;
        }

        sealed class Grower
        {
            public Random Rng;
            public TreeShape Out;
            public int Detail;
            public double Top;

            public double Range(double a, double b) => a + (b - a) * Rng.NextDouble();
            V Any() => new V(Range(-1, 1), Range(-1, 1), Range(-1, 1)).Unit;

            public void Branch(V at, V dir, double length, double radius, int left)
            {
                var end = Limb(at, dir, length, radius, radius * 0.55, left == 0 ? 2 : 3, 0.14);
                if (left == 0) { Flowers(at, end.at); return; }
                int n = left == 2 ? 4 : 3;
                for (int i = 0; i < n; i++)
                {
                    double along = i == 0 ? 1 : Range(0.45, 0.95);
                    var side = V.Cross(dir, Any()).Unit;
                    // Limbs flatten as they reach out, which gives the wide umbrella crown.
                    var next = (dir + side * Range(0.55, 0.95) + new V(0, left == 2 ? -0.10 : -0.18, 0)).Unit;
                    Branch(at + (end.at - at) * along, next, length * Range(0.55, 0.72), radius * 0.5, left - 1);
                }
            }

            /// <summary>A tapered tube that wanders a little. Returns where it ends and which way it points.</summary>
            public (V at, V dir) Limb(V at, V dir, double length, double r0, double r1, int steps, double wander)
            {
                int sides = Detail == 0 ? (r0 > 0.015 ? 8 : r0 > 0.006 ? 5 : 3) : 3;
                bool draw = Detail == 0 || r0 > (Detail == 1 ? 0.007 : 0.015);
                var across = V.Cross(dir, Math.Abs(dir.Y) < 0.9 ? new V(0, 1, 0) : new V(1, 0, 0)).Unit;
                int first = Out.Vertices;
                double run = 0;
                for (int s = 0; s <= steps; s++)
                {
                    double t = s / (double)steps, r = r0 + (r1 - r0) * t;
                    if (s == 0 && r0 > 0.03) r *= 1.45; // the root flare
                    if (draw)
                    {
                        var other = V.Cross(dir, across).Unit;
                        for (int k = 0; k <= sides; k++)
                        {
                            double a = Math.PI * 2 * k / sides;
                            var n = across * Math.Cos(a) + other * Math.Sin(a);
                            Add(at + n * r, n, 2.0 * k / sides, run * 8);
                        }
                    }
                    if (s == steps) break;
                    at += dir * (length / steps);
                    run += length / steps;
                    dir = (dir + Any() * wander).Unit;
                    across = V.Cross(V.Cross(dir, across), dir).Unit; // carried along so the tube does not twist
                }
                if (draw)
                    for (int s = 0; s < steps; s++)
                        for (int k = 0; k < sides; k++)
                        {
                            int a = first + s * (sides + 1) + k, b = a + sides + 1;
                            Out.Wood.AddRange(new[] { a, a + 1, b, b, a + 1, b + 1 });
                        }
                Top = Math.Max(Top, at.Y);
                return (at, dir);
            }

            void Flowers(V a, V b)
            {
                // Fewer, larger cards at a distance keep the crown equally full. Every level draws the same random numbers.
                const int cards = 18;
                int step = Detail == 0 ? 1 : Detail == 1 ? 3 : 8;
                double grow = Detail == 0 ? 1 : Detail == 1 ? 1.6 : 2.5;
                for (int i = 0; i < cards; i++)
                {
                    var at = a + (b - a) * Range(-0.2, 1.1) + Any() * Range(0, 0.05);
                    var face = Any(); var spin = Any(); double size = Range(0.030, 0.050);
                    if (i % step != 0) continue;
                    size *= grow;
                    var u = V.Cross(face, spin).Unit * size; var v = V.Cross(face, u).Unit * size;
                    // Normals point out of the crown, so the whole tree shades like one soft mass.
                    var n = (at - new V(0, 0.55, 0)).Unit;
                    int k = Out.Vertices;
                    Add(at - u - v, n, 0, 0); Add(at + u - v, n, 1, 0); Add(at + u + v, n, 1, 1); Add(at - u + v, n, 0, 1);
                    Out.Blossom.AddRange(new[] { k, k + 2, k + 1, k, k + 3, k + 2 });
                }
            }

            void Add(V p, V n, double u, double v)
            {
                Out.Positions.Add((float)p.X); Out.Positions.Add((float)p.Y); Out.Positions.Add((float)p.Z);
                Out.Normals.Add((float)n.X); Out.Normals.Add((float)n.Y); Out.Normals.Add((float)n.Z);
                Out.Uvs.Add((float)u); Out.Uvs.Add((float)v);
            }
        }
    }

    /// <summary>A square of cherry blossom, drawn in code: RGBA bytes, clear between the flowers.</summary>
    public static class BlossomArt
    {
        public static byte[] Paint(int size)
        {
            var px = new byte[size * size * 4];
            // Clear pixels keep the petal colour, so no dark fringe appears when the texture shrinks.
            for (int i = 0; i < px.Length; i += 4) { px[i] = 240; px[i + 1] = 200; px[i + 2] = 212; }
            var rng = new Random(83);
            for (int f = 0; f < 34; f++)
            {
                double reach = Math.Sqrt(rng.NextDouble()) * 0.38, a = rng.NextDouble() * Math.PI * 2, r = 0.075 + rng.NextDouble() * 0.045;
                Flower(px, size, 0.5 + Math.Cos(a) * reach, 0.5 + Math.Sin(a) * reach, r, rng.NextDouble() * Math.PI, 0.80 + 0.20 * f / 34, 0.55 + 0.45 * rng.NextDouble());
            }
            return px;
        }

        static void Flower(byte[] px, int size, double cx, double cy, double r, double turn, double light, double squash)
        {
            for (int y = Math.Max(0, (int)((cy - r) * size)); y < Math.Min(size, (cy + r) * size); y++)
                for (int x = Math.Max(0, (int)((cx - r) * size)); x < Math.Min(size, (cx + r) * size); x++)
                {
                    double dx = (x + 0.5) / size - cx, dy = ((y + 0.5) / size - cy) / squash, d = Math.Sqrt(dx * dx + dy * dy) / r;
                    double petal = (Math.Atan2(dy, dx) + turn + Math.PI * 4) / (Math.PI * 2 / 5);
                    double off = Math.Abs(petal - Math.Floor(petal) - 0.5) * 2; // 0 on a petal's middle line, 1 between petals
                    double edge = 0.98 - 0.45 * off * off * off - (off < 0.14 ? 0.12 * (1 - off / 0.14) : 0); // the notch at each tip
                    if (d > edge) continue;
                    double heart = Math.Max(0, 1 - d * 2.6), shade = light * (1 - 0.13 * off);
                    int i = (y * size + x) * 4;
                    px[i] = (byte)(255 * shade * (1 - 0.10 * heart));
                    px[i + 1] = (byte)(222 * shade * (1 - 0.48 * heart));
                    px[i + 2] = (byte)(231 * shade * (1 - 0.36 * heart));
                    px[i + 3] = 255;
                }
        }
    }
}

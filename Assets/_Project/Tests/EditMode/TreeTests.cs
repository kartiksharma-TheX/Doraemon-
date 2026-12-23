using System;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class TreeTests
    {
        [Test]
        public void TreesAreSoundAtEveryDetailLevel()
        {
            for (int seed = 1; seed <= 5; seed++)
                for (int detail = 0; detail < 3; detail++)
                {
                    var t = CherryTree.Grow(seed, detail);
                    Assert.AreEqual(t.Positions.Count, t.Normals.Count);
                    Assert.AreEqual(t.Vertices * 2, t.Uvs.Count);
                    Assert.IsTrue(t.Positions.Concat(t.Normals).All(f => !float.IsNaN(f) && Math.Abs(f) < 1.5f));
                    Assert.IsTrue(t.Wood.Concat(t.Blossom).All(i => i >= 0 && i < t.Vertices));
                    Assert.Less(t.Positions.Where((_, i) => i % 3 == 1).Min(), 0, "the roots must reach below the ground");
                }
        }

        [Test]
        public void DetailLevelsGetCheaperAndKeepTheirSize()
        {
            int[] limit = { 5200, 1700, 750 };
            for (int seed = 1; seed <= 5; seed++)
            {
                float first = 0;
                for (int detail = 0; detail < 3; detail++)
                {
                    var t = CherryTree.Grow(seed, detail);
                    Assert.Less(t.Triangles, limit[detail], "seed " + seed + " detail " + detail);
                    float top = t.Positions.Where((_, i) => i % 3 == 1).Max();
                    if (detail == 0) first = top;
                    Assert.AreEqual(first, top, 0.12f);
                }
            }
        }

        [Test]
        public void BarkFacesOutwards()
        {
            // Unity draws the side a triangle's cross product points to, so it must agree with the normals.
            var t = CherryTree.Grow(1, 0);
            Func<int, double[]> at = i => new double[] { t.Positions[i * 3], t.Positions[i * 3 + 1], t.Positions[i * 3 + 2] };
            int wrong = 0;
            for (int i = 0; i < t.Wood.Count; i += 3)
            {
                double[] a = at(t.Wood[i]), b = at(t.Wood[i + 1]), c = at(t.Wood[i + 2]);
                double x1 = b[0] - a[0], y1 = b[1] - a[1], z1 = b[2] - a[2], x2 = c[0] - a[0], y2 = c[1] - a[1], z2 = c[2] - a[2];
                int n = t.Wood[i] * 3;
                if ((y1 * z2 - z1 * y2) * t.Normals[n] + (z1 * x2 - x1 * z2) * t.Normals[n + 1] + (x1 * y2 - y1 * x2) * t.Normals[n + 2] < 0) wrong++;
            }
            Assert.Less(wrong, t.Wood.Count / 3 / 50, "triangles are inside out");
        }

        [Test]
        public void BlossomTextureHasFlowersAndGaps()
        {
            var px = BlossomArt.Paint(128);
            int solid = 0;
            for (int i = 3; i < px.Length; i += 4) if (px[i] == 255) solid++;
            Assert.That(solid / (128.0 * 128), Is.InRange(0.3, 0.8));
        }
    }
}

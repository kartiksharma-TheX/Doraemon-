using System;
using System.Collections.Generic;
using System.Linq;
using Nightpost.Core;
using Nightpost.Game;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;

namespace Nightpost.Tests
{
    public class TownModelTests
    {
        [Test]
        public void EveryLandmarkAndHouseHasItsModels()
        {
            var bad = new List<string>();
            var marks = Resources.Load<GameObject>("Town/Landmarks").transform;
            foreach (var d in TownPlan.Districts)
                foreach (var b in TownPlan.Blocks(d).Where(b => b.Kind == BlockKind.Landmark && !b.IsTree))
                {
                    Check(marks, b.Model, bad, out var size);
                    if (size.y < b.Height * 0.8f || size.y > b.Height * 1.4f + 3) bad.Add(b.Name + " is " + size.y + " m tall, not " + b.Height);
                    if (size.x < b.SizeX * 0.75f || size.z < b.SizeZ * 0.7f) bad.Add(b.Name + " covers " + size.x + " x " + size.z + ", not " + b.SizeX + " x " + b.SizeZ);
                }
            var homes = Resources.Load<GameObject>("Town/Homes").transform;
            for (int i = 0; i < 5; i++) Check(homes, "Home" + i, bad, out _);
            Assert.IsEmpty(bad, string.Join("\n", bad));
        }

        [Test]
        public void ThePicturesAreInUse()
        {
            Assert.IsNotNull(Resources.Load<Texture2D>("Sky/Moon"), "the moon has no face");
            var set = MaterialSet.Active;
            Assert.AreEqual(2, set.layers.Length, "ground textures");
            Assert.IsTrue(set.land.IsKeywordEnabled("_NORMALMAP") && set.land.IsKeywordEnabled("_MASKMAP"), "the ground ignores its bumps and shine");
            foreach (string name in new[] { "Plaster", "Brick", "Stone", "Slate", "Timber", "Bark", "street_lamp_01", "painted_wooden_bench", "wine_barrel_01", "wooden_crate_02" })
                Assert.IsNotNull(set.Find(name)?.mainTexture, name + " has no picture");
        }

        static void Check(Transform file, string name, List<string> bad, out Vector3 size)
        {
            size = Vector3.zero;
            for (int level = 0; level < 2; level++)
            {
                var part = file.Find(name + "_L" + level);
                if (part == null) { bad.Add(name + "_L" + level + " is missing"); continue; }
                var skin = part.GetComponent<MeshRenderer>();
                if (level == 0) size = skin.bounds.size;
                foreach (var m in skin.sharedMaterials) if (!Palette.Names.Contains(m.name)) bad.Add(name + " uses an unknown paint, " + m.name);
            }
        }

        /// <summary>
        /// Builds Unity's own NavMesh for the whole town, with the walker the game uses, and asks it for a path along every road
        /// and to every event. Step by step rather than end to end, because one search only looks so far.
        /// </summary>
        [Test]
        public void TheNavMeshJoinsEveryDistrictAndEvent()
        {
            var data = new TerrainData { heightmapResolution = 1025, size = new Vector3(TownPlan.Size, TownPlan.MaxHeight, TownPlan.Size) };
            data.SetHeights(0, 0, World.Heights());
            var sources = new List<NavMeshBuildSource>
            {
                new NavMeshBuildSource { shape = NavMeshBuildSourceShape.Terrain, sourceObject = data, transform = Matrix4x4.Translate(new Vector3(-TownPlan.Half, 0, -TownPlan.Half)) }
            };
            void Solid(Vector3 at, Quaternion turn, Vector3 size) => sources.Add(new NavMeshBuildSource { shape = NavMeshBuildSourceShape.Box, size = size, transform = Matrix4x4.TRS(at, turn, Vector3.one) });
            foreach (var d in TownPlan.Districts)
                foreach (var b in TownPlan.Blocks(d))
                {
                    bool trunk = b.Kind == BlockKind.Tree || b.IsTree;
                    Solid(new Vector3(b.X, TownPlan.Height(b.X, b.Z) + b.Height / 2, b.Z), Quaternion.identity, trunk ? new Vector3(1, b.Height, 1) : new Vector3(b.SizeX, b.Height + 1, b.SizeZ));
                }
            foreach (var b in TownPlan.Bridges())
            {
                Vector3 p = new Vector3(b.X0, b.Y0, b.Z0), q = new Vector3(b.X1, b.Y1, b.Z1);
                Solid((p + q) / 2 + Vector3.down * 0.3f, Quaternion.LookRotation(q - p), new Vector3(b.Width, 0.6f, (q - p).magnitude));
            }
            World.Rivers(-TownPlan.Half, TownPlan.Half, sources);

            var nav = NavMeshBuilder.BuildNavMeshData(World.Walker(), sources, new Bounds(new Vector3(0, 70, 0), new Vector3(TownPlan.Size, 160, TownPlan.Size)), Vector3.zero, Quaternion.identity);
            var added = NavMesh.AddNavMeshData(nav);
            try
            {
                var lost = new List<string>();
                foreach (var r in TownPlan.Roads) if (!Follow(r, out string where)) lost.Add(where);
                foreach (var d in TownPlan.Districts) if (!TownPlan.Roads.Any(r => r.A == d || r.B == d)) lost.Add(d.Name + " has no road");
                foreach (var e in StoryCatalogue.All)
                {
                    var from = TownPlan.Districts.OrderBy(d => d.DistanceTo(e.X, e.Z)).First();
                    if (!Walk(Stop(from), OnLand(e.X, e.Z))) lost.Add(e.Id + " from " + from.Name);
                }
                Assert.IsEmpty(lost, "No path to: " + string.Join(", ", lost));

                // The ground inside a house is on the map too. He must not start there, because there is no way out.
                int sealedIn = 0;
                foreach (var d in TownPlan.Districts)
                    foreach (var b in TownPlan.Blocks(d).Where(b => b.Kind == BlockKind.Building))
                    {
                        if (!NavMesh.SamplePosition(OnLand(b.X, b.Z), out var inside, 1, NavMesh.AllAreas) || Mathf.Abs(inside.position.y - TownPlan.Height(b.X, b.Z)) > 1) continue;
                        sealedIn++;
                        if (NavMesh.SamplePosition(Stop(d), out var street, 3, NavMesh.AllAreas) && Tallyman.CanWalk(inside.position, street.position)) lost.Add(d.Name + " " + b.X + ", " + b.Z);
                    }
                Debug.Log("NIGHTPOST NAVMESH inside " + sealedIn + " houses");
                Assert.IsEmpty(lost, "He could walk out through a wall: " + string.Join("; ", lost));
            }
            finally { NavMesh.RemoveNavMeshData(added); UnityEngine.Object.DestroyImmediate(data); }
        }

        static Vector3 OnLand(float x, float z) => new Vector3(x, TownPlan.Height(x, z), z);
        static Vector3 Stop(District d) { TownPlan.Stop(d, out float x, out float z); return OnLand(x, z); }

        /// <summary>From one call box to the next in steps of 50 m or less, over the bridges.</summary>
        static bool Follow(Road r, out string where)
        {
            float dx = r.B.X - r.A.X, dz = r.B.Z - r.A.Z, length = Mathf.Sqrt(dx * dx + dz * dz);
            int steps = Mathf.CeilToInt(length / 50);
            var at = Stop(r.A);
            for (int i = 1; i <= steps; i++)
            {
                var next = i == steps ? Stop(r.B) : OnLand(r.A.X + dx * i / steps, r.A.Z + dz * i / steps);
                if (i < steps && next.z < TownPlan.RiverHeadZ && TownPlan.RiverDistance(next.x, next.z) < TownPlan.RiverBank) TownPlan.RoadDistance(r, next.x, next.z, out next.y); // on the deck, not the river bed
                where = r.A.Name + " to " + r.B.Name + ", between " + length * (i - 1) / steps + " and " + length * i / steps + " m";
                if (!Walk(at, next)) return false;
                at = next;
            }
            where = null;
            return true;
        }

        static bool Walk(Vector3 a, Vector3 b)
        {
            var path = new NavMeshPath();
            return NavMesh.SamplePosition(a, out var from, 3, NavMesh.AllAreas) && NavMesh.SamplePosition(b, out var to, 3, NavMesh.AllAreas)
                && NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, path) && path.status == NavMeshPathStatus.PathComplete;
        }
    }
}

using System.Collections;
using System.Collections.Generic;
using System.Threading.Tasks;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;

namespace Nightpost.Game
{
    /// <summary>Builds the town from TownPlan, streams it in chunks, and keeps a NavMesh around the player.</summary>
    public sealed class World : MonoBehaviour
    {
        const int TreeKinds = 5, TreeLevels = 3;
        readonly Mesh[] treeMeshes = new Mesh[TreeKinds * TreeLevels];

        sealed class Chunk { public string Name; public GameObject Root; public bool Wanted; }

        const float NavReach = 90;
        const float ReservoirLevel = 40;

        public bool Ready { get; private set; }
        public QualitySettingsPlan Quality;

        readonly List<Chunk> chunks = new List<Chunk>();
        readonly Dictionary<GameObject, List<Light>> lampsOf = new Dictionary<GameObject, List<Light>>();
        readonly Dictionary<GameObject, List<Vector3>> coverOf = new Dictionary<GameObject, List<Vector3>>();
        readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
        readonly List<Light> near = new List<Light>();
        readonly Dictionary<Vector3, Mesh> blocks = new Dictionary<Vector3, Mesh>();
        List<Bridge> bridges;
        ParticleSystem petals;
        NavMeshData nav;
        AsyncOperation navJob;
        Vector3 navAt = Vector3.one * 1e6f;
        bool navDirty, building;
        float nextLampSort;

        public static float WaterSurface(float z) => z > 655 ? ReservoirLevel : TownPlan.WaterLevel(z);

        /// <summary>Ground or bridge deck height, whichever a walker would stand on.</summary>
        public float Surface(float x, float z)
        {
            float y = TownPlan.Height(x, z);
            foreach (var b in bridges)
            {
                float dx = b.X1 - b.X0, dz = b.Z1 - b.Z0;
                float t = Mathf.Clamp01(((x - b.X0) * dx + (z - b.Z0) * dz) / (dx * dx + dz * dz));
                float ex = x - b.X0 - dx * t, ez = z - b.Z0 - dz * t;
                if (ex * ex + ez * ez < b.Width * b.Width / 4) y = Mathf.Max(y, Mathf.Lerp(b.Y0, b.Y1, t));
            }
            return y;
        }

        /// <summary>What a foot would land on here: wood on bridges, stone on roads, dirt beside them, grass elsewhere.</summary>
        public string GroundUnder(Vector3 p)
        {
            if (Surface(p.x, p.z) > TownPlan.Height(p.x, p.z) + 0.1f) return "wood";
            float best = 1e9f;
            foreach (var r in TownPlan.Roads) best = Mathf.Min(best, TownPlan.RoadDistance(r, p.x, p.z, out _));
            return best < 4 ? "stone" : best < 6 ? "dirt" : "grass";
        }

        public Vector3 StopAt(string district)
        {
            TownPlan.Stop(TownPlan.Get(district), out float x, out float z);
            return new Vector3(x, Surface(x, z), z);
        }

        // ---- building ----

        const int HeightSamples = 1025;

        /// <summary>The ground as Unity's terrain wants it: rows from south to north, 0 to 1. Slow, but safe on any thread.</summary>
        public static float[,] Heights()
        {
            const int n = HeightSamples;
            var heights = new float[n, n];
            Parallel.For(0, n, j =>
            {
                for (int i = 0; i < n; i++)
                    heights[j, i] = TownPlan.Height(-TownPlan.Half + TownPlan.Size * i / (n - 1), -TownPlan.Half + TownPlan.Size * j / (n - 1)) / TownPlan.MaxHeight;
            });
            return heights;
        }

        public IEnumerator Build()
        {
            bridges = TownPlan.Bridges();
            const int n = HeightSamples, a = 512;
            float[,] heights = null;
            var paint = new float[a, a, 2];
            // TownPlan is plain C# and never changes, so rows can be worked out in parallel.
            var job = Task.Run(() =>
            {
                heights = Heights();
                Parallel.For(0, a, j =>
                {
                    for (int i = 0; i < a; i++)
                    {
                        float x = -TownPlan.Half + TownPlan.Size * (i + 0.5f) / a, z = -TownPlan.Half + TownPlan.Size * (j + 0.5f) / a, best = 1e9f;
                        foreach (var r in TownPlan.Roads) best = Mathf.Min(best, TownPlan.RoadDistance(r, x, z, out _));
                        float road = 1 - Mathf.SmoothStep(0, 1, Mathf.InverseLerp(3.2f, 5.6f, best));
                        paint[j, i, 0] = 1 - road; paint[j, i, 1] = road;
                    }
                });
            });
            while (!job.IsCompleted) yield return null;
            if (job.IsFaulted) { Debug.LogException(job.Exception); yield break; }

            var data = new TerrainData { heightmapResolution = n, alphamapResolution = a, size = new Vector3(TownPlan.Size, TownPlan.MaxHeight, TownPlan.Size) };
            data.SetHeights(0, 0, heights);
            var set = MaterialSet.Active;
            data.terrainLayers = set != null && set.layers.Length == 2 ? set.layers : new[] { Layer(new Color(0.16f, 0.17f, 0.15f), 5), Layer(new Color(0.36f, 0.31f, 0.27f), 3) };
            data.SetAlphamaps(0, 0, paint);
            var land = Terrain.CreateTerrainGameObject(data);
            land.name = "Land";
            land.transform.SetParent(transform, false);
            land.transform.position = new Vector3(-TownPlan.Half, 0, -TownPlan.Half);
            // Named here on purpose: Unity adds this collider itself, so the Android build saw no use of it and left it out.
            var ground = land.GetComponent<TerrainCollider>();
            if (ground == null) ground = land.AddComponent<TerrainCollider>();
            ground.terrainData = data;
            var terrain = land.GetComponent<Terrain>();
            terrain.materialTemplate = LandMaterial();
            // Instanced ground reads its slopes from a picture that stays black for a terrain made while the game runs,
            // on both pipelines. Light then falls on it from the wrong side, and nothing casts a shadow on it.
            terrain.drawInstanced = false;
            terrain.heightmapPixelError = Quality.Tier == QualityTier.Low ? 12 : 6;
            yield return null;

            foreach (var b in bridges)
            {
                Vector3 p = new Vector3(b.X0, b.Y0, b.Z0), q = new Vector3(b.X1, b.Y1, b.Z1);
                var deck = Box("Bridge", transform, (p + q) / 2 + Vector3.down * 0.3f, new Vector3(b.Width, 0.6f, (q - p).magnitude), "Timber");
                deck.transform.rotation = Quaternion.LookRotation(q - p);
                foreach (float side in new[] { -1f, 1f })
                {
                    var rail = Box("Rail", transform, (p + q) / 2 + deck.transform.right * side * (b.Width / 2 - 0.1f) + Vector3.up * 0.5f, new Vector3(0.15f, 1, (q - p).magnitude * 0.8f), "Timber");
                    rail.transform.rotation = deck.transform.rotation;
                }
            }
            Water();
            for (int i = 0; i < 4; i++)
            {
                var wall = new GameObject("Edge").AddComponent<BoxCollider>();
                wall.transform.SetParent(transform, false);
                wall.transform.position = Quaternion.Euler(0, i * 90, 0) * new Vector3(0, 100, TownPlan.Half - 2);
                wall.transform.rotation = Quaternion.Euler(0, i * 90, 0);
                wall.size = new Vector3(TownPlan.Size, 300, 2);
            }
            foreach (var name in ChunkPolicy.Chunks) chunks.Add(new Chunk { Name = name });

            nav = new NavMeshData(0);
            NavMesh.AddNavMeshData(nav);
            Petals();
            Physics.SyncTransforms();
            var start = StopAt("D01");
            if (!Physics.Raycast(start + Vector3.up * 3, Vector3.down, 6)) { Debug.LogError("There is no solid ground at " + start + "."); yield break; }
            Ready = true;
        }

        IEnumerator Fill(Chunk c)
        {
            building = true;
            var root = new GameObject("Chunk " + c.Name);
            root.transform.SetParent(transform, false);
            c.Root = root;
            var lamps = lampsOf[root] = new List<Light>();
            var cover = coverOf[root] = new List<Vector3>();
            int made = 0;
            foreach (var d in TownPlan.Districts)
            {
                if (d.Chunk != c.Name) continue;
                CallBox(d, root.transform);
                foreach (var b in TownPlan.Blocks(d))
                {
                    Place(b, root.transform, lamps, cover);
                    if (++made % 10 == 0) yield return null;
                }
            }
            navDirty = true;
            building = false;
        }

        void Place(Block b, Transform parent, List<Light> lamps, List<Vector3> cover)
        {
            float y = TownPlan.Height(b.X, b.Z);
            var at = new Vector3(b.X, y, b.Z);
            var up = Vector3.up;
            switch (b.Kind)
            {
                case BlockKind.Building:
                    int home = Home(b, out float facing);
                    var walls = Homes[home];
                    var house = Model("Town/Homes", "Home" + home, parent, at, facing, out _);
                    house.name = b.Name;
                    var body = house.AddComponent<BoxCollider>();
                    body.center = up * (walls.y / 2 - 0.45f); body.size = new Vector3(walls.x, walls.y + 0.9f, walls.z);
                    if (Pick(b) % 3 == 0) Prop(Pick(b) % 2 == 0 ? "wine_barrel_01" : "wooden_crate_02", parent, at + house.transform.rotation * new Vector3(walls.x / 2 + 0.6f, 0, 1.5f), facing + 90, Pick(b) % 2 == 0 ? 0.87f : 0.46f, 40);
                    break;
                case BlockKind.Landmark:
                    if (b.IsTree) { Tree(b, at, parent, 1.3f); break; }
                    var mark = Model("Town/Landmarks", b.Model, parent, at, Facing(at, 0, 180), out var far);
                    mark.name = b.Name;
                    // Halls are solid. Things made of posts and steps are as hollow as they look.
                    if (System.Array.IndexOf(Open, b.Model) >= 0) far.gameObject.AddComponent<MeshCollider>().sharedMesh = far.GetComponent<MeshFilter>().sharedMesh;
                    else { var box = mark.AddComponent<BoxCollider>(); box.center = up * (b.Height * 0.4f - 0.45f); box.size = new Vector3(b.SizeX, b.Height * 0.8f + 0.9f, b.SizeZ); }
                    break;
                case BlockKind.Tree: Tree(b, at, parent, 1); break;
                case BlockKind.Low:
                    Box(b.Name, parent, at + up * (b.Height / 2 - 0.2f), new Vector3(b.SizeX, b.Height + 0.4f, b.SizeZ), "Stone");
                    for (float x = -b.SizeX / 2 + 1; x < b.SizeX / 2; x += 2) cover.Add(at + new Vector3(x, 0, 0));
                    break;
                case BlockKind.Lamp:
                    float turn = Facing(at, 0, 90, 180, 270);
                    var post = Box(b.Name, parent, at + up * (b.Height / 2), new Vector3(0.14f, b.Height, 0.14f), "Iron");
                    var real = Prop("street_lamp_01", parent, at, turn, b.Height, 30, post.GetComponent<Renderer>());
                    float lantern = real != null ? b.Height * 0.845f : b.Height + 0.15f;
                    Decor(parent, at + up * lantern, real != null ? new Vector3(0.19f, 0.3f, 0.19f) : Vector3.one * 0.36f, "Lamplight").GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
                    var bulb = new GameObject("Bulb");
                    bulb.transform.SetParent(parent, false);
                    bulb.transform.position = at + up * (real != null ? lantern : b.Height - 0.2f);
                    if (Pick(b) % 3 == 0) Prop("painted_wooden_bench", parent, at + Quaternion.Euler(0, turn, 0) * new Vector3(1.4f, 0, 0), turn, 0.89f, 45);
                    var l = Atmosphere.Current.AddLight(bulb, LightType.Point, 1100, 15, new Color(1f, 0.72f, 0.42f));
                    l.enabled = false;
                    lamps.Add(l);
                    break;
            }
        }

        // ---- models ----

        /// <summary>Width, height to the eaves and depth of the five houses in Tools/models/town.py.</summary>
        static readonly Vector3[] Homes = { new Vector3(9, 5.6f, 8), new Vector3(10, 5.9f, 8.2f), new Vector3(11, 5.7f, 9), new Vector3(9, 3.5f, 9.6f), new Vector3(11.4f, 8.3f, 9.4f) };

        /// <summary>Landmarks a person can walk into, under or up.</summary>
        static readonly string[] Open = { "D00_3", "D01_2", "D03_1", "D06_2", "D08_1", "D10_1", "D11_0", "D11_2" };

        static int Pick(Block b) => Mathf.Abs(Mathf.RoundToInt(b.X * 7 + b.Z * 13));

        /// <summary>The house for this plot, and the way it faces: whichever fitting side is nearest a road.</summary>
        static int Home(Block b, out float yaw)
        {
            var fit = new List<int>();
            for (int i = 0; i < Homes.Length; i++) if (Fits(Homes[i].x, Homes[i].z, b) || Fits(Homes[i].z, Homes[i].x, b)) fit.Add(i);
            int home = fit.Count > 0 ? fit[Pick(b) % fit.Count] : 0;
            var h = Homes[home];
            bool along = Fits(h.x, h.z, b), across = Fits(h.z, h.x, b);
            var at = new Vector3(b.X, 0, b.Z);
            yaw = along && across ? Facing(at, 0, 90, 180, 270) : across ? Facing(at, 90, 270) : Facing(at, 0, 180);
            return home;
        }

        static bool Fits(float x, float z, Block b) => x <= b.SizeX && z <= b.SizeZ;

        static float Facing(Vector3 at, params float[] ways)
        {
            float best = 1e9f, pick = 0;
            foreach (float yaw in ways)
            {
                var p = at + Quaternion.Euler(0, yaw, 0) * Vector3.forward * 8;
                foreach (var r in TownPlan.Roads)
                {
                    float d = TownPlan.RoadDistance(r, p.x, p.z, out _);
                    if (d < best) { best = d; pick = yaw; }
                }
            }
            return pick;
        }

        /// <summary>A place to look at a house from the street, for the picture tour.</summary>
        public void HouseView(string district, out Vector3 at, out float yaw)
        {
            at = StopAt(district); yaw = 0;
            var blocks = TownPlan.Blocks(TownPlan.Get(district));
            foreach (var b in blocks)
            {
                if (b.Kind != BlockKind.Building) continue;
                Home(b, out float front);
                var house = new Vector3(b.X, 0, b.Z);
                var stand = house + Quaternion.Euler(0, front + 18, 0) * Vector3.forward * 13;
                if (blocks.Exists(o => !(o.X == b.X && o.Z == b.Z) && Between(o, house, stand))) continue; // a neighbour is in the way
                at = stand; at.y = Surface(at.x, at.z); yaw = front + 198;
                return;
            }
        }

        /// <summary>A place to look at a street lamp and its bench, for the picture tour.</summary>
        public void LampView(string district, out Vector3 at, out float yaw)
        {
            at = StopAt(district); yaw = 0;
            foreach (var b in TownPlan.Blocks(TownPlan.Get(district)))
            {
                if (b.Kind != BlockKind.Lamp || Pick(b) % 3 != 0) continue;
                float turn = Facing(new Vector3(b.X, 0, b.Z), 0, 90, 180, 270);
                at = new Vector3(b.X, 0, b.Z) + Quaternion.Euler(0, turn, 0) * new Vector3(0.7f, 0, 4.6f);
                at.y = Surface(at.x, at.z); yaw = turn + 180;
                return;
            }
        }

        static bool Between(Block o, Vector3 from, Vector3 to)
        {
            for (int i = 0; i <= 14; i++)
            {
                var p = Vector3.Lerp(from, to, i / 14f);
                if (Mathf.Abs(p.x - o.X) < o.SizeX / 2 + 1.5f && Mathf.Abs(p.z - o.Z) < o.SizeZ / 2 + 1.5f) return true;
            }
            return false;
        }

        /// <summary>A model from Tools/models with its near and far versions, in this pipeline's paints.</summary>
        GameObject Model(string file, string name, Transform parent, Vector3 at, float yaw, out Transform far)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            var source = Resources.Load<GameObject>(file).transform;
            var steps = new LOD[2];
            far = null;
            for (int level = 0; level < 2; level++)
            {
                far = Instantiate(source.Find(name + "_L" + level), go.transform, false);
                var skin = far.GetComponent<MeshRenderer>();
                var paints = skin.sharedMaterials;
                for (int i = 0; i < paints.Length; i++) paints[i] = Paint(paints[i].name);
                skin.sharedMaterials = paints;
                steps[level].renderers = new Renderer[] { skin };
            }
            Fade(go, steps, 45, 900);
            return go;
        }

        /// <summary>A downloaded prop, scaled to a height in metres, or null if it was not fetched. far, if given, takes over at a distance.</summary>
        GameObject Prop(string name, Transform parent, Vector3 at, float yaw, float height, float seenTo, Renderer far = null)
        {
            var source = Resources.Load<GameObject>("Props/" + name);
            var paint = MaterialSet.Active != null ? MaterialSet.Active.Find(name) : null;
            if (source == null || paint == null) return null;
            var go = new GameObject(name);
            var body = Instantiate(source, go.transform, false).transform;
            var skins = body.GetComponentsInChildren<Renderer>();
            var size = skins[0].bounds;
            foreach (var s in skins)
            {
                size.Encapsulate(s.bounds);
                var paints = s.sharedMaterials;
                for (int i = 0; i < paints.Length; i++) paints[i] = paint;
                s.sharedMaterials = paints;
                if (far != null) s.shadowCastingMode = ShadowCastingMode.Off; // a lantern would shade its own light
            }
            float k = height / size.size.y;
            body.localScale *= k;
            body.localPosition = new Vector3(-size.center.x, -size.min.y, -size.center.z) * k;
            if (far == null) { var solid = go.AddComponent<BoxCollider>(); solid.center = Vector3.up * height / 2; solid.size = size.size * k; }
            go.transform.SetParent(parent, false);
            go.transform.SetPositionAndRotation(at, Quaternion.Euler(0, yaw, 0));
            if (far == null) Fade(go, new[] { new LOD(0, skins) }, seenTo, seenTo);
            else Fade(go, new[] { new LOD(0, skins), new LOD(0, new[] { far }) }, seenTo, 400);
            return go;
        }

        /// <summary>Swaps a thing for its simple version at near metres (more for a large thing) and hides it at gone metres.</summary>
        static void Fade(GameObject go, LOD[] steps, float near, float gone)
        {
            var group = go.AddComponent<LODGroup>();
            for (int i = 0; i < steps.Length; i++) steps[i].screenRelativeTransitionHeight = 0.5f / (i + 1);
            group.SetLODs(steps);
            group.RecalculateBounds();
            // Share of the picture's height that something this size fills at that distance, with a 60 degree view.
            float share = 0.866f * group.size;
            for (int i = 0; i < steps.Length; i++) steps[i].screenRelativeTransitionHeight = i == steps.Length - 1 ? Mathf.Min(share / gone, 0.4f) : Mathf.Min(share / (near + group.size * 0.8f), 0.8f);
            group.SetLODs(steps);
        }

        void Tree(Block b, Vector3 at, Transform parent, float girth)
        {
            int pick = Pick(b);
            var go = new GameObject(b.Name);
            go.transform.SetParent(parent, false);
            go.transform.position = at;
            go.transform.rotation = Quaternion.Euler(0, pick * 47 % 360, 0);
            go.transform.localScale = new Vector3(b.Height * girth, b.Height, b.Height * girth);
            var trunk = go.AddComponent<CapsuleCollider>(); // in tree units, where the whole tree is 1 tall
            trunk.radius = 0.04f; trunk.height = 0.36f; trunk.center = new Vector3(0, 0.15f, 0);

            var steps = new LOD[TreeLevels];
            for (int level = 0; level < TreeLevels; level++)
            {
                var part = new GameObject("Detail " + level);
                part.transform.SetParent(go.transform, false);
                part.AddComponent<MeshFilter>().sharedMesh = TreeMesh(pick % TreeKinds, level);
                var skin = part.AddComponent<MeshRenderer>();
                skin.sharedMaterials = new[] { Paint("Bark"), Paint("Blossom") };
                if (level == TreeLevels - 1) skin.shadowCastingMode = ShadowCastingMode.Off;
                steps[level] = new LOD(level == 0 ? 0.35f : level == 1 ? 0.12f : 0.015f, new Renderer[] { skin });
            }
            var group = go.AddComponent<LODGroup>();
            group.SetLODs(steps);
            group.RecalculateBounds();
        }

        // Every tree in town shares these few meshes; turning and scaling them hides the repeats.
        Mesh TreeMesh(int kind, int level)
        {
            int at = kind * TreeLevels + level;
            if (treeMeshes[at] != null) return treeMeshes[at];
            var shape = CherryTree.Grow(kind + 1, level);
            var p = new Vector3[shape.Vertices]; var n = new Vector3[p.Length]; var uv = new Vector2[p.Length];
            for (int i = 0; i < p.Length; i++)
            {
                p[i] = new Vector3(shape.Positions[i * 3], shape.Positions[i * 3 + 1], shape.Positions[i * 3 + 2]);
                n[i] = new Vector3(shape.Normals[i * 3], shape.Normals[i * 3 + 1], shape.Normals[i * 3 + 2]);
                uv[i] = new Vector2(shape.Uvs[i * 2], shape.Uvs[i * 2 + 1]);
            }
            var m = new Mesh { name = "Cherry " + kind + "." + level, vertices = p, normals = n, uv = uv, subMeshCount = 2 };
            m.SetTriangles(shape.Wood, 0); m.SetTriangles(shape.Blossom, 1);
            m.RecalculateBounds(); m.RecalculateTangents(); // the bark has a normal map
            m.UploadMeshData(true);
            return treeMeshes[at] = m;
        }

        void CallBox(District d, Transform parent)
        {
            var at = StopAt(d.Id) + new Vector3(2.8f, 0, 2.4f);
            Box("Call box " + d.Name, parent, at + Vector3.up * 1.2f, new Vector3(0.9f, 2.4f, 0.9f), "CallBox");
            Decor(parent, at + new Vector3(0, 1.6f, -0.45f), new Vector3(0.6f, 1, 0.06f), "Lamplight");
        }

        GameObject Box(string name, Transform parent, Vector3 centre, Vector3 size, string paint)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.position = centre;
            go.transform.localScale = size;
            if (paint == "Timber" || paint == "Stone") go.GetComponent<MeshFilter>().sharedMesh = MetreCube(size);
            go.GetComponent<Renderer>().sharedMaterial = Paint(paint);
            return go;
        }

        /// <summary>Unity's cube, but with its texture in metres, so that boards and stones keep their size on a long wall.</summary>
        Mesh MetreCube(Vector3 size)
        {
            if (blocks.TryGetValue(size, out var m)) return m;
            var v = new Vector3[24]; var uv = new Vector2[24]; var n = new Vector3[24]; var t = new int[36];
            for (int f = 0; f < 6; f++)
            {
                int axis = f / 2; float side = f % 2 == 0 ? 1 : -1;
                Vector3 normal = Vector3.zero; normal[axis] = side;
                Vector3 right = axis == 0 ? Vector3.forward : Vector3.right, over = axis == 1 ? Vector3.forward : Vector3.up;
                for (int c = 0; c < 4; c++)
                {
                    float a = c == 1 || c == 2 ? 0.5f : -0.5f, b = c > 1 ? 0.5f : -0.5f;
                    v[f * 4 + c] = normal * 0.5f + right * a + over * b;
                    n[f * 4 + c] = normal;
                    uv[f * 4 + c] = new Vector2(a * Vector3.Dot(right, size), b * Vector3.Dot(over, size));
                }
                bool flip = Vector3.Dot(Vector3.Cross(over, right), normal) < 0; // clockwise from outside
                int k = f * 4, i = f * 6;
                t[i] = k; t[i + 1] = flip ? k + 1 : k + 2; t[i + 2] = flip ? k + 2 : k + 1;
                t[i + 3] = k; t[i + 4] = flip ? k + 2 : k + 3; t[i + 5] = flip ? k + 3 : k + 2;
            }
            m = new Mesh { name = "Block", vertices = v, normals = n, uv = uv, triangles = t };
            m.RecalculateBounds(); m.RecalculateTangents();
            return blocks[size] = m;
        }

        GameObject Decor(Transform parent, Vector3 centre, Vector3 size, string paint)
        {
            var go = Box(paint, parent, centre, size, paint);
            Destroy(go.GetComponent<Collider>());
            return go;
        }

        /// <summary>The material for this pipeline, or a plain one if the setup tool has not run yet.</summary>
        public Material Paint(string name)
        {
            if (materials.TryGetValue(name, out var m)) return m;
            var set = MaterialSet.Active;
            m = set == null ? null : set.Find(name);
            if (m == null)
            {
                var pipeline = GraphicsSettings.currentRenderPipeline;
                m = new Material(pipeline != null ? pipeline.defaultShader : Shader.Find("Standard")) { name = name, enableInstancing = true, color = Palette.Of(name) };
            }
            return materials[name] = m;
        }

        static Material LandMaterial()
        {
            var set = MaterialSet.Active;
            if (set != null && set.land != null) return set.land;
            var pipeline = GraphicsSettings.currentRenderPipeline;
            return pipeline != null ? pipeline.defaultTerrainMaterial : new Material(Shader.Find("Nature/Terrain/Standard"));
        }

        static TerrainLayer Layer(Color c, float tile)
        {
            var tex = new Texture2D(64, 64, TextureFormat.RGBA32, true) { name = "Ground" };
            var px = new Color[64 * 64];
            var rng = new System.Random(61);
            for (int i = 0; i < px.Length; i++) { px[i] = c * (0.82f + 0.36f * (float)rng.NextDouble()); px[i].a = 0; } // alpha is smoothness
            tex.SetPixels(px);
            tex.Apply();
            return new TerrainLayer { diffuseTexture = tex, tileSize = Vector2.one * tile, metallic = 0, smoothness = 0.1f };
        }

        /// <summary>One cherry petal a unit long: narrow at the stem, notched at the tip, cupped, and seen from both sides.</summary>
        static Mesh PetalShape()
        {
            float[] x = { 0, 0.24f, 0.40f, 0.34f, 0.12f, 0, -0.12f, -0.34f, -0.40f, -0.24f }, y = { -0.5f, -0.24f, 0.08f, 0.38f, 0.5f, 0.36f, 0.5f, 0.38f, 0.08f, -0.24f };
            var v = new List<Vector3>(); var tri = new List<int>();
            for (int side = 0; side < 2; side++)
            {
                int first = v.Count;
                v.Add(new Vector3(0, 0.05f, 0.14f));
                for (int i = 0; i < x.Length; i++) v.Add(new Vector3(x[i], y[i], 0));
                for (int i = 0; i < x.Length; i++)
                {
                    int a = first + 1 + i, b = first + 1 + (i + 1) % x.Length;
                    tri.Add(first); tri.Add(side == 0 ? a : b); tri.Add(side == 0 ? b : a);
                }
            }
            var mesh = new Mesh { name = "Petal" };
            mesh.SetVertices(v); mesh.SetTriangles(tri, 0); mesh.RecalculateNormals(); mesh.RecalculateBounds();
            return mesh;
        }

        void Water()
        {
            var v = new List<Vector3>();
            var tri = new List<int>();
            for (float z = -TownPlan.Half; z <= TownPlan.RiverHeadZ; z += 10)
            {
                float x = TownPlan.RiverX(z), y = TownPlan.WaterLevel(z);
                v.Add(new Vector3(x - 13, y, z)); v.Add(new Vector3(x + 13, y, z));
                int k = v.Count;
                if (k > 2) tri.AddRange(new[] { k - 4, k - 2, k - 3, k - 3, k - 2, k - 1 });
            }
            int s = v.Count;
            v.Add(new Vector3(-240, ReservoirLevel, 655)); v.Add(new Vector3(520, ReservoirLevel, 655));
            v.Add(new Vector3(-240, ReservoirLevel, 700)); v.Add(new Vector3(520, ReservoirLevel, 700));
            tri.AddRange(new[] { s, s + 2, s + 1, s + 1, s + 2, s + 3 });
            var mesh = new Mesh { name = "Water" };
            mesh.SetVertices(v); mesh.SetTriangles(tri, 0); mesh.RecalculateNormals(); mesh.RecalculateBounds();
            var go = new GameObject("Water");
            go.transform.SetParent(transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = Paint("Water");
        }

        void Petals()
        {
            var go = new GameObject("Petals");
            go.transform.SetParent(transform, false);
            petals = go.AddComponent<ParticleSystem>();
            petals.Stop();
            var main = petals.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startLifetime = 9; main.startSpeed = 0; main.gravityModifier = 0.012f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.03f, 0.07f);
            main.startRotation3D = true; main.startRotationX = main.startRotationY = main.startRotationZ = new ParticleSystem.MinMaxCurve(0, 6.28f);
            var shape = petals.shape;
            shape.shapeType = ParticleSystemShapeType.Box; shape.scale = new Vector3(44, 9, 44);
            var drift = petals.velocityOverLifetime;
            drift.enabled = true; drift.space = ParticleSystemSimulationSpace.World;
            drift.x = new ParticleSystem.MinMaxCurve(0.4f, 1.1f); drift.y = new ParticleSystem.MinMaxCurve(-0.6f, -0.2f); drift.z = new ParticleSystem.MinMaxCurve(-0.3f, 0.3f);
            var spin = petals.rotationOverLifetime;
            spin.enabled = true; spin.separateAxes = true; spin.x = spin.y = spin.z = new ParticleSystem.MinMaxCurve(-2, 2);
            var look = go.GetComponent<ParticleSystemRenderer>();
            look.sharedMaterial = Paint("Petal");
            look.renderMode = ParticleSystemRenderMode.Mesh; look.mesh = PetalShape(); look.enableGPUInstancing = false;
            ApplyQuality(Quality);
            petals.Play();
        }

        public void ApplyQuality(QualitySettingsPlan q)
        {
            Quality = q;
            QualitySettings.lodBias = q.LodBias;
            QualitySettings.globalTextureMipmapLimit = q.Tier == QualityTier.Low ? 1 : 0; // half-size textures
            if (petals == null) return;
            var main = petals.main; main.maxParticles = q.PetalCap;
            var rate = petals.emission; rate.rateOverTime = q.PetalCap / 9f;
        }

        // ---- streaming ----

        public void Follow(Vector3 p)
        {
            if (!Ready) return;
            petals.transform.position = p + Vector3.up * 5;
            foreach (var c in chunks)
            {
                c.Wanted = ChunkPolicy.ShouldBeLoaded(c.Name, c.Root != null, p.x, p.z, Quality);
                if (c.Wanted && c.Root == null && !building) StartCoroutine(Fill(c));
                else if (!c.Wanted && c.Root != null && !building)
                {
                    lampsOf.Remove(c.Root); coverOf.Remove(c.Root);
                    Destroy(c.Root); c.Root = null; navDirty = true;
                }
            }
            SortLamps(p);
            if ((navJob == null || navJob.isDone) && !building && (navDirty || (p - navAt).sqrMagnitude > 35 * 35)) BuildNav(p);
        }

        /// <summary>True once the ground around p has its buildings, so the player never arrives in an empty street.</summary>
        public bool IsFilled(Vector3 p)
        {
            foreach (var c in chunks)
                if (ChunkPolicy.DistanceTo(c.Name, p.x, p.z) < 60 && (c.Root == null || building)) return false;
            return true;
        }

        /// <summary>True when the NavMesh built for this area has finished; route planners must not use the previous area's mesh.</summary>
        public bool NavReadyAt(Vector3 p) => navJob != null && navJob.isDone && !navDirty && (p - navAt).sqrMagnitude <= 35 * 35;

        /// <summary>The camera has come down from somewhere else, such as a cutscene's stage: sort the lamps and the walking ground around it at once.</summary>
        public void Settle()
        {
            nextLampSort = 0;
            navDirty = true;
            if (Camera.main != null) Follow(Camera.main.transform.position);
        }

        void SortLamps(Vector3 p)
        {
            if (Time.unscaledTime < nextLampSort) return;
            nextLampSort = Time.unscaledTime + 0.4f;
            near.Clear();
            foreach (var list in lampsOf.Values) near.AddRange(list);
            near.Sort((a, b) => (a.transform.position - p).sqrMagnitude.CompareTo((b.transform.position - p).sqrMagnitude));
            bool phone = Application.isMobilePlatform;
            int lit = phone ? Quality.PhoneLamps : Quality.ShadowLights * 4;
            int casting = phone ? Quality.PhoneLampShadows : Quality.ShadowLights - 1;
            for (int i = 0; i < near.Count; i++)
            {
                near[i].enabled = i < lit && (near[i].transform.position - p).sqrMagnitude < 90 * 90;
                near[i].shadows = i < casting ? LightShadows.Soft : LightShadows.None;
            }
        }

        void BuildNav(Vector3 p)
        {
            navDirty = false; navAt = p;
            var bounds = new Bounds(new Vector3(p.x, 70, p.z), new Vector3(NavReach * 2, 160, NavReach * 2));
            var sources = new List<NavMeshBuildSource>();
            NavMeshBuilder.CollectSources(bounds, Physics.DefaultRaycastLayers, NavMeshCollectGeometry.PhysicsColliders, 0, new List<NavMeshBuildMarkup>(), sources);
            Rivers(p.z - NavReach, p.z + NavReach, sources);
            navJob = NavMeshBuilder.UpdateNavMeshDataAsync(nav, Walker(), sources, bounds);
        }

        /// <summary>Rivers are solid to him: a box over the water carves it out.</summary>
        public static void Rivers(float from, float to, List<NavMeshBuildSource> sources)
        {
            for (float z = from; z < to; z += 8)
            {
                if (z > TownPlan.RiverHeadZ || z < -TownPlan.Half) continue;
                sources.Add(new NavMeshBuildSource
                {
                    shape = NavMeshBuildSourceShape.ModifierBox, area = 1,
                    size = new Vector3(TownPlan.RiverHalfWidth * 2 + 2, 2.6f, 8.2f),
                    transform = Matrix4x4.Translate(new Vector3(TownPlan.RiverX(z), TownPlan.WaterLevel(z) - 1.4f, z))
                });
            }
        }

        /// <summary>The size of whoever uses the NavMesh.</summary>
        public static NavMeshBuildSettings Walker()
        {
            var settings = NavMesh.GetSettingsByID(0);
            settings.agentRadius = 0.4f; settings.agentHeight = 2.2f; settings.agentSlope = 42; settings.agentClimb = 0.45f;
            settings.overrideVoxelSize = true; settings.voxelSize = 0.2f;
            return settings;
        }

        public bool NearLamp(Vector3 p, float metres)
        {
            foreach (var l in near) if (l != null && l.enabled && Flat(l.transform.position, p) < metres) return true;
            return false;
        }

        public bool NearCover(Vector3 p, float metres)
        {
            foreach (var list in coverOf.Values) foreach (var c in list) if (Flat(c, p) < metres) return true;
            return false;
        }

        /// <summary>Everything standing now that a crouched player can hide behind.</summary>
        public IEnumerable<Vector3> Cover() { foreach (var list in coverOf.Values) foreach (var c in list) yield return c; }

        public static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;
    }

    public static class Palette
    {
        public static readonly string[] Names = { "Plaster", "Slate", "Brick", "Timber", "Iron", "Bark", "Blossom", "Petal", "Window", "Lamplight", "Water", "CallBox", "Coat", "Chalk",
            "Boards", "Wallpaper", "Linen", "Wool", "Paper", "Ink", "Leather", "Brass", "Bakelite", "Skin", "Graphite", "Wax", "Stone", "Trim", "Shutter", "Glass", "Ash", "Tablet" };

        public static Color Of(string name)
        {
            switch (name)
            {
                case "Plaster": return new Color(0.50f, 0.46f, 0.43f);
                case "Slate": return new Color(0.13f, 0.14f, 0.18f);
                case "Brick": return new Color(0.37f, 0.20f, 0.16f);
                case "Timber": return new Color(0.22f, 0.14f, 0.09f);
                case "Iron": return new Color(0.07f, 0.08f, 0.08f);
                case "Bark": return new Color(0.16f, 0.11f, 0.10f);
                case "Blossom": return new Color(0.80f, 0.52f, 0.60f);
                case "Petal": return new Color(0.95f, 0.70f, 0.77f);
                case "Window": return new Color(0.95f, 0.66f, 0.30f);
                case "Lamplight": return new Color(1.00f, 0.80f, 0.50f);
                case "Water": return new Color(0.03f, 0.06f, 0.08f);
                case "CallBox": return new Color(0.10f, 0.30f, 0.27f);
                case "Coat": return new Color(0.05f, 0.05f, 0.06f);
                case "Boards": return new Color(0.35f, 0.27f, 0.21f);
                case "Wallpaper": return new Color(0.58f, 0.61f, 0.58f);
                case "Linen": return new Color(0.81f, 0.80f, 0.77f);
                case "Wool": return new Color(0.40f, 0.42f, 0.47f);
                case "Paper": return new Color(0.87f, 0.83f, 0.75f);
                case "Ink": return new Color(0.19f, 0.19f, 0.25f);
                case "Leather": return new Color(0.44f, 0.30f, 0.21f);
                case "Brass": return new Color(0.77f, 0.65f, 0.40f);
                case "Bakelite": return new Color(0.11f, 0.105f, 0.11f);
                case "Skin": return new Color(0.70f, 0.56f, 0.47f);
                case "Graphite": return new Color(0.25f, 0.25f, 0.25f);
                case "Wax": return new Color(0.63f, 0.19f, 0.19f);
                case "Stone": return new Color(0.31f, 0.29f, 0.27f);
                case "Trim": return new Color(0.62f, 0.60f, 0.54f);
                case "Shutter": return new Color(0.16f, 0.27f, 0.25f);
                case "Glass": return new Color(0.05f, 0.06f, 0.08f);
                case "Ash": return new Color(0.44f, 0.42f, 0.39f); // his hands, grey with chalk
                case "Tablet": return new Color(0.09f, 0.10f, 0.11f);
                default: return new Color(0.85f, 0.84f, 0.80f);
            }
        }

        /// <summary>0 for cloth, 1 for a mirror.</summary>
        public static float Smooth(string name)
        {
            switch (name)
            {
                case "Water": return 0.94f;
                case "Glass": return 0.9f;
                case "Bakelite": return 0.78f;
                case "Brass": return 0.62f;
                case "Leather": case "Boards": return 0.42f;
                case "Linen": case "Wool": case "Wallpaper": case "Paper": return 0.08f;
                default: return 0.25f;
            }
        }

        public static bool Glows(string name) => name == "Window" || name == "Lamplight";
    }
}

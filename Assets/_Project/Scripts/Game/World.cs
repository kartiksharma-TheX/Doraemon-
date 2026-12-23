using System.Collections;
using System.Collections.Generic;
using System.Threading.Tasks;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;

namespace Nightpost.Game
{
    /// <summary>Builds the greybox town from TownPlan, streams it in chunks, and keeps a NavMesh around the player.</summary>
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
        Mesh gable;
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

        public IEnumerator Build()
        {
            bridges = TownPlan.Bridges();
            gable = Gable();
            const int n = 1025, a = 512;
            var heights = new float[n, n];
            var paint = new float[a, a, 2];
            // TownPlan is plain C# and never changes, so rows can be worked out in parallel.
            var job = Task.Run(() =>
            {
                Parallel.For(0, n, j =>
                {
                    for (int i = 0; i < n; i++)
                        heights[j, i] = TownPlan.Height(-TownPlan.Half + TownPlan.Size * i / (n - 1), -TownPlan.Half + TownPlan.Size * j / (n - 1)) / TownPlan.MaxHeight;
                });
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
            data.terrainLayers = new[] { Layer(new Color(0.16f, 0.17f, 0.15f), 5), Layer(new Color(0.36f, 0.31f, 0.27f), 3) };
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
            terrain.drawInstanced = true;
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
                    Box(b.Name, parent, at + up * (b.Height / 2 - 0.5f), new Vector3(b.SizeX, b.Height + 1, b.SizeZ), "Plaster");
                    var roof = new GameObject("Roof");
                    roof.transform.SetParent(parent, false);
                    roof.transform.position = at + up * b.Height;
                    roof.transform.localScale = new Vector3(b.SizeX + 0.8f, b.SizeX * 0.42f, b.SizeZ + 0.8f);
                    roof.AddComponent<MeshFilter>().sharedMesh = gable;
                    roof.AddComponent<MeshRenderer>().sharedMaterial = Paint("Slate");
                    Decor(parent, at + new Vector3(b.SizeX * 0.24f, 1.7f, b.SizeZ / 2), new Vector3(1.1f, 1.3f, 0.12f), "Window");
                    Decor(parent, at + new Vector3(-b.SizeX * 0.24f, 1.05f, b.SizeZ / 2), new Vector3(1.1f, 2.1f, 0.12f), "Timber");
                    break;
                case BlockKind.Landmark:
                    if (b.IsTree) { Tree(b, at, parent, 1.3f); break; }
                    Box(b.Name, parent, at + up * (b.Height / 2 - 0.5f), new Vector3(b.SizeX, b.Height + 1, b.SizeZ), "Brick");
                    if (b.Height > 5 && b.SizeX > 9)
                        for (float x = -b.SizeX / 2 + 3; x < b.SizeX / 2 - 2; x += 6)
                            Decor(parent, at + new Vector3(x, 2.4f, b.SizeZ / 2), new Vector3(1.4f, 2, 0.12f), "Window");
                    break;
                case BlockKind.Tree: Tree(b, at, parent, 1); break;
                case BlockKind.Low:
                    Box(b.Name, parent, at + up * (b.Height / 2 - 0.2f), new Vector3(b.SizeX, b.Height + 0.4f, b.SizeZ), "Brick");
                    for (float x = -b.SizeX / 2 + 1; x < b.SizeX / 2; x += 2) cover.Add(at + new Vector3(x, 0, 0));
                    break;
                case BlockKind.Lamp:
                    Box(b.Name, parent, at + up * (b.Height / 2), new Vector3(0.14f, b.Height, 0.14f), "Iron");
                    var glass = Decor(parent, at + up * (b.Height + 0.15f), Vector3.one * 0.36f, "Lamplight");
                    var bulb = new GameObject("Bulb");
                    bulb.transform.SetParent(glass.transform.parent, false);
                    bulb.transform.position = at + up * (b.Height - 0.2f);
                    var l = Atmosphere.Current.AddLight(bulb, LightType.Point, 1100, 15, new Color(1f, 0.72f, 0.42f));
                    l.enabled = false;
                    lamps.Add(l);
                    break;
            }
        }

        void Tree(Block b, Vector3 at, Transform parent, float girth)
        {
            int pick = Mathf.Abs(Mathf.RoundToInt(b.X * 7 + b.Z * 13));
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
            m.RecalculateBounds();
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
            go.GetComponent<Renderer>().sharedMaterial = Paint(paint);
            return go;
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

        static Mesh Gable()
        {
            Vector3 a = new Vector3(-0.5f, 0, -0.5f), b = new Vector3(0.5f, 0, -0.5f), c = new Vector3(0.5f, 0, 0.5f), d = new Vector3(-0.5f, 0, 0.5f), e = new Vector3(0, 1, -0.5f), f = new Vector3(0, 1, 0.5f);
            var v = new[] { a, e, b, d, c, f, a, d, f, e, b, e, f, c, a, b, c, d }; // split corners keep the edges hard
            var t = new[] { 0, 1, 2, 3, 4, 5, 6, 7, 8, 6, 8, 9, 10, 11, 12, 10, 12, 13, 14, 15, 16, 14, 16, 17 };
            var m = new Mesh { name = "Gable", vertices = v, triangles = t };
            m.RecalculateNormals(); m.RecalculateBounds();
            return m;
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
            main.startRotation = new ParticleSystem.MinMaxCurve(0, 6.28f);
            var shape = petals.shape;
            shape.shapeType = ParticleSystemShapeType.Box; shape.scale = new Vector3(44, 9, 44);
            var drift = petals.velocityOverLifetime;
            drift.enabled = true; drift.space = ParticleSystemSimulationSpace.World;
            drift.x = new ParticleSystem.MinMaxCurve(0.4f, 1.1f); drift.y = new ParticleSystem.MinMaxCurve(-0.6f, -0.2f); drift.z = new ParticleSystem.MinMaxCurve(-0.3f, 0.3f);
            var spin = petals.rotationOverLifetime;
            spin.enabled = true; spin.z = new ParticleSystem.MinMaxCurve(-2, 2);
            go.GetComponent<ParticleSystemRenderer>().sharedMaterial = Paint("Petal");
            ApplyQuality(Quality);
            petals.Play();
        }

        public void ApplyQuality(QualitySettingsPlan q)
        {
            Quality = q;
            QualitySettings.lodBias = q.LodBias;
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

        void SortLamps(Vector3 p)
        {
            if (Time.unscaledTime < nextLampSort) return;
            nextLampSort = Time.unscaledTime + 0.4f;
            near.Clear();
            foreach (var list in lampsOf.Values) near.AddRange(list);
            near.Sort((a, b) => (a.transform.position - p).sqrMagnitude.CompareTo((b.transform.position - p).sqrMagnitude));
            int lit = Quality.ShadowLights * 4;
            int casting = Application.isMobilePlatform ? Mathf.Min(1, Quality.ShadowLights - 1) : Quality.ShadowLights - 1; // each lamp costs six shadow passes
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
            // Rivers are solid to him: a box over the water carves it out.
            for (float z = p.z - NavReach; z < p.z + NavReach; z += 8)
            {
                if (z > TownPlan.RiverHeadZ || z < -TownPlan.Half) continue;
                sources.Add(new NavMeshBuildSource
                {
                    shape = NavMeshBuildSourceShape.ModifierBox, area = 1,
                    size = new Vector3(TownPlan.RiverHalfWidth * 2 + 2, 2.6f, 8.2f),
                    transform = Matrix4x4.Translate(new Vector3(TownPlan.RiverX(z), TownPlan.WaterLevel(z) - 1.4f, z))
                });
            }
            var settings = NavMesh.GetSettingsByID(0);
            settings.agentRadius = 0.4f; settings.agentHeight = 2.2f; settings.agentSlope = 42; settings.agentClimb = 0.45f;
            settings.overrideVoxelSize = true; settings.voxelSize = 0.2f;
            navJob = NavMeshBuilder.UpdateNavMeshDataAsync(nav, settings, sources, bounds);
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

        public static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;
    }

    public static class Palette
    {
        public static readonly string[] Names = { "Plaster", "Slate", "Brick", "Timber", "Iron", "Bark", "Blossom", "Petal", "Window", "Lamplight", "Water", "CallBox", "Coat", "Chalk",
            "Boards", "Wallpaper", "Linen", "Wool", "Paper", "Ink", "Leather", "Brass", "Bakelite", "Skin", "Graphite", "Wax" };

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
                default: return new Color(0.85f, 0.84f, 0.80f);
            }
        }

        /// <summary>0 for cloth, 1 for a mirror.</summary>
        public static float Smooth(string name)
        {
            switch (name)
            {
                case "Water": return 0.94f;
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

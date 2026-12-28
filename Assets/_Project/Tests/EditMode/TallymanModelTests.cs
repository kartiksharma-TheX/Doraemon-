using System.Collections.Generic;
using System.Linq;
using Nightpost.Game;
using NUnit.Framework;
using UnityEngine;

namespace Nightpost.Tests
{
    /// <summary>What Unity made of Tools/models/tallyman.py: right way up, facing ahead, standing on the ground, and not sliding.</summary>
    public class TallymanModelTests
    {
        GameObject him;
        SkinnedMeshRenderer skin;
        Dictionary<string, AnimationClip> clips;

        [SetUp]
        public void Load()
        {
            him = Object.Instantiate(Resources.Load<GameObject>("Characters/Tallyman"));
            skin = him.GetComponentInChildren<SkinnedMeshRenderer>();
            var body = him.GetComponent<Animation>();
            Assert.IsNotNull(body, "no Animation came with the model");
            clips = body.Cast<AnimationState>().ToDictionary(s => s.name.Substring(s.name.LastIndexOf('|') + 1), s => s.clip);
        }

        [TearDown]
        public void Clear() => Object.DestroyImmediate(him);

        Vector3[] Shape(string clip, float part)
        {
            clips[clip].SampleAnimation(him, clips[clip].length * part);
            var mesh = new Mesh();
            skin.BakeMesh(mesh, true);
            var points = mesh.vertices.Select(v => skin.transform.TransformPoint(v)).ToArray();
            Object.DestroyImmediate(mesh);
            return points;
        }

        [Test]
        public void TheLoudCatchIsHeardTheMomentHeIsSeen()
        {
            var clip = Resources.Load<AudioClip>("Audio/sting_claim");
            clip.LoadAudioData();
            var wave = new float[clip.samples * clip.channels];
            Assert.IsTrue(clip.GetData(wave, 0), "the sound could not be read");
            int n = clip.frequency * clip.channels / 20; // 50 ms
            var level = Enumerable.Range(0, wave.Length / n).Select(i => Mathf.Sqrt(wave.Skip(i * n).Take(n).Sum(v => v * v) / n)).ToList();
            float late = level.FindIndex(v => v > level.Max() / 2) * 0.05f;
            Assert.Less(late, 0.1f, "he can be gone after 0.6 s"); // it once began with 0.7 s of near silence
        }

        [Test]
        public void EveryMovementStandsOnTheGroundAndFacesAhead()
        {
            CollectionAssert.AreEquivalent(new[] { "Stand", "Count", "Listen", "Walk", "Search", "Run", "Reach" }, clips.Keys);
            foreach (var m in skin.sharedMaterials) Assert.Contains(m.name, Palette.Names);
            Assert.LessOrEqual(skin.bones.Length, 60);
            int chalk = System.Array.FindIndex(skin.sharedMaterials, m => m.name == "Chalk");
            var strokes = skin.sharedMesh.GetIndices(chalk).Distinct().ToArray();
            foreach (string name in clips.Keys)
                foreach (float part in new[] { 0, 0.3f, 0.6f, 0.9f })
                {
                    var points = Shape(name, part);
                    bool leap = name == "Run" && part > 0.8f; // between two strides both feet are off the ground, by up to 8 cm in Blender too
                    Assert.That(points.Min(p => p.y), Is.InRange(leap ? 0.02f : -0.05f, leap ? 0.12f : 0.05f), name + " at " + part + ": lowest point");
                    Assert.That(points.Max(p => p.y), Is.InRange(1.6f, 2.6f), name + " at " + part + ": height");
                    if (name != "Reach") Assert.Greater(strokes.Average(i => points[i].z), 0.05f, name + " at " + part + ": the slate is not in front");
                }
        }

        [Test]
        public void APlantedFootMovesExactlyAsFastAsHeDoes()
        {
            foreach (var (name, speed) in new[] { ("Walk", Tallyman.WalkClip), ("Search", Tallyman.SearchClip), ("Run", Tallyman.RunClip) })
            {
                var foot = System.Array.Find(skin.bones, b => b.name == "FootL");
                float from = 0.12f, to = 0.18f; // flat on the ground in all three
                Shape(name, from); float a = foot.position.z;
                Shape(name, to); float b = foot.position.z;
                Assert.AreEqual(speed, (a - b) / ((to - from) * clips[name].length), speed * 0.12f, name);
            }
        }
    }
}

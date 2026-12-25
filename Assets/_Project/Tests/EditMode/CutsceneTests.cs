#if UNITY_5_3_OR_NEWER // needs the engine, so Tools/OfflineCheck leaves it out
using System.Linq;
using Nightpost.Core;
using Nightpost.Game;
using NUnit.Framework;
using UnityEngine;

namespace Nightpost.Tests
{
    [TestFixture("cs00")]
    [TestFixture("cs01")]
    public class CutsceneTests
    {
        readonly string id;
        public CutsceneTests(string id) => this.id = id;

        CutPlan Plan => Cutscene.Read(id);
        GameObject Set => Resources.Load<GameObject>("Cutscenes/" + Plan.model);

        [Test]
        public void ThePlanHasNoGapsAndStartsAndEndsOnBlack()
        {
            // The Bible has every cutscene skipped after first viewing. The opening's scenes are let through at any time by the data table; any other scene is not.
            var tables = Tables.Read();
            bool opening = System.Array.IndexOf(tables.OpeningScenes, id) >= 0;
            bool anytime = opening && tables.OpeningSkippableAnytime;
            Assert.IsEmpty(Plan.Problems(anytime));
            Assert.AreEqual(anytime, Plan.skipAnytime, "the opening's own scenes may be skipped at any time, and only if the data table says so");
            Assert.AreEqual(Plan.skipAnytime, Plan.SkippableAnytime);
            Assert.AreEqual(Plan.skipAnytime, Plan.SkippableFromTheStart, "the way out is open from the start of every scene that may be skipped at any time");
            Assert.GreaterOrEqual(Plan.SkipAfter, 1f, "the way out opens once the first picture is up");
            Assert.Less(Plan.SkipAfter, Plan.seconds - 5f, "and long before the end");
            Assert.IsTrue(Plan.MaySkipAt(Plan.SkipAfter) && !Plan.MaySkipAt(Plan.SkipAfter - 0.1f), "and it opens at the moment it names, not before");
            Assert.IsFalse(Plan.MaySkipAt(0f) || Plan.MaySkipAt(Plan.seconds), "never while the picture is black");
            // A scene watched part of before is begun where something was never heard out, and from there its way out is open at once.
            float half = Plan.seconds / 2f;
            float begun = Plan.StartFor(half);
            Assert.Greater(begun, half - 0.001f, "a scene begun half way begins at the next thing that starts, or at its start");
            Assert.Less(begun, Plan.seconds - 5f, "and not at its very end");
            Assert.IsTrue(Plan.MaySkipAt(begun + 0.5f), "a scene that is only begun can be skipped at once");
            var watch = new CutPlan.SkipWatch();
            watch.Begin();
            Assert.IsFalse(watch.Feed(Plan, begun, true, true, false), "a scene that is only begun is not skipped by the press that began it");
            Assert.IsTrue(watch.Feed(Plan, begun + 0.2f, true, false, false) == false && watch.Feed(Plan, begun + 0.3f, true, true, false), "but by a fresh press, a moment later");
        }

        [Test]
        public void ItPlaysWhenANewGameStarts() => Assert.Contains(id, StoryCatalogue.OpeningScenes);

        [Test]
        public void EverySoundAndLineExists()
        {
            foreach (var s in Plan.sounds) Assert.IsNotNull(Resources.Load<AudioClip>("Audio/" + s.clip), s.clip);
            foreach (var c in Plan.captions) Assert.IsNotEmpty(GameData.Line(c.line), c.line);
            foreach (string key in new[] { "cut_skip_key", "cut_skip_tap", "cut_skip_look_touch", "cut_seen_skip" }) Assert.IsNotEmpty(GameData.Line(key), key);
        }

        [Test]
        public void TheModelCameInTheRightWayRoundAndTheRightSize()
        {
            // Where Tools/models/room.py and car.py put these, in this game's axes. A wrong axis or scale setting shows up here.
            bool room = id == "cs00";
            if (room)
            {
                Near(new Vector3(2.03f, 1.32f, 0.64f), "Receiver");
                Near(new Vector3(-0.62f, 1.55f, 1.18f), "Head");
                Near(new Vector3(0.18f, 0.76f, 1.16f), "Letters");
            }
            else
            {
                Near(new Vector3(1.03f, 1.32f, 1.88f), "Receiver");
                Near(new Vector3(0, 1.96f, 2.52f), "Blind");
            }
            var size = Set.transform.Find("Shell").GetComponent<MeshFilter>().sharedMesh.bounds.size;
            var want = room ? new Vector3(4.6f, 2.89f, 4.0f) : new Vector3(2.4f, 2.6f, 5.3f);
            for (int i = 0; i < 3; i++) Assert.AreEqual(want[i], size[i], 0.05f);
        }

        void Near(Vector3 want, string part)
        {
            var t = Set.transform.Find(part);
            Assert.IsNotNull(t, part);
            Assert.Less(Vector3.Distance(want, t.localPosition), 0.02f, part + " is at " + t.localPosition.ToString("0.00"));
            Assert.Less(Quaternion.Angle(Quaternion.identity, t.localRotation), 0.5f, part + " is turned");
            Assert.Less(Vector3.Distance(Vector3.one, t.localScale), 0.01f, part + " is scaled");
        }

        [Test]
        public void EveryMovingPartIsThereAndEveryPaintIsKnown()
        {
            foreach (var m in Plan.moves) Assert.IsNotNull(Set.transform.Find(m.node), m.node);
            foreach (string paint in Set.GetComponentsInChildren<MeshRenderer>().SelectMany(r => r.sharedMaterials).Select(m => m.name).Distinct())
                Assert.Contains(paint, Palette.Names);
        }

        [Test]
        public void EveryFigureHasBothOfItsMovements()
        {
            foreach (var f in Plan.figures ?? new CutFigure[0])
            {
                var body = Resources.Load<GameObject>("Characters/" + f.model);
                Assert.IsNotNull(body, f.model);
                var clips = body.GetComponent<Animation>().Cast<AnimationState>().Select(s => s.name.Substring(s.name.LastIndexOf('|') + 1)).ToArray();
                Assert.Contains(f.clip, clips); Assert.Contains(f.turnClip, clips);
            }
        }

        [Test]
        public void EveryCameraStaysInside()
        {
            var half = id == "cs00" ? new Vector3(2.05f, 2.4f, 1.75f) : new Vector3(1.05f, 2.2f, 2.5f);
            foreach (var s in Plan.shots)
                foreach (var p in new[] { s.from, s.to })
                    Assert.IsTrue(Mathf.Abs(p[0]) < half.x && p[1] > 0.05f && p[1] < half.y && Mathf.Abs(p[2]) < half.z, "shot " + s.shot);
        }

        [Test]
        public void ThePlayerIsNeverLeftWithNothingToDoForTwoMinutes()
        {
            float spent = 0;
            foreach (string scene in StoryCatalogue.OpeningScenes)
                Assert.Less(Cutscene.Read(scene).LongestWithoutControl(spent, out spent), 120f, scene);
        }
    }
}
#endif

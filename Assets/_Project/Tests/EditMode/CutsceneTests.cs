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
        public void ThePlanHasNoGapsAndStartsAndEndsOnBlack() => Assert.IsEmpty(Plan.Problems());

        [Test]
        public void ItPlaysWhenANewGameStarts() => Assert.Contains(id, GameRoot.OpeningScenes);

        [Test]
        public void EverySoundAndLineExists()
        {
            foreach (var s in Plan.sounds) Assert.IsNotNull(Resources.Load<AudioClip>("Audio/" + s.clip), s.clip);
            foreach (var c in Plan.captions) Assert.IsNotEmpty(GameData.Line(c.line), c.line);
            Assert.IsNotEmpty(GameData.Line("cut_skip"));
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
            foreach (string scene in GameRoot.OpeningScenes)
                Assert.Less(Cutscene.Read(scene).LongestWithoutControl(spent, out spent), 120f, scene);
        }
    }
}
#endif

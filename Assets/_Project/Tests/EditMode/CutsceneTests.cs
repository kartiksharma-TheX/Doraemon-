#if UNITY_5_3_OR_NEWER // needs the engine, so Tools/OfflineCheck leaves it out
using System.Linq;
using Nightpost.Core;
using Nightpost.Game;
using NUnit.Framework;
using UnityEngine;

namespace Nightpost.Tests
{
    public class CutsceneTests
    {
        static CutPlan Plan => Cutscene.Read("cs00");
        static GameObject Set => Resources.Load<GameObject>("Cutscenes/CS00_Room");

        [Test]
        public void ThePlanHasNoGapsAndStartsAndEndsOnBlack() => Assert.IsEmpty(Plan.Problems());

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
            // Where Tools/models/room.py put these, in this game's axes. A wrong axis or scale setting shows up here.
            Near(new Vector3(2.03f, 1.32f, 0.64f), "Receiver");
            Near(new Vector3(-0.62f, 1.55f, 1.18f), "Head");
            Near(new Vector3(0.18f, 0.76f, 1.16f), "Letters");
            var size = Set.transform.Find("Shell").GetComponent<MeshFilter>().sharedMesh.bounds.size;
            Assert.AreEqual(4.6f, size.x, 0.05f); Assert.AreEqual(2.89f, size.y, 0.05f); Assert.AreEqual(4.0f, size.z, 0.05f);
        }

        static void Near(Vector3 want, string part)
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
        public void EveryCameraStaysInsideTheRoom()
        {
            foreach (var s in Plan.shots)
                foreach (var p in new[] { s.from, s.to })
                    Assert.IsTrue(Mathf.Abs(p[0]) < 2.05f && p[1] > 0.05f && p[1] < 2.4f && Mathf.Abs(p[2]) < 1.75f, "shot " + s.shot);
        }
    }
}
#endif

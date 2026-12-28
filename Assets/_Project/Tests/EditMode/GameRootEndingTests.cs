using Nightpost.Core;
using Nightpost.Game;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace Nightpost.Tests
{
    public class GameRootEndingTests
    {
        const string BlockedAutomaticEnding = "NIGHTPOST ENDING Automatic ending blocked: finale is incomplete.";

        GameObject host;
        GameRoot root;

        [SetUp]
        public void SetUp()
        {
            host = new GameObject("D-06 ending guard");
            root = host.AddComponent<GameRoot>();
            typeof(GameRoot).GetProperty(nameof(GameRoot.Story)).GetSetMethod(true)
                .Invoke(root, new object[] { new StoryState() });
        }

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(host);

        [Test]
        public void AutomaticEndingWithoutFinaleOnlyWarns()
        {
            LogAssert.Expect(BlockedAutomaticEnding);
            root.End(false, true);
            Assert.AreEqual(GameMode.Loading, root.Mode, "the automatic ending must not change the mode");
            LogAssert.NoUnexpectedReceived();
        }
    }
}

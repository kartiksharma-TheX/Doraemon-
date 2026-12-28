using System;
using System.Collections.Generic;
using System.Linq;
using Nightpost.Core;
using NUnit.Framework;

namespace Nightpost.Tests
{
    public class TallymanTests
    {
        const float Step = 0.05f;

        static TallySenses Seen(float d) => new TallySenses { Distance = d, SeesPlayer = true, Light = 1, Nerve = 100 };
        static TallySenses Away(float d) => new TallySenses { Distance = d, Nerve = 100 };

        static TallymanBrain Awake() { var b = new TallymanBrain(); b.Wake(); return b; }

        /// <summary>Ticks until he is in this state and returns how long it took, or -1.</summary>
        static float Until(TallymanBrain b, TallyState want, TallySenses n, int chapter = 3, float limit = 120)
        {
            for (float t = 0; t < limit; t += Step) if (b.Tick(Step, n, chapter, 0) == want) return t;
            return -1;
        }

        static TallymanBrain Chasing(int chapter = 3)
        {
            var b = Awake();
            Assert.GreaterOrEqual(Until(b, TallyState.Chase, Seen(8), chapter), 0, "never chased");
            return b;
        }

        [Test]
        public void HeIsOnlyASoundUntilTheStoryWakesHim()
        {
            var b = new TallymanBrain();
            Assert.AreEqual(-1, Until(b, TallyState.Wander, Seen(3)));
            Assert.AreEqual(TallyState.Dormant, b.State);
            b.Wake();
            Assert.AreEqual(TallyState.Wander, b.State);
        }

        [Test]
        public void HeGoesThroughEveryStateInOrder()
        {
            var b = new TallymanBrain();
            var path = new List<TallyState> { b.State };
            void Until2(TallyState want, TallySenses n) { Assert.GreaterOrEqual(Until(b, want, n), 0, "stuck in " + b.State + " before " + want); path.Add(want); }
            b.Wake(); path.Add(b.State);
            Until2(TallyState.Stalk, Away(30));
            var noisy = Away(10); noisy.Noise = 14;
            Until2(TallyState.Listen, noisy);
            Until2(TallyState.Hunt, noisy);
            Until2(TallyState.Listen, Seen(8));
            Until2(TallyState.Chase, Seen(8));
            Until2(TallyState.Jumpscare, Seen(1));
            b.Release(); path.Add(b.State);
            Until2(TallyState.Reset, Away(80));
            Until2(TallyState.Wander, Away(80));
            Assert.AreEqual("Dormant Wander Stalk Listen Hunt Listen Chase Jumpscare Vanish Reset Wander", string.Join(" ", path));
        }

        [Test]
        public void HeAlwaysWarnsBeforeHeChases()
        {
            foreach (int chapter in new[] { 1, 6 })
            {
                var b = Awake();
                float t = 0, warned = -1;
                b.Warned += () => warned = t;
                while (t < 60 && b.State != TallyState.Chase) { t += Step; b.Tick(Step, Seen(5), chapter, 3600); }
                Assert.AreEqual(TallyState.Chase, b.State);
                Assert.GreaterOrEqual(t - warned, TallymanBrain.WarnSeconds - 0.001f);
            }
        }

        [Test]
        public void SixSecondsOutOfSightEndAChaseAndBuyARest()
        {
            var b = Chasing();
            Until(b, TallyState.Hunt, Away(9), 3, 6.2f);
            Assert.AreEqual(TallyState.Hunt, b.State);
            float again = Until(b, TallyState.Chase, Seen(9));
            Assert.GreaterOrEqual(again, TallymanBrain.EscapeRest - 0.1f, "an escape has to be worth something");
        }

        [Test]
        public void AHiddenPlayerIsNeverCaught()
        {
            var b = Chasing();
            var hidden = Seen(1); hidden.Hidden = true;
            for (float t = 0; t < 60; t += Step) Assert.AreNotEqual(TallyState.Jumpscare, b.Tick(Step, hidden, 3, 0));
        }

        [Test]
        public void ATruceStopsEverything()
        {
            foreach (var from in new[] { TallyState.Stalk, TallyState.Listen, TallyState.Chase })
            {
                var b = Awake();
                Assert.GreaterOrEqual(Until(b, from, from == TallyState.Stalk ? Away(30) : Seen(8)), 0);
                var talk = Seen(1); talk.Truce = true; talk.Nerve = 0;
                for (float t = 0; t < 30; t += Step) Assert.AreEqual(TallyState.Wander, b.Tick(Step, talk, 6, 3600), "from " + from);
            }
        }

        [Test]
        public void AGlanceIsFreeButStaringWhileHeStalksCostsNerveAndSendsHimAway()
        {
            var b = Awake();
            Until(b, TallyState.Stalk, Away(30));
            var stare = Away(12); stare.PlayerWatchesHim = true;
            for (float t = 0; t < 2.9f; t += Step) { b.Tick(Step, stare, 1, 0); Assert.LessOrEqual(b.NerveDrainPerSecond, 2); }
            Assert.AreEqual(TallyState.Stalk, b.State);
            b.Tick(0.2f, stare, 1, 0);
            Assert.AreEqual(20, b.NerveDrainPerSecond);
            Assert.GreaterOrEqual(Until(b, TallyState.Vanish, stare, 1, 1), 0);
        }

        [Test]
        public void HeCannotSeeWhileHeStalksBecauseHeLooksAway()
        {
            var b = Awake();
            Until(b, TallyState.Stalk, Away(30));
            for (float t = 0; t < 10; t += Step) Assert.AreEqual(TallyState.Stalk, b.Tick(Step, Seen(10), 6, 3600));
            Assert.AreEqual(0, b.Suspicion);
        }

        [Test]
        public void DarknessCrouchingAndDistanceSlowHimDown()
        {
            float Notice(TallySenses n) => Until(Awake(), TallyState.Listen, n, 2);
            float lit = Notice(Seen(8));
            var dark = Seen(8); dark.Light = 0.2f;
            var low = dark; low.Crouched = true;
            Assert.Less(lit, Notice(dark));
            Assert.Less(Notice(dark), Notice(low));
            Assert.Less(lit, Notice(Seen(15)));
            Assert.AreEqual(-1, Notice(new TallySenses { Distance = 20, SeesPlayer = true, Light = 0.2f, Nerve = 100 }), "18 m is as far as he sees in the dark");
            Assert.Greater(Notice(new TallySenses { Distance = 20, SeesPlayer = true, Light = 1, EasySeen = true, Nerve = 100 }), 0, "a lamp or a run is seen to 25 m");
        }

        [Test]
        public void LosingAllNerveBringsHimButStillWithAWarning()
        {
            var b = Awake();
            float t = 0, warned = -1; int caught = 0;
            b.Warned += () => warned = t; b.Caught += () => caught++;
            Until(b, TallyState.Stalk, Away(60)); t = 0;
            var broken = Away(60); broken.Nerve = 0;
            while (caught == 0 && t < 30) { t += Step; b.Tick(Step, broken, 3, 0); }
            Assert.AreEqual(1, caught);
            Assert.GreaterOrEqual(t - warned, TallymanBrain.WarnSeconds - 0.001f);

            b = Awake(); caught = 0; b.Caught += () => caught++;
            Until(b, TallyState.Listen, broken);
            for (t = 0; t < 1; t += Step) b.Tick(Step, broken, 3, 0);
            broken.Nerve = 5; // a street lamp steadied the player in time
            for (t = 0; t < 10; t += Step) b.Tick(Step, broken, 3, 0);
            Assert.AreEqual(0, caught);
        }

        [Test]
        public void AFreshRunnerCanAlwaysReachTheNextCorner()
        {
            // From 8 m, the nearest he can start: a two second burst, then a run until out of breath. Streets have a corner at least every 45 m.
            for (int chapter = 1; chapter <= 6; chapter++)
            {
                var b = Chasing(chapter);
                float runner = 8, him = 0, breath = 100;
                for (float t = 0; runner < 8 + 45; t += Step)
                {
                    float speed = Gait.Speed(true, false, false, t, breath <= 0);
                    runner += speed * Step; him += b.Speed(chapter) * Step; breath -= Gait.RunTire * Step;
                    Assert.Greater(runner - him, TallymanBrain.ClaimRange, "caught in chapter " + chapter + " after " + t + " s");
                }
                Assert.Greater(b.Speed(chapter), Gait.Walk + 1, "he must gain on a walker");
            }
        }

        // A chase along an open road to a low wall. The player loses a share of the way in bends, which he cuts. He sees the player all the way, runs as he does in the game, and looks for them where he last saw them.
        static bool GetsAway(float gap, float metres, float bends, int chapter, float step, DifficultyTier? tier = null, int eaten = 0)
        {
            var b = Chasing(chapter);
            float me = 0, his = -gap, hisSpeed = 0, breath = 100, lastKnown = 0; bool seenHiding = false, wasHidden = false;
            for (float t = 0; t < 40; t += step)
            {
                bool there = me >= metres - 0.7f;
                if (!there) { breath -= Gait.RunTire * step; me = Math.Min(metres, me + Gait.Speed(true, false, true, t, breath <= 0) * (1 - bends) * step); }
                float speed = tier.HasValue ? b.Speed(chapter, tier.Value, eaten) : b.Speed(chapter);
                hisSpeed = Math.Min(speed, hisSpeed + 14 * step);
                his = Math.Min(lastKnown, his + hisSpeed * step);
                if (there && !wasHidden) seenHiding = me - his < TallymanBrain.SeesHidingWithin;
                wasHidden = there;
                bool hidden = there && !seenHiding;
                if (!hidden) lastKnown = me;
                var senses = new TallySenses { Distance = me - his, SeesPlayer = true, EasySeen = !there, Noise = there ? 0 : 10, Light = 0.2f, Nerve = 100, Crouched = there, Hidden = hidden };
                if (tier.HasValue) b.Tick(step, senses, chapter, 0, tier.Value);
                else b.Tick(step, senses, chapter, 0);
                if (b.State == TallyState.Jumpscare) return false;
                if (b.State == TallyState.Hunt) return true;
            }
            return false;
        }

        [Test]
        public void SeenFromFarEnoughOffTheOpenRoadCanBeSurvived()
        {
            foreach (float step in new[] { 1 / 60f, 1 / 30f, 1 / 3f })
            {
                if (step < 0.1f) Assert.IsTrue(GetsAway(6.8f, 46, 0, 1, step), "a clean run is enough, even from near"); // at the build machine's three pictures a second it is not
                Assert.IsFalse(GetsAway(6.8f, 46, 0.1f, 1, step), "too near for a way with bends: he watches the player duck"); // the launch check of 24 December
                for (int chapter = 1; chapter <= (step < 0.1f ? 6 : 1); chapter++) Assert.IsTrue(GetsAway(14, 46, chapter < 4 ? 0.1f : 0.05f, chapter, step), "chapter " + chapter + ", step " + step);
            }
        }

        [Test]
        public void HardcoreChaseKeepsTheEscapeFloor()
        {
            // Drive 23's fairness route is at most 25 m. The old 46 m straight-line
            // diagnostic was not such a route; this is a real cover route with bends.
            const float startGap = 16, escapeMetres = 20, bends = 0.05f;
            Assert.LessOrEqual(escapeMetres, Gait.MaxEscapeRouteMetres);
            Assert.IsTrue(Gait.IsFairEscapeRoute(escapeMetres, TallymanBrain.SeesHidingWithin + 1));
            Assert.IsFalse(Gait.IsFairEscapeRoute(Gait.MaxEscapeRouteMetres + 1, TallymanBrain.SeesHidingWithin + 1));
            Assert.IsFalse(Gait.IsFairEscapeRoute(escapeMetres, TallymanBrain.SeesHidingWithin));
            // Use the same overloads as Tallyman.Update/Walk on every tier, including
            // the maximum permanent yume-mochi speed cost.
            foreach (DifficultyTier tier in new[] { DifficultyTier.NOWHERE, DifficultyTier.HARD, DifficultyTier.STORY })
                for (int chapter = 1; chapter <= 6; chapter++)
                    foreach (int eaten in new[] { 0, 8 })
                        Assert.IsTrue(GetsAway(startGap, escapeMetres, bends, chapter, 1 / 60f, tier, eaten),
                            tier + " chapter " + chapter + ", eaten " + eaten + " must leave a real route");
        }

        // Runs a way with corners at the build machine's three pictures a second, and has him run straight at the player. Returns how far off he is on arrival.
        static float Arrives((float X, float Z)[] way, float hisX, float hisZ, float hisSpeed, float step)
        {
            float x = way[0].X, z = way[0].Z, t = 0; int next = 1;
            while (next < way.Length)
            {
                float dx = way[next].X - x, dz = way[next].Z - z, far = (float)Math.Sqrt(dx * dx + dz * dz), go = Math.Min(far, Gait.Speed(true, false, true, t, false) * step);
                if (far < 0.7f) { next++; continue; }
                x += dx / far * go; z += dz / far * go; t += step;
                dx = x - hisX; dz = z - hisZ; far = (float)Math.Sqrt(dx * dx + dz * dz);
                if (far <= TallymanBrain.ClaimRange) return 0;
                hisX += dx / far * hisSpeed * step; hisZ += dz / far * hisSpeed * step;
            }
            return (float)Math.Sqrt((x - hisX) * (x - hisX) + (z - hisZ) * (z - hisZ));
        }

        [Test]
        public void AWallWithEnoughLeadIsAlwaysReachedUnseen()
        {
            var rng = new Random(1961);
            float speed = Chasing(1).Speed(1); int good = 0, poor = 0;
            for (int i = 0; i < 20000; i++)
            {
                var way = new (float X, float Z)[2 + rng.Next(3)];
                double turn = (rng.NextDouble() - 0.5) * Math.PI; float metres = 0; // the first leg leads away from him, up to a right angle
                for (int k = 1; k < way.Length; k++)
                {
                    float leg = 14 + (float)rng.NextDouble() * 14; metres += leg;
                    way[k] = (way[k - 1].X + (float)Math.Sin(turn) * leg, way[k - 1].Z + (float)Math.Cos(turn) * leg);
                    turn += (rng.NextDouble() - 0.5) * Math.PI;
                }
                if (metres > 50) continue;
                float gap = 12 + (float)rng.NextDouble() * 4; var end = way[way.Length - 1];
                float hisWay = (float)Math.Sqrt(end.X * end.X + (end.Z + gap) * (end.Z + gap));
                bool enough = Gait.LeadOnArrival(metres, hisWay, speed) > TallymanBrain.SeesHidingWithin;
                foreach (float step in new[] { 1 / 60f, 1 / 3f })
                {
                    float left = Arrives(way, 0, -gap, speed, step);
                    if (left <= TallymanBrain.SeesHidingWithin) poor++;
                    if (enough) { good++; Assert.Greater(left, TallymanBrain.SeesHidingWithin, metres + " m to run, " + gap + " m ahead, he comes " + hisWay + " m"); }
                }
            }
            Assert.Greater(good, 2000, "it must not turn down every wall");
            Assert.Greater(poor, 2000, "and there must be bad ones to turn down");
        }

        [Test]
        public void HeGetsWorseEveryChapter()
        {
            for (int c = 2; c <= 6; c++)
            {
                Assert.Greater(TallymanBrain.Pressure(c, 0), TallymanBrain.Pressure(c - 1, 0));
                Assert.Greater(Chasing(c).Speed(c), Chasing(c - 1).Speed(c - 1));
            }
            Assert.Greater(TallymanBrain.Pressure(2, 3000), TallymanBrain.Pressure(2, 0));
            Assert.LessOrEqual(TallymanBrain.Pressure(6, 99999), 1);
        }

        [Test]
        public void ThereIsAlwaysSomewhereForHimToWalk()
        {
            var rng = new Random(4);
            foreach (var d in TownPlan.Districts)
            {
                TownPlan.Stop(d, out float x, out float z);
                foreach (float near in new[] { Patrol.Near, Patrol.Far })
                    for (int i = 0; i < 40; i++)
                    {
                        Assert.IsTrue(Patrol.Next(x, z, x + 40, z, near, near + 60, rng.Next, out float px, out float pz), d.Id);
                        Assert.GreaterOrEqual(Math.Sqrt((px - x) * (px - x) + (pz - z) * (pz - z)), near - 0.01, d.Id);
                    }
            }
        }

        /// <summary>
        /// Forty hours with a player who does things at random, on open ground, so far worse than real play.
        /// Whatever happens, the promises to the player have to hold.
        /// </summary>
        [Test]
        public void NoAmountOfBadPlayBreaksTheFairnessRules()
        {
            var rng = new Random(11);
            var seen = new HashSet<TallyState>();
            int loudInAll = 0, catches = 0;
            for (int game = 0; game < 20; game++)
            {
                var b = Awake();
                var scares = new ScareBudget();
                double now = 0, warned = -99, caught = -99, lastLoud = -9999, truceEnd = 0;
                var loud = new int[3];
                bool placed = false, wasTruce = false;
                float px = 0, pz = 0, hx = 0, hz = 0, nerve = 100, turn = 0;
                int doing = 0, chapter = 1;
                var last = b.State;
                b.Warned += () => warned = now;
                b.Caught += () =>
                {
                    catches++;
                    Assert.IsFalse(wasTruce, "caught in a truce");
                    Assert.GreaterOrEqual(now - warned, TallymanBrain.WarnSeconds - 0.001, "no warning");
                    Assert.GreaterOrEqual(now - caught, TallymanBrain.CatchRest - 0.001, "caught again too soon");
                    caught = now;
                    int part = chapter <= 3 ? 1 : 2;
                    if (!scares.MayStartle(part, now)) return;
                    Assert.GreaterOrEqual(now - lastLoud, 600 - 0.001);
                    lastLoud = now; loud[part]++; loudInAll++;
                };
                for (; now < 7200; now += Step)
                {
                    chapter = 1 + (int)(now / 1200.001);
                    if (rng.NextDouble() < Step / 6) { doing = rng.Next(6); turn = (float)(rng.NextDouble() * 6.28); }
                    if (rng.NextDouble() < Step / 90) truceEnd = now + 8;
                    wasTruce = now < truceEnd;
                    float speed = doing == 0 ? 0 : doing == 1 ? Gait.Crouch : doing == 2 ? Gait.Run : Gait.Walk;
                    px += (float)Math.Cos(turn) * speed * Step; pz += (float)Math.Sin(turn) * speed * Step;
                    float d = placed ? (float)Math.Sqrt((px - hx) * (px - hx) + (pz - hz) * (pz - hz)) : 999;
                    var state = b.Tick(Step, new TallySenses
                    {
                        Distance = d, SeesPlayer = d < 40 && doing != 1, EasySeen = doing == 2, Light = doing == 3 ? 1 : 0.2f, Crouched = doing == 1,
                        Hidden = doing == 1 && rng.NextDouble() < 0.9, Noise = doing == 2 ? 14 : doing == 0 ? 0 : 6, PlayerWatchesHim = d < 40 && doing == 4,
                        Nerve = nerve, Truce = wasTruce
                    }, chapter, now % 3600);
                    seen.Add(state);
                    nerve = Math.Max(0, Math.Min(100, nerve - b.NerveDrainPerSecond * Step + (doing == 5 ? 2.5f : -0.12f) * Step));
                    if (state == TallyState.Chase && last != TallyState.Chase) Assert.GreaterOrEqual(now - warned, TallymanBrain.WarnSeconds - 0.001);
                    if (state == TallyState.Jumpscare) { b.Release(); nerve = Math.Max(nerve, 40); }
                    if (b.Gone) placed = false;
                    else if (!placed)
                    {
                        float a = (float)(rng.NextDouble() * 6.28), r = b.AppearFrom;
                        Assert.GreaterOrEqual(r, 8, "never within 8 m");
                        hx = px + (float)Math.Cos(a) * r; hz = pz + (float)Math.Sin(a) * r; placed = true;
                    }
                    else if (d > TallymanBrain.StalkDistance || state != TallyState.Stalk) { float k = Math.Min(1, b.Speed(chapter) * Step / Math.Max(0.01f, d)); hx += (px - hx) * k; hz += (pz - hz) * k; }
                    last = state;
                }
                Assert.LessOrEqual(loud[1], ScareBudget.PerPart); Assert.LessOrEqual(loud[2], ScareBudget.PerPart);
            }
            Assert.AreEqual(8, seen.Count, "states reached: " + string.Join(" ", seen)); // all but Dormant
            Assert.Greater(catches, loudInAll, "some catches have to be quiet");
            Assert.Greater(loudInAll, 20);
        }
    }

    public class CatchTests
    {
        [Test]
        public void ASecondCatchWithinTenMinutesIsQuiet()
        {
            // Being caught used to play the loudest sound in the game every time, without asking the budget.
            var b = new ScareBudget();
            Assert.IsTrue(b.MayStartle(1, 300));
            Assert.IsFalse(b.MayStartle(1, 899));
            Assert.IsTrue(b.MayStartle(1, 900));
            Assert.AreEqual(2, b.Used.Count(), "each one is a different scare");
        }

        [Test]
        public void LoadingAnOlderSaveDoesNotBringTheNextScareForward()
        {
            // Scare at 1000 s. Two minutes later the player loads a save made at 900 s, before it.
            var b = new ScareBudget();
            Assert.IsTrue(b.MayStartle(1, 1000));
            var loaded = new ScareBudget();
            loaded.Restore(new string[0], 0, 0, 0);
            loaded.KeepGap(b, 1120, 900);
            Assert.IsFalse(loaded.MayStartle(1, 900 + 479));
            Assert.IsTrue(loaded.MayStartle(1, 900 + 480));

            var fresh = new ScareBudget();
            fresh.KeepGap(new ScareBudget(), 500, 0); // nothing has happened yet, so nothing is held back
            Assert.IsTrue(fresh.MayStartle(1, 0));
        }

        [Test]
        public void ANewGameDoesNotBringTheNextScareForward()
        {
            var b = new ScareBudget();
            Assert.IsTrue(b.MayStartle(1, 1000));
            var next = new ScareBudget(b, 1120); // two minutes after the scare, the player starts again
            Assert.AreEqual(0, next.Used.Count(), "a new game may use every scare again");
            Assert.IsFalse(next.MayStartle(1, 479));
            Assert.IsTrue(next.MayStartle(1, 480));
            Assert.IsTrue(new ScareBudget(null, 0).MayStartle(1, 0), "the first game");
        }

        [Test]
        public void EveryStartleHasItsOwnStaging()
        {
            var ways = Enumerable.Range(0, ScareBudget.PerPart * 2).Select(Staging.Of).ToArray();
            Assert.AreEqual(ways.Length, ways.Select(w => w.Name).Distinct().Count());
            Assert.AreEqual(ways.Length, ways.Select(w => (w.From, w.Height, w.Lean, w.Near)).Distinct().Count());
            foreach (var w in ways) { Assert.That(w.Near, Is.InRange(0.45f, 1.1f), w.Name); Assert.That(w.Seconds, Is.InRange(0.5f, 1.4f), w.Name); }
        }
    }
}

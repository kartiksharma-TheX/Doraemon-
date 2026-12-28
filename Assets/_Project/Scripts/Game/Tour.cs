using System;
using System.Collections;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.AI;

namespace Nightpost.Game
{
    /// <summary>
    /// A fixed walk through the opening and the sky for Tools/launch-check, started with "-tour" on PC or the "tour" extra on Android.
    /// It logs each stop and then holds still, so the script can take a picture of every sky without playing for two hours.
    /// </summary>
    public sealed class Tour : MonoBehaviour
    {
        const float Hold = 16;

        GameRoot game;

        public static bool Wanted
        {
            get
            {
#if UNITY_ANDROID && !UNITY_EDITOR
                using (var player = new AndroidJavaClass("com.unity3d.player.UnityPlayer"))
                using (var activity = player.GetStatic<AndroidJavaObject>("currentActivity"))
                using (var intent = activity.Call<AndroidJavaObject>("getIntent"))
                    return intent.Call<bool>("hasExtra", "tour");
#else
                return Array.IndexOf(Environment.GetCommandLineArgs(), "-tour") >= 0;
#endif
            }
        }

        public void Run(GameRoot root) { game = root; game.Touring = true; StartCoroutine(Walk()); }

        IEnumerator Walk()
        {
            yield return game.Rehearse(Stop);
            var home = game.World.StopAt("D01");
            foreach (SkyPhase phase in Enum.GetValues(typeof(SkyPhase)))
            {
                yield return game.Visit(home, 60, phase);
                yield return Stop("sky-" + phase + "-street");
                game.Player.Place(home, NightSky.MoonYaw); game.Player.Tilt(-28);
                yield return Stop("sky-" + phase + "-moon");
                game.Player.Place(home, NightSky.GlowYaw); game.Player.Tilt(-8);
                yield return Stop("sky-" + phase + "-glow");
            }
            // The town: what stands in four districts, then one house from the street.
            var phases = new[] { SkyPhase.RoseDusk, SkyPhase.RoseDusk, SkyPhase.DeepBlue, SkyPhase.RedWater };
            var places = new[] { "D00", "D01", "D02", "D09" };
            for (int i = 0; i < places.Length; i++)
            {
                var d = TownPlan.Get(places[i]);
                var stand = game.World.StopAt(places[i]);
                var mark = TownPlan.Blocks(d)[0];
                yield return game.Visit(stand, Mathf.Atan2(mark.X - stand.x, mark.Z - stand.z) * Mathf.Rad2Deg, phases[i]);
                game.Player.Tilt(-7);
                yield return Stop("town-" + places[i]);
            }
            game.World.HouseView("D02", out var at, out float yaw);
            yield return game.Visit(at, yaw, SkyPhase.RoseDusk);
            game.Player.Tilt(-7);
            yield return Stop("town-house");
            foreach (string district in new[] { "D02", "D00" })
            {
                game.World.LampView(district, out at, out yaw);
                yield return game.Visit(at, yaw, SkyPhase.DeepBlue);
                game.Player.Tilt(5);
                yield return Stop("town-lamp-" + district);
            }
            yield return Him();
            Debug.Log("NIGHTPOST TOUR END");
        }

        // The Tallyman: how he looks standing, running and catching, and then a real hunt with the real rules.
        IEnumerator Him()
        {
            var him = game.Tallyman;
            game.World.LampView("D02", out var at, out float yaw);
            yield return game.Visit(at, yaw, SkyPhase.DeepBlue);
            var ahead = Quaternion.Euler(0, yaw, 0) * Vector3.forward;
            Vector3 Ground(float metres) { var p = at + ahead * metres; p.y = game.World.Surface(p.x, p.z); return p; }
            him.Pose("Stand", 0, Ground(3.4f), yaw + 165);
            yield return Stop("him-stands");
            him.Pose("Run", 0.2f, Ground(4), yaw + 195);
            yield return Stop("him-runs");
            him.Release();
            foreach (int way in new[] { 0, 8 })
            {
                him.Hold(way);
                yield return Stop("him-catches-" + way);
                him.Release();
            }
            yield return game.Visit(game.World.StopAt("D05"), 60, SkyPhase.DeepBlue); // the most low walls to hide behind
            yield return Hunt(him);
        }

        const int SaveSlot = SaveStore.SlotCount - 1, Escapes = 3;
        const float Enough = TallymanBrain.SeesHidingWithin + 1, Plenty = Enough + 3; // he comes up to 3 m nearer before he notices the lamp

        // Plays the player: waits, runs up to him, slips away when he listens, comes back with the lamp on and is chased. Runs behind a wall and gets away.
        // Lets the next chase end in a catch, then loses all nerve. Last, loads a save from before all of it, which must not bring back the loud catch.
        IEnumerator Hunt(Tallyman him)
        {
            var player = game.Player;
            int caught = 0;
            bool fled = false, ran = false, loaded = false, ready = false, walled = false;
            int escapes = 0; float escaped = -99, met = 0;
            Vector3[] route = null, planned = null; int next = 0;
            var shown = TallyState.Dormant;
            float from = Time.time, since = Time.time;
            void Say(string said) => Debug.Log("NIGHTPOST TALLYMAN " + Time.time.ToString("0.00") + " " + said);
            him.Tell = said => { Say(said); if (said.StartsWith("caught")) caught++; };
            // HidingPlace needs the NavMesh for this arrival, not the previous district's mesh.
            if (!game.World.NavReadyAt(player.transform.position))
            {
                Say("waiting for the route mesh");
                yield return WaitForRoute();
            }
            if (!game.World.NavReadyAt(player.transform.position))
            {
                Say("route mesh was not ready");
                yield break;
            }
            game.Story.Met.Add("tallyman");
            game.Save(SaveSlot);
            while (Time.time < from + 900 && !(caught == 3 && him.Brain.State == TallyState.Reset))
            {
                var state = him.Brain.State;
                if (state != shown)
                {
                    shown = state; since = Time.time; ready = false;
                    if (state == TallyState.Wander && !ran)
                    {
                        fled = false; planned = null; walled = false; // a new wander starts with a new route plan
                    }
                    if (him.Present) Debug.Log("NIGHTPOST TOUR live-" + state); // the launch script takes a picture
                }
                if (caught == 2 && !loaded && state == TallyState.Reset && game.Mode == GameMode.Playing)
                {
                    loaded = true;
                    Say("loads a save from before the first catch");
                    game.Load(SaveSlot);
                    yield return null;
                    continue;
                }
                var way = him.transform.position - player.transform.position; way.y = 0;
                float yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                if (state == TallyState.Chase && !ran)
                {
                    route = HidingPlace(player.transform.position, him.transform.position, out float lead);
                    if (route == null || lead <= Enough)
                    {
                        // An old plan is not evidence of an escape from this position.
                        // Abort this tour-only chase and plan again instead of taking an unsafe fallback.
                        Say("found nowhere to hide");
                        route = null; planned = null; walled = false; ran = fled = false;
                        player.Drive = Vector2.zero; player.DriveFast = false; player.Extinguish();
                        him.Release();
                        yield return null;
                        continue;
                    }
                    ran = true; next = 1;
                    game.Story.Vitals.Rest(100); // it is the hiding that is on trial, not the breath spent on walking up to him
                    Say("runs " + Length(route).ToString("0") + " m to hide, at least " + lead.ToString("0.0") + " m ahead at the end");
                }
                if (route != null && state != TallyState.Chase)
                {
                    Say("is not chased any more"); route = null;
                    if (state == TallyState.Hunt && ++escapes < Escapes) { ran = fled = false; escaped = Time.time; } // from the beginning again: once could be luck
                }
                if (route != null)
                {
                    player.Extinguish();
                    while (next < route.Length && World.Flat(route[next], player.transform.position) < 0.7f) next++;
                    bool there = next == route.Length;
                    if (there && !player.DriveLow) Say("goes behind the wall with him " + way.magnitude.ToString("0.0") + " m away" + (player.Hidden || game.World.NearCover(player.transform.position, 2.2f) ? "" : ", but too far from it"));
                    float step = there ? 0 : World.Flat(route[next], player.transform.position) / (Gait.Burst * Mathf.Max(0.001f, Time.deltaTime)); // no further than the corner, even at three pictures a second
                    if (!there) { var leg = route[next] - player.transform.position; player.Face(Mathf.Atan2(leg.x, leg.z) * Mathf.Rad2Deg); }
                    player.Drive = there ? Vector2.zero : Vector2.up * Mathf.Clamp(step, 0.2f, 1); player.DriveFast = true; player.DriveLow = there;
                    yield return null;
                    continue;
                }
                // After an escape: stay down until he has given up and turned his back.
                player.DriveLow = escapes > 0 && !ran && !fled && (state == TallyState.Hunt || state == TallyState.Wander);
                if (player.DriveLow || Time.time < escaped + 1) { player.Drive = Vector2.zero; yield return null; continue; }
                if (state == TallyState.Listen && !fled && Time.time > since + 1)
                {
                    fled = true;
                    player.Extinguish();
                    for (int turn = 0; turn < 360; turn += 30) // somewhere far off that a person could walk to
                    {
                        var to = him.transform.position + Quaternion.Euler(0, yaw + 180 + turn, 0) * Vector3.forward * 36;
                        if (!NavMesh.SamplePosition(to, out var hit, 8, NavMesh.AllAreas) || !Tallyman.CanWalk(hit.position, him.transform.position)) continue;
                        player.Place(hit.position, yaw); break;
                    }
                    // This teleport moves the player out of the old NavMesh area. Finish its rebuild
                    // before the following Hunt plans a route, without pausing Hunt or Chase repeatedly.
                    if (!game.World.NavReadyAt(player.transform.position))
                    {
                        Say("waiting for the route mesh");
                        yield return WaitForRoute();
                        if (!game.World.NavReadyAt(player.transform.position)) Say("route mesh was not ready");
                    }
                }
                bool far = !ran && state == TallyState.Hunt && way.magnitude < 16; // near enough to be noticed with a lamp, far enough to get away
                bool closer = him.Present && !far && ((state == TallyState.Stalk && (way.magnitude < 17 || Time.time > since + 15)) || (state == TallyState.Hunt && Time.time > since + 5));
                if (far && (!ready || Time.time > met + 6 || (way.magnitude < 11 && Time.time > met + 1)))
                {
                    // He walks where he likes, so the two may have met with no wall in reach. The trial is about hiding: it must begin where that can be done.
                    // And he may be searching with his back turned, or come too near by chance: then meet him again, where he looks.
                    bool again = ready;
                    ready = true; met = Time.time;
                    Vector3 his = him.transform.position, me = player.transform.position;
                    planned = HidingPlace(me, his, out float ahead);
                    bool found = !again && ahead > Plenty && !Physics.Linecast(me + Vector3.up * 1.6f, his + Vector3.up * 2.2f);
                    float most = Enough; var spot = me;
                    for (int i = 0; i < 48 && !found && most < Plenty; i++)
                    {
                        int turn = i % 24; // 0, 15, -15, 30, -30 ... degrees from straight ahead of him
                        var to = his + Quaternion.Euler(0, him.transform.eulerAngles.y + (turn + 1) / 2 * (turn % 2 == 0 ? -15 : 15), 0) * Vector3.forward * (i < 24 ? 15 : 14);
                        if (!NavMesh.SamplePosition(to, out var hit, 1.5f, NavMesh.AllAreas) || World.Flat(hit.position, his) < 12.5f || World.Flat(hit.position, his) > 15.9f || Physics.Linecast(hit.position + Vector3.up * 1.6f, his + Vector3.up * 2.2f)) continue;
                        var route2 = Tallyman.CanWalk(hit.position, his) ? HidingPlace(hit.position, his, out ahead) : null;
                        if (route2 == null || ahead <= most) continue;
                        most = ahead; planned = route2; spot = hit.position;
                    }
                    if (!found && most > Enough)
                    {
                        found = true;
                        way = his - spot; way.y = 0; yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                        player.Place(spot, yaw);
                        Say("is met again " + way.magnitude.ToString("0.0") + " m away, with a wall in reach, at least " + most.ToString("0.0") + " m ahead");
                    }
                    walled = found;
                    if (!found) Say("has no wall in reach anywhere near him, and stays in the dark");
                }
                if ((closer || (far && walled)) && !player.LampOn) player.LightUp();
                if (closer || (him.Present && (far || state == TallyState.Listen || state == TallyState.Chase))) player.Face(closer ? yaw + (way.magnitude < 7 ? 90 : 35) : yaw); // not straight at him, because a stare sends him away
                player.Drive = closer ? Vector2.up : Vector2.zero; player.DriveFast = closer;
                if (caught == 0) game.Story.Vitals.Steady(100); // so that the first catch needs a chase
                if (caught > 0 && game.Mode == GameMode.Playing) game.Story.Vitals.Unnerve(100);
                yield return null;
            }
            player.Drive = null; him.Tell = null;
            Debug.Log("NIGHTPOST TALLYMAN END after " + (Time.time - from).ToString("0") + " s, caught " + caught + " times");
        }

        IEnumerator WaitForRoute()
        {
            var player = game.Player;
            bool restore = game.Mode == GameMode.Playing;
            if (restore) game.SetMode(GameMode.Cutscene); // tour only: freeze him while the ground finishes
            float readyBy = Time.realtimeSinceStartup + 30;
            while (!game.World.NavReadyAt(player.transform.position) && Time.realtimeSinceStartup < readyBy)
            {
                game.World.Follow(player.transform.position);
                yield return null;
            }
            if (restore && game.Mode == GameMode.Cutscene) game.SetMode(GameMode.Playing);
        }

        static float Length(Vector3[] route) { float metres = 0; for (int i = 1; i < route.Length; i++) metres += World.Flat(route[i - 1], route[i]); return metres; }

        // The way to the low wall the player reaches with him farthest behind, or null. Never one that starts towards him.
        Vector3[] HidingPlace(Vector3 me, Vector3 his, out float lead)
        {
            Vector3[] best = null; lead = -99;
            float speed = TallymanBrain.ChaseSpeed(game.Story.Chapter, game.Story.Difficulty, game.Story.Hardcore.yumeMochiEaten);
            foreach (var wall in game.World.Cover())
                foreach (float side in new[] { -1.3f, 1.3f })
                {
                    if (World.Flat(wall, me) > Gait.MaxEscapeRouteMetres || World.Flat(wall, his) < 12) continue; // Drive 23: a real escape route is within 25 m
                    if (Gait.LeadOnArrival(World.Flat(wall, me) - 1.4f, World.Flat(wall, his) + 1.4f, speed) <= lead) continue; // not even in a straight line
                    if (!NavMesh.SamplePosition(me, out var start, 3, NavMesh.AllAreas) || !NavMesh.SamplePosition(wall + new Vector3(0, 0, side), out var end, 1.5f, NavMesh.AllAreas) || World.Flat(end.position, wall) > 1.4f) continue; // beside the wall, or it is no cover
                    var path = new NavMeshPath();
                    if (!NavMesh.CalculatePath(start.position, end.position, NavMesh.AllAreas, path) || path.status != NavMeshPathStatus.PathComplete || path.corners.Length < 2) continue;
                    float metres = Length(path.corners);
                    float ahead = Gait.LeadOnArrival(metres, World.Flat(end.position, his), speed);
                    if (metres < 14 || !Gait.IsFairEscapeRoute(metres, ahead) || ahead <= lead || Vector3.Dot((path.corners[1] - me).normalized, (his - me).normalized) > 0) continue;
                    lead = ahead; best = path.corners;
                }
            return best;
        }

        IEnumerator Stop(string name)
        {
            for (int i = 0; i < 12; i++) yield return null; // let exposure and shadows settle
            yield return new WaitForSecondsRealtime(3);
            float loud = 0;
            game.Sound.HearFromNow();
            yield return null;
            for (int i = 0; i < 10; i++) { loud = Mathf.Max(loud, game.Sound.Loudness()); yield return new WaitForSecondsRealtime(0.1f); }
            Debug.Log("NIGHTPOST TOUR " + name + " sound " + AudioDirector.Decibels(loud) + " dB");
            yield return new WaitForSecondsRealtime(Hold);
        }
    }
}

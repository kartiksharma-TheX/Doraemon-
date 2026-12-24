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
            yield return game.Visit(game.World.StopAt("D02"), 60, SkyPhase.DeepBlue);
            yield return Hunt(him);
        }

        // Plays the player: waits, runs up to him, slips away when he listens, comes back with the lamp on and is caught. Then loses all nerve.
        IEnumerator Hunt(Tallyman him)
        {
            var player = game.Player;
            int caught = 0;
            bool fled = false;
            var shown = TallyState.Dormant;
            float from = Time.time, since = Time.time;
            him.Tell = said =>
            {
                Debug.Log("NIGHTPOST TALLYMAN " + Time.time.ToString("0.00") + " " + said);
                if (said.StartsWith("caught")) caught++;
            };
            game.Story.Met.Add("tallyman");
            while (Time.time < from + 420 && !(caught == 2 && him.Brain.State == TallyState.Reset))
            {
                var state = him.Brain.State;
                if (state != shown)
                {
                    shown = state; since = Time.time;
                    if (him.Present) Debug.Log("NIGHTPOST TOUR live-" + state); // the launch script takes a picture
                }
                var way = him.transform.position - player.transform.position; way.y = 0;
                float yaw = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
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
                }
                bool closer = him.Present && ((state == TallyState.Stalk && (way.magnitude < 17 || Time.time > since + 15)) || (state == TallyState.Hunt && Time.time > since + 5));
                if (closer && !player.LampOn) player.LightUp();
                if (closer || (him.Present && (state == TallyState.Listen || state == TallyState.Chase))) player.Face(closer ? yaw + (way.magnitude < 7 ? 90 : 35) : yaw); // not straight at him, because a stare sends him away
                player.Drive = closer ? Vector2.up : Vector2.zero; player.DriveFast = closer;
                if (caught == 0) game.Story.Vitals.Steady(100); // so that the first catch needs a chase
                if (caught == 1 && game.Mode == GameMode.Playing) game.Story.Vitals.Unnerve(100);
                yield return null;
            }
            player.Drive = null; him.Tell = null;
            Debug.Log("NIGHTPOST TALLYMAN END after " + (Time.time - from).ToString("0") + " s, caught " + caught + " times");
        }

        IEnumerator Stop(string name)
        {
            for (int i = 0; i < 12; i++) yield return null; // let exposure and shadows settle
            yield return new WaitForSecondsRealtime(3);
            float loud = 0;
            for (int i = 0; i < 10; i++) { loud = Mathf.Max(loud, game.Sound.Loudness()); yield return new WaitForSecondsRealtime(0.1f); }
            Debug.Log("NIGHTPOST TOUR " + name + " sound " + AudioDirector.Decibels(loud) + " dB");
            yield return new WaitForSecondsRealtime(Hold);
        }
    }
}

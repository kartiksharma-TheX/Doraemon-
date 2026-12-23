using System;
using System.Collections;
using Nightpost.Core;
using UnityEngine;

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
                game.Player.Tilt(-7);
                yield return Stop("town-lamp-" + district);
            }
            // Looking for what washes out the ground on PC: the same place with one thing at a time switched off.
            if (Application.platform == RuntimePlatform.WindowsPlayer)
            {
                game.World.LampView("D02", out at, out yaw);
                yield return game.Visit(at, yaw, SkyPhase.DeepBlue);
                game.Player.Tilt(12);
                yield return Stop("ground-as-is");
                var land = FindFirstObjectByType<Terrain>().terrainData;
                foreach (string part in new[] { "bumps", "shine", "volumetric", "fog", "moon" })
                {
                    foreach (var l in land.terrainLayers)
                    {
                        if (part == "bumps") l.normalScale = 0;
                        if (part == "shine") l.maskMapRemapMax = new Vector4(1, 1, 1, 0);
                    }
                    land.terrainLayers = land.terrainLayers;
                    Atmosphere.Current.Without(part);
                    yield return Stop("ground-no-" + part);
                }
            }
            Debug.Log("NIGHTPOST TOUR END");
        }

        IEnumerator Stop(string name)
        {
            for (int i = 0; i < 12; i++) yield return null; // let exposure and shadows settle
            yield return new WaitForSecondsRealtime(3);
            float loud = 0;
            for (int i = 0; i < 10; i++) { loud = Mathf.Max(loud, game.Sound.Loudness()); yield return new WaitForSecondsRealtime(0.1f); }
            Debug.Log("NIGHTPOST TOUR " + name + " sound " + (20 * Mathf.Log10(Mathf.Max(loud, 1e-6f))).ToString("0") + " dB");
            yield return new WaitForSecondsRealtime(Hold);
        }
    }
}

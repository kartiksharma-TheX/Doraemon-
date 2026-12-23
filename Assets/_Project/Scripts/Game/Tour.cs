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
            // Looking for what shades the ground under a lamp on PC: the same place with one more thing switched off each time.
            if (Application.platform == RuntimePlatform.WindowsPlayer)
            {
                game.World.LampView("D02", out at, out yaw);
                yield return game.Visit(at, yaw, SkyPhase.DeepBlue);
                game.Player.Tilt(12);
                yield return Stop("lampground-as-is");
                foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None))
                    if (l.type == LightType.Point && (l.transform.position - at).magnitude < 14) Debug.Log("LAMP " + l.transform.position + " height " + (l.transform.position.y - at.y) + " " + l.enabled + " " + l.shadows + " near " + l.shadowNearPlane + " bias " + l.shadowBias + " " + l.shadowNormalBias);
                foreach (var r in FindObjectsByType<Renderer>(FindObjectsSortMode.None))
                {
                    if (!r.bounds.Intersects(new Bounds(at, Vector3.one * 24))) continue;
                    if (r.shadowCastingMode != UnityEngine.Rendering.ShadowCastingMode.Off) Debug.Log("CASTER " + r.name + " of " + (r.transform.parent != null ? r.transform.parent.name : "none") + " at " + r.bounds.center + " size " + r.bounds.size + " seen " + r.isVisible);
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                }
                yield return Stop("lampground-no-things");
                var land = FindFirstObjectByType<Terrain>();
                Debug.Log("CASTER land " + land.shadowCastingMode);
                land.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                yield return Stop("lampground-no-land");
                World.LampsCast = false;
                yield return Stop("lampground-no-shadows");
                World.LampsCast = true;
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

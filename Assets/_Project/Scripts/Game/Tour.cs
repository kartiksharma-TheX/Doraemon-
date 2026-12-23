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

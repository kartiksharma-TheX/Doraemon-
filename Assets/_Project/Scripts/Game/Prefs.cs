using System;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>Per-device settings. Kept apart from story saves so a new game does not reset them.</summary>
    [Serializable]
    public sealed class Prefs
    {
        const string Key = "nightpost.prefs";

        public float lookSpeed = 1, fieldOfView = 70, volume = 0.8f, textScale = 1;
        public bool invertX, invertY, runToggles;
        public int quality = -1; // -1 picks from hardware
        public string bindings = "";
        public TouchLayout touch = TouchLayout.Preset("Standard");

        public static Prefs Load()
        {
            string text = PlayerPrefs.GetString(Key, "");
            if (text.Length > 0)
            {
                try { return JsonUtility.FromJson<Prefs>(text); }
                catch (ArgumentException) { Debug.LogWarning("Settings were unreadable and have been reset."); }
            }
            return new Prefs();
        }

        public void Save() { PlayerPrefs.SetString(Key, JsonUtility.ToJson(this)); PlayerPrefs.Save(); }
    }

    public enum StickMode { Floating, Fixed }

    [Serializable]
    public sealed class TouchButton
    {
        public string action;
        public float x, y;      // centre, 0..1 of the safe area, y down
        public float size = 84; // reference pixels at 1080 high
        public bool shown = true;
    }

    [Serializable]
    public sealed class TouchLayout
    {
        public static readonly string[] Presets = { "Standard", "Comfort", "One-hand", "Compact" };

        public string preset = "Standard";
        public float opacity = 0.6f, stickSize = 230, stickX = 0.14f, stickY = 0.72f, deadZone = 0.1f, lookAreaFrom = 0.42f;
        public StickMode stick = StickMode.Floating;
        public bool haptics = true;
        public TouchButton[] buttons = Array.Empty<TouchButton>();

        public static TouchLayout Preset(string name)
        {
            float s = name == "Comfort" ? 116 : name == "Compact" ? 68 : 88;
            var t = new TouchLayout { preset = name };
            if (name == "One-hand")
            {
                t.lookAreaFrom = 0.32f; t.stick = StickMode.Fixed;
                t.buttons = new[] { B("Interact", 0.29f, 0.62f, s), B("Run", 0.05f, 0.42f, s), B("Crouch", 0.13f, 0.42f, s), B("Lamp", 0.21f, 0.42f, s), B("Map", 0.05f, 0.25f, s), B("Pause", 0.05f, 0.09f, s) };
                return t;
            }
            float gap = name == "Comfort" ? 0.09f : name == "Compact" ? 0.055f : 0.07f;
            t.stickSize = name == "Comfort" ? 280 : name == "Compact" ? 180 : 230;
            t.buttons = new[]
            {
                B("Interact", 0.94f - gap, 0.62f, s * 1.2f), B("Run", 0.94f, 0.82f, s), B("Crouch", 0.94f - gap, 0.86f, s),
                B("Lamp", 0.94f, 0.42f, s), B("Map", 0.94f, 0.24f, s), B("Pause", 0.94f, 0.08f, s)
            };
            return t;
        }

        static TouchButton B(string action, float x, float y, float size) => new TouchButton { action = action, x = x, y = y, size = size };
    }
}

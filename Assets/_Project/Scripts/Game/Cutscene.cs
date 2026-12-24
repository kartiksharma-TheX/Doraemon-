using System.Collections;
using System.Collections.Generic;
using Nightpost.Core;
using Unity.Cinemachine;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.Playables;
using UnityEngine.Timeline;

namespace Nightpost.Game
{
    /// <summary>
    /// Plays one cutscene from its data file. A Timeline is the clock and makes the cuts between Cinemachine cameras;
    /// this class moves the cameras, props, lights and sounds to match the Timeline's time.
    /// </summary>
    public sealed class Cutscene : MonoBehaviour
    {
        const float SkipHold = 0.9f, HintSeconds = 2.5f;
        static readonly Vector3 Stage = new Vector3(0, 600, 0); // far above the town's fog, turned the same way so the real moon shines in

        sealed class Part { public Transform T; public Vector3 Place; public Quaternion Turn; public CutMove Move; }
        sealed class Voice { public AudioSource Source; public CutSound Sound; public bool Started; }

        GameRoot game;
        CutPlan plan;
        PlayableDirector director;
        CinemachineBrain brain;
        readonly List<CinemachineCamera> cameras = new List<CinemachineCamera>();
        readonly List<Part> parts = new List<Part>();
        readonly List<Voice> voices = new List<Voice>();
        readonly List<Light> lights = new List<Light>();
        float held, hintUntil;
        bool released;

        public CutPlan Plan => plan;

        public static CutPlan Read(string id) => JsonUtility.FromJson<CutPlan>(Resources.Load<TextAsset>("Cutscenes/" + id).text);

        /// <summary>Builds the set. The screen should already be black.</summary>
        public void Build(GameRoot root, string id, string model)
        {
            game = root;
            plan = Read(id);
            transform.position = Stage;
            var set = Instantiate(Resources.Load<GameObject>("Cutscenes/" + model), transform, false);
            foreach (var r in set.GetComponentsInChildren<MeshRenderer>())
            {
                var paints = r.sharedMaterials;
                for (int i = 0; i < paints.Length; i++) paints[i] = game.World.Paint(paints[i].name);
                r.sharedMaterials = paints;
            }
            foreach (var m in plan.moves)
            {
                var t = set.transform.Find(m.node);
                if (t == null) { Debug.LogError(model + " has no part called " + m.node); continue; }
                parts.Add(new Part { T = t, Place = t.localPosition, Turn = t.localRotation, Move = m });
            }
            foreach (var l in plan.lights)
            {
                var go = new GameObject(l.name);
                go.transform.SetParent(transform, false);
                go.transform.localPosition = V(l.at);
                // The lamp was set against the moon in Blender, so here too it is given as a share of the moon.
                var lamp = Atmosphere.Current.AddLight(go, LightType.Point, l.power * 0.31f * Atmosphere.Current.MoonLux, 6, new Color(l.colour[0], l.colour[1], l.colour[2]));
                lamp.shadows = l.shadow ? LightShadows.Soft : LightShadows.None;
                lights.Add(lamp);
            }
            foreach (var s in plan.sounds)
            {
                var a = gameObject.AddComponent<AudioSource>();
                a.clip = Sfx.Clip(s.clip); a.playOnAwake = false; a.spatialBlend = 0; a.loop = s.until > 0; a.volume = s.until > 0 ? 0 : s.volume;
                voices.Add(new Voice { Source = a, Sound = s });
            }
            Cut();
            Pose(0);
        }

        // The Timeline: one track, one clip per camera. The first and last also cover the black at each end.
        void Cut()
        {
            brain = game.Player.View.gameObject.AddComponent<CinemachineBrain>();
            brain.DefaultBlend = new CinemachineBlendDefinition(CinemachineBlendDefinition.Styles.Cut, 0);
            var timeline = ScriptableObject.CreateInstance<TimelineAsset>();
            timeline.name = plan.id;
            timeline.durationMode = TimelineAsset.DurationMode.FixedLength;
            timeline.fixedDuration = plan.seconds;
            director = gameObject.AddComponent<PlayableDirector>();
            director.playOnAwake = false;
            director.extrapolationMode = DirectorWrapMode.Hold;
            director.timeUpdateMode = DirectorUpdateMode.GameTime;
            var track = timeline.CreateTrack<CinemachineTrack>(null, "Cameras");
            for (int i = 0; i < plan.shots.Length; i++)
            {
                var s = plan.shots[i];
                var go = new GameObject("Shot " + s.shot);
                go.transform.SetParent(transform, false);
                var cam = go.AddComponent<CinemachineCamera>();
                cameras.Add(cam);
                var clip = track.CreateClip<CinemachineShot>();
                clip.displayName = go.name;
                clip.start = i == 0 ? 0 : s.start;
                clip.duration = (i == plan.shots.Length - 1 ? plan.seconds : s.end) - clip.start;
                var shot = (CinemachineShot)clip.asset;
                var name = new PropertyName(plan.id + "/" + s.shot);
                shot.VirtualCamera = new ExposedReference<CinemachineVirtualCameraBase> { exposedName = name };
                director.SetReferenceValue(name, cam);
            }
            director.playableAsset = timeline;
            director.SetGenericBinding(track, brain);
        }

        /// <summary>Plays to the end, or until the player holds any key, button or finger down.</summary>
        public IEnumerator Play()
        {
            float began = Time.realtimeSinceStartup;
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " START");
            director.Play();
            bool skipped = false;
            var loud = new float[plan.shots.Length]; // the loudest moment of each shot; Tools/check-tour.py fails the build if one is silent
            while (!skipped && director.time < plan.seconds - 0.02 && director.state == PlayState.Playing)
            {
                float t = (float)director.time;
                Pose(t); Sound(t);
                int shot = System.Array.IndexOf(plan.shots, plan.ShotAt(t));
                loud[shot] = Mathf.Max(loud[shot], game.Sound.Loudness());
                skipped = Skip();
                game.Ui.Cut(plan.Black(t), plan.CaptionAt(t), Time.unscaledTime < hintUntil ? Mathf.Clamp01(held / SkipHold) : -1);
                yield return null;
            }
            for (float left = skipped ? 0.25f : 0; left > 0; left -= Time.unscaledDeltaTime)
            {
                foreach (var v in voices) v.Source.volume = Mathf.MoveTowards(v.Source.volume, 0, Time.unscaledDeltaTime * 5);
                game.Ui.Cut(Mathf.Max(plan.Black((float)director.time), 1 - left / 0.25f), null, -1);
                yield return null;
            }
            game.Ui.Cut(1, null, -1);
            string levels = "";
            for (int i = 0; i < loud.Length; i++) levels += ", shot " + plan.shots[i].shot + " " + AudioDirector.Decibels(loud[i]) + " dB";
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " END after " + (Time.realtimeSinceStartup - began).ToString("0") + " s" + (skipped ? ", skipped" : "") + levels);
        }

        /// <summary>For the launch check: hold still at one moment.</summary>
        public void Freeze(float t)
        {
            if (director.state != PlayState.Playing) director.Play();
            director.playableGraph.GetRootPlayable(0).SetSpeed(0); // Pause() would let go of the camera
            director.time = t;
            Pose(t);
            director.Evaluate();
            game.Ui.Cut(plan.Black(t), plan.CaptionAt(t), -1);
        }

        void Pose(float t)
        {
            for (int i = 0; i < cameras.Count; i++)
            {
                var s = plan.shots[i];
                float k = Mathf.InverseLerp(s.start, s.end, t);
                var at = Vector3.Lerp(V(s.from), V(s.to), k);
                var cam = cameras[i];
                cam.transform.localPosition = at;
                cam.transform.localRotation = Quaternion.LookRotation(Vector3.Lerp(V(s.lookFrom), V(s.lookTo), k) - at);
                var lens = cam.Lens;
                lens.FieldOfView = Mathf.Lerp(s.fovFrom, s.fovTo, k);
                lens.Dutch = Mathf.Lerp(s.dutchFrom, s.dutchTo, Mathf.SmoothStep(0, 1, k));
                lens.NearClipPlane = 0.05f; lens.FarClipPlane = 1600;
                cam.Lens = lens;
            }
            foreach (var p in parts)
            {
                bool slide = p.Move.what == "up";
                float v = CutPlan.Sample(p.Move.times, p.Move.values, t, !slide);
                if (slide) p.T.localPosition = p.Place + Vector3.up * v;
                else p.T.localRotation = p.Turn * Quaternion.AngleAxis(v, p.Move.what == "yaw" ? Vector3.up : p.Move.what == "pitch" ? Vector3.right : Vector3.forward);
            }
            int now = plan.ShotAt(t).shot;
            for (int i = 0; i < lights.Count; i++) lights[i].enabled = System.Array.IndexOf(plan.lights[i].shots, now) >= 0;
        }

        void Sound(float t)
        {
            foreach (var v in voices)
            {
                if (v.Sound.until > 0) v.Source.volume = CutPlan.Volume(v.Sound, t);
                if (!v.Started && t >= v.Sound.at) { v.Started = true; v.Source.Play(); }
                else if (v.Sound.until > 0 && t >= v.Sound.until && v.Source.isPlaying) v.Source.Stop();
            }
        }

        // The press that chose "New game" must be let go before it can count.
        bool Skip()
        {
            bool down = AnythingHeld();
            if (!down) { released = true; held = 0; return false; }
            if (!released) return false;
            hintUntil = Time.unscaledTime + HintSeconds;
            held += Time.unscaledDeltaTime;
            return held >= SkipHold;
        }

        static bool AnythingHeld()
        {
            if (Keyboard.current != null && Keyboard.current.anyKey.isPressed) return true;
            if (Mouse.current != null && Mouse.current.leftButton.isPressed) return true;
            if (Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed) return true;
            if (Gamepad.current != null) foreach (var c in Gamepad.current.allControls) if (c is ButtonControl b && !b.synthetic && b.isPressed) return true;
            return false;
        }

        static Vector3 V(float[] p) => new Vector3(p[0], p[1], p[2]);

        void OnDestroy()
        {
            if (director != null) { director.Stop(); if (director.playableAsset != null) Destroy(director.playableAsset); }
            if (brain != null) Destroy(brain);
        }
    }
}

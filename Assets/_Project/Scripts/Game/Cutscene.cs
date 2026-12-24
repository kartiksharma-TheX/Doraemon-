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
        readonly List<Figure> figures = new List<Figure>();
        Vector2 turned; // how far the player has turned the head in a shot that allows it
        bool looksBack;
        float held, hintUntil, fogBefore;
        bool released;

        public CutPlan Plan => plan;

        public static CutPlan Read(string id) => JsonUtility.FromJson<CutPlan>(Resources.Load<TextAsset>("Cutscenes/" + id).text);

        /// <summary>Builds the set. The screen should already be black.</summary>
        public void Build(GameRoot root, string id)
        {
            game = root;
            plan = Read(id);
            transform.position = Stage;
            fogBefore = RenderSettings.fogDensity;
            if (plan.fogMetres > 0) RenderSettings.fogDensity = 1 / plan.fogMetres; // for Android; on PC the stage is above the fog
            var set = Painted("Cutscenes/" + plan.model);
            foreach (var m in plan.moves)
            {
                var t = set.transform.Find(m.node);
                if (t == null) { Debug.LogError(plan.model + " has no part called " + m.node); continue; }
                parts.Add(new Part { T = t, Place = t.localPosition, Turn = t.localRotation, Move = m });
            }
            foreach (var f in plan.figures ?? new CutFigure[0]) figures.Add(new Figure(f, Painted("Characters/" + f.model)));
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

        GameObject Painted(string model)
        {
            var go = Instantiate(Resources.Load<GameObject>(model), transform, false);
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                var paints = r.sharedMaterials;
                for (int i = 0; i < paints.Length; i++) paints[i] = game.World.Paint(paints[i].name);
                r.sharedMaterials = paints;
            }
            return go;
        }

        // Posed from the scene's own time, so that a held picture and a played one look the same.
        sealed class Figure
        {
            readonly CutFigure plan;
            readonly GameObject body;
            readonly Animation bones;
            readonly AnimationState before, after;

            public Figure(CutFigure plan, GameObject body)
            {
                this.plan = plan; this.body = body;
                body.transform.localPosition = V(plan.at); body.transform.localRotation = Quaternion.Euler(0, plan.yaw, 0);
                bones = body.GetComponent<Animation>();
                bones.playAutomatically = false; bones.Stop();
                foreach (AnimationState s in bones)
                {
                    string name = s.name.Substring(s.name.LastIndexOf('|') + 1);
                    if (name == plan.clip) before = s; else if (name == plan.turnClip) after = s;
                }
                foreach (var s in new[] { before, after }) { s.wrapMode = WrapMode.Loop; s.speed = 0; s.enabled = true; }
                foreach (var skin in body.GetComponentsInChildren<SkinnedMeshRenderer>()) skin.updateWhenOffscreen = true;
            }

            public void Pose(float t)
            {
                bool here = t >= plan.from && t < plan.until;
                if (body.activeSelf != here) body.SetActive(here);
                if (!here) return;
                float k = Mathf.SmoothStep(0, 1, (t - plan.turnAt) / plan.turnSeconds);
                before.enabled = after.enabled = true;
                before.time = t - plan.from; before.weight = 1 - k;
                after.time = Mathf.Clamp(t - plan.turnAt, 0, plan.turnHold > 0 ? plan.turnHold : 1e6f); after.weight = k;
                bones.Sample();
            }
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
            game.Sound.Loudness(); // what came before does not count
            director.Play();
            bool skipped = false;
            var loud = new float[plan.shots.Length]; // the loudest moment of each shot; Tools/check-tour.py fails the build if one is silent
            while (!skipped && director.time < plan.seconds - 0.02 && director.state == PlayState.Playing)
            {
                float t = (float)director.time;
                Look(plan.ShotAt(t));
                Pose(t); Sound(t);
                int shot = System.Array.IndexOf(plan.shots, plan.ShotAt(t));
                loud[shot] = Mathf.Max(loud[shot], game.Sound.Loudness());
                skipped = Skip(plan.ShotAt(t).look > 0);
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
        public void Freeze(float t, float turn = 0)
        {
            turned = new Vector2(turn, 0);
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
                var ahead = Quaternion.LookRotation(Vector3.Lerp(V(s.lookFrom), V(s.lookTo), k) - at);
                if (s.look > 0) ahead = Quaternion.Euler(0, turned.x, 0) * ahead * Quaternion.Euler(turned.y, 0, 0);
                cam.transform.localRotation = ahead;
                if (s.shake > 0) cam.transform.localPosition = at + new Vector3(Mathf.PerlinNoise(t * 3.1f, 0) - 0.5f, Mathf.PerlinNoise(0, t * 7.3f) - 0.5f, 0) * s.shake;
                var lens = cam.Lens;
                lens.FieldOfView = Mathf.Lerp(s.fovFrom, s.fovTo, k);
                lens.Dutch = Mathf.Lerp(s.dutchFrom, s.dutchTo, Mathf.SmoothStep(0, 1, k));
                lens.NearClipPlane = 0.05f; lens.FarClipPlane = 1600;
                cam.Lens = lens;
            }
            foreach (var p in parts) p.T.localPosition = p.Place; // a thing may slide two ways at once
            foreach (var p in parts)
            {
                bool slide = System.Array.IndexOf(CutPlan.Slides, p.Move.what) >= 0;
                float v = p.Move.At(t, !slide);
                if (slide) p.T.localPosition += (p.Move.what == "up" ? Vector3.up : p.Move.what == "along" ? Vector3.forward : Vector3.right) * v;
                else p.T.localRotation = p.Turn * Quaternion.AngleAxis(v, p.Move.what == "yaw" ? Vector3.up : p.Move.what == "pitch" ? Vector3.right : Vector3.forward);
            }
            foreach (var f in figures) f.Pose(t);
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

        // In a shot with "look" the head is the player's: mouse, right stick, or a finger drawn over the screen.
        void Look(CutShot s)
        {
            if (s.look <= 0) { turned = Vector2.zero; return; }
            var by = game.Input.TakeLook(Time.deltaTime) * game.Prefs.lookSpeed;
            var finger = Touchscreen.current?.primaryTouch;
            if (finger != null && finger.press.isPressed) by += finger.delta.ReadValue() * (110f / Screen.height) * game.Prefs.lookSpeed;
            turned.x = Mathf.Clamp(turned.x + by.x * (game.Prefs.invertX ? -1 : 1), -s.look, s.look);
            turned.y = Mathf.Clamp(turned.y - by.y * (game.Prefs.invertY ? -1 : 1), -30, 25);
            if (looksBack || Mathf.Abs(turned.x) < 120) return;
            looksBack = true;
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " the player looked back");
        }

        // The press that chose "New game" must be let go before it can count, and a finger that looks around is not a finger that skips.
        bool Skip(bool looking)
        {
            bool down = AnythingHeld() && !(looking && Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed && Moved(Touchscreen.current.primaryTouch));
            if (!down) { released = true; held = 0; return false; }
            if (!released) return false;
            hintUntil = Time.unscaledTime + HintSeconds;
            held += Time.unscaledDeltaTime;
            return held >= SkipHold;
        }

        static bool Moved(TouchControl finger) => (finger.position.ReadValue() - finger.startPosition.ReadValue()).magnitude > Screen.height * 0.03f;

        static bool AnythingHeld()
        {
            if (Keyboard.current != null && Keyboard.current.anyKey.isPressed) return true;
            if (Mouse.current != null && Mouse.current.leftButton.isPressed) return true;
            if (Touchscreen.current != null && Touchscreen.current.primaryTouch.press.isPressed) return true;
            if (Gamepad.current != null) foreach (var c in Gamepad.current.allControls) if (c is ButtonControl b && !b.synthetic && b.isPressed) return true;
            return false;
        }

        static Vector3 V(float[] p) => new Vector3(p[0], p[1], p[2]);

        /// <summary>Puts the night back. Call before the next sky is set.</summary>
        public void Leave() => RenderSettings.fogDensity = fogBefore;

        void OnDestroy()
        {
            if (director != null) { director.Stop(); if (director.playableAsset != null) Destroy(director.playableAsset); }
            if (brain != null) Destroy(brain);
        }
    }
}

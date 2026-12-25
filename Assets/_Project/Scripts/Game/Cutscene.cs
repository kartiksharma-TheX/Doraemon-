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
        static readonly Vector3 Stage = new Vector3(0, 600, 0); // far above the town, turned the same way so the real moon shines in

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
        bool fingerSkip; // in a shot where the player looks round, a finger skips only if the scene says so
        bool wasTouched;
        bool firstFrame = true; // a scene watched before says so for a moment when its way out opens
        bool seenBefore;
        readonly CutPlan.SkipWatch skipWatch = new CutPlan.SkipWatch();

        public CutPlan Plan => plan;

        /// <summary>The scene's data file, or null if there is none by that name.</summary>
        public static CutPlan Read(string id)
        {
            var file = string.IsNullOrEmpty(id) ? null : Resources.Load<TextAsset>("Cutscenes/" + id);
            return file != null ? JsonUtility.FromJson<CutPlan>(file.text) : null;
        }

        /// <summary>Builds the set. The screen should already be black.</summary>
        public void Build(GameRoot root, string id)
        {
            game = root;
            plan = Read(id);
            fingerSkip = plan.skipByHoldingAFinger;
            transform.position = Stage;
            Atmosphere.Current.ClearAir(plan.fogMetres);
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

        /// <summary>Where the scene stood when a finger was last pressed or let go. For the launch check: a finger that was held still must have skipped there.</summary>
        public float FingerAt { get; private set; } = -1;

        /// <summary>
        /// Plays the scene: to the end, to its own end when it is only begun, or until the player skips it.
        /// It can be skipped once its way out is open: at any time if skippable is set, and otherwise once it has been watched to the end before.
        /// A key or a button skips it. So does a finger, unless the shot lets the player look round and the scene has not said a finger may.
        /// </summary>
        public IEnumerator Play(bool skippable, float from = 0, bool seenBefore = false)
        {
            this.seenBefore = seenBefore;
            firstFrame = true;
            skipWatch.Begin();
            float began = Time.realtimeSinceStartup;
            if (from > 0) director.time = from;
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " START" + (skippable ? ", can be skipped" : ", cannot be skipped") + (seenBefore ? ", watched before" : "") + (from > 0 ? ", from " + from.ToString("0.#") + " s" : ""));
            game.Sound.Loudness(); // what came before does not count
            director.Play();
            bool skipped = false;
            var loud = new float[plan.shots.Length]; // the loudest moment of each shot; Tools/check-tour.py fails the build if one is silent
            while (!skipped && director.time < plan.seconds - 0.02 && director.state == PlayState.Playing)
            {
                float t = (float)director.time;
                var now = plan.ShotAt(t);
                Look(now);
                Pose(t); Sound(t);
                int shot = System.Array.IndexOf(plan.shots, now);
                loud[shot] = Mathf.Max(loud[shot], game.Sound.Loudness());
                skipped = Skip(t, now.look > 0, skippable);
                game.Ui.Cut(plan.Black(t), plan.CaptionAt(t), Hint(t, skippable, now));
                if (skipped) Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " SKIPPED after " + (Time.realtimeSinceStartup - began).ToString("0") + " s, at " + t.ToString("0.0") + " s into the scene, in shot " + now.shot);
                yield return null;
            }
            for (float left = skipped ? 0.25f : 0; left > 0; left -= Time.unscaledDeltaTime)
            {
                foreach (var v in voices) v.Source.volume = Mathf.MoveTowards(v.Source.volume, 0, Time.unscaledDeltaTime * 5);
                game.Ui.Cut(Mathf.Max(plan.Black((float)director.time), 1 - left / 0.25f), null, "");
                yield return null;
            }
            game.Ui.Cut(1, null, "");
            string levels = "";
            for (int i = 0; i < loud.Length; i++) levels += ", shot " + plan.shots[i].shot + " " + AudioDirector.Decibels(loud[i]) + " dB";
            bool whole = !skipped && from <= 0;
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " END after " + (Time.realtimeSinceStartup - began).ToString("0") + " s" + (skipped ? ", skipped" : whole ? (seenBefore ? "" : ", watched whole for the first time, so it is remembered as watched") : ", from " + from.ToString("0.#") + " s, so not heard whole") + levels);
            if (skipped) game.Skipped(plan.id);
            else if (whole) game.Saw(plan.id, plan.seconds);
        }

        // The way out is written small in the corner. A scene watched before says so in the same place for a moment when its way out opens.
        string Hint(float t, bool skippable, CutShot s)
        {
            bool open = skipWatch.Open(plan, t, skippable);
            if (firstFrame && open && seenBefore && game.IsTouch) return "cut_seen_skip";
            return CutPlan.SkipHintKey(open, game.IsTouch, s.look > 0, fingerSkip);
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
            game.Ui.Cut(plan.Black(t), plan.CaptionAt(t), "");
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

        // A press skips, once the way out is open. The press that chose "New game" counts for nothing, and neither does a finger that is being drawn to look round.
        bool Skip(float t, bool looking, bool skippable)
        {
            var finger = Touchscreen.current?.primaryTouch;
            if (finger != null && (finger.wasPressedThisFrame || finger.wasReleasedThisFrame)) FingerAt = (float)director.time;
            wasTouched = finger != null && finger.press.isPressed;
            bool down = AnythingHeld() && !(looking && !fingerSkip && wasTouched && Moved(finger));
            bool skipped = skipWatch.Feed(plan, t, skippable, down, looking && !fingerSkip && wasTouched && Moved(finger));
            if (skipWatch.Open(plan, t, skippable)) firstFrame = false;
            if (skipped && wasTouched) game.Input.ClearTaps(); // the tap that skipped must not also do something in the town
            return skipped;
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

        void OnDestroy()
        {
            if (director != null) { director.Stop(); if (director.playableAsset != null) Destroy(director.playableAsset); }
            if (brain != null) Destroy(brain);
        }
    }
}

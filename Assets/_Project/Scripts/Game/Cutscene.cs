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
        bool wasDown = true; // a key, a button or a finger was held down in the last frame: only a fresh press counts. The scene begins as if one were, so the press that chose it counts for nothing.
        bool paused; // the player has paused it
        bool away; // the game was put behind something else
        bool leave; // the player took the way out of a scene watched before
        bool wasTouched;
        bool seenBefore;
        readonly CutPlan.PauseWatch standing = new CutPlan.PauseWatch();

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
            standing.Feed(0, 0);
            Pose();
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

        bool frozen; // held still by Freeze, for a picture of the tour

        /// <summary>
        /// Plays the scene to its end, or until the player takes the way out. The owner's cutscene law of 25 December:
        /// the player watches and has no control. The first time there is no way out, only a pause. Once the scene has been watched to the end
        /// there is a way out, and it is written small in the corner. It can be paused either way. The press that began the scene counts for nothing.
        /// </summary>
        public IEnumerator Play(bool seenBefore)
        {
            this.seenBefore = seenBefore && plan.SkippableOnceWatched;
            leave = false; paused = false; away = false; wasDown = true; standing.Held = false;
            float began = Time.realtimeSinceStartup, held = 0;
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " START" + (this.seenBefore ? ", watched before, can be skipped" : ", cannot be skipped") + ". The only control is the pause.");
            game.Sound.Loudness(); // what came before does not count
            director.Play();
            bool skipped = false;
            var loud = new float[plan.shots.Length]; // the loudest moment of each shot; Tools/check-tour.py fails the build if one is silent
            while (!skipped && director.time < plan.seconds - 0.02 && director.state == PlayState.Playing)
            {
                float heldNow = Time.unscaledDeltaTime;
                Watch();
                var now = plan.ShotAt((float)director.time);
                if (!Paused) Look(now);
                Pose(); Sound();
                int shot = System.Array.IndexOf(plan.shots, now);
                loud[shot] = Mathf.Max(loud[shot], game.Sound.Loudness());
                game.Ui.Cut(plan.Black(standing.Now.Seconds), plan.CaptionAt(standing.Now.Seconds), Corner());
                if (Paused) held += heldNow;
                skipped = leave;
                if (skipped) Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " SKIPPED after " + (Time.realtimeSinceStartup - began).ToString("0") + " s, at " + standing.Now.Seconds.ToString("0.0") + " s into the scene, in shot " + now.shot);
                yield return null;
            }
            paused = false; away = false; standing.Held = false; Settle(); // nothing stays held still once the scene is over
            for (float left = skipped ? 0.25f : 0; left > 0; left -= Time.unscaledDeltaTime)
            {
                foreach (var v in voices) v.Source.volume = Mathf.MoveTowards(v.Source.volume, 0, Time.unscaledDeltaTime * 5);
                game.Ui.Cut(Mathf.Max(plan.Black((float)director.time), 1 - left / 0.25f), null, "");
                yield return null;
            }
            game.Ui.Cut(1, null, "");
            string levels = "";
            for (int i = 0; i < loud.Length; i++) levels += ", shot " + plan.shots[i].shot + " " + AudioDirector.Decibels(loud[i]) + " dB";
            string pausedFor = held >= 1 ? ", paused for " + held.ToString("0") + " s" : "";
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + " END after " + (Time.realtimeSinceStartup - began).ToString("0") + " s" + (skipped ? ", skipped, so not remembered as watched" : this.seenBefore ? ", watched again" : ", watched whole for the first time, so it is remembered as watched") + pausedFor + levels);
            if (skipped) game.Skipped(plan.id);
            else if (!this.seenBefore) game.Saw(plan.id, plan.seconds);
        }

        /// <summary>Was the player taking the way out? For the launch check.</summary>
        public bool Leave => leave;

        /// <summary>Is the scene standing still: paused by the player, or the game put behind something else?</summary>
        public bool Paused => paused || away;

        /// <summary>The player holds the scene still, with its sound, or lets it go on. The same moment and the same picture stand while it is held.</summary>
        public void Hold(bool on)
        {
            if (paused == on) return;
            paused = on;
            if (!on) wasDown = true; // the press that lets it go on counts for nothing
            Settle();
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + (on ? " PAUSED at " + standing.Now.Seconds.ToString("0.0") + " s. The scene stands still." : " GOES ON from " + standing.Now.Seconds.ToString("0.0") + " s."));
        }

        /// <summary>The game itself holds the scene still, while it is behind something else, and lets it go on when it is back. Not the player's pause.</summary>
        public void HoldByTheGame(bool on)
        {
            if (away == on || frozen) return;
            away = on;
            Settle();
            Debug.Log("NIGHTPOST CUTSCENE " + plan.id + (on ? " held still by the game, which was put behind something else, at " + standing.Now.Seconds.ToString("0.0") + " s" : " goes on: the game is back"));
        }

        void Settle()
        {
            standing.Held = Paused;
            bool holding = standing.Held;
            if (director.state != PlayState.Playing) return;
            director.playableGraph.GetRootPlayable(0).SetSpeed(holding ? 0 : 1); // Pause() would let go of the camera
            foreach (var v in voices)
            {
                if (holding) { if (v.Source.isPlaying) v.Source.Pause(); }
                else v.Source.UnPause();
            }
        }

        // One frame of what the player may do. Pause always. Leave only in a scene watched before, and only by a fresh press that is not a finger being drawn to look round.
        void Watch()
        {
            bool pausePressed = game.Input.Pressed("Pause") || game.Input.PauseHeldByAFinger;
            bool down = AnythingHeld();
            var finger = Touchscreen.current?.primaryTouch;
            bool looking = finger != null && finger.press.isPressed && Moved(finger);
            bool fresh = down && !wasDown;
            wasDown = down;
            // The press that began the scene counts for nothing in its first half second, and neither does one that was let go in it: the scene begins as if a press were held.
            if (!CutPlan.PressCounts(standing.Now.Seconds)) { if (!down) wasDown = true; return; }
            if (pausePressed && !away) Hold(!paused);
            if (!CutPlan.LeavesNow(seenBefore, fresh, looking) || paused || away) return;
            leave = true;
            if (wasTouched) game.Input.ClearTaps(); // the tap that skipped must not also do something in the town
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

        // What is written small in the corner: the way out, in a scene watched before, or the pause, the first time. The keys are in the data file of the scene and the words in the Names table.
        // They say "pause key" and "hold a finger still", so that one text is true of a keyboard and of a phone alike.
        string Corner()
        {
            string key = plan.CornerText(seenBefore, game.IsTouch, paused);
            if (key.Length == 0) return "";
            string words = GameData.Line(key);
            return key == "cut_pause" || key == "cut_paused" ? words.Replace("{pause}", game.Ui.PauseName()) : words;
        }

        /// <summary>For the launch check: hold still at one moment.</summary>
        public void Freeze(float t, float turn = 0)
        {
            turned = new Vector2(turn, 0);
            if (director.state != PlayState.Playing) director.Play();
            director.playableGraph.GetRootPlayable(0).SetSpeed(0); // Pause() would let go of the camera
            director.time = t;
            frozen = true;
            standing.Held = false;
            standing.Feed(t, turned.x);
            standing.Held = true; // held still, as a pause holds it, so that a tour's picture stays exactly where it was put
            Pose();
            director.Evaluate();
            game.Ui.Cut(plan.Black(t), plan.CaptionAt(t), Corner());
        }

        // Posed from where the scene stands. While it is held, that is the same moment as before, so the picture cannot move.
        void Pose()
        {
            var at = standing.Feed((float)director.time, turned.x);
            turned.x = at.Turn;
            float t = at.Seconds;
            for (int i = 0; i < cameras.Count; i++)
            {
                var s = plan.shots[i];
                float k = Mathf.InverseLerp(s.start, s.end, t);
                var place = Vector3.Lerp(V(s.from), V(s.to), k);
                var cam = cameras[i];
                cam.transform.localPosition = place;
                var ahead = Quaternion.LookRotation(Vector3.Lerp(V(s.lookFrom), V(s.lookTo), k) - place);
                if (s.look > 0) ahead = Quaternion.Euler(0, turned.x, 0) * ahead * Quaternion.Euler(turned.y, 0, 0);
                cam.transform.localRotation = ahead;
                if (s.shake > 0) cam.transform.localPosition = place + new Vector3(Mathf.PerlinNoise(t * 3.1f, 0) - 0.5f, Mathf.PerlinNoise(0, t * 7.3f) - 0.5f, 0) * s.shake;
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

        void Sound()
        {
            float t = standing.Now.Seconds;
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



        static Vector3 V(float[] p) => new Vector3(p[0], p[1], p[2]);

        void OnDestroy()
        {
            if (director != null) { director.Stop(); if (director.playableAsset != null) Destroy(director.playableAsset); }
            if (brain != null) Destroy(brain);
        }
    }
}

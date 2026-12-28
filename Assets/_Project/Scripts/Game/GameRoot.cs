using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.Rendering;

namespace Nightpost.Game
{
    public enum GameMode { Loading, Title, Playing, Paused, Map, Card, Travelling, Cutscene, Caught, Ended }

    /// <summary>
    /// Starts the game in whatever scene is open, owns the story state and runs the main loop.
    /// Main beats fire on arrival, side events on Interact, and both only through their gates.
    /// </summary>
    public sealed class GameRoot : MonoBehaviour
    {
        sealed class JsonCodec : ISaveCodec
        {
            public string Encode(SaveData d) => JsonUtility.ToJson(d, true);
            public SaveData Decode(string t) => JsonUtility.FromJson<SaveData>(t);
        }

        const float EventReach = 5, CallBoxReach = 6, TravelRest = 20;

        public GameMode Mode { get; private set; } = GameMode.Loading;
        public StoryState Story { get; private set; }
        public GateBoard Board { get; private set; }
        public ScareBudget Scares { get; private set; }
        public SaveStore Saves { get; private set; }
        public Prefs Prefs { get; private set; }
        public GameInput Input { get; private set; }
        public World World { get; private set; }
        public PlayerRig Player { get; private set; }
        public Tallyman Tallyman { get; private set; }
        public GameUi Ui { get; private set; }
        public AudioDirector Sound { get; private set; }

        /// <summary>He may not hunt during cards, travel, or the grace period after either.</summary>
        public bool Truce => Mode != GameMode.Playing || Time.time < truceUntil;
        public bool IsTouch => Application.isMobilePlatform;
        /// <summary>The launch check is showing the town. Nothing may happen on its own.</summary>
        public bool Touring;
        /// <summary>Music and town sounds stop, for cutscenes that bring their own.</summary>
        public bool Silent;
        /// <summary>The PC launch check starts a new game in code; normal play never uses this flag.</summary>
        static bool LaunchCheckWanted => Array.IndexOf(Environment.GetCommandLineArgs(), "-launch-check") >= 0;

        readonly Queue<StoryEvent> toShow = new Queue<StoryEvent>();
        float truceUntil, nextPoll, nextTravel, slowTime, frameSum;
        int frames;
        SkyPhase sky;
        QualityTier autoTier;
        readonly ResolutionGovernor resolution = new ResolutionGovernor();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (FindFirstObjectByType<GameRoot>() == null) new GameObject("Game").AddComponent<GameRoot>();
        }

        IEnumerator Start()
        {
            // The game makes its own camera and lights; anything left in the scene would double up.
            foreach (var c in FindObjectsByType<Camera>(FindObjectsSortMode.None)) Destroy(c.gameObject);
            foreach (var l in FindObjectsByType<Light>(FindObjectsSortMode.None)) Destroy(l.gameObject);

            GameData.Use(Tables.Read());
            Prefs = Prefs.Load();
            Input = new GameInput(Prefs.bindings);
            Saves = new SaveStore(Path.Combine(Application.persistentDataPath, "saves"), new JsonCodec());
            Fresh();
            autoTier = QualityPolicy.Pick(SystemInfo.systemMemorySize, SystemInfo.graphicsMemorySize, IsTouch).Tier;

            World = new GameObject("World").AddComponent<World>();
            World.Quality = PlanQuality();
            Atmosphere.Current.Build(World.transform);
            Player = new GameObject("Player", typeof(CharacterController)).AddComponent<PlayerRig>();
            Player.Setup(this);
            Player.transform.position = new Vector3(0, 200, 0);
            Tallyman = new GameObject("Tallyman").AddComponent<Tallyman>();
            Tallyman.Setup(this);
            Ui = gameObject.AddComponent<GameUi>();
            Ui.Setup(this);
            Sound = new GameObject("Sound").AddComponent<AudioDirector>();
            Sound.Setup(this);
            ApplyPrefs();
            Ui.Loading(GameData.Line("waking"));

            yield return World.Build();
            if (!World.Ready) { Ui.Loading("The town could not be built. See the log for the reason."); yield break; }
            Player.Place(World.StopAt("D01"), 60);
            Atmosphere.Current.SetSky(SkyPhase.RoseDusk, 0);
            SetMode(GameMode.Title);
            Debug.Log("NIGHTPOST READY after " + Time.realtimeSinceStartup.ToString("0") + " s on " + SystemInfo.graphicsDeviceType + ", " + PlanQuality().Tier); // Tools/launch-check.sh waits for this
            if (Tour.Wanted) gameObject.AddComponent<Tour>().Run(this);
            else if (LaunchCheckWanted)
            {
                Debug.Log("NIGHTPOST LAUNCH CHECK New game started");
                NewGame();
            }
        }

        void Fresh()
        {
            Scares = new ScareBudget(Scares, Story?.PlayedSeconds ?? 0);
            Story = new StoryState();
            Board = new GateBoard(StoryCatalogue.All);
            // A new game keeps the scenes watched to the end on this machine: once watched, a scene may be skipped. Nothing has fired yet.
            foreach (var scene in Saves.ReadSeen()) { Story.Seen.Add(scene.id); Story.SeenFor[scene.id] = scene.seconds; } // watched to the end in an earlier game: the story knows it as well as the way out does
            if (Tallyman != null) Tallyman.Forget();
            Board.Fired += e => { if (!e.Gate.OpensWhenTheyAreOver || toShow == null) toShow.Enqueue(e); if (e.Id == "M04") truceUntil = Time.time + 12; }; // the first beat is the town's beginning: it is not shown as news
            Board.NotYet += (e, why) => Ui.Toast(e.NotYetHint);
        }

        QualitySettingsPlan PlanQuality() => QualityPolicy.For(Prefs.quality < 0 ? autoTier : (QualityTier)Prefs.quality);

        public void ApplyPrefs()
        {
            AudioListener.volume = Prefs.volume * (IsTouch ? 1 : 0.5f); // the mix is made for -18 LUFS on a phone; PC is played 6 dB lower, at -24
            var q = PlanQuality();
            World.ApplyQuality(q);
            Atmosphere.Current.Configure(Player.View, q);
            QualitySettings.vSyncCount = IsTouch ? 0 : 1;
            Application.targetFrameRate = IsTouch ? (q.Tier >= QualityTier.High ? 60 : 30) : -1;
            Prefs.Save();
        }

        // ---- modes ----

        public void SetMode(GameMode m)
        {
            if (Mode == GameMode.Card && m == GameMode.Playing) truceUntil = Mathf.Max(truceUntil, Time.time + 4);
            Mode = m;
            Time.timeScale = m == GameMode.Playing || m == GameMode.Travelling || m == GameMode.Cutscene || m == GameMode.Caught ? 1 : 0;
            bool free = m != GameMode.Playing && m != GameMode.Travelling && m != GameMode.Cutscene && m != GameMode.Caught;
            Cursor.visible = free;
            Cursor.lockState = free || IsTouch ? CursorLockMode.None : CursorLockMode.Locked;
            Input.ClearTaps();
            Input.TouchMove = Input.TouchLook = Vector2.zero;
            Ui.Show(m);
        }

        public void NewGame()
        {
            Fresh();
            Player.Extinguish();
            StartCoroutine(Opening());
        }

        /// <summary>A new game begins once the player has said yes to it: the scene they chose it with has let go of the button by then, and counts for nothing in the first cutscene.</summary>
        public void AskForNewGame()
        {
            if (Saves.Read(SaveStore.AutoSlot, out _) == null) NewGame();
            else Ui.AskToStartAgain();
        }

        /// <summary>
        /// A new game: from the title, or from a game in the town in which the player has not taken a step yet. The story begins anew, with the opening watched again from its first picture.
        /// </summary>
        public void StartAgain()
        {
            if (Tallyman != null) Tallyman.Dismiss();
            NewGame();
        }

        // The opening plays on every new game. The town loads behind it. The first time there is no way out of a scene but its pause; once watched, it may be skipped. Each carries the story on when it is over.
        IEnumerator Opening()
        {
            var home = World.StopAt(HaltDistrict);
            foreach (string id in OpeningScenes)
            {
                var plan = Cutscene.Read(id);
                if (plan == null) { Debug.LogError("NIGHTPOST CUTSCENE " + id + " is named in the data table and has no file. Left out of the opening."); continue; }
                bool seen = Seen(id); // watched to the end on this machine before: only then does it have a way out
                yield return Stage(home, id);
                yield return cutscene.Play(seen);
                Strike();
                SceneOver(id);
                AutosaveAfter(id); // the owner's law: the autosave goes at the end of a cutscene, and nowhere else
            }
            yield return Arrive(home, 60);
        }

        /// <summary>The night before, and the ride down, in order. The data table names them; each has its own file, shot list and set.</summary>
        public static string[] OpeningScenes => StoryCatalogue.OpeningScenes;
        public static string HaltDistrict = "D01";

        /// <summary>Has this scene been watched to the end on this machine? Only then does it have a way out.</summary>
        public bool Seen(string scene) => Story.Seen.Contains(scene);

        /// <summary>The scene was watched to the end for the first time. It is remembered for the next time, on this machine, in the one file kept for that, and never in a save.</summary>
        public void Saw(string scene, float seconds)
        {
            Story.Seen.Add(scene);
            if (!Story.SeenFor.TryGetValue(scene, out float before) || seconds > before) Story.SeenFor[scene] = seconds;
            Saves.RememberWatched(scene, seconds);
            Debug.Log("NIGHTPOST CUTSCENE " + scene + " SEEN. This machine has watched it " + Story.SeenFor[scene].ToString("0.#") + " s, and remembers it for the next time.");
        }

        /// <summary>The player took the way out of a scene watched before. It is marked so, and the machine does not remember it as watched.</summary>
        public void Skipped(string scene)
        {
            Story.Skipped.Add(scene);
            Debug.Log("NIGHTPOST CUTSCENE " + scene + " SKIPPED, so not remembered as watched");
        }

        /// <summary>
        /// A cutscene is over. The scene is marked watched or skipped, and the story goes on from it: its own event has fired, and so has whatever it opens, wherever the player is.
        /// Its card is left waiting; it comes up once there is a screen for it, which is after the scene has been struck.
        /// </summary>
        void SceneOver(string scene)
        {
            int fired = Board.CutsceneOver(scene, Story);
            var own = StoryCatalogue.EventOf(scene);
            Debug.Log("NIGHTPOST STORY " + scene + " is over: " + fired + " event" + (fired == 1 ? "" : "s") + " fired" + (own != null ? ", its own " + own.Id : "") + ". Objective: " + Objective());
        }

        /// <summary>
        /// The owner's cutscene law of 25 December: the autosave goes only at the end of a cutscene. The story table says which scene has one.
        /// Never during a scene, never at its start: the autosave before a scene stays what it was until the scene is over.
        /// </summary>
        void AutosaveAfter(string scene)
        {
            if (!CutscenePlaces.SavesWhenOver(scene)) { Debug.Log("NIGHTPOST CUTSCENE " + scene + " is over. The story table has no autosave after it, so nothing was saved."); return; }
            Save(SaveStore.AutoSlot); // after a cutscene
            Debug.Log("NIGHTPOST CUTSCENE " + scene + " is over. Autosaved after a cutscene.");
        }

        Cutscene cutscene;

        IEnumerator Stage(Vector3 next, string id)
        {
            SetMode(GameMode.Cutscene);
            Silent = true;
            Tallyman.Dismiss();
            Player.Place(next, 60);
            yield return null; // the black screen is up before the set is built
            Atmosphere.Current.SetSky(SkyPhase.DeepBlue, 0);
            cutscene = new GameObject("Cutscene").AddComponent<Cutscene>();
            cutscene.Build(this, id);
        }

        void Strike()
        {
            Atmosphere.Current.ClearAir(0); Destroy(cutscene.gameObject); cutscene = null; Silent = false;
            World.Settle(); // the cutscene's camera stood half a kilometre above the town
        }

        /// <summary>For the launch check: every shot of the opening, held still past its middle, and what is behind the player where they may turn round.</summary>
        public IEnumerator Rehearse(System.Func<string, IEnumerator> stop)
        {
            foreach (string id in OpeningScenes)
            {
                yield return Stage(World.StopAt("D01"), id);
                foreach (var s in cutscene.Plan.shots)
                {
                    cutscene.Freeze(Mathf.Lerp(s.start, s.end, 0.72f)); yield return stop(id + "-shot" + s.shot);
                }
                Strike();
            }
        }


        string FiredBeats()
        {
            var order = new List<string>();
            foreach (var e in StoryCatalogue.Main) if (Board.StatusOf(e.Id) == GateStatus.Fired) order.Add(e.Id);
            return order.Count == 0 ? "nothing" : string.Join(", ", order);
        }

        public void Load(int slot)
        {
            var data = Saves.Read(slot, out bool backup);
            if (data == null) { Ui.Toast("That save could not be read."); return; }
            var scares = Scares; double at = Story.PlayedSeconds;
            Fresh();
            // What was watched to the end on this machine is remembered besides the saves, and a skip never is. Fresh() has told the story of it already.
            var opened = new List<StoryEvent>();
            Saves.Restore(data, Story, Board, Scares, opened); // the same door every test of a save goes through
            // Whatever the save has just opened, its card is shown: the save did not list it, or it opens by itself as the town begins.
            foreach (var e in opened) if (!toShow.Contains(e)) toShow.Enqueue(e);
            foreach (var e in Board.OpenedByTheSave) if (!toShow.Contains(e)) toShow.Enqueue(e);
            Scares.KeepGap(scares, at, Story.PlayedSeconds);
            Player.Extinguish();
            if (backup) Ui.Toast("That save was damaged, so the backup was used.");
            // Height comes from the ground, so saves survive changes to the terrain.
            StartCoroutine(Arrive(new Vector3(data.x, World.Surface(data.x, data.z), data.z), data.yaw, true));
        }

        public void Save(int slot, bool quiet = true)
        {
            var d = SaveData.Capture(Story, Board, Scares, ScenesSeen());
            foreach (var kv in Story.SeenFor) d.sceneSeconds.Add(new SeenScene { id = kv.Key, seconds = kv.Value });
            d.skippedScenes = new List<string>(Story.Skipped); d.skippedScenes.Sort(StringComparer.Ordinal);
            var p = Player.transform.position;
            d.x = p.x; d.y = p.y; d.z = p.z; d.yaw = Player.Yaw; d.place = PlaceName(p);
            try { Saves.Write(slot, d); }
            catch (IOException e) { Debug.LogException(e); Ui.Toast("Could not save. Check free storage."); return; }
            Ui.Toast(quiet ? "Saving..." : "Saved to slot " + slot + ".");
        }

        public static string PlaceName(Vector3 p)
        {
            District best = null; float d = float.MaxValue;
            foreach (var t in TownPlan.Districts) { float v = t.DistanceTo(p.x, p.z); if (v < d) { d = v; best = t; } }
            return d < 25 ? best.Name : "Near " + best.Name;
        }

        /// <summary>May the player start the game again from here without losing a step? In the town, before anything of the story has happened but the end of the opening.</summary>
        public bool CanStartAgain => Mode == GameMode.Playing && !Touring && Story != null && Board != null && StoryCatalogue.MayStartAgain(Board, Story);

        /// <summary>
        /// Back to the title. Nothing is saved here. The owner's cutscene law of 25 December: the autosave goes only at the end of a cutscene,
        /// so the town's autosave stays where the last cutscene left it, and "Save" in the pause menu writes slots 1 to 3.
        /// </summary>
        public void QuitToTitle() { SetMode(GameMode.Title); }

        string[] ScenesSeen() { var ids = new List<string>(Story.Seen); ids.Sort(StringComparer.Ordinal); return ids.ToArray(); }

        /// <summary>
        /// Takes out of the story what the last scene gave. For the launch check only, to see the scene's autosave undo a scene that was skipped after it was watched once.
        /// </summary>
        public void UndoTheLastSceneForTheCheck(string scene)
        {
            var e = StoryCatalogue.EventOf(scene);
            if (e == null) return;
            e.TakeBack(Story);
            Debug.Log("NIGHTPOST CHECK " + e.Id + " taken back: in hand " + (Story.Items.Count == 0 ? "nothing" : string.Join(", ", Story.Items)) + ", flag " + StoryCatalogue.OpeningFlag + " " + (Story.Flags.Contains(StoryCatalogue.OpeningFlag) ? "set" : "not set"));
        }


        // ---- the telephone line ----

        public bool Knows(District d) => Story.Flags.Contains("stop_" + d.Id);

        /// <summary>Why the Exchange will not connect the player, or null if it will.</summary>
        public string TravelBlocker(District d)
        {
            if (!Story.Flags.Contains("line_open")) return GameData.Line("travel_line_dead");
            if (!Knows(d)) return GameData.Line("travel_unknown");
            if (Tallyman.Hunting) return GameData.Line("travel_hunted");
            if (NearestCallBox() == null) return GameData.Line("travel_no_box");
            if (Time.time < nextTravel) return GameData.Line("travel_wait");
            return null;
        }

        District NearestCallBox()
        {
            foreach (var d in TownPlan.Districts)
            {
                TownPlan.Stop(d, out float x, out float z);
                if (World.Flat(Player.transform.position, new Vector3(x, 0, z)) < CallBoxReach) return d;
            }
            return null;
        }

        public void Travel(District d)
        {
            string no = TravelBlocker(d);
            if (no != null) { Ui.Toast(no); return; }
            nextTravel = Time.time + TravelRest;
            Sfx.Play("phone_ring", 0.8f);
            StartCoroutine(Arrive(World.StopAt(d.Id), Player.Yaw));
        }

        /// <summary>For the launch check: stand at a place under a given sky.</summary>
        public IEnumerator Visit(Vector3 at, float yaw, SkyPhase phase)
        {
            yield return Arrive(at, yaw);
            sky = phase;
            Atmosphere.Current.SetSky(phase, 0);
        }

        // The player is set down somewhere in the town. Nothing is saved here: the autosave goes only at the end of a cutscene. loaded: a save has just been put in, and what it has opened fires now.
        IEnumerator Arrive(Vector3 at, float yaw, bool loaded = false)
        {
            SetMode(GameMode.Travelling);
            Ui.Loading(loaded ? GameData.Line("travelling") : GameData.Line("arriving"));
            Tallyman.Dismiss();
            sky = Story.Sky;
            Atmosphere.Current.SetSky(sky, 0);
            float giveUp = Time.realtimeSinceStartup + 20;
            do { World.Follow(at); yield return null; } while (!World.IsFilled(at) && Time.realtimeSinceStartup < giveUp);
            Player.Place(at, yaw);
            yield return new WaitForSecondsRealtime(0.4f);
            truceUntil = Time.time + 8;
            SetMode(GameMode.Playing);
            // A loaded save may open what its scenes have opened, and whatever fires now does so with the player standing in the town.
            if (loaded) { Board.CatchUp(Story); ShowWaitingCard(); }
        }

        // ---- loop ----

        void Update()
        {
            if (Player == null || Ui == null || !World.Ready) return;
            if (Mode == GameMode.Paused || Mode == GameMode.Map)
            {
                bool back = Input.Pressed("Pause") | (Input.Pressed("Map") && Mode == GameMode.Map);
                if (back && !Ui.Rebinding) SetMode(GameMode.Playing);
                return;
            }
            if (Mode == GameMode.Title || Mode == GameMode.Cutscene) { World.Follow(Player.transform.position); return; }
            if (Mode != GameMode.Playing) return;
            if (Touring) { World.Follow(Player.transform.position); return; }

            Story.Tick(Time.deltaTime);
            World.Follow(Player.transform.position);
            if (Story.Sky != sky) { sky = Story.Sky; Atmosphere.Current.SetSky(sky, 20); } // the town goes from one phase of the night to the next, and nothing is saved: see AutosaveAfter
            Recover(Time.deltaTime);
            WatchFrameRate();

            if (Input.Pressed("Pause")) { SetMode(GameMode.Paused); return; }
            if (Input.Pressed("Map")) { SetMode(GameMode.Map); return; }
            bool interact = Input.Pressed("Interact");
            if (Time.time >= nextPoll || interact) { nextPoll = Time.time + 0.2f; Look(interact); }
            if (Mode != GameMode.Playing) return;

            if (ShowWaitingCard()) return;
            if (Story.Part == 2 && Story.SecondsIntoPart >= StoryClock.PartSeconds && !Story.Flags.Contains("finale")) { End(false, true); return; }
        }

        void Recover(float dt)
        {
            if (Tallyman.Hunting) return;
            if (World.NearLamp(Player.transform.position, 7)) { Story.Vitals.Steady(2.5f * dt); Story.Vitals.Heal(1.2f * dt); }
            else if (!Player.LampOn) Story.Vitals.Unnerve(0.12f * dt);
        }

        void Look(bool interact)
        {
            var p = Player.transform.position;
            string prompt = "";
            var box = NearestCallBox();
            if (box != null)
            {
                Story.Flags.Add("stop_" + box.Id);
                if (Story.Flags.Contains("line_open")) prompt = GameData.Line("use_call_box");
            }
            StoryEvent side = null;
            foreach (var e in Board.All)
            {
                if (Board.StatusOf(e.Id) == GateStatus.Fired || World.Flat(p, new Vector3(e.X, 0, e.Z)) > EventReach) continue;
                if (!e.SideEvent) { if (Board.Arrive(e.Id, Story)) return; }
                else if (e.Gate.IsOpen(Story)) side = e;
                else Board.Arrive(e.Id, Story); // records PENDING and hints once
            }
            Board.Refresh(Story);
            if (Mode == GameMode.Card) return;
            if (side != null && !Tallyman.Hunting) prompt = side.Title;
            Ui.Prompt(prompt);
            if (!interact || prompt.Length == 0) return;
            if (side != null && !Tallyman.Hunting) Board.Arrive(side.Id, Story);
            else SetMode(GameMode.Map);
        }

        /// <summary>
        /// Shows the card of the next beat that has fired, if there is one and the player is standing in the town. Says whether it did.
        /// Its card is shown before anything else in the town happens, the first time they walk as well as after a scene or a load.
        /// </summary>
        bool ShowWaitingCard()
        {
            if (toShow.Count == 0 || Mode != GameMode.Playing) return false;
            Ui.Card(toShow.Dequeue());
            return true;
        }

        /// <summary>Called by the UI when a story card is closed.</summary>
        public void CardClosed(StoryEvent e)
        {
            if (StoryCatalogue.IsFinal(e.Id)) return; // the last card asks for a choice and calls End
            SetMode(GameMode.Playing);
            Board.Refresh(Story);
            // No save here. The owner's cutscene law of 25 December: the autosave goes only at the end of a cutscene. This card was shown once the cutscene that raised it was over,
            // and that was when the game saved; the next autosave comes with the next cutscene, if the story table gives it one.
        }

        public void End(bool burnedLedger, bool outOfTime)
        {
            // A deadline must not invent an ending before the final choice exists.
            // The M13 buttons call End directly and remain the explicit choice path.
            if (outOfTime && (Story == null || !Story.Flags.Contains("finale")))
            {
                Debug.LogWarning("NIGHTPOST ENDING Automatic ending blocked: finale is incomplete.");
                return;
            }
            // No save here: the autosave stays just before the last card, so the other ending is one Continue away.
            Ui.Ending(EndingRules.Resolve(Story, burnedLedger, outOfTime));
            SetMode(GameMode.Ended);
        }

        /// <summary>He caught the player. It costs health and nerve, and at zero the last autosave is loaded.</summary>
        public void Claimed()
        {
            Story.Vitals.Hurt(35);
            Story.Vitals.Unnerve(30);
            Story.Vitals.Steady(Mathf.Max(0, 40 - Story.Vitals.Nerve)); // or he would be back at once
            if (Story.Vitals.Health <= 0)
            {
                Ui.Toast(GameData.Line("caught"));
                if (Saves.Read(SaveStore.AutoSlot, out _) != null) { Load(SaveStore.AutoSlot); Story.Vitals.Steady(100); Story.Vitals.Heal(60); }
                else StartCoroutine(StartOver());
                return;
            }
            District best = TownPlan.Districts[1]; float d = float.MaxValue;
            foreach (var t in TownPlan.Districts)
            {
                if (!Knows(t)) continue;
                float v = World.Flat(Player.transform.position, World.StopAt(t.Id));
                if (v < d) { d = v; best = t; }
            }
            Ui.Toast(GameData.Line("woken"));
            StartCoroutine(Arrive(World.StopAt(best.Id), Player.Yaw));
        }

        // Without a save to go back to, the story begins again with its opening, as a new game does. The game has no other place to begin a story: its autosave comes at the end of a cutscene.
        IEnumerator StartOver() { NewGame(); yield break; }

        // On automatic quality, ten slow seconds in a row drop one tier.
        void WatchFrameRate()
        {
            frameSum += Time.unscaledDeltaTime; frames++;
            if (frameSum < 1) return;
            float average = frameSum / frames;
            slowTime = average > 1f / 25 ? slowTime + frameSum : 0;
            frameSum = 0; frames = 0;
            if (IsTouch)
            {
                float was = resolution.Scale, scale = resolution.Feed(average, 1f / Application.targetFrameRate);
                if (scale != was) ScalableBufferManager.ResizeBuffers(scale, scale);
            }
            if (Prefs.quality >= 0 || autoTier == QualityTier.Low || slowTime < 10) return;
            slowTime = 0;
            autoTier--;
            ApplyPrefs();
            Ui.Toast("Quality lowered to keep the game smooth.");
        }

        public string Objective()
        {
            var now = StoryCatalogue.Objective(Board);
            return now ?? GameData.Line("first_objective");
        }

        public StoryEvent NextBeat()
        {
            foreach (var e in StoryCatalogue.Main) if (Board.StatusOf(e.Id) != GateStatus.Fired) return e;
            return null;
        }

        /// <summary>
        /// The game was put behind something else, or came back. In the town it pauses, and nothing is saved: the owner's law is that the autosave goes only at the end of a cutscene.
        /// In a cutscene the scene stands still while the game is away, and goes on when it is back; the player has paused it, and the first time that is all they can do.
        /// </summary>
        void OnApplicationPause(bool paused)
        {
            if (Mode == GameMode.Cutscene) { if (cutscene != null && !Touring) cutscene.HoldByTheGame(paused); return; }
            if (!paused || Mode != GameMode.Playing || World == null || !World.Ready) return;
            SetMode(GameMode.Paused);
        }

        void OnDestroy() { Time.timeScale = 1; Input?.Dispose(); }
    }
}

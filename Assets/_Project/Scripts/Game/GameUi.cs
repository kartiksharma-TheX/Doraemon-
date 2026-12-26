using System;
using System.Collections.Generic;
using Nightpost.Core;
using UnityEngine;
using UnityEngine.Accessibility;
using UnityEngine.InputSystem;
using UnityEngine.UIElements;

namespace Nightpost.Game
{
    /// <summary>All screens, built in code with UI Toolkit: title, HUD, map, story cards, pause, settings, saves, endings.</summary>
    public sealed class GameUi : MonoBehaviour
    {
        static readonly Color Ink = new Color(0.05f, 0.045f, 0.07f, 0.94f), Paper = new Color(0.93f, 0.88f, 0.8f),
            Faint = new Color(0.93f, 0.88f, 0.8f, 0.62f), Rust = new Color(0.72f, 0.3f, 0.22f), Line = new Color(0.93f, 0.88f, 0.8f, 0.22f);

        public bool Rebinding { get; private set; }

        GameRoot game;
        VisualElement root, safe, hud, screen, toastBox, health, nerve, stamina, shade, lids;
        Label clock, objective, prompt, toast;
        TouchControls touch;
        float toastUntil, blinkUntil;
        bool launchCheckMode;
        AccessibilityHierarchy launchHierarchy;
        AccessibilityNode launchNewGame;

        public void Setup(GameRoot g)
        {
            game = g;
            launchCheckMode = Array.IndexOf(Environment.GetCommandLineArgs(), "-launch-check") >= 0;
            var panel = ScriptableObject.CreateInstance<PanelSettings>();
            panel.themeStyleSheet = Resources.Load<ThemeStyleSheet>("NightpostTheme");
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution = new Vector2Int(1920, 1080);
            panel.match = 1;
            var doc = new GameObject("UI").AddComponent<UIDocument>();
            doc.panelSettings = panel;
            root = doc.rootVisualElement;
            root.style.color = Paper;
            root.style.flexGrow = 1;

            shade = Pane(root); shade.pickingMode = PickingMode.Ignore;
            safe = Pane(root); safe.pickingMode = PickingMode.Ignore;
            safe.RegisterCallback<GeometryChangedEvent>(e => FitSafeArea());
            root.RegisterCallback<GeometryChangedEvent>(e => FitSafeArea());
            BuildHud();
            screen = Pane(root);
            toastBox = new VisualElement { pickingMode = PickingMode.Ignore };
            toastBox.style.position = Position.Absolute; toastBox.style.left = 0; toastBox.style.right = 0; toastBox.style.top = 90; toastBox.style.alignItems = Align.Center;
            toast = Text(toastBox, "", 26);
            toast.style.backgroundColor = Ink; Pad(toast, 12, 24); toast.pickingMode = PickingMode.Ignore; toast.visible = false;
            root.Add(toastBox);
            lids = Pane(root); lids.pickingMode = PickingMode.Ignore; lids.style.backgroundColor = Color.black; lids.style.display = DisplayStyle.None;
        }

        void FitSafeArea()
        {
            float w = root.resolvedStyle.width, h = root.resolvedStyle.height;
            if (float.IsNaN(w) || Screen.width <= 0 || Screen.height <= 0) return;
            var s = Screen.safeArea;
            safe.style.left = s.xMin / Screen.width * w; safe.style.right = (1 - s.xMax / Screen.width) * w;
            safe.style.bottom = s.yMin / Screen.height * h; safe.style.top = (1 - s.yMax / Screen.height) * h;
        }

        // ---- HUD ----

        void BuildHud()
        {
            hud = Pane(safe); hud.pickingMode = PickingMode.Ignore;
            if (game.IsTouch) { touch = new TouchControls(game); hud.Add(touch); }
            var top = new VisualElement { pickingMode = PickingMode.Ignore };
            top.style.position = Position.Absolute; top.style.left = 36; top.style.top = 28;
            hud.Add(top);
            clock = Text(top, "", 40);
            objective = Text(top, "", 24); objective.style.color = Faint; objective.style.maxWidth = 620;
            health = Bar(top, Rust); nerve = Bar(top, new Color(0.5f, 0.6f, 0.82f)); stamina = Bar(top, new Color(0.8f, 0.72f, 0.45f));
            var low = new VisualElement { pickingMode = PickingMode.Ignore };
            low.style.position = Position.Absolute; low.style.left = 0; low.style.right = 0; low.style.bottom = 120; low.style.alignItems = Align.Center;
            hud.Add(low);
            prompt = Text(low, "", 28); prompt.style.unityTextAlign = TextAnchor.MiddleCenter;
        }

        VisualElement Bar(VisualElement to, Color c)
        {
            var back = new VisualElement { pickingMode = PickingMode.Ignore };
            back.style.width = 220; back.style.height = 7; back.style.marginTop = 9; back.style.backgroundColor = Line;
            var fill = new VisualElement(); fill.style.height = 7; fill.style.backgroundColor = c;
            back.Add(fill); to.Add(back);
            return fill;
        }

        void Update()
        {
            if (game == null) return;
            if (blinkUntil > 0 && Time.unscaledTime > blinkUntil) { blinkUntil = 0; Lids(false); }
            if (toast.visible && Time.unscaledTime > toastUntil) toast.visible = false;
            if (game.Mode != GameMode.Playing) return;
            hud.style.opacity = game.Touring ? 0 : 1;
            var v = game.Story.Vitals;
            clock.text = StoryClock.Label(game.Story.Minute);
            objective.text = game.Objective();
            health.style.width = Length.Percent(v.Health); nerve.style.width = Length.Percent(v.Nerve); stamina.style.width = Length.Percent(v.Stamina);
            shade.style.backgroundColor = new Color(0.02f, 0, 0.03f, Mathf.InverseLerp(45, 0, v.Nerve) * 0.5f);
        }

        public void Prompt(string text)
            => prompt.text = text.Length > 0 ? (game.IsTouch ? text : text + "  [" + Key("Interact") + "]") : game.Player.Hidden ? "Hidden" : "";

        /// <summary>The player's own words for the pause button, on the device they play on: "Esc" for a key, "Start" on a pad, "Pause" on a phone.</summary>
        string Key(string action) => game.Input.Map.FindAction(action, true).GetBindingDisplayString(0);

        public string PauseName()
        {
            var controls = game.Input.Map.FindAction("Pause", true).controls;
            return controls.Count > 0 ? controls[0].displayName : "Esc"; // "Esc" for a key, "Start" for a pad
        }

        public void Toast(string text) { toast.text = text; toast.visible = true; toastUntil = Time.unscaledTime + 3.2f; }

        /// <summary>The player's eyes, shut or open: over everything else on the screen.</summary>
        public void Lids(bool shut) => lids.style.display = shut ? DisplayStyle.Flex : DisplayStyle.None;

        public void Blink() { Lids(true); blinkUntil = Time.unscaledTime + 0.13f; }

        // ---- screens ----

        public void Show(GameMode m)
        {
            ClearLaunchCheckAccessibility();
            Rebinding = false;
            touch?.LetGo();
            hud.visible = m == GameMode.Playing;
            hud.style.display = m == GameMode.Playing ? DisplayStyle.Flex : DisplayStyle.None;
            if (m == GameMode.Playing) Blank(false);
            else if (m == GameMode.Travelling) Blank(!game.Touring); // the tour takes pictures of the street itself
            else if (m == GameMode.Title) Title();
            else if (m == GameMode.Paused) Pause();
            else if (m == GameMode.Map) Map();
            else if (m == GameMode.Cutscene) CutScreen();
        }

        // ---- cutscenes ----

        VisualElement curtain, whiteCurtain, barTop, barBottom;
        Label cutTitle, cutLine, cutHint;

        void CutScreen()
        {
            Blank(true);
            screen.Clear();
            screen.style.backgroundColor = Color.clear;
            curtain = Pane(screen); curtain.style.backgroundColor = Color.black;
            barTop = Pane(screen); barTop.style.backgroundColor = Color.black; barTop.style.bottom = StyleKeyword.Auto;
            barBottom = Pane(screen); barBottom.style.backgroundColor = Color.black; barBottom.style.top = StyleKeyword.Auto;
            whiteCurtain = Pane(screen); whiteCurtain.style.backgroundColor = Color.white; whiteCurtain.style.opacity = 0; whiteCurtain.pickingMode = PickingMode.Ignore;
            var middle = Pane(screen); middle.style.justifyContent = Justify.Center; middle.style.alignItems = Align.Center;
            cutTitle = Text(middle, "", 42); cutTitle.style.maxWidth = 1100; cutTitle.style.unityTextAlign = TextAnchor.MiddleCenter;
            var low = Pane(screen); low.style.top = StyleKeyword.Auto; low.style.bottom = 150; low.style.alignItems = Align.Center;
            cutLine = Text(low, "", 34); cutLine.style.maxWidth = 1300; cutLine.style.unityTextAlign = TextAnchor.MiddleCenter;
            cutLine.style.textShadow = new TextShadow { offset = new Vector2(0, 2), blurRadius = 6, color = Color.black };
            var corner = Pane(screen); corner.style.top = StyleKeyword.Auto; corner.style.bottom = 40; corner.style.right = 60; corner.style.alignItems = Align.FlexEnd;
            cutHint = Text(corner, "", 26);
            Cut(1, null, "");
        }

        /// <summary>
        /// One frame of a cutscene's screen: how black it is, what is written on it, and what is written small in the corner (the words themselves, "" for nothing).
        /// The letterbox is 2.39 to 1 and the subtitles are always on: the owner's cutscene law of 25 December.
        /// </summary>
        public void Cut(float black, CutCaption caption, string corner, float white = 0)
        {
            curtain.style.opacity = black;
            whiteCurtain.style.opacity = white;
            float w = root.resolvedStyle.width, h = root.resolvedStyle.height;
            float bar = CutPlan.BarHeight(w, h);
            barTop.style.height = bar; barBottom.style.height = bar;
            bool title = caption != null && caption.style == "title";
            string speaker = caption != null && !string.IsNullOrEmpty(caption.speaker) ? GameData.Name(caption.speaker).ToUpperInvariant() + ": " : "";
            cutTitle.text = title ? GameData.Line(caption.line) : "";
            if (title && caption.speaker != "narration" && speaker.Length > 0) cutTitle.text = speaker + cutTitle.text;
            cutLine.text = caption != null && !title ? speaker + GameData.Line(caption.line) : "";
            cutHint.text = corner;
            cutHint.style.opacity = corner.Length > 0 ? 0.8f : 0;
        }

        VisualElement Blank(bool on, bool scroll = false)
        {
            screen.Clear();
            screen.style.display = on ? DisplayStyle.Flex : DisplayStyle.None;
            screen.style.backgroundColor = Ink;
            if (!on) return screen;
            VisualElement column = scroll ? new ScrollView() : new VisualElement();
            column.style.flexGrow = 1;
            Pad(column, 70, 120);
            screen.Add(column);
            return column;
        }

        public void Loading(string text)
        {
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            Text(c, text, 44);
            var tip = Text(c, GameData.Line("loading_tip"), 24); tip.style.color = Faint;
        }

        void Title()
        {
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            Text(c, GameData.Name("title").ToUpperInvariant(), 104).style.letterSpacing = 14;
            Text(c, GameData.Line("tagline"), 30).style.color = Faint;
            Gap(c, 40);
            var auto = game.Saves.Read(SaveStore.AutoSlot, out _);
            if (auto != null) Button(c, "Continue", () => game.Load(SaveStore.AutoSlot));
            ExposeNewGameForLaunchCheck(Button(c, "New game", game.AskForNewGame));
            Button(c, "Load", () => Slots(false, Title));
            Button(c, "Settings", () => Settings(Title));
            Button(c, "How to play", () => HowTo(Title));
            if (!game.IsTouch) Button(c, "Quit", Application.Quit);
        }

        // Unity 6.3 exposes UI Toolkit buttons to Windows UI Automation only through an accessibility node.
        // Keep that test-only node out of normal play; the PC launcher passes -launch-check.
        void ExposeNewGameForLaunchCheck(Button button)
        {
            if (!launchCheckMode) return;
            ClearLaunchCheckAccessibility();
            button.name = "New game";
            launchHierarchy = new AccessibilityHierarchy();
            launchNewGame = launchHierarchy.AddNode(button.text);
            launchNewGame.role = AccessibilityRole.Button;
            launchNewGame.state = button.enabledSelf ? AccessibilityState.None : AccessibilityState.Disabled;
            launchNewGame.frameGetter = () =>
            {
                if (button.panel == null) return new Rect();
                var bounds = button.worldBound;
                float scale = button.panel.scaledPixelsPerPoint;
                return new Rect(bounds.position * scale, bounds.size * scale);
            };
            launchNewGame.invoked += () =>
            {
                if (button == null || !button.enabledSelf) return false;
                using (var evt = NavigationSubmitEvent.GetPooled())
                {
                    evt.target = button;
                    button.SendEvent(evt);
                }
                return true;
            };
            AssistiveSupport.screenReaderStatusOverride = AssistiveSupport.ScreenReaderStatusOverride.ForceEnabled;
            AssistiveSupport.activeHierarchy = launchHierarchy;
            Debug.Log("NIGHTPOST LAUNCH CHECK New game button ready");
        }

        void ClearLaunchCheckAccessibility()
        {
            if (launchHierarchy == null) return;
            AssistiveSupport.activeHierarchy = null;
            launchHierarchy.Clear();
            launchHierarchy = null;
            launchNewGame = null;
            AssistiveSupport.screenReaderStatusOverride = AssistiveSupport.ScreenReaderStatusOverride.OSDriven;
        }

        void Pause()
        {
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            Text(c, "Paused", 60);
            Text(c, "Chapter " + game.Story.Chapter + "   " + StoryClock.Label(game.Story.Minute) + "   " + Played(game.Story.PlayedSeconds), 24).style.color = Faint;
            Gap(c, 26);
            Button(c, "Resume", () => game.SetMode(GameMode.Playing));
            Button(c, "Save", () => Slots(true, Pause));
            Button(c, "Load", () => Slots(false, Pause));
            Button(c, "Settings", () => Settings(Pause));
            Button(c, "How to play", () => HowTo(Pause));
            if (game.CanStartAgain) Small(c, GameData.Line("start_again"), () => Confirm(GameData.Line("start_again_ask"), game.StartAgain, Pause));
            Button(c, "Quit to title", game.QuitToTitle);
        }

        void HowTo(Action back)
        {
            var c = Blank(true, true);
            Text(c, "How to play", 50);
            for (int i = 1; i <= 7; i++) { var t = Text(c, GameData.Line("howto_" + i), 27); t.style.marginTop = 16; t.style.maxWidth = 1100; }
            Gap(c, 26);
            Button(c, "Back", back);
        }

        /// <summary>The question before a new game replaces the autosave. In a scene of its own, so that the button that is pressed to say yes is gone before the first cutscene begins.</summary>
        public void AskToStartAgain() => Confirm(GameData.Line("start_again_ask"), game.NewGame, Title);

        void Confirm(string question, Action yes, Action no)
        {
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            Text(c, question, 34).style.maxWidth = 1000;
            Gap(c, 26);
            Button(c, "Yes", yes); Button(c, "No", no);
        }

        void Slots(bool saving, Action back)
        {
            var c = Blank(true, true);
            Text(c, saving ? "Save" : "Load", 50);
            Gap(c, 14);
            for (int i = saving ? 1 : 0; i < SaveStore.SlotCount; i++)
            {
                int slot = i;
                var d = game.Saves.Read(slot, out _);
                string name = slot == 0 ? "Autosave" : "Slot " + slot;
                string info = d == null ? "empty" : "Chapter " + d.chapter + ", " + d.place + ", " + StoryClock.Label(StoryClock.MinuteAt(d.chapter <= 3 ? 1 : 2, d.secondsIntoPart)) + ", played " + Played(d.playedSeconds) + (GameRoot.OpeningScenes.Length > 0 && !d.flags.Contains(StoryCatalogue.OpeningFlag) ? ", opening not finished" : "");
                var row = Row(c); row.style.alignItems = Align.FlexStart;
                var pick = Row(row); pick.style.width = 980;
                Button(pick, name + ": " + info, () =>
                {
                    if (!saving) { if (d != null) game.Load(slot); return; }
                    Action write = () => { game.Save(slot, false); Slots(true, back); };
                    if (d == null) write(); else Confirm("Overwrite slot " + slot + "?", write, () => Slots(true, back));
                }).style.width = 980;
                if (d != null) { var drop = Row(row); Button(drop, "Delete", () => Confirm("Delete " + name.ToLowerInvariant() + "? This cannot be undone.", () => { game.Saves.Delete(slot); Slots(saving, back); }, () => Slots(saving, back))).style.width = 150; }
            }
            Gap(c, 20);
            // The opening cannot be skipped from here, or anywhere: the owner's cutscene law of 25 December, the first time there is no way out but the pause.
            Button(c, "Back", back);
        }

        static string Played(double s) => (int)(s / 60) + " min";

        void Settings(Action back)
        {
            var c = Blank(true, true);
            var p = game.Prefs;
            Text(c, "Settings", 50);
            Choice(c, "Quality", new[] { "Auto", "Low", "Medium", "High", "Ultra" }, p.quality + 1, i => p.quality = i - 1);
            Slide(c, "Volume", 0, 1, p.volume, v => p.volume = v);
            Slide(c, "Look speed", 0.2f, 3, p.lookSpeed, v => p.lookSpeed = v);
            Slide(c, "Field of view", 55, 100, p.fieldOfView, v => p.fieldOfView = v);
            Slide(c, "Text size", 0.85f, 1.5f, p.textScale, v => p.textScale = v);
            Choice(c, "Invert look up and down", new[] { "Off", "On" }, p.invertY ? 1 : 0, i => p.invertY = i == 1);
            Choice(c, "Invert look left and right", new[] { "Off", "On" }, p.invertX ? 1 : 0, i => p.invertX = i == 1);
            Choice(c, "Run", new[] { "Hold", "Toggle" }, p.runToggles ? 1 : 0, i => { p.runToggles = i == 1; game.Input.TouchRun = false; });
            Gap(c, 20);
            Action done = () => { game.ApplyPrefs(); back(); };
            if (game.IsTouch) Button(c, "Edit touch controls", () => { game.ApplyPrefs(); EditTouch(() => Settings(back)); });
            else Button(c, "Change keys", () => { game.ApplyPrefs(); Keys(() => Settings(back)); });
            Button(c, "Back", done);
        }

        void Keys(Action back)
        {
            var c = Blank(true, true);
            Text(c, "Change keys", 50);
            Gap(c, 12);
            foreach (var (action, index, label) in game.Input.Rebindable())
            {
                var row = Row(c);
                Text(row, label, 26).style.width = 420;
                Button b = null;
                b = Button(row, action.GetBindingDisplayString(index), () =>
                {
                    if (Rebinding) return;
                    Rebinding = true;
                    b.text = "Press a key...";
                    game.Input.Rebind(action, index, () =>
                    {
                        game.Prefs.bindings = game.Input.SaveOverrides();
                        game.Prefs.Save();
                        Keys(back);
                        // Hold the flag for a moment so the new key does not also close the menu.
                        screen.schedule.Execute(() => Rebinding = false).StartingIn(150);
                    });
                });
            }
            Gap(c, 16);
            Button(c, "Reset to default", () => { game.Input.ResetOverrides(); game.Prefs.bindings = ""; game.Prefs.Save(); Keys(back); });
            Button(c, "Back", back);
        }

        void EditTouch(Action back)
        {
            Blank(false);
            hud.style.display = DisplayStyle.Flex; hud.visible = true;
            touch.Edit(true);
            var t = game.Prefs.touch;
            var bar = new VisualElement();
            bar.style.position = Position.Absolute; bar.style.left = Length.Percent(30); bar.style.right = Length.Percent(24); bar.style.top = 20;
            bar.style.backgroundColor = Ink; Pad(bar, 14, 20);
            hud.Add(bar);
            Text(bar, "Drag a button to move it. Tap the left side to place the stick.", 22);
            var row = Row(bar); row.style.flexWrap = Wrap.Wrap;
            Action again = () => { bar.RemoveFromHierarchy(); EditTouch(back); };
            Small(row, "Bigger", () => touch.ResizePicked(8)); Small(row, "Smaller", () => touch.ResizePicked(-8)); Small(row, "Hide or show", touch.TogglePicked);
            Small(row, "Stick: " + t.stick, () => { t.stick = t.stick == StickMode.Fixed ? StickMode.Floating : StickMode.Fixed; again(); });
            Small(row, "Vibrate: " + (t.haptics ? "on" : "off"), () => { t.haptics = !t.haptics; again(); });
            Slide(bar, "Opacity", 0.2f, 1, t.opacity, v => t.opacity = v);
            Slide(bar, "Dead zone", 0, 0.3f, t.deadZone, v => t.deadZone = v);
            Slide(bar, "Look area starts", 0.25f, 0.6f, t.lookAreaFrom, v => t.lookAreaFrom = v);
            Choice(bar, "Preset", TouchLayout.Presets, Mathf.Max(0, Array.IndexOf(TouchLayout.Presets, t.preset)), i => { game.Prefs.touch = TouchLayout.Preset(TouchLayout.Presets[i]); again(); });
            Button(bar, "Done", () =>
            {
                bar.RemoveFromHierarchy();
                touch.Edit(false);
                game.Prefs.Save();
                hud.style.display = DisplayStyle.None;
                back();
            });
        }

        // ---- map ----

        void Map()
        {
            Blank(true);
            screen.Clear();
            var sheet = new VisualElement();
            sheet.style.position = Position.Absolute; sheet.style.left = 60; sheet.style.top = 50; sheet.style.width = 980; sheet.style.height = 980;
            sheet.style.backgroundColor = new Color(0.13f, 0.12f, 0.15f);
            screen.Add(sheet);
            sheet.generateVisualContent += ctx =>
            {
                var p = ctx.painter2D;
                p.lineWidth = 9; p.strokeColor = new Color(0.25f, 0.4f, 0.48f); p.BeginPath();
                for (float z = -700; z <= TownPlan.RiverHeadZ; z += 25) { var q = OnMap(TownPlan.RiverX(z), z); if (z == -700) p.MoveTo(q); else p.LineTo(q); }
                p.Stroke();
                p.lineWidth = 4; p.strokeColor = Line;
                foreach (var r in TownPlan.Roads) { p.BeginPath(); p.MoveTo(OnMap(r.A.X, r.A.Z)); p.LineTo(OnMap(r.B.X, r.B.Z)); p.Stroke(); }
                var me = game.Player.transform;
                Vector2 at = OnMap(me.position.x, me.position.z), f = new Vector2(me.forward.x, -me.forward.z), s = new Vector2(-f.y, f.x);
                p.fillColor = Color.white; p.BeginPath(); p.MoveTo(at + f * 16); p.LineTo(at - f * 9 + s * 9); p.LineTo(at - f * 9 - s * 9); p.ClosePath(); p.Fill();
            };
            var next = game.NextBeat();
            foreach (var d in TownPlan.Districts)
            {
                var place = d;
                TownPlan.Stop(d, out float x, out float z);
                var q = OnMap(x, z);
                bool known = game.Knows(d), goal = next != null && next.District == d.Id;
                var b = new Button(() => { if (game.TravelBlocker(place) is string no) Toast(no); else game.Travel(place); }) { text = d.Name };
                Plain(b, 20);
                b.style.position = Position.Absolute; b.style.left = q.x - 85; b.style.top = q.y + 12; b.style.width = 170; b.style.unityTextAlign = TextAnchor.MiddleCenter;
                b.style.color = goal ? new Color(1, 0.72f, 0.45f) : known ? Paper : Faint;
                sheet.Add(b);
            }
            var side = new VisualElement();
            side.style.position = Position.Absolute; side.style.left = 1100; side.style.top = 60; side.style.right = 60;
            screen.Add(side);
            Text(side, GameData.Name("town"), 50);
            Text(side, game.Objective(), 28).style.whiteSpace = WhiteSpace.Normal;
            Gap(side, 18);
            Text(side, GameData.Line("map_help"), 24).style.color = Faint;
            Gap(side, 26);
            Button(side, "Close", () => game.SetMode(GameMode.Playing));
        }

        static Vector2 OnMap(float x, float z) => new Vector2((x + 700) * 0.7f, (700 - z) * 0.7f);

        // ---- story ----

        public void Card(StoryEvent e)
        {
            Sfx.Play("letter", 0.8f);
            game.SetMode(GameMode.Card);
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            Text(c, e.Title, 54);
            if (e.Kind == EventKind.Side)
            {
                Body(c, e.Play);
                Gap(c, 20);
                Button b = null;
                b = Button(c, "Play it through", () =>
                {
                    b.RemoveFromHierarchy();
                    var last = Body(c, e.Unease); last.style.color = new Color(0.95f, 0.62f, 0.55f);
                    Gap(c, 20);
                    Button(c, "Leave", () => game.CardClosed(e));
                });
                return;
            }
            Body(c, e.Card);
            Gap(c, 20);
            if (e.Id == "M13")
            {
                Button(c, GameData.Line("choice_deliver"), () => game.End(false, false));
                Button(c, GameData.Line("choice_burn"), () => game.End(true, false));
            }
            else
            {
                Text(c, "Next: " + e.Objective, 26).style.color = new Color(1, 0.72f, 0.45f);
                Gap(c, 14);
                Button(c, "Go on", () => game.CardClosed(e));
            }
        }

        public void Ending(Ending end)
        {
            var c = Blank(true);
            c.style.justifyContent = Justify.Center;
            string key = "ending_" + end.ToString().ToLowerInvariant();
            Text(c, GameData.Line(key + "_title"), 70);
            Body(c, GameData.Line(key));
            Gap(c, 26);
            Button(c, "Title", () => game.SetMode(GameMode.Title));
        }

        // ---- small parts ----

        static VisualElement Pane(VisualElement to)
        {
            var v = new VisualElement();
            v.style.position = Position.Absolute; v.style.left = 0; v.style.right = 0; v.style.top = 0; v.style.bottom = 0;
            to.Add(v);
            return v;
        }

        Label Text(VisualElement to, string text, float size)
        {
            var l = new Label(text) { pickingMode = PickingMode.Ignore };
            l.style.fontSize = size * game.Prefs.textScale; l.style.color = Paper; l.style.whiteSpace = WhiteSpace.Normal;
            to.Add(l);
            return l;
        }

        Label Body(VisualElement to, string text)
        {
            var l = Text(to, text, 30);
            l.style.maxWidth = 1150; l.style.marginTop = 22;
            return l;
        }

        static void Gap(VisualElement to, float h) { var v = new VisualElement(); v.style.height = h; v.style.flexShrink = 0; to.Add(v); }
        static void Pad(VisualElement v, float y, float x) { v.style.paddingTop = v.style.paddingBottom = y; v.style.paddingLeft = v.style.paddingRight = x; }

        static VisualElement Row(VisualElement to)
        {
            var v = new VisualElement();
            v.style.flexDirection = FlexDirection.Row; v.style.alignItems = Align.Center; v.style.flexShrink = 0;
            to.Add(v);
            return v;
        }

        void Plain(Button b, float size)
        {
            b.style.backgroundColor = Color.clear; b.style.color = Paper; b.style.fontSize = size * game.Prefs.textScale;
            b.style.borderTopWidth = b.style.borderBottomWidth = b.style.borderLeftWidth = b.style.borderRightWidth = 0;
        }

        Button Button(VisualElement to, string text, Action act)
        {
            var b = new Button(() => { Sfx.Play("ui_click", 0.6f); act(); }) { text = text };
            Plain(b, 30);
            b.style.unityTextAlign = TextAnchor.MiddleLeft; b.style.minHeight = 58; b.style.width = 520; b.style.flexShrink = 0;
            b.style.marginTop = 4; b.style.paddingLeft = 16; b.style.whiteSpace = WhiteSpace.Normal;
            b.RegisterCallback<PointerEnterEvent>(e => b.style.backgroundColor = Line);
            b.RegisterCallback<PointerLeaveEvent>(e => b.style.backgroundColor = Color.clear);
            b.RegisterCallback<FocusInEvent>(e => b.style.backgroundColor = Line);
            b.RegisterCallback<FocusOutEvent>(e => b.style.backgroundColor = Color.clear);
            to.Add(b);
            return b;
        }

        void Small(VisualElement to, string text, Action act)
        {
            var b = Button(to, text, act);
            b.style.width = StyleKeyword.Auto; b.style.fontSize = 22; b.style.minHeight = 48; b.style.paddingRight = 16; b.style.backgroundColor = Line;
            b.style.marginRight = 8;
        }

        void Slide(VisualElement to, string label, float min, float max, float value, Action<float> set)
        {
            var row = Row(to); row.style.minHeight = 54;
            Text(row, label, 26).style.width = 420;
            var s = new Slider(min, max) { value = value }; s.style.width = 420;
            s.RegisterValueChangedCallback(e => set(e.newValue));
            row.Add(s);
        }

        void Choice(VisualElement to, string label, string[] names, int value, Action<int> set)
        {
            var row = Row(to); row.style.minHeight = 54;
            Text(row, label, 26).style.width = 420;
            var all = new List<Button>();
            for (int i = 0; i < names.Length; i++)
            {
                int k = i;
                var b = new Button(() => { for (int j = 0; j < all.Count; j++) all[j].style.color = j == k ? Paper : Faint; set(k); }) { text = names[i] };
                Plain(b, 26);
                b.style.color = i == value ? Paper : Faint; b.style.minHeight = 48;
                all.Add(b); row.Add(b);
            }
        }
    }
}

using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Nightpost.Game
{
    /// <summary>On-screen stick, look area and buttons, plus the layout editor that moves and resizes them.</summary>
    public sealed class TouchControls : VisualElement
    {
        readonly GameRoot game;
        readonly VisualElement ring = new VisualElement(), knob = new VisualElement();
        readonly VisualElement moveArea = new VisualElement(), lookArea = new VisualElement();
        readonly Dictionary<VisualElement, TouchButton> buttons = new Dictionary<VisualElement, TouchButton>();
        TouchButton picked;
        VisualElement pickedView;
        bool editing;
        int stickId = -1, lookId = -1;
        Vector2 stickCentre, lookLast;

        TouchLayout Layout => game.Prefs.touch;

        public TouchControls(GameRoot root)
        {
            game = root;
            style.position = Position.Absolute;
            style.left = style.right = style.top = style.bottom = 0;
            pickingMode = PickingMode.Ignore;
            RegisterCallback<GeometryChangedEvent>(e => Arrange());
            Rebuild();
        }

        public void Rebuild()
        {
            Clear(); buttons.Clear();
            stickId = lookId = -1; picked = null; pickedView = null;
            Fill(moveArea); Fill(lookArea);
            Add(moveArea); Add(lookArea);
            Disc(ring, 0.12f); Disc(knob, 0.4f);
            ring.pickingMode = knob.pickingMode = PickingMode.Ignore;
            Add(ring); Add(knob);
            foreach (var b in Layout.buttons)
            {
                if (!b.shown && !editing) continue;
                var view = new Label(b.action);
                Disc(view, 0.3f);
                view.style.unityTextAlign = TextAnchor.MiddleCenter;
                view.style.color = Color.white;
                view.style.fontSize = 20;
                buttons[view] = b;
                Add(view);
                var button = b;
                view.RegisterCallback<PointerDownEvent>(e => ButtonDown(e, view, button));
                view.RegisterCallback<PointerMoveEvent>(e => ButtonMove(e, view, button));
                view.RegisterCallback<PointerUpEvent>(e => ButtonUp(e, view, button));
                view.RegisterCallback<PointerCancelEvent>(e => { if (button.action == "Run") game.Input.TouchRun = false; view.ReleasePointer(e.pointerId); });
            }
            Arrange();
        }

        /// <summary>Drops any held stick or look drag; a screen change can swallow the finger lifting.</summary>
        public void LetGo()
        {
            if (stickId >= 0) moveArea.ReleasePointer(stickId);
            if (lookId >= 0) lookArea.ReleasePointer(lookId);
            stickId = lookId = -1;
            game.Input.TouchMove = Vector2.zero;
            game.Input.TouchRun = false;
            Arrange();
        }

        public void Edit(bool on) { editing = on; Rebuild(); }

        void Fill(VisualElement area)
        {
            area.style.position = Position.Absolute; area.style.top = 0; area.style.bottom = 0;
            area.UnregisterCallback<PointerDownEvent>(AreaDown); area.RegisterCallback<PointerDownEvent>(AreaDown);
            area.UnregisterCallback<PointerMoveEvent>(AreaMove); area.RegisterCallback<PointerMoveEvent>(AreaMove);
            area.UnregisterCallback<PointerUpEvent>(AreaUp); area.RegisterCallback<PointerUpEvent>(AreaUp);
            area.UnregisterCallback<PointerCancelEvent>(AreaCancel); area.RegisterCallback<PointerCancelEvent>(AreaCancel);
        }

        static void Disc(VisualElement v, float shade)
        {
            v.style.position = Position.Absolute;
            v.style.backgroundColor = new Color(0.85f, 0.8f, 0.75f, shade);
        }

        void Arrange()
        {
            float w = resolvedStyle.width, h = resolvedStyle.height;
            if (float.IsNaN(w) || w < 10) return;
            style.opacity = editing ? 1 : Layout.opacity;
            float split = Layout.lookAreaFrom * w;
            moveArea.style.left = 0; moveArea.style.width = split;
            lookArea.style.left = split; lookArea.style.right = 0;
            foreach (var pair in buttons)
            {
                Centre(pair.Key, new Vector2(pair.Value.x * w, pair.Value.y * h), pair.Value.size);
                pair.Key.style.opacity = pair.Value.shown ? 1 : 0.3f;
            }
            if (stickId < 0) ShowStick(new Vector2(Layout.stickX * w, Layout.stickY * h), Vector2.zero, editing || Layout.stick == StickMode.Fixed);
        }

        void ShowStick(Vector2 centre, Vector2 lean, bool visible)
        {
            stickCentre = centre;
            Centre(ring, centre, Layout.stickSize);
            Centre(knob, centre + lean * Layout.stickSize * 0.35f, Layout.stickSize * 0.42f);
            ring.visible = knob.visible = visible;
        }

        static void Centre(VisualElement v, Vector2 at, float size)
        {
            v.style.left = at.x - size / 2; v.style.top = at.y - size / 2;
            v.style.width = v.style.height = size;
            v.style.borderTopLeftRadius = v.style.borderTopRightRadius = v.style.borderBottomLeftRadius = v.style.borderBottomRightRadius = size / 2;
        }

        void AreaDown(PointerDownEvent e)
        {
            var area = (VisualElement)e.currentTarget;
            var at = this.WorldToLocal(e.position);
            if (editing)
            {
                if (area == moveArea) { Layout.stickX = at.x / resolvedStyle.width; Layout.stickY = at.y / resolvedStyle.height; Arrange(); }
                return;
            }
            if (area == moveArea && stickId < 0)
            {
                stickId = e.pointerId;
                if (Layout.stick == StickMode.Floating) stickCentre = at;
                Lean(at);
            }
            else if (area == lookArea && lookId < 0) { lookId = e.pointerId; lookLast = at; }
            else return;
            area.CapturePointer(e.pointerId);
        }

        void AreaMove(PointerMoveEvent e)
        {
            var at = this.WorldToLocal(e.position);
            if (e.pointerId == stickId) Lean(at);
            else if (e.pointerId == lookId)
            {
                var d = at - lookLast; lookLast = at;
                game.Input.TouchLook += new Vector2(d.x, -d.y) * 0.16f;
            }
        }

        void Lean(Vector2 at)
        {
            var lean = Vector2.ClampMagnitude((at - stickCentre) / (Layout.stickSize * 0.5f), 1);
            float m = lean.magnitude;
            var used = m <= Layout.deadZone ? Vector2.zero : lean / m * Mathf.InverseLerp(Layout.deadZone, 1, m);
            game.Input.TouchMove = new Vector2(used.x, -used.y);
            ShowStick(stickCentre, lean, true);
        }

        void AreaUp(PointerUpEvent e) => Release((VisualElement)e.currentTarget, e.pointerId);
        void AreaCancel(PointerCancelEvent e) => Release((VisualElement)e.currentTarget, e.pointerId);

        void Release(VisualElement area, int id)
        {
            if (id == stickId) { stickId = -1; game.Input.TouchMove = Vector2.zero; Arrange(); }
            if (id == lookId) lookId = -1;
            area.ReleasePointer(id);
        }

        void ButtonDown(PointerDownEvent e, VisualElement view, TouchButton b)
        {
            view.CapturePointer(e.pointerId);
            e.StopPropagation();
            if (editing) { picked = b; if (pickedView != null) Outline(pickedView, 0); pickedView = view; Outline(view, 3); return; }
            if (b.action == "Run") game.Input.TouchRun = game.Prefs.runToggles ? !game.Input.TouchRun : true;
            else game.Input.Tap(b.action);
#if UNITY_ANDROID || UNITY_IOS
            if (Layout.haptics) Handheld.Vibrate();
#endif
        }

        void ButtonMove(PointerMoveEvent e, VisualElement view, TouchButton b)
        {
            if (!editing || !view.HasPointerCapture(e.pointerId)) return;
            var at = this.WorldToLocal(e.position);
            b.x = Mathf.Clamp01(at.x / resolvedStyle.width); b.y = Mathf.Clamp01(at.y / resolvedStyle.height);
            Arrange();
        }

        void ButtonUp(PointerUpEvent e, VisualElement view, TouchButton b)
        {
            if (!editing && b.action == "Run" && !game.Prefs.runToggles) game.Input.TouchRun = false;
            view.ReleasePointer(e.pointerId);
        }

        static void Outline(VisualElement v, float w)
        {
            v.style.borderTopWidth = v.style.borderBottomWidth = v.style.borderLeftWidth = v.style.borderRightWidth = w;
            v.style.borderTopColor = v.style.borderBottomColor = v.style.borderLeftColor = v.style.borderRightColor = Color.white;
        }

        public void ResizePicked(float by)
        {
            if (picked == null) Layout.stickSize = Mathf.Clamp(Layout.stickSize + by * 2, 140, 380);
            else picked.size = Mathf.Clamp(picked.size + by, 56, 180);
            Arrange();
        }

        public void TogglePicked()
        {
            if (picked == null || picked.action == "Pause") return; // Pause must stay reachable
            picked.shown = !picked.shown;
            Arrange();
        }
    }
}

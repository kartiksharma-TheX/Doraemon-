using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Nightpost.Game
{
    /// <summary>Keyboard, mouse, gamepad and touch, merged. Every keyboard and gamepad binding can be changed.</summary>
    public sealed class GameInput : IDisposable
    {
        public readonly InputActionMap Map = new InputActionMap("Player");
        readonly InputAction move, lookMouse, lookStick, run;
        readonly HashSet<string> tapped = new HashSet<string>();

        // Written by TouchControls.
        public Vector2 TouchMove, TouchLook;
        public bool TouchRun;

        public GameInput(string overrides)
        {
            move = Map.AddAction("Move", InputActionType.Value);
            move.AddCompositeBinding("2DVector").With("Up", "<Keyboard>/w").With("Down", "<Keyboard>/s").With("Left", "<Keyboard>/a").With("Right", "<Keyboard>/d");
            move.AddBinding("<Gamepad>/leftStick");
            lookMouse = Map.AddAction("LookMouse", InputActionType.PassThrough, "<Mouse>/delta");
            lookStick = Map.AddAction("LookStick", InputActionType.Value, "<Gamepad>/rightStick");
            run = Button("Run", "<Keyboard>/leftShift", "<Gamepad>/leftStickPress");
            Button("Crouch", "<Keyboard>/c", "<Gamepad>/buttonEast");
            Button("Interact", "<Keyboard>/e", "<Gamepad>/buttonSouth");
            Button("Lamp", "<Keyboard>/f", "<Gamepad>/buttonWest");
            Button("Map", "<Keyboard>/m", "<Gamepad>/select");
            Button("Pause", "<Keyboard>/escape", "<Gamepad>/start");
            if (!string.IsNullOrEmpty(overrides)) Map.LoadBindingOverridesFromJson(overrides);
            Map.Enable();
        }

        InputAction Button(string name, string key, string pad)
        {
            var a = Map.AddAction(name, InputActionType.Button, key);
            a.AddBinding(pad);
            return a;
        }

        public Vector2 Move => Vector2.ClampMagnitude(move.ReadValue<Vector2>() + TouchMove, 1);
        public bool RunHeld => run.IsPressed() || TouchRun;

        /// <summary>Degrees to turn this frame. Mouse and touch report movement; the stick reports a rate.</summary>
        public Vector2 TakeLook(float dt)
        {
            var v = lookMouse.ReadValue<Vector2>() * 0.09f + lookStick.ReadValue<Vector2>() * (150f * dt) + TouchLook;
            TouchLook = Vector2.zero;
            return v;
        }

        public void Tap(string action) => tapped.Add(action);

        /// <summary>True once per press, from any device.</summary>
        public bool Pressed(string action) => Map.FindAction(action, true).WasPressedThisFrame() | tapped.Remove(action);

        /// <summary>
        /// True while the finger that presses Pause is on the screen, so that a cutscene can be held still with a finger. On a phone there is no key to press.
        /// The finger counts in the corner where the button is, and as a tap made anywhere else; a finger that is being drawn to look round does not.
        /// </summary>
        public bool PauseHeldByAFinger
        {
            get
            {
                var finger = Touchscreen.current?.primaryTouch;
                if (finger == null || !finger.press.isPressed || (finger.position.ReadValue() - finger.startPosition.ReadValue()).magnitude > Screen.height * 0.03f) return false;
                var pause = Map.FindAction("Pause", true);
                var controls = pause.controls;
                if (controls.Count == 0) return false;
                // The finger itself, where the button is; or any finger that was put down without being drawn.
                return controls[0] is UnityEngine.InputSystem.Controls.ButtonControl b && b.isPressed || tapped.Contains("Pause");
            }
        }

        public void ClearTaps() => tapped.Clear();

        /// <summary>Every binding a player can change, with a label.</summary>
        public IEnumerable<(InputAction action, int index, string label)> Rebindable()
        {
            foreach (var a in Map.actions)
            {
                if (a == lookMouse || a == lookStick) continue;
                for (int i = 0; i < a.bindings.Count; i++)
                {
                    var b = a.bindings[i];
                    if (b.isComposite || b.path == "<Gamepad>/leftStick") continue;
                    string label = b.isPartOfComposite ? "Move " + b.name : a.name;
                    yield return (a, i, label + (b.path.StartsWith("<Gamepad>", StringComparison.Ordinal) ? " (pad)" : ""));
                }
            }
        }

        public void Rebind(InputAction action, int index, Action done)
        {
            Map.Disable();
            bool pad = action.bindings[index].path.StartsWith("<Gamepad>", StringComparison.Ordinal);
            action.PerformInteractiveRebinding(index)
                .WithControlsHavingToMatchPath(pad ? "<Gamepad>" : "<Keyboard>")
                .WithTimeout(6)
                .OnComplete(op => Finish(op, done))
                .OnCancel(op => Finish(op, done))
                .Start();
        }

        void Finish(InputActionRebindingExtensions.RebindingOperation op, Action done)
        {
            op.Dispose();
            Map.Enable();
            done();
        }

        public string SaveOverrides() => Map.SaveBindingOverridesAsJson();
        public void ResetOverrides() => Map.RemoveAllBindingOverrides();
        public void Dispose() => Map.Dispose();
    }
}

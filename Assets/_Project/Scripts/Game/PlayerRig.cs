using Nightpost.Core;
using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>First-person body: movement, look, lamp, footsteps, and what the Tallyman can notice.</summary>
    [RequireComponent(typeof(CharacterController))]
    public sealed class PlayerRig : MonoBehaviour
    {
        const float Tall = 1.75f, Low = 1.05f;

        public Camera View { get; private set; }
        public bool Crouched { get; private set; }
        public bool LampOn { get; private set; }
        public float Noise { get; private set; }
        public bool Hidden { get; private set; }
        public float Yaw => yaw;
        public bool Winded => winded;
        public bool Running { get; private set; }
        /// <summary>For the launch check: walk or run this way instead of listening to the controls.</summary>
        public Vector2? Drive;
        public bool DriveFast, DriveLow;

        CharacterController body;
        AudioSource feet;
        Light lamp;
        GameRoot game;
        float yaw, pitch, fall, stride, bob;
        bool winded, runLatched;
        Vector3 lastDry;

        public void Setup(GameRoot root)
        {
            game = root;
            gameObject.layer = 2; // Ignore Raycast, so sight checks pass through the player
            body = GetComponent<CharacterController>();
            body.height = Tall; body.radius = 0.32f; body.center = new Vector3(0, Tall / 2, 0);
            body.slopeLimit = 46; body.stepOffset = 0.35f;

            var eye = new GameObject("View") { tag = "MainCamera" };
            eye.transform.SetParent(transform, false);
            eye.transform.localPosition = new Vector3(0, Tall - 0.13f, 0);
            View = eye.AddComponent<Camera>();
            View.nearClipPlane = 0.05f; View.farClipPlane = 1600;
            eye.AddComponent<AudioListener>();

            var hand = new GameObject("Lamp");
            hand.transform.SetParent(eye.transform, false);
            hand.transform.localPosition = new Vector3(0.24f, -0.22f, 0.2f);
            lamp = Atmosphere.Current.AddLight(hand, LightType.Spot, 900, 26, new Color(1f, 0.84f, 0.6f));
            lamp.spotAngle = 68; lamp.innerSpotAngle = 24; lamp.shadows = LightShadows.Soft;
            lamp.enabled = false;

            feet = gameObject.AddComponent<AudioSource>();
            feet.spatialBlend = 0;
        }

        public void Place(Vector3 at, float newYaw)
        {
            body.enabled = false;
            transform.SetPositionAndRotation(at + Vector3.up * 0.1f, Quaternion.Euler(0, newYaw, 0));
            body.enabled = true;
            yaw = newYaw; pitch = 0; fall = 0; lastDry = at;
        }

        /// <summary>For the launch check: turn the head to look up or down.</summary>
        public void Tilt(float down) => pitch = down;

        public void Extinguish() => SetLamp(false);
        public void LightUp() => SetLamp(true);
        public void Face(float newYaw) => yaw = newYaw;

        void SetLamp(bool on) { LampOn = on; lamp.enabled = on; }

        void Update()
        {
            if (game == null || game.Mode != GameMode.Playing) { Noise = 0; Running = false; return; }
            float dt = Time.deltaTime;
            var input = game.Input;
            var prefs = game.Prefs;
            var vitals = game.Story.Vitals;

            var look = input.TakeLook(dt) * prefs.lookSpeed;
            yaw += look.x * (prefs.invertX ? -1 : 1);
            pitch = Mathf.Clamp(pitch - look.y * (prefs.invertY ? -1 : 1), -85, 85);
            transform.rotation = Quaternion.Euler(0, yaw, 0);
            View.fieldOfView = prefs.fieldOfView;

            if (input.Pressed("Crouch") && (!Crouched || HasHeadroom())) Crouched = !Crouched;
            if (Drive != null) Crouched = DriveLow || (Crouched && !HasHeadroom());
            if (input.Pressed("Lamp") && game.Story.Items.Contains("lamp")) SetLamp(!LampOn);

            var stick = Drive ?? input.Move;
            bool moving = stick.sqrMagnitude > 0.02f;
            if (prefs.runToggles) { if (input.Pressed("Run")) runLatched = !runLatched; if (!moving) runLatched = false; }
            bool wantsRun = (prefs.runToggles ? runLatched || input.TouchRun : input.RunHeld) && moving && !Crouched;
            if (Drive != null) wantsRun = DriveFast && moving;
            if (vitals.Stamina <= 0.5f) winded = true;
            if (vitals.Stamina > 25) winded = false;
            bool running = wantsRun && !winded;
            Running = running;
            if (running) vitals.Tire(Gait.RunTire * dt); else vitals.Rest((moving ? 7 : 14) * dt);

            float speed = Gait.Speed(running, Crouched, moving, game.Tallyman.ChaseSeconds, winded);
            if (body.isGrounded && fall < 0) fall = -2;
            fall -= 18 * dt;
            var velocity = transform.TransformDirection(new Vector3(stick.x, 0, stick.y)) * speed;
            velocity.y = fall;
            body.Move(velocity * dt);

            float height = Mathf.MoveTowards(body.height, Crouched ? Low : Tall, 4 * dt);
            body.height = height; body.center = new Vector3(0, height / 2, 0);

            Noise = !moving ? 0 : Crouched ? 1.5f : running ? 10 : 4;
            if (moving && body.isGrounded)
            {
                stride += speed * stick.magnitude * dt;
                if (stride > (running ? 1.9f : 1.3f))
                {
                    stride = 0;
                    feet.pitch = Random.Range(0.92f, 1.07f);
                    feet.PlayOneShot(Sfx.Step(game.World.GroundUnder(transform.position)), Crouched ? 0.18f : running ? 0.8f : 0.5f);
                }
            }
            bob = Mathf.MoveTowards(bob, moving ? 1 : 0, 4 * dt);
            float dip = Mathf.Sin(stride / (running ? 1.9f : 1.3f) * Mathf.PI) * 0.025f * bob;
            View.transform.localPosition = new Vector3(0, height - 0.13f - dip, 0);
            View.transform.localRotation = Quaternion.Euler(pitch, 0, 0);

            Hidden = Crouched && !LampOn && game.World.NearCover(transform.position, 2.2f);
            CheckWater();
        }

        bool HasHeadroom() => !Physics.SphereCast(transform.position + Vector3.up * 0.5f, 0.28f, Vector3.up, out _, Tall - 0.7f);

        void CheckWater()
        {
            var p = transform.position;
            bool wet = TownPlan.InWater(p.x, p.z) && p.y < World.WaterSurface(p.z) - 0.4f;
            if (!wet && p.y > -20) { if (body.isGrounded && !TownPlan.InWater(p.x, p.z)) lastDry = p; return; }
            game.Story.Vitals.Unnerve(15);
            game.Ui.Toast(GameData.Line("river"));
            Place(lastDry, yaw);
        }

        public float LightOnMe() => LampOn ? 1 : game.World.NearLamp(transform.position, 8) ? 0.8f : 0.2f;
    }
}

using UnityEngine;

namespace Panos.City
{
    // Editor play-test controller. The city continues streaming around the scene camera.
    [RequireComponent(typeof(CharacterController))]
    public sealed class CityThirdPerson : MonoBehaviour
    {
        private CharacterController body;
        private Camera view;
        private float yaw, pitch = 14f, vertical;
        private IlyaMotion motion;
        private Vector3 velocity;
        private float grace, buffered, cameraY, cameraYRate, cameraDistance = 4;
        private float desiredDistance = 4, zoomDistance = 4, zoomRate, savedNear;
        private float orbitYaw, orbitPitch, yawRate, pitchRate;
        private bool capturedLastFrame, heroHidden;
        private SkinnedMeshRenderer[] heroMeshes;
        private UnityEngine.Rendering.ShadowCastingMode[] shadowModes;
        private bool grounded, turning;
        private const float MaxSpeed = 30f;
        private int mode;
        private float showModeUntil;
        private static readonly string[] Modes = {
            "Игровая    1,42 / 5,6 м/с", "Проверочная    6 / 14 м/с", "Супербыстрая    16 / 30 м/с"
        };

        private RaycastHit[] cameraHits = new RaycastHit[16];
        private CityWorld physicsWorld;
        private int physicsInterest;
        private bool physicsWorldLooked;

        public void Initialize(Camera camera, float heading)
        {
            view = camera;
            orbitYaw = yaw = heading;
            orbitPitch = pitch;
            savedNear = view.nearClipPlane;
            view.nearClipPlane = Mathf.Min(.1f, savedNear);
            body = GetComponent<CharacterController>();
            body.height = 1.82f;
            body.radius = .25f;
            body.center = Vector3.up * .91f;
            body.stepOffset = .3f;
            body.skinWidth = .025f;
            body.minMoveDistance = 0;
            body.slopeLimit = 45;
            transform.rotation = Quaternion.Euler(0, yaw, 0);
            cameraY = transform.position.y;
            var prefab = Resources.Load<GameObject>("KEM-0001-Ilya");
            var model = Instantiate(prefab, transform, false);
            heroMeshes = model.GetComponentsInChildren<SkinnedMeshRenderer>(true);
            shadowModes = System.Array.ConvertAll(heroMeshes, mesh => mesh.shadowCastingMode);
            motion = new IlyaMotion(transform, model.transform);
            motion.Animate(Vector3.zero, Vector3.zero, true, 0, 0, 0);
            showModeUntil = Time.unscaledTime + 3;
            PlaceCamera();
        }

        private void Update()
        {
            if (!view) return;
            if (Input.GetKeyDown(KeyCode.Escape)) SetCapture(false);
            else if (Input.GetMouseButtonDown(0)) SetCapture(true);
            bool captured = Cursor.lockState == CursorLockMode.Locked;
            // The first delta after cursor warping can span the whole Game view.
            if (captured && capturedLastFrame)
            {
                yaw += Input.GetAxisRaw("Mouse X") * 2.3f;
                pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2.3f, -35f, 65f);
                desiredDistance = Mathf.Clamp(desiredDistance - Input.mouseScrollDelta.y * .45f, 1.65f, 7f);
            }
            capturedLastFrame = captured;
            Vector3 input = captured ? new Vector3(Key(KeyCode.D)-Key(KeyCode.A), 0, Key(KeyCode.W)-Key(KeyCode.S)) : Vector3.zero;
            input = Vector3.ClampMagnitude(input, 1);
            var direction = Quaternion.Euler(0,yaw,0) * input;
            if (Input.GetKeyDown(KeyCode.V))
            {
                mode = (mode + 1) % Modes.Length;
                showModeUntil = Time.unscaledTime + 2;
            }
            Simulate(direction, Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift),
                captured && Input.GetKeyDown(KeyCode.Space), Mathf.Min(Time.deltaTime, .1f));
        }

        private void OnGUI()
        {
            if (view && (mode != 0 || Time.unscaledTime < showModeUntil))
                GUI.Box(new Rect(12, 12, 260, 26), "V   ·   " + Modes[mode]);
        }

        private void Simulate(Vector3 direction, bool sprint, bool jump, float dt)
        {
            if (jump) buffered = .14f;
            if (dt <= 0) return;
            float speed = mode == 0 ? (sprint ? 5.6f : 1.42f)
                : mode == 1 ? (sprint ? 14 : 6) : (sprint ? MaxSpeed : 16);

            // Keep each sweep shorter than the capsule radius even at test speed.
            int count = Mathf.CeilToInt(dt * Mathf.Max(60, Mathf.Max(speed, velocity.magnitude) / .2f));
            float h = dt / count;
            for (int i = 0; i < count; i++)
            {
                var previous = velocity;
                float impact = 0;
                float angle = Vector3.Angle(transform.forward, direction);
                if (direction.sqrMagnitude < .01f || angle < .15f) turning = false;
                else if (angle > 68 || (velocity.sqrMagnitude < .04f && angle > 24)) turning = true;
                // Brake along the old heading. Reverse travel requires a completed step turn.
                var wish = turning ? Vector3.zero : Vector3.RotateTowards(transform.forward, direction, .14f, 0);
                if (direction.sqrMagnitude < .01f) wish = Vector3.zero;
                bool launch = buffered > 0 && (grounded || grace > 0);
                float vy = launch ? 4.65f : grounded ? 0 : vertical;
                float scale = Mathf.Max(1, Mathf.Max(speed, velocity.magnitude) / 5.6f);
                bool braking = Vector3.Dot(wish, velocity) <= 0;
                float rate = grounded ? (braking ? motion.BrakeRate(velocity.magnitude) : sprint ? 10 : 5.2f) : 3;
                if (grounded && velocity.magnitude > 5.6f && (braking || velocity.magnitude > speed))
                    rate = 55;
                float pace = grounded && !launch ? motion.WalkSpeed(speed) : speed;
                var next = Vector3.MoveTowards(velocity, wish * pace, rate * scale * h);
                float gravity = vy > 0 ? 14f : 18f;
                var step = next * h + Vector3.up * ((vy - gravity * h * .5f) * h);
                var from = transform.position;
                if (!PrepareStaticPhysics(from + step)) break;
                if (launch) buffered = grace = 0;
                buffered -= h;
                grace -= h;
                bool followGround = grounded && !launch;
                body.stepOffset = followGround ? .3f : 0;
                if (followGround) step.y = -1.5f * h;
                var flags = body.Move(step);
                // Follow descending stairs without pulling a jump back to the floor.
                if (followGround && (flags & CollisionFlags.Below) == 0 &&
                    Physics.SphereCast(transform.position + Vector3.up * .32f, .21f, Vector3.down,
                        out var floor, .41f, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)
                    && floor.normal.y >= .7071f)
                    flags |= body.Move(Vector3.down * Mathf.Max(.025f, floor.distance - .06f));

                vertical = Mathf.Max(-45, vy - gravity * h);
                if ((flags & CollisionFlags.Above) != 0) vertical = Mathf.Min(0, vertical);
                bool supported = (flags & CollisionFlags.Below) != 0 && vertical <= 0;
                if (supported)
                {
                    if (!grounded) impact = Mathf.Max(impact, -vertical);
                    vertical = 0;
                    grace = .095f;
                }
                grounded = supported;
                velocity = next;
                if ((flags & CollisionFlags.Sides) != 0)
                    velocity = Vector3.ClampMagnitude(Vector3.ProjectOnPlane(transform.position - from, Vector3.up) / h, next.magnitude);
                var travel = Vector3.ProjectOnPlane(transform.position - from, Vector3.up);
                motion.Animate(travel, (velocity - previous) / h, grounded, vertical, impact, h, direction, turning);
            }
        }

        private void LateUpdate() { if (view) PlaceCamera(); }

        private void PlaceCamera()
        {
            if (!PrepareStaticPhysics(transform.position)) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, .1f);
            if (dt <= 0) return;
            var pivot = transform.position;
            cameraY = Mathf.SmoothDamp(cameraY, pivot.y, ref cameraYRate, .08f, Mathf.Infinity, dt);
            cameraY = Mathf.Clamp(cameraY, pivot.y - .22f, pivot.y + .22f);
            pivot.y = cameraY + 1.38f;
            orbitYaw = Mathf.SmoothDampAngle(orbitYaw, yaw, ref yawRate, .035f, Mathf.Infinity, dt);
            orbitPitch = Mathf.SmoothDamp(orbitPitch, pitch, ref pitchRate, .035f, Mathf.Infinity, dt);
            zoomDistance = Mathf.SmoothDamp(zoomDistance, desiredDistance, ref zoomRate, .14f, Mathf.Infinity, dt);
            var rotation = Quaternion.Euler(orbitPitch, orbitYaw, 0);
            var back = -(rotation * Vector3.forward);

            // Cover the corners of the near plane, including wide Game views.
            float halfHeight = view.nearClipPlane * Mathf.Tan(view.fieldOfView * Mathf.Deg2Rad * .5f);
            float radius = Mathf.Sqrt(view.nearClipPlane * view.nearClipPlane +
                halfHeight * halfHeight * (1 + view.aspect * view.aspect));
            float safe = CityCameraCollision.Distance(pivot, Mathf.Max(.16f, radius), back, zoomDistance,
                0, .04f, transform, ref cameraHits, rigidbodyRoot:true);
            // Retract immediately. Ease back out without changing the player's zoom.
            cameraDistance = Mathf.Min(safe, Mathf.Lerp(cameraDistance, safe, 1 - Mathf.Exp(-8 * dt)));
            SetHeroHidden(cameraDistance < (heroHidden ? .84f : .68f));
            view.transform.SetPositionAndRotation(pivot + back * cameraDistance, rotation);
        }

        private void SetHeroHidden(bool hidden)
        {
            if (hidden == heroHidden) return;
            heroHidden = hidden;
            for (int i = 0; i < heroMeshes.Length; i++)
                if (heroMeshes[i]) heroMeshes[i].shadowCastingMode = hidden
                    ? UnityEngine.Rendering.ShadowCastingMode.ShadowsOnly : shadowModes[i];
        }

        private static int Key(KeyCode key) => Input.GetKey(key) ? 1 : 0;
        private static void SetCapture(bool capture)
        {
            Cursor.lockState = capture ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !capture;
        }
        private bool PrepareStaticPhysics(Vector3 target)
        {
            if (!Application.isPlaying) return true;
            if (!physicsWorld && !physicsWorldLooked)
            {
                physicsWorldLooked = true;
                physicsWorld = FindFirstObjectByType<CityWorld>();
            }
            if (!physicsWorld) return true; // no adaptive world in this scene
            if (!physicsWorld.HasPhysicsInterest(physicsInterest))
                physicsInterest = physicsWorld.RegisterPhysicsInterest(transform, 128f, MaxSpeed, 0f, true);
            return physicsInterest != 0 && physicsWorld.PreparePhysicsInterest(physicsInterest, target, MaxSpeed);
        }
        private void OnEnable()
        {
            if (!view) return;
            view.nearClipPlane = Mathf.Min(.1f, savedNear);
            PrepareStaticPhysics(transform.position);
        }
        private void OnDisable()
        {
            if (physicsWorld && physicsInterest != 0) physicsWorld.UnregisterPhysicsInterest(physicsInterest);
            physicsInterest = 0;
            capturedLastFrame = false;
            SetHeroHidden(false);
            if (view) view.nearClipPlane = savedNear;
            SetCapture(false);
        }
        public void CaptureMouse() => SetCapture(true);
    }
}

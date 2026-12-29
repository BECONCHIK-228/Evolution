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
        private Transform visual;
        private Transform leftLeg, rightLeg, leftArm, rightArm;
        private float stride;
        private RaycastHit[] cameraHits = new RaycastHit[16];
        private CityWorld physicsWorld;
        private int physicsInterest;
        private bool physicsWorldLooked;

        public void Initialize(Camera camera, float heading)
        {
            view = camera;
            yaw = heading;
            body = GetComponent<CharacterController>();
            body.height = 1.75f;
            body.radius = .25f;
            body.center = Vector3.up * .875f;
            body.stepOffset = .3f;
            body.skinWidth = .035f;
            visual = new GameObject("Модель 1,75 м").transform;
            visual.SetParent(transform, false);
            var blue = new Color(.18f,.42f,.74f);
            var dark = new Color(.15f,.19f,.26f);
            var skin = new Color(.86f,.63f,.44f);
            Part("Туловище", PrimitiveType.Capsule, visual, new Vector3(0,1.12f,0), new Vector3(.43f,.39f,.27f), blue);
            Part("Голова", PrimitiveType.Sphere, visual, new Vector3(0,1.59f,0), new Vector3(.32f,.32f,.32f), skin);
            leftLeg = Limb("Левая нога", new Vector3(-.12f,.85f,0), .76f, .17f, dark);
            rightLeg = Limb("Правая нога", new Vector3(.12f,.85f,0), .76f, .17f, dark);
            leftArm = Limb("Левая рука", new Vector3(-.27f,1.38f,0), .55f, .14f, blue);
            rightArm = Limb("Правая рука", new Vector3(.27f,1.38f,0), .55f, .14f, blue);
            PlaceCamera();
        }

        private Transform Limb(string name, Vector3 position, float length, float width, Color color)
        {
            var pivot = new GameObject(name).transform;
            pivot.SetParent(visual, false);
            pivot.localPosition = position;
            Part(name, PrimitiveType.Capsule, pivot, Vector3.down * length * .5f,
                new Vector3(width, length * .5f, width), color);
            return pivot;
        }

        private static void Part(string name, PrimitiveType shape, Transform parent, Vector3 position, Vector3 scale, Color color)
        {
            var go = GameObject.CreatePrimitive(shape);
            go.name = name;
            var collider = go.GetComponent<Collider>();
            collider.enabled = false;
            Destroy(collider);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localScale = scale;
            var block = new MaterialPropertyBlock();
            block.SetColor("_BaseColor", color);
            block.SetColor("_Color", color);
            go.GetComponent<Renderer>().SetPropertyBlock(block);
        }

        private void Update()
        {
            if (!view) return;
            if (Input.GetKeyDown(KeyCode.Escape)) SetCapture(false);
            else if (Input.GetMouseButtonDown(0)) SetCapture(true);
            bool captured = Cursor.lockState == CursorLockMode.Locked;
            if (captured)
            {
                yaw += Input.GetAxisRaw("Mouse X") * 2.3f;
                pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2.3f, -35f, 65f);
            }
            Vector3 input = captured ? new Vector3(Key(KeyCode.D)-Key(KeyCode.A), 0, Key(KeyCode.W)-Key(KeyCode.S)) : Vector3.zero;
            input = Vector3.ClampMagnitude(input, 1);
            var direction = Quaternion.Euler(0,yaw,0) * input;
            float speed = Input.GetKey(KeyCode.LeftShift) ? 30f : 2.5f;
            if (direction.sqrMagnitude > .01f)
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(direction), 14 * Time.deltaTime);
            if (body.isGrounded && vertical < 0) vertical = -2f;
            if (body.isGrounded && captured && Input.GetKeyDown(KeyCode.Space)) vertical = 5f;
            vertical += Physics.gravity.y * Time.deltaTime;
            var step = (direction * speed + Vector3.up * vertical) * Time.deltaTime;
            if (PrepareStaticPhysics(transform.position + step)) body.Move(step);
            else vertical = 0; // keep the actor/camera at the last ready pose
            stride += Time.deltaTime * (Input.GetKey(KeyCode.LeftShift) ? 13 : 9);
            float swing = Mathf.Sin(stride) * 28 * input.magnitude;
            leftLeg.localRotation = Quaternion.Euler(swing,0,0);
            rightLeg.localRotation = Quaternion.Euler(-swing,0,0);
            leftArm.localRotation = Quaternion.Euler(-swing,0,0);
            rightArm.localRotation = Quaternion.Euler(swing,0,0);
        }

        private void LateUpdate() { if (view) PlaceCamera(); }

        private void PlaceCamera()
        {
            if (!PrepareStaticPhysics(transform.position)) return;
            var pivot = transform.position + Vector3.up * 1.42f;
            var rotation = Quaternion.Euler(pitch, yaw, 0);
            var back = -(rotation * Vector3.forward);
            float distance = CityCameraCollision.Distance(pivot, .18f, back, 4f, .35f, .12f, transform, ref cameraHits, rigidbodyRoot:true);
            view.transform.SetPositionAndRotation(pivot + back * distance, rotation);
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
                physicsInterest = physicsWorld.RegisterPhysicsInterest(transform, 128f, 30f, 0f, true);
            return physicsInterest != 0 && physicsWorld.PreparePhysicsInterest(physicsInterest, target, 30f);
        }
        private void OnEnable() { if (view) PrepareStaticPhysics(transform.position); }
        private void OnDisable()
        {
            if (physicsWorld && physicsInterest != 0) physicsWorld.UnregisterPhysicsInterest(physicsInterest);
            physicsInterest = 0;
            SetCapture(false);
        }
        public void CaptureMouse() => SetCapture(true);
    }
}

using UnityEngine;

namespace Panos.Interiors
{
    [RequireComponent(typeof(CharacterController))]
    public sealed class Flat41Walk : MonoBehaviour
    {
        private CharacterController body;
        private Transform eyes;
        private float pitch;
        private float vertical;

        private void Awake()
        {
            body = GetComponent<CharacterController>();
            eyes = GetComponentInChildren<Camera>().transform;
        }

        private void OnEnable() => Capture(true);
        private void OnDisable() => Capture(false);

        private static void Capture(bool active)
        {
            Cursor.lockState = active ? CursorLockMode.Locked : CursorLockMode.None;
            Cursor.visible = !active;
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.Escape)) Capture(false);
            else if (Input.GetMouseButtonDown(0)) Capture(true);
            if (Cursor.lockState != CursorLockMode.Locked) return;

            transform.Rotate(0, Input.GetAxisRaw("Mouse X") * 2f, 0);
            pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2f, -85f, 85f);
            eyes.localRotation = Quaternion.Euler(pitch, 0, 0);

            var direction = new Vector3(Key(KeyCode.D) - Key(KeyCode.A), 0,
                                        Key(KeyCode.W) - Key(KeyCode.S));
            float speed = Input.GetKey(KeyCode.LeftShift) ? 3.6f : 1.85f;
            var velocity = transform.TransformDirection(Vector3.ClampMagnitude(direction, 1f)) * speed;
            vertical = body.isGrounded ? -2f : vertical + Physics.gravity.y * Time.deltaTime;
            velocity.y = vertical;
            body.Move(velocity * Time.deltaTime);
        }

        private static int Key(KeyCode key) => Input.GetKey(key) ? 1 : 0;
    }
}

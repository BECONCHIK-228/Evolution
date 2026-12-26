using UnityEngine;

namespace Panos.City
{
    public sealed class CityFlight : MonoBehaviour
    {
        private float pitch, yaw;

        private void Start()
        {
            var euler = transform.eulerAngles;
            pitch = Mathf.DeltaAngle(0, euler.x);
            yaw = euler.y;
        }

        private void Update()
        {
            if (Input.GetMouseButtonDown(1)) Cursor.lockState = CursorLockMode.Locked;
            if (Input.GetMouseButtonUp(1) || Input.GetKeyDown(KeyCode.Escape)) Cursor.lockState = CursorLockMode.None;
            if (Cursor.lockState == CursorLockMode.Locked)
            {
                yaw += Input.GetAxisRaw("Mouse X") * 2.3f;
                pitch = Mathf.Clamp(pitch - Input.GetAxisRaw("Mouse Y") * 2.3f, -88, 88);
                transform.rotation = Quaternion.Euler(pitch, yaw, 0);
            }

            float x = Key(KeyCode.D) - Key(KeyCode.A);
            float z = Key(KeyCode.W) - Key(KeyCode.S);
            float y = Key(KeyCode.E) - Key(KeyCode.Q);
            float speed = Input.GetKey(KeyCode.LeftShift) ? 250 : 55;
            var delta = transform.right * x + transform.forward * z + Vector3.up * y;
            transform.position += delta.normalized * (speed * Time.unscaledDeltaTime);
        }

        private void OnDisable() => Cursor.lockState = CursorLockMode.None;

        private static int Key(KeyCode code) => Input.GetKey(code) ? 1 : 0;
    }
}

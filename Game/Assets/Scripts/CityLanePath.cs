using UnityEngine;

namespace Panos.City
{
    // Ordered local-space waypoints for a future traffic controller; not a live traffic simulation.
    public sealed class CityLanePath : MonoBehaviour
    {
        [SerializeField] private Vector3[] points = System.Array.Empty<Vector3>();
        public System.Collections.Generic.IReadOnlyList<Vector3> Points => points;
        public void SetPoints(Vector3[] value) => points = value;

        private void OnDrawGizmosSelected()
        {
            Gizmos.color = new Color(.15f, .9f, .75f);
            for (int i = 1; i < points.Length; i++)
            {
                Vector3 from = transform.TransformPoint(points[i - 1]), to = transform.TransformPoint(points[i]);
                Gizmos.DrawLine(from, to);
                if (i % 5 == 0) Gizmos.DrawSphere(to, .12f);
            }
        }
    }
}

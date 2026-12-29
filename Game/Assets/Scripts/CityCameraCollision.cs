using System;
using UnityEngine;

namespace Panos.City
{
    // Reused query storage belongs to the individual camera, never a global pool.
    // PhysX does not guarantee which hits are returned when its caller-filled buffer
    // saturates. Repeat with a larger buffer; the uncommon >1024 case uses the
    // complete allocating query rather than compromising camera clipping.
    public static class CityCameraCollision
    {
        public static float Distance(Vector3 pivot, float radius, Vector3 back, float distance,
            float minimum, float padding, Transform ignored, ref RaycastHit[] buffer, bool rigidbodyRoot = false)
        {
            if (buffer == null || buffer.Length == 0) buffer = new RaycastHit[16];
            int hits;
            RaycastHit[] source;
            while (true)
            {
                hits = Physics.SphereCastNonAlloc(pivot, radius, back, buffer, distance, ~0,
                    QueryTriggerInteraction.Ignore);
                if (hits < buffer.Length) { source = buffer; break; }
                if (buffer.Length >= 1024)
                {
                    source = Physics.SphereCastAll(pivot, radius, back, distance, ~0, QueryTriggerInteraction.Ignore);
                    hits = source.Length;
                    break;
                }
                Array.Resize(ref buffer, Math.Min(1024, buffer.Length * 2));
            }
            // Ignore the player/vehicle and preserve the original minimum/padding.
            for (int i = 0; i < hits; i++)
            {
                var hit = source[i];
                var collider = hit.collider;
                if (collider && (!ignored || !(rigidbodyRoot ? hit.transform : collider.transform).IsChildOf(ignored)))
                    distance = Mathf.Min(distance, Mathf.Max(minimum, hit.distance - padding));
            }
            return distance;
        }
        // Returns just the valid prefix; never retain pooled hits past this query.
        public static RaycastHit[] Raycast(Vector3 origin, Vector3 direction, float distance,
            ref RaycastHit[] buffer, out int hits)
        {
            if (buffer == null || buffer.Length == 0) buffer = new RaycastHit[16];
            while (true)
            {
                hits = Physics.RaycastNonAlloc(origin,direction,buffer,distance,Physics.DefaultRaycastLayers,
                    QueryTriggerInteraction.UseGlobal);
                if (hits < buffer.Length) return buffer;
                if (buffer.Length >= 1024)
                {
                    var all = Physics.RaycastAll(origin,direction,distance,Physics.DefaultRaycastLayers,
                        QueryTriggerInteraction.UseGlobal);
                    hits = all.Length;
                    return all;
                }
                Array.Resize(ref buffer, Math.Min(1024, buffer.Length*2));
            }
        }
    }
}

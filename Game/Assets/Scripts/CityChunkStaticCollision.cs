using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // World-space XZ, never the visual camera height. Invalid sources fail open.
    internal readonly struct CityPhysicsRegion
    {
        internal readonly Vector2 Center;
        internal readonly float HardRadius, EnterRadius, ExitRadius;
        internal CityPhysicsRegion(Vector2 center,float hardRadius,float enterRadius,float exitRadius)
        { Center=center; HardRadius=hardRadius; EnterRadius=enterRadius; ExitRadius=exitRadius; }
        internal bool Valid=>float.IsFinite(Center.x)&&float.IsFinite(Center.y)&&
            float.IsFinite(HardRadius)&&float.IsFinite(EnterRadius)&&float.IsFinite(ExitRadius)&&
            HardRadius>=0&&EnterRadius>=HardRadius&&ExitRadius>=EnterRadius;
    }

    internal readonly struct CityStaticCollisionInterest
    {
        internal readonly IReadOnlyList<CityPhysicsRegion> Regions;
        internal bool Enabled=>Regions!=null&&Regions.Count>0;
        internal CityStaticCollisionInterest(IReadOnlyList<CityPhysicsRegion> regions){Regions=regions;}
        internal bool Includes(Bounds bounds,bool currentlyEnabled)=>Intersects(bounds,currentlyEnabled?2:1);
        internal bool IncludesHard(Bounds bounds)=>Intersects(bounds,0);
        private bool Intersects(Bounds bounds,int band)
        {
            if(!Enabled)return true;
            var min=bounds.min;var max=bounds.max;
            for(int i=0;i<Regions.Count;i++)
            {
                var r=Regions[i];if(!r.Valid)return true;
                double x=Math.Max(0,Math.Max((double)min.x-r.Center.x,r.Center.x-(double)max.x));
                double z=Math.Max(0,Math.Max((double)min.z-r.Center.y,r.Center.y-(double)max.z));
                double radius=band==2?r.ExitRadius:band==1?r.EnterRadius:r.HardRadius;
                if(x*x+z*z<=radius*radius)return true;
            }
            return false;
        }
        internal bool Covers(Bounds bounds)
        {
            if(!Enabled)return true;
            var min=bounds.min;var max=bounds.max;
            for(int i=0;i<Regions.Count;i++)
            {
                var r=Regions[i];if(!r.Valid)return true;
                double x=Math.Max(Math.Abs((double)min.x-r.Center.x),Math.Abs((double)max.x-r.Center.x));
                double z=Math.Max(Math.Abs((double)min.z-r.Center.y),Math.Abs((double)max.z-r.Center.y));
                double radius=r.HardRadius;
                if(x*x+z*z<=radius*radius)return true;
            }
            return false;
        }
    }

    public sealed partial class CityChunk
    {
        // Static, explicitly admitted colliders only. A 64m spatial cohort is
        // tested by its complete bounds first; individual colliders are visited
        // only at an interest boundary or if a whole cohort changes state.
        private sealed class StaticColliderEntry
        {
            internal Collider collider;
            internal Bounds bounds, sourceMeshBounds;
            internal Matrix4x4 placement;
            internal Mesh sourceMesh;
            internal bool enabled, retired;
            internal StaticColliderCohort cohort;
        }
        private sealed class StaticColliderCohort
        {
            internal readonly List<StaticColliderEntry> entries=new();
            internal Bounds bounds;
            internal int enabledCount;
        }
        private readonly Dictionary<Vector2Int,StaticColliderCohort> staticCollisionCohorts=new();
        private readonly HashSet<Collider> staticCollisionOwners=new();
        private readonly Queue<StaticColliderEntry> staticCollisionQueue=new();
        private readonly List<StaticColliderEntry> disabledStaticOwners=new();
        private CityStaticCollisionInterest staticCollisionInterest;
        private int staticCollisionDisabled;
        internal int RegisteredStaticColliderCount=>staticCollisionOwners.Count;
        internal int PolicyDisabledStaticColliderCount=>staticCollisionDisabled;
        internal bool HasPendingStaticCollisionInterest=>staticCollisionQueue.Count>0;

        internal bool ProcessNextStaticCollisionInterest()
        {
            if(!Application.isPlaying||staticCollisionQueue.Count==0)return false;
            var entry=staticCollisionQueue.Dequeue();
            if(!entry.retired&&!entry.enabled&&entry.collider&&staticCollisionInterest.Includes(entry.bounds,false))
                SetStaticCollision(entry,entry.cohort,true);
            return true; // one atomic collider or stale-queue discard
        }

        internal void SetStaticCollisionInterest(CityStaticCollisionInterest interest)
        {
            if(!Application.isPlaying)return; // no editor/Verify side effects
            staticCollisionInterest=interest;
            GuardStaticCollisionOwners();
            staticCollisionQueue.Clear();
            foreach(var group in staticCollisionCohorts.Values)
            {
                // Broadphase cannot omit any collider's outer edge.
                if(!interest.Includes(group.bounds,true))
                {
                    if(group.enabledCount!=0)
                        foreach(var entry in group.entries)SetStaticCollision(entry,group,false);
                    continue;
                }
                if(interest.Covers(group.bounds))
                {
                    if(group.enabledCount!=group.entries.Count)
                        foreach(var entry in group.entries)SetStaticCollision(entry,group,true);
                    continue;
                }
                foreach(var entry in group.entries)
                {
                    if(entry.retired)continue;
                    if(entry.enabled)SetStaticCollision(entry,group,interest.Includes(entry.bounds,true));
                    else if(interest.IncludesHard(entry.bounds))SetStaticCollision(entry,group,true);
                    else if(interest.Includes(entry.bounds,false))staticCollisionQueue.Enqueue(entry);
                }
            }
        }

        // A newly attached dynamic body/trigger is never managed by the
        // static policy. The world may also call this at pre-physics barriers.
        // Scan only currently suppressed explicit owners (not a hierarchy).
        internal void GuardStaticCollisionOwners()
        {
            for(int i=disabledStaticOwners.Count-1;i>=0;i--)
            {
                var entry=disabledStaticOwners[i];var c=entry.collider;
                if(!c||c.enabled||HasDynamicOwner(c)||ChangedStaticShape(entry))
                {
                    if(c&&!c.enabled)c.enabled=true; // original admitted flag was true
                    RetireStaticOwner(entry);
                }
            }
        }
        private static bool HasDynamicOwner(Collider c)
        {
            // PhysX attachedRigidbody may return NULL for a disabled collider
            // even after AddComponent<Rigidbody>. Check the exact parent chain
            // explicitly, including inactive owners; only <=30 reviewed slots.
            return c.isTrigger||c.GetComponentInParent<Rigidbody>(true)||c.GetComponentInParent<ArticulationBody>(true);
        }
        private static bool ChangedStaticShape(StaticColliderEntry entry)
        {
            var c=entry.collider;
            if(!c||!c.transform.localToWorldMatrix.Equals(entry.placement))return true;
            if(c is MeshCollider m)return !m.sharedMesh||m.sharedMesh!=entry.sourceMesh||
                !m.sharedMesh.bounds.Equals(entry.sourceMeshBounds);
            return !TryStaticBounds(c,out var now)||!now.Equals(entry.bounds);
        }
        private void RetireStaticOwner(StaticColliderEntry entry)
        {
            if(entry.retired)return;
            if(!entry.enabled)
            {disabledStaticOwners.Remove(entry);staticCollisionDisabled--;entry.cohort.enabledCount++;}
            entry.enabled=true;entry.retired=true;
            staticCollisionOwners.Remove(entry.collider);
        }
        private void SetStaticCollision(StaticColliderEntry entry,StaticColliderCohort group,bool enabled)
        {
            if(entry.retired)return;
            var c=entry.collider;
            if(!c){RetireStaticOwner(entry);return;}
            // Never undo a separate authored/dynamic owner's change.
            if(c.enabled!=entry.enabled){RetireStaticOwner(entry);return;}
            // The currently suppressed set was already guarded. A stable
            // enabled entry is authoritative without native shape/body queries.
            if(entry.enabled==enabled)return;
            if(HasDynamicOwner(c)||ChangedStaticShape(entry))
            {
                if(!c.enabled)c.enabled=true;
                RetireStaticOwner(entry);return;
            }
            c.enabled=enabled;entry.enabled=enabled;
            group.enabledCount+=enabled?1:-1;staticCollisionDisabled+=enabled?-1:1;
            if(enabled)disabledStaticOwners.Remove(entry);else disabledStaticOwners.Add(entry);
        }

        private static bool ActiveWithin(Transform child,Transform root)
        {
            for(var p=child;p&&p!=root;p=p.parent)if(!p.gameObject.activeSelf)return false;
            return true;
        }
        private static bool IsStaticCollider(Collider c)
        {
            if(!c||!c.enabled||HasDynamicOwner(c))return false;
            // Reject unknown shapes, terrain, character controllers, triggers.
            return c is MeshCollider||c is BoxCollider||c is SphereCollider||c is CapsuleCollider;
        }
        private bool KnownStaticAncestors(Transform node)
        {
            // No unknown behaviour can alter these colliders while dormant.
            for(var p=node;p&&p!=transform;p=p.parent)
            {
                if(p.TryGetComponent<Rigidbody>(out _)||p.TryGetComponent<ArticulationBody>(out _)||
                    p.GetComponents<MonoBehaviour>().Length>0)return false;
            }
            return true;
        }
        private static bool Finite(Vector3 v)=>float.IsFinite(v.x)&&float.IsFinite(v.y)&&float.IsFinite(v.z);
        private static bool TryStaticBounds(Collider c,out Bounds world)
        {
            world=default;
            // Disabled Collider.bounds is EMPTY, including during initial
            // inactive prefab staging. Derive a conservative true world AABB.
            Matrix4x4 matrix=c.transform.localToWorldMatrix;
            if(c is MeshCollider mesh)
            {
                if(!mesh.sharedMesh)return false;
                Bounds local=mesh.sharedMesh.bounds;Vector3 e=local.extents;
                Vector3 x=matrix.MultiplyVector(new Vector3(e.x,0,0));
                Vector3 y=matrix.MultiplyVector(new Vector3(0,e.y,0));
                Vector3 z=matrix.MultiplyVector(new Vector3(0,0,e.z));
                Vector3 ext=new(Mathf.Abs(x.x)+Mathf.Abs(y.x)+Mathf.Abs(z.x),
                    Mathf.Abs(x.y)+Mathf.Abs(y.y)+Mathf.Abs(z.y),Mathf.Abs(x.z)+Mathf.Abs(y.z)+Mathf.Abs(z.z));
                world=new Bounds(matrix.MultiplyPoint3x4(local.center),ext*2);
            }
            else
            {
                // PhysX scales primitive radius by a maximum axis. A sphere
                // envelope using the Frobenius norm is conservative even with
                // mirrored/nonuniform hierarchy scale and parent shear.
                Vector3 center,ext;
                if(c is BoxCollider box){center=box.center;ext=box.size*.5f;}
                else if(c is SphereCollider sphere){center=sphere.center;ext=Vector3.one*sphere.radius;}
                else if(c is CapsuleCollider capsule){center=capsule.center;ext=Vector3.one*Mathf.Max(capsule.height*.5f,capsule.radius);}
                else return false;
                float norm=Mathf.Sqrt(matrix.MultiplyVector(Vector3.right).sqrMagnitude+
                    matrix.MultiplyVector(Vector3.up).sqrMagnitude+matrix.MultiplyVector(Vector3.forward).sqrMagnitude);
                world=new Bounds(matrix.MultiplyPoint3x4(center),Vector3.one*(2*ext.magnitude*norm));
            }
            // Small additional contact/cooking margin. Any invalid or degenerate
            // source is kept at authored state, never disabled speculatively.
            if(!Finite(world.center)||!Finite(world.extents)||world.size.sqrMagnitude<=0)return false;
            world.Expand(Mathf.Max(.2f,c.contactOffset*2));return Finite(world.min)&&Finite(world.max);
        }

        // Called only by reviewed static prop creation paths. All other
        // colliders (source mesh, rails, roads, soils, play furniture, etc.) are
        // deliberately absent, not inferred from arbitrary hierarchy/name.
        internal void RegisterStaticCollider(Collider c)
        {
            if(!Application.isPlaying||!IsStaticCollider(c)||!KnownStaticAncestors(c.transform)||
                !TryStaticBounds(c,out var bounds)||!staticCollisionOwners.Add(c))return;
            var key=new Vector2Int(Mathf.FloorToInt(bounds.center.x/64),Mathf.FloorToInt(bounds.center.z/64));
            if(!staticCollisionCohorts.TryGetValue(key,out var group))
            {group=new StaticColliderCohort{bounds=bounds};staticCollisionCohorts.Add(key,group);}
            else group.bounds.Encapsulate(bounds);
            var entry=new StaticColliderEntry{collider=c,bounds=bounds,enabled=true,cohort=group,placement=c.transform.localToWorldMatrix};
            if(c is MeshCollider mesh){entry.sourceMesh=mesh.sharedMesh;entry.sourceMeshBounds=mesh.sharedMesh.bounds;}
            group.entries.Add(entry);group.enabledCount++;
            // Newly built collider should activate only if actually inside
            // EnterRadius, not the broader exit hysteresis band.
            SetStaticCollision(entry,group,staticCollisionInterest.IncludesHard(bounds));
            if(!entry.enabled&&staticCollisionInterest.Includes(bounds,false))staticCollisionQueue.Enqueue(entry);
        }
        internal void RegisterStaticColliderGroup(Transform root)
        {
            if(!Application.isPlaying||!root)return;
            foreach(var collider in root.GetComponentsInChildren<Collider>(true))
                if(ActiveWithin(collider.transform,root))RegisterStaticCollider(collider);
        }
        private void ReleaseStaticCollisionRegistry()
        {
            staticCollisionCohorts.Clear();staticCollisionOwners.Clear();staticCollisionQueue.Clear();disabledStaticOwners.Clear();
            staticCollisionInterest=default;staticCollisionDisabled=0;
        }
        private bool AdmissibleHousePrefab(string houseId,GameObject prefab)
        {
            if(!Application.isPlaying||!prefab||!prefab.activeSelf||!CityHouseCollisionPolicy.HasHouse(houseId,prefab))return false;
            // Only pure static imported FBX/prefab content. A custom behaviour,
            // dynamic body, trigger, or unknown component means no staging or
            // registry for this prefab. Never mutate the source prefab.
            foreach(var component in prefab.GetComponentsInChildren<Component>(true))
            {
                if(component is Transform||component is MeshFilter||component is MeshRenderer||component is LODGroup)continue;
                if(component is Collider collider && !collider.isTrigger&&
                    (collider is MeshCollider||collider is BoxCollider||collider is SphereCollider||collider is CapsuleCollider))continue;
                return false;
            }
            return true;
        }
        private void RegisterStaticHouseColliders(string houseId,Transform placement,Transform model)
        {
            foreach(var collider in placement.GetComponentsInChildren<MeshCollider>(true))
                if(ActiveWithin(collider.transform,placement)&&CityHouseCollisionPolicy.Admits(houseId,model,collider))
                    RegisterStaticCollider(collider);
        }
    }
}

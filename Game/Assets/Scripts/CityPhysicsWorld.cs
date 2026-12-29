using System.Collections.Generic;
using UnityEngine;
using Stopwatch = System.Diagnostics.Stopwatch;

namespace Panos.City
{
    public sealed partial class CityWorld
    {
        // Static colliders only. Rendering and requested city cells remain the
        // existing camera-centred square. Remote sources beyond that square
        // are not-ready; a future network/physics-only lease is separate.
        private const float PhysicsRefreshDistance = 8f;
        private const float PhysicsExitMargin = 64f;
        private const float PhysicsSafetyCellRadius = 64f;
        private const float PhysicsLookaheadSeconds = .5f;
        private const double SoftPhysicsBudgetMs = 3.0;
        private static readonly double PhysicsTickMs = 1000.0 / Stopwatch.Frequency;

        private sealed class PhysicsSource
        {
            public Transform Actor;
            public bool TracksTransform, Primary, HasForecast, Sampled;
            public Vector3 Position, Forecast, LastSample;
            public float Radius, Speed, Brake, RequiredRadius;
            public double MovingUntil;
            public bool Valid;
        }
        private readonly Dictionary<int, PhysicsSource> physicsSources = new();
        private readonly List<int> deadPhysicsSources = new();
        private readonly List<CityPhysicsRegion> physicsRegions = new(8);
        private readonly List<CityPhysicsRegion> nextPhysicsRegions = new(8);
        private readonly List<CityChunk> softPhysicsChunks = new(25);
        private readonly List<CityChunk> registeredPhysicsChunks = new(8);
        private bool physicsAdaptive, physicsDirty = true, softPhysicsDirty = true, softPhysicsWanted;
        private bool registeredPhysicsDirty = true;
        private int physicsHandle, softPhysicsCursor, lastSoftPhysicsFrame = -1;
        private CityFlight physicsFlight;
        private Camera physicsFlightCamera;
        private bool flightSampled;
        private Vector3 flightLastSample;
        private double flightMovingUntil;
        private CityStaticCollisionInterest CurrentStaticCollisionInterest => physicsAdaptive
            ? new CityStaticCollisionInterest(physicsRegions) : default;

        /// <summary>Register a runtime actor transform, not its detached camera.
        /// The optional primary owns the current rendered area on a teleport;
        /// other actors contribute only within the existing requested city.</summary>
        public int RegisterPhysicsInterest(Transform actor, float radius = 128f,
            float maxSpeed = 30f, float braking = 0f, bool primary = false)
        {
            if (!Application.isPlaying || !isActiveAndEnabled || !actor) return 0;
            return AddPhysicsSource(actor, actor.position, true, radius, maxSpeed, braking, primary);
        }

        /// <summary>Register an explicit runtime position. Call
        /// PreparePhysicsInterest before moving/teleporting or making a query.
        /// Brake is a positive guaranteed horizontal deceleration in m/s²
        /// where relevant; 0 means no braking model (e.g. spline tram/observer).</summary>
        public int RegisterPhysicsInterest(Vector3 position, float radius = 128f,
            float maxSpeed = 30f, float braking = 0f, bool primary = false)
            => Application.isPlaying && isActiveAndEnabled ? AddPhysicsSource(null, position, false, radius, maxSpeed, braking, primary) : 0;

        private int AddPhysicsSource(Transform actor, Vector3 position, bool transformSource,
            float radius, float speed, float braking, bool primary)
        {
            // One controlling local actor; remote actors never silently move
            // the active map away from the view. A replacement primary takes
            // precedence during a mode switch in the same frame.
            if (primary)
                foreach (var old in physicsSources.Values) old.Primary = false;
            do { if (++physicsHandle <= 0) physicsHandle = 1; }
            while (physicsSources.ContainsKey(physicsHandle));
            physicsSources.Add(physicsHandle, new PhysicsSource
            {
                Actor = actor, TracksTransform = transformSource, Primary = primary,
                Position = position, Radius = radius, Speed = speed, Brake = braking,
                Valid = Finite(position) && PositiveFinite(radius) && NonnegativeFinite(speed) && NonnegativeFinite(braking)
            });
            physicsDirty = true;
            return physicsHandle;
        }

        public bool HasPhysicsInterest(int handle) => handle != 0 && physicsSources.ContainsKey(handle);

        public void UnregisterPhysicsInterest(int handle)
        {
            // In a walker->tram transition, unregister and register are in the
            // same callback. Do not enable a whole city in that tiny gap.
            if (physicsSources.Remove(handle)) physicsDirty = true;
        }

        /// <summary>Ensure the hard collision region before a synchronous cast
        /// or actor step. A primary teleport loads necessary nearby source
        /// cells immediately. For remote/missing cells returns false: caller
        /// must gate its movement/query; no extra map tiles are created.</summary>
        public bool PreparePhysicsInterest(int handle, Vector3 position, float maxSpeed = -1f)
            => PreparePhysicsInterest(handle, position, maxSpeed, PhysicsSafetyCellRadius);

        /// <summary>As above, plus a conservative XZ swept/camera reach for a
        /// known next operation. Hard collision and required loaded-cell checks
        /// cover the entire supplied radius before returning true.</summary>
        public bool PreparePhysicsInterest(int handle, Vector3 position, float maxSpeed, float requiredCellRadius)
        {
            if (!Application.isPlaying || !isActiveAndEnabled || !physicsSources.TryGetValue(handle, out var source)) return false;
            if (!Finite(position) || (maxSpeed != -1f && !NonnegativeFinite(maxSpeed)) ||
                !NonnegativeFinite(requiredCellRadius) || requiredCellRadius > CityData.CellSize * 4f)
            {
                source.Valid = false;
                physicsDirty = true;
                RefreshPhysicsPolicy(); // unknown => all authored colliders
                return false;
            }
            if (maxSpeed >= 0 && source.Speed != maxSpeed)
            { source.Speed = maxSpeed; physicsDirty = true; }
            var actual = source.TracksTransform && source.Actor ? source.Actor.position : source.Position;
            if ((FlatPhysics(position) - FlatPhysics(actual)).sqrMagnitude > .0004f) source.MovingUntil = Time.unscaledTimeAsDouble + .25;
            if (source.TracksTransform)
            { source.Forecast = position; source.HasForecast = true; }
            else source.Position = position;
            source.Valid = PositiveFinite(source.Radius) && NonnegativeFinite(source.Speed) &&
                NonnegativeFinite(source.Brake);
            source.RequiredRadius = Mathf.Max(PhysicsSafetyCellRadius, requiredCellRadius);
            bool areaChanged = source.Primary && EnsurePrimaryArea(position, source.RequiredRadius);
            bool changed = RefreshPhysicsPolicy();
            bool guarded = GuardPhysicsOwners();
            bool ready = EnsurePhysicsCells(position, source.RequiredRadius, out bool built);
            if (changed || guarded || areaChanged || built) Physics.SyncTransforms();
            source.HasForecast = false;
            source.RequiredRadius = 0; // applied margin remains conservative until next refresh
            return ready;
        }

        /// <summary>Refresh all registered actor transforms before custom casts.
        /// FixedUpdate also does this before the ordinary physics simulation.</summary>
        public void RefreshPhysicsInterest()
        {
            bool changed = RefreshPhysicsPolicy();
            bool guarded = GuardPhysicsOwners();
            if (changed || guarded) Physics.SyncTransforms();
        }

        private bool GuardPhysicsOwners()
        {
            if (!physicsAdaptive) return false;
            if (registeredPhysicsDirty)
            {
                registeredPhysicsChunks.Clear();
                foreach (var c in loaded.Values)
                    if (c && c.RegisteredStaticColliderCount > 0) registeredPhysicsChunks.Add(c);
                registeredPhysicsDirty = false;
            }
            bool changed = false;
            foreach (var c in registeredPhysicsChunks)
            {
                if (!c || c.PolicyDisabledStaticColliderCount == 0) continue;
                int before = c.PolicyDisabledStaticColliderCount;
                c.GuardStaticCollisionOwners();
                changed |= c.PolicyDisabledStaticColliderCount != before;
            }
            return changed;
        }

        private static bool PositiveFinite(float x) => x > 0 && !float.IsInfinity(x);
        private static bool NonnegativeFinite(float x) => x >= 0 && !float.IsInfinity(x);
        private static bool Finite(Vector3 p) => !float.IsNaN(p.x) && !float.IsNaN(p.y) && !float.IsNaN(p.z) &&
            !float.IsInfinity(p.x) && !float.IsInfinity(p.y) && !float.IsInfinity(p.z);
        private static Vector2 FlatPhysics(Vector3 p) => new(p.x, p.z);

        private bool AddPhysicsRegion(Vector3 position, float radius, float speed, float brake, bool moving, float required = 0)
        {
            // Hard zone covers camera reach, one conservative movement horizon,
            // and configured braking distance where a real vehicle needs it.
            // Additional enter zone is filled on a time budget only while
            // moving. Exit hysteresis avoids repeatedly cooking at a boundary.
            float hard = radius + PhysicsRefreshDistance + PhysicsLookaheadSeconds * speed;
            if (brake > 0) hard += speed * speed / (2 * brake);
            hard = Mathf.Max(hard, required + PhysicsRefreshDistance);
            float enter = hard + (moving ? Mathf.Max(64f, speed * .75f) : 0f);
            float exit = enter + PhysicsExitMargin;
            if (!Finite(position) || !PositiveFinite(radius) || !NonnegativeFinite(speed) ||
                !NonnegativeFinite(brake) || !PositiveFinite(exit)) return false;
            nextPhysicsRegions.Add(new CityPhysicsRegion(FlatPhysics(position), hard, enter, exit));
            return true;
        }

        private bool CollectPhysicsRegions()
        {
            nextPhysicsRegions.Clear();
            deadPhysicsSources.Clear();
            double now = Time.unscaledTimeAsDouble;
            bool valid = true, primary = false;
            foreach (var pair in physicsSources)
            {
                var s = pair.Value;
                if (s.TracksTransform && !s.Actor) { deadPhysicsSources.Add(pair.Key); continue; }
                if (s.TracksTransform && !s.Actor.gameObject.activeInHierarchy) continue;
                var p = s.TracksTransform ? s.Actor.position : s.Position;
                if (!s.Valid || !Finite(p)) { valid = false; continue; }
                if (s.Sampled && (FlatPhysics(p) - FlatPhysics(s.LastSample)).sqrMagnitude > .0004f) s.MovingUntil = now + .25;
                s.Sampled = true;
                s.LastSample = p;
                bool moving = now < s.MovingUntil;
                primary |= s.Primary;
                valid &= AddPhysicsRegion(p, s.Radius, s.Speed, s.Brake, moving, s.RequiredRadius);
                // The caller's actual and intended positions form a union,
                // not a guessed straight-line route across a teleport.
                if (s.HasForecast && (FlatPhysics(s.Forecast) - FlatPhysics(p)).sqrMagnitude > PhysicsRefreshDistance * PhysicsRefreshDistance * .0625f)
                    valid &= AddPhysicsRegion(s.Forecast, s.Radius, s.Speed, s.Brake, moving, s.RequiredRadius);
            }
            foreach (int id in deadPhysicsSources) { physicsSources.Remove(id); physicsDirty = true; }

            // Only a known active free-flight controller qualifies as a
            // spectator fallback; an arbitrary camera is never physics truth.
            if (physicsFlightCamera != cityCamera)
            {
                physicsFlightCamera = cityCamera;
                physicsFlight = cityCamera ? cityCamera.GetComponent<CityFlight>() : null;
                flightSampled = false;
            }
            if (!primary && physicsFlight && physicsFlight.isActiveAndEnabled)
            {
                var p = cityCamera.transform.position;
                if (flightSampled && (FlatPhysics(p) - FlatPhysics(flightLastSample)).sqrMagnitude > .0004f) flightMovingUntil = now + .25;
                flightSampled = true; flightLastSample = p;
                valid &= AddPhysicsRegion(p, 128f, 250f, 0f, now < flightMovingUntil);
            }
            else flightSampled = false;
            return valid && nextPhysicsRegions.Count > 0;
        }

        private bool RefreshPhysicsPolicy()
        {
            if (!Application.isPlaying || !CollectPhysicsRegions()) return RestoreExactPhysicsInterest();
            bool changed = physicsDirty || !physicsAdaptive || physicsRegions.Count != nextPhysicsRegions.Count;
            if (!changed)
                for (int i = 0; i < physicsRegions.Count; i++)
                {
                    var a = physicsRegions[i]; var b = nextPhysicsRegions[i];
                    if ((a.Center - b.Center).sqrMagnitude >= PhysicsRefreshDistance * PhysicsRefreshDistance ||
                        Mathf.Abs(a.HardRadius - b.HardRadius) > 4f || Mathf.Abs(a.EnterRadius - b.EnterRadius) > 4f ||
                        Mathf.Abs(a.ExitRadius - b.ExitRadius) > 4f)
                    { changed = true; break; }
                }
            if (!changed) return false;
            physicsAdaptive = true;
            physicsDirty = false;
            physicsRegions.Clear();
            softPhysicsWanted = false;
            foreach (var region in nextPhysicsRegions)
            {
                physicsRegions.Add(region);
                softPhysicsWanted |= region.EnterRadius > region.HardRadius;
            }
            var interest = CurrentStaticCollisionInterest;
            foreach (var c in loaded.Values) if (c) c.SetStaticCollisionInterest(interest);
            softPhysicsDirty = true;
            return true;
        }

        private bool RestoreExactPhysicsInterest()
        {
            physicsDirty = true;
            if (!physicsAdaptive) return false;
            physicsAdaptive = false;
            softPhysicsWanted = false;
            foreach (var c in loaded.Values) if (c) c.SetStaticCollisionInterest(default);
            physicsRegions.Clear();
            softPhysicsChunks.Clear();
            softPhysicsDirty = true;
            return true;
        }

        private void ForgetPhysicsChunks()
        {
            physicsAdaptive = false;
            physicsDirty = softPhysicsDirty = true;
            softPhysicsWanted = false;
            physicsRegions.Clear();
            nextPhysicsRegions.Clear();
            softPhysicsChunks.Clear();
            registeredPhysicsChunks.Clear();
            registeredPhysicsDirty = true;
            softPhysicsCursor = 0;
        }

        private void ForgetPhysicsSources()
        {
            physicsSources.Clear();
            deadPhysicsSources.Clear();
            physicsFlight = null; physicsFlightCamera = null;
            flightSampled = false;
            ForgetPhysicsChunks();
        }

        // Before simulation, refresh even if the camera is stationary; a
        // remote actor or a transform teleported by external code may move.
        private void FixedUpdate()
        {
            if (!Application.isPlaying) return;
            RefreshPhysicsPolicy();
            GuardPhysicsOwners();
            foreach (var s in physicsSources.Values)
            {
                if (!s.Primary || !s.Valid || (s.TracksTransform && (!s.Actor || !s.Actor.gameObject.activeInHierarchy))) continue;
                var p = s.TracksTransform ? s.Actor.position : s.Position;
                if (!Finite(p)) continue;
                EnsurePrimaryArea(p);
                EnsurePhysicsCells(p, PhysicsSafetyCellRadius, out _);
                break;
            }
        }

        private Vector3 ActualStreamingPosition(Vector3 cameraPosition)
        {
            // In ordinary play actor/view separation is <44m. Only when a
            // primary actor has actually teleported and the follow camera is
            // one callback behind use the new actor position for this frame.
            foreach (var s in physicsSources.Values)
            {
                if (!s.Primary || !s.Valid || (s.TracksTransform && (!s.Actor || !s.Actor.gameObject.activeInHierarchy))) continue;
                var p = s.TracksTransform ? s.Actor.position : s.Position;
                if (Finite(p) && (FlatPhysics(p) - FlatPhysics(cameraPosition)).sqrMagnitude > 128f * 128f) return p;
                break;
            }
            return cameraPosition;
        }

        private bool EnsurePrimaryArea(Vector3 position, float safetyRadius = PhysicsSafetyCellRadius)
        {
            if (!HasCell(CellAt(position))) return false;
            int wanted = areaRange ?? radius;
            var center = CellAt(position);
            var low = CellAt(position - new Vector3(safetyRadius, 0, safetyRadius));
            var high = CellAt(position + new Vector3(safetyRadius, 0, safetyRadius));
            if (areaRange.HasValue && InArea(low, areaCenter, wanted) && InArea(high, areaCenter, wanted)) return false;
            bool adjacent = areaRange == wanted && Mathf.Max(Mathf.Abs(center.x - areaCenter.x), Mathf.Abs(center.y - areaCenter.y)) <= 1;
            if (!adjacent && (warm.Count != 0 || tooLarge.Count != 0)) ResetWarm();
            UpdateArea(center, wanted, adjacent);
            return true;
        }

        private bool EnsurePhysicsCells(Vector3 position, float safetyRadius, out bool built)
        {
            built = false;
            var center = CellAt(position);
            if (!areaRange.HasValue || !HasCell(center) || !InArea(center, areaCenter, areaRange.Value)) return false;
            bool ready = true;
            int rings = Mathf.CeilToInt(safetyRadius / CityData.CellSize);
            for (int ring = 0; ring <= rings; ring++)
            for (int z = -ring; z <= ring; z++)
            for (int x = -ring; x <= ring; x++)
            {
                if (Mathf.Max(Mathf.Abs(x), Mathf.Abs(z)) != ring) continue;
                var cell = center + new Vector2Int(x, z);
                var origin = CityData.Origin(cell);
                float dx = Mathf.Max(0, Mathf.Max(origin.x - position.x, position.x - origin.x - CityData.CellSize));
                float dz = Mathf.Max(0, Mathf.Max(origin.z - position.z, position.z - origin.z - CityData.CellSize));
                if (dx * dx + dz * dz > safetyRadius * safetyRadius || !HasCell(cell)) continue;
                if (!InArea(cell, areaCenter, areaRange.Value)) { ready = false; continue; }
                if (!loaded.TryGetValue(cell, out var c))
                {
                    built |= Add(cell);
                    loaded.TryGetValue(cell, out c);
                }
                if (!c || !c.gameObject.activeInHierarchy) ready = false;
            }
            return ready;
        }

        private void AdvanceSoftPhysicsInterest()
        {
            if (!Application.isPlaying || !physicsAdaptive || !softPhysicsWanted ||
                lastSoftPhysicsFrame == Time.frameCount) return;
            lastSoftPhysicsFrame = Time.frameCount;
            if (softPhysicsDirty)
            {
                softPhysicsChunks.Clear();
                foreach (var c in loaded.Values)
                    if (c && c.HasPendingStaticCollisionInterest) softPhysicsChunks.Add(c);
                softPhysicsCursor = 0;
                softPhysicsDirty = false;
            }
            if (softPhysicsChunks.Count == 0) return;
            long started = Stopwatch.GetTimestamp();
            do
            {
                if (softPhysicsCursor >= softPhysicsChunks.Count) softPhysicsCursor = 0;
                var c = softPhysicsChunks[softPhysicsCursor];
                if (!c || !c.HasPendingStaticCollisionInterest || !c.ProcessNextStaticCollisionInterest())
                { softPhysicsChunks.RemoveAt(softPhysicsCursor); continue; }
                softPhysicsCursor++;
            } while (softPhysicsChunks.Count != 0 &&
                (Stopwatch.GetTimestamp() - started) * PhysicsTickMs < SoftPhysicsBudgetMs);
        }
    }
}

using System.Collections.Generic;
using Stopwatch = System.Diagnostics.Stopwatch;
using UnityEngine;

namespace Panos.City
{
    [DisallowMultipleComponent]
    public sealed partial class CityWorld : MonoBehaviour
    {
        public const string ResourcePath = "Kemerovo/City";
        [SerializeField] private Camera cityCamera;
        [SerializeField] private Material[] materials;
        [SerializeField] private PhysicsMaterial[] surfacePhysics;
        [SerializeField] private CityOverrides edits;
        [SerializeField, Range(1, 4)] private int radius = 2;

        private CityData data;
        private readonly Dictionary<Vector2Int, CityChunk> loaded = new();
        private readonly Queue<Vector2Int> pending = new();
        private Vector2Int areaCenter;
        private int? areaRange;
        public bool LoadingArea => pending.Count > 0;
        private readonly List<Vector2Int> unloading = new();

        // Only already-built, just-retired cells. No speculative construction.
        // Never expose inactive entries through LoadedChunks.
        private const int MaxWarmTiles = 10;
        private const long MaxWarmBytes = 64L * 1024 * 1024;
        private readonly Dictionary<Vector2Int, (CityChunk chunk, long bytes)> warm = new();
        private readonly List<Vector2Int> warmOrder = new();
        private readonly HashSet<Vector2Int> tooLarge = new();
        private readonly List<MeshFilter> warmFilters = new();
        private readonly List<MeshCollider> warmColliders = new();
        private readonly HashSet<Mesh> warmMeshes = new();
        private long warmBytes;
        public int WarmCount => warm.Count;
        public long WarmEstimatedBytes => warmBytes;

        public CityOverrides Edits => edits;
#if UNITY_EDITOR
        public void BuildRoadSample(CityChunk sample, CityChunk.Road road) =>
            sample.BuildRoadSample(road, materials);
#endif
        private CityOverrides street, streetSource;
        public StreetRevision.Index History {get; private set;}
        public CityOverrides Street
        {
            get
            {
                if(street && streetSource==edits)return street;
                if(!edits)return null;
#if UNITY_EDITOR
                if(!UnityEditor.EditorUtility.IsPersistent(edits))return edits;
#endif
                streetSource=edits;
                street=ScriptableObject.CreateInstance<CityOverrides>();
                street.hideFlags=HideFlags.HideAndDontSave;
                History=new StreetRevision.Index();
                History.Load(edits,street,Resources.LoadAll<StreetRevision>("StreetHistory"));
                return street;
            }
        }

        public void ReloadStreet()
        {
            Clear();
            if(street)
            {
                if(Application.isPlaying)Destroy(street);
                else DestroyImmediate(street);
            }
            street=null;
            History=null;
        }
        public int LoadedCount => loaded.Count;
        public int AvailableCount => Data.TileCount;
        public IEnumerable<CityChunk> LoadedChunks => loaded.Values;

        private CityData Data => data ??= new CityData(Resources.Load<TextAsset>(ResourcePath));

        public void Configure(Camera camera, Material[] palette, CityOverrides cityEdits, PhysicsMaterial[] physics)
        {
            RestoreExactPhysicsInterest();
            ForgetPhysicsSources();
            ResetWarm();
            cityCamera = camera;
            materials = palette;
            edits = cityEdits;
            surfacePhysics = physics;
        }

        public CityChunk LoadedChunk(Vector2Int cell) => loaded.TryGetValue(cell, out var chunk) ? chunk : null;

        public Vector2Int CellAt(Vector3 localPosition) => CityData.CellAt(localPosition);

        public bool HasCell(Vector2Int cell) => Data.HasTile(cell);

        private void Start()
        {
            if (cityCamera)
            {
                RefreshPhysicsPolicy();
                UpdateArea(CellAt(cityCamera.transform.position), radius, false);
                int count = 4;
                while (count > 0 && pending.Count > 0)
                {
                    if (Add(pending.Peek())) count--;
                    pending.Dequeue();
                }
            }
            var tracks = Resources.Load<TramNetwork>(TramNetwork.Resource);
            if (cityCamera && tracks && tracks.edges.Count > 0)
                gameObject.AddComponent<TramDriver>().Setup(cityCamera, tracks);
        }

        private void LateUpdate()
        {
            if (cityCamera)
            {
                StreamArea(ActualStreamingPosition(cityCamera.transform.position), radius, Time.unscaledDeltaTime, true);
                if (!LoadingArea) AdvanceSoftPhysicsInterest();
            }
        }

        public bool IsSoil(Collider surface)
        {
            var chunk = surface.transform.parent ? surface.transform.parent.GetComponent<CityChunk>() : null;
            if (!chunk && surface.name == "Ручное покрытие") chunk = surface.GetComponentInParent<CityChunk>();
            if (!chunk) return false;
            if (surface.name == "Рельеф") return true;
            if (surface.name != "Ручное покрытие") return false;
            return chunk.Soil.Contains(surface);
        }

        // Original synchronous/count-limited request for all editing and
        // verification tools. Discard retained geometry before an exact call.
        public void ShowArea(Vector3 cameraPosition, int range, int perFrame = int.MaxValue)
        {
            RestoreExactPhysicsInterest();
            if (warm.Count != 0 || tooLarge.Count != 0) ResetWarm();
            UpdateArea(CityData.CellAt(cameraPosition), range, false);
            while (perFrame > 0 && pending.Count > 0)
            {
                if (Add(pending.Peek())) perFrame--;
                pending.Dequeue();
            }
        }

        // Game streaming. Preserve the original two complete queued tiles per
        // tick and their exact ring order; only defer the second after a first
        // slow atomic build. Never build outside the currently requested area.
        // This method can also be measured without warming in Editor checks.
        public void StreamArea(Vector3 cameraPosition, int range, float deltaSeconds,
            bool allowWarm, float budgetMilliseconds = 6f)
        {
            if (!allowWarm) { ShowArea(cameraPosition, range, 3); return; }
            RefreshPhysicsPolicy();
            var center = CityData.CellAt(cameraPosition);
            if (areaRange == range && areaCenter == center && pending.Count == 0) return;
            bool adjacent = areaRange == range &&
                Mathf.Max(Mathf.Abs(center.x - areaCenter.x), Mathf.Abs(center.y - areaCenter.y)) <= 1;
            if (!adjacent && (warm.Count != 0 || tooLarge.Count != 0)) ResetWarm();
            UpdateArea(center, range, adjacent);
            int done = 0;
            // Keep the first necessary tile regardless of the budget. The
            // inexpensive second tile is never delayed by an empty timer check.
            double expensiveMs = Mathf.Clamp(budgetMilliseconds * 2f, 10f, 20f);
            while (done < 2 && pending.Count > 0)
            {
                var cell = pending.Peek();
                long tick = Stopwatch.GetTimestamp();
                bool added = Add(cell);
                pending.Dequeue();
                if (!added) continue;
                if (++done == 1 && (Stopwatch.GetTimestamp() - tick) *
                    (1000.0 / Stopwatch.Frequency) > expensiveMs) break;
            }
        }

        private static bool InArea(Vector2Int cell, Vector2Int center, int range) =>
            Mathf.Abs(cell.x - center.x) <= range && Mathf.Abs(cell.y - center.y) <= range;

        private void UpdateArea(Vector2Int center, int range, bool retain)
        {
            if (areaRange == range && areaCenter == center) return;
            areaRange = null;
            pending.Clear();
            unloading.Clear();
            foreach (var cell in loaded.Keys)
                if (!InArea(cell, center, range)) unloading.Add(cell);
            foreach (var cell in unloading)
            {
                if (retain && loaded.Remove(cell, out var chunk) && chunk)
                    KeepWarm(cell, chunk, center, range);
                else Remove(cell);
            }
            // Unchanged original near-to-far order.
            for (int ring = 0; ring <= range; ring++)
            for (int z = -ring; z <= ring; z++)
            for (int x = -ring; x <= ring; x++)
            {
                if (Mathf.Max(Mathf.Abs(x), Mathf.Abs(z)) != ring) continue;
                var cell = center + new Vector2Int(x, z);
                if (!loaded.ContainsKey(cell) && HasCell(cell)) pending.Enqueue(cell);
            }
            areaCenter = center;
            areaRange = range;
        }

        private long EstimateWarmBytes(CityChunk chunk)
        {
            chunk.GetComponentsInChildren<MeshFilter>(true, warmFilters);
            chunk.GetComponentsInChildren<MeshCollider>(true, warmColliders);
            long bytes = 4096L + (warmFilters.Count + warmColliders.Count) * 1024L;
            foreach (var filter in warmFilters)
                if (filter.sharedMesh) warmMeshes.Add(filter.sharedMesh);
            foreach (var collider in warmColliders)
                if (collider.sharedMesh) warmMeshes.Add(collider.sharedMesh);
            foreach (var mesh in warmMeshes)
            {
                // Conservative buffer estimate, not actual process RSS.
                bytes += mesh.vertexCount * 96L;
                for (int i = 0; i < mesh.subMeshCount; i++) bytes += mesh.GetIndexCount(i) * 8L;
            }
            warmFilters.Clear();
            warmColliders.Clear();
            warmMeshes.Clear();
            return bytes;
        }

        private void KeepWarm(Vector2Int cell, CityChunk chunk, Vector2Int target, int range)
        {
            softPhysicsDirty = registeredPhysicsDirty = true;
            chunk.gameObject.SetActive(false);
            if (tooLarge.Contains(cell))
            {
                DestroyChunk(chunk.gameObject);
                return;
            }
            long bytes = EstimateWarmBytes(chunk);
            if (bytes > MaxWarmBytes)
            {
                tooLarge.Add(cell);
                DestroyChunk(chunk.gameObject);
                return;
            }
            // Don't evict an already-retained tile newly required by the
            // requested square just to save its outgoing neighbor.
            while (warm.Count >= MaxWarmTiles || warmBytes + bytes > MaxWarmBytes)
            {
                int i = 0;
                while (i < warmOrder.Count && InArea(warmOrder[i], target, range)) i++;
                if (i == warmOrder.Count)
                {
                    DestroyChunk(chunk.gameObject);
                    return;
                }
                var key = warmOrder[i];
                var old = warm[key];
                warm.Remove(key);
                warmOrder.RemoveAt(i);
                warmBytes -= old.bytes;
                if (old.chunk) DestroyChunk(old.chunk.gameObject);
            }
            warm.Add(cell, (chunk, bytes));
            warmOrder.Add(cell);
            warmBytes += bytes;
        }

        private void ResetWarm()
        {
            foreach (var entry in warm.Values)
                if (entry.chunk) DestroyChunk(entry.chunk.gameObject);
            warm.Clear();
            warmOrder.Clear();
            tooLarge.Clear();
            warmBytes = 0;
        }

        public void Rebuild(Vector2Int cell)
        {
            RestoreExactPhysicsInterest();
            ResetWarm(); // user edits / detail changes invalidate all retained tiles
            if (!loaded.ContainsKey(cell)) return;
            areaRange = null;
            Remove(cell);
            Add(cell);
        }

        public void Clear()
        {
            ForgetPhysicsChunks();
            ResetWarm();
            areaRange = null;
            pending.Clear();
            unloading.Clear();
            unloading.AddRange(loaded.Keys);
            foreach (var cell in unloading) Remove(cell);
        }

        public void VerifyData()
        {
            RestoreExactPhysicsInterest();
            ResetWarm();
            foreach (var cell in Data.Tiles)
            {
                if (!Add(cell)) continue;
                Remove(cell);
            }
        }

        private bool Add(Vector2Int cell)
        {
            if (loaded.ContainsKey(cell)) return false;
            if (warm.Remove(cell, out var entry))
            {
                warmOrder.Remove(cell);
                warmBytes -= entry.bytes;
                if (entry.chunk)
                {
                    entry.chunk.SetStaticCollisionInterest(CurrentStaticCollisionInterest);
                    loaded.Add(cell, entry.chunk);
                    entry.chunk.gameObject.SetActive(true);
                    softPhysicsDirty = registeredPhysicsDirty = true;
                    return true;
                }
            }
            using var reader = Data.Open(cell);
            if (reader == null) return false;
            var obj = new GameObject($"Участок {cell.x}, {cell.y}")
            {
                hideFlags = HideFlags.DontSave | HideFlags.NotEditable
            };
            obj.transform.SetParent(transform, false);
            obj.transform.localPosition = CityData.Origin(cell);
            try
            {
                var chunk = obj.AddComponent<CityChunk>();
                chunk.SetStaticCollisionInterest(CurrentStaticCollisionInterest);
                chunk.Build(cell, reader, materials, surfacePhysics, edits, true, Data, Street);
                loaded.Add(cell, chunk);
                softPhysicsDirty = registeredPhysicsDirty = true;
                return true;
            }
            catch
            {
                DestroyChunk(obj);
                throw;
            }
        }

        private void Remove(Vector2Int cell)
        {
            if (!loaded.Remove(cell, out var chunk) || !chunk) return;
            softPhysicsDirty = registeredPhysicsDirty = true;
            DestroyChunk(chunk.gameObject);
        }

        private static void DestroyChunk(GameObject obj)
        {
            obj.SetActive(false);
            if(obj.TryGetComponent<CityChunk>(out var chunk))chunk.ReleaseBuildAssets();
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }

        private void OnDisable()
        {
            ReloadStreet();
            ForgetPhysicsSources();
        }
    }
}

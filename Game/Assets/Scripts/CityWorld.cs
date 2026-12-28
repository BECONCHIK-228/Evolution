using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    [DisallowMultipleComponent]
    public sealed class CityWorld : MonoBehaviour
    {
        public const string ResourcePath = "Kemerovo/City";
        [SerializeField] private Camera cityCamera;
        [SerializeField] private Material[] materials;
        [SerializeField] private PhysicsMaterial[] surfacePhysics;
        [SerializeField] private CityOverrides edits;
        [SerializeField, Range(1, 4)] private int radius = 2;

        private CityData data;
        private readonly Dictionary<Vector2Int, CityChunk> loaded = new();
        private readonly HashSet<Vector2Int> wanted = new();
        private readonly List<Vector2Int> unloading = new();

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
            if (cityCamera) ShowArea(cityCamera.transform.position, radius, 4);
            var tracks = Resources.Load<TramNetwork>(TramNetwork.Resource);
            if (cityCamera && tracks && tracks.edges.Count > 0)
                gameObject.AddComponent<TramDriver>().Setup(cityCamera, tracks);
        }

        private void LateUpdate()
        {
            if (cityCamera) ShowArea(cityCamera.transform.position, radius, 2);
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

        public void ShowArea(Vector3 cameraPosition, int range, int perFrame = int.MaxValue)
        {
            Vector2Int center = CityData.CellAt(cameraPosition);
            wanted.Clear();
            for (int z = -range; z <= range; z++)
            for (int x = -range; x <= range; x++) wanted.Add(center + new Vector2Int(x, z));

            unloading.Clear();
            foreach (var cell in loaded.Keys)
                if (!wanted.Contains(cell)) unloading.Add(cell);
            foreach (var cell in unloading) Remove(cell);

            int loadedNow = 0;
            for (int ring = 0; ring <= range && loadedNow < perFrame; ring++)
            for (int z = -ring; z <= ring && loadedNow < perFrame; z++)
            for (int x = -ring; x <= ring && loadedNow < perFrame; x++)
            {
                if (Mathf.Max(Mathf.Abs(x), Mathf.Abs(z)) == ring &&
                    Add(center + new Vector2Int(x, z))) loadedNow++;
            }
        }

        public void Rebuild(Vector2Int cell)
        {
            if (!loaded.ContainsKey(cell)) return;
            Remove(cell);
            Add(cell);
        }

        public void Clear()
        {
            unloading.Clear();
            unloading.AddRange(loaded.Keys);
            foreach (var cell in unloading) Remove(cell);
        }

        public void VerifyData()
        {
            foreach (var cell in Data.Tiles)
            {
                if (!Add(cell)) continue;
                Remove(cell);
            }
        }

        private bool Add(Vector2Int cell)
        {
            if (loaded.ContainsKey(cell)) return false;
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
                chunk.Build(cell, reader, materials, surfacePhysics, edits, true, Data, Street);
                loaded.Add(cell, chunk);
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
            DestroyChunk(chunk.gameObject);
        }

        private static void DestroyChunk(GameObject obj)
        {
            obj.SetActive(false);
            if (Application.isPlaying) Destroy(obj);
            else DestroyImmediate(obj);
        }

        private void OnDisable() => ReloadStreet();
    }
}

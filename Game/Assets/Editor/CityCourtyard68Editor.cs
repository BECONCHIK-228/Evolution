using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace Panos.CityEditor
{
    // Check the installed city instance, not the standalone playground test scene.
    public static class CityCourtyard68Editor
    {
        public const string PropId = "f040cbfbecc853cebb313e84bc8a7aad";
        private const string Kind = "Playground68";
        private const string ModelPath = "Assets/City/Playground68/Playground68.fbx";
        private static readonly Vector3 Centre = new(1113.6131f, -.083904f, 1970.1331f);
        private const float Yaw = -1.020871f, Scale = 1.05088038f;
        private static readonly Vector2[] InnerSamples = {
            new(1114.4877f,1970.2052f),
            new(1098.4594f,1952.0246f),
            new(1128.1710f,1961.6778f),
            new(1116.8326f,1996.9130f)
        };
        private static readonly Vector2[] ExteriorSamples = {
            new(1092.9111f,1945.7314f),
            new(1132.9075f,1958.7261f),
            new(1117.6443f,2006.1581f)
        };

        private static CityWorld Load()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Exit Play Mode before verifying the city courtyard.");
            var city = Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = Object.FindFirstObjectByType<CityWorld>();
            }
            if (!city) throw new InvalidDataException("CityWorld was not loaded.");
            city.ReloadStreet();
            city.ShowArea(Centre, 1);
            return city;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 68 — площадка")]
        public static void Focus()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            var city = Load();
            if (city && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(Centre, Quaternion.Euler(72, 0, 0), 82);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 68 — площадка во дворе")]
        public static void Verify()
        {
            var city = Load();
            if (!city) return;
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            var props = city.Street.props.Where(p => p.kind == Kind && p.id == PropId).ToArray();
            if (props.Length != 1 || city.Street.Resolve(Kind) != model)
                throw new InvalidDataException("StreetRevision must register exactly one courtyard instance and the existing model.");
            var chunk = city.LoadedChunk(city.CellAt(Centre));
            if (!chunk || !chunk.Props.TryGetValue(PropId, out var root) || !root)
                throw new InvalidDataException("Registered playground did not spawn in CityChunk.");
            if (Vector3.Distance(root.position, Centre) > .035f ||
                Mathf.Abs(Mathf.DeltaAngle(root.eulerAngles.y, Yaw)) > .05f ||
                Vector3.Distance(root.localScale, Vector3.one * Scale) > .005f)
                throw new InvalidDataException($"Playground placement mismatch: {root.position}, {root.eulerAngles}, {root.localScale}.");
            var renderers = root.GetComponentsInChildren<MeshRenderer>();
            var colliders = root.GetComponentsInChildren<MeshCollider>();
            var materials = renderers.SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            if (renderers.Length != 10 || colliders.Length != 10 || materials.Length != 20 ||
                materials.Any(m => !m || !m.shader || !m.shader.name.StartsWith("Universal Render Pipeline/")))
                throw new InvalidDataException($"Invalid playground components: {renderers.Length}/{colliders.Length}/{materials.Length}.");
            var foundation = colliders.Single(c => c.name.Contains("Foundation_And_Rubber"));
            Physics.SyncTransforms();
            foreach (var p in InnerSamples)
            {
                if (!foundation.Raycast(new Ray(new Vector3(p.x, 8, p.y), Vector3.down), out var hit, 10) ||
                    Mathf.Abs(hit.point.y - .1f) > .035f)
                    throw new InvalidDataException($"Ground/placement does not match at world XZ {p}.");
            }
            foreach (var p in ExteriorSamples)
                if (foundation.Raycast(new Ray(new Vector3(p.x,8,p.y), Vector3.down), out _, 10))
                    throw new InvalidDataException($"Playground extends beyond its expected satellite border at {p}.");
            var bounds = renderers[0].bounds;
            foreach (var r in renderers) bounds.Encapsulate(r.bounds);
            Debug.Log($"CITY_COURTYARD68_PLAYGROUND_PASS: {renderers.Length} meshes/{colliders.Length} colliders/{materials.Length} materials; position={root.position}, yaw={Yaw}, scale={Scale}, bounds={bounds}; 4 internal/external probes.");
        }
    }
}

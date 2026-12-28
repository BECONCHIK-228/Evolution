using System;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Panos.CityEditor
{
    public static class CityPlayground68Editor
    {
        public const string ModelPath = "Assets/City/Playground68/Playground68.fbx";
        private const string TestPath = "Assets/Scenes/Playground68Test.unity";

        [MenuItem("pAnos/Кемерово/Проверки/Тестовая площадка 68")]
        public static void VerifyAndPrepare()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (!asset) throw new InvalidOperationException("Не импортирован FBX площадки.");
            var previous = SceneManager.GetActiveScene();
            var scene = EditorSceneManager.GetSceneByPath(TestPath);
            bool opened = !scene.IsValid() || !scene.isLoaded;
            bool create = !AssetDatabase.LoadAssetAtPath<SceneAsset>(TestPath);
            if (opened) scene = create ? EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive) : EditorSceneManager.OpenScene(TestPath, OpenSceneMode.Additive);
            try
            {
                var instance = scene.GetRootGameObjects().FirstOrDefault(o => o.name == "Playground68");
                if (!instance) instance = (GameObject)PrefabUtility.InstantiatePrefab(asset, scene);
                var renderers = instance.GetComponentsInChildren<MeshRenderer>();
                var colliders = instance.GetComponentsInChildren<MeshCollider>();
                var materials = renderers.SelectMany(r => r.sharedMaterials).Distinct().ToArray();
                if (renderers.Length != 10 || colliders.Length != 10 || materials.Length != 20 || materials.Any(m => !m || !m.shader.name.StartsWith("Universal Render Pipeline/")))
                    throw new InvalidOperationException($"Материалы или меши площадки: {renderers.Length}/{colliders.Length}/{materials.Length}.");
                var bounds = renderers[0].bounds; foreach (var r in renderers) bounds.Encapsulate(r.bounds);
                if (Mathf.Abs(bounds.size.x - 35.445f) > .08f || Mathf.Abs(bounds.size.y - 3.875f) > .08f || Mathf.Abs(bounds.size.z - 52.485f) > .08f)
                    throw new InvalidOperationException($"Неверный масштаб: {bounds.size}.");
                var foundation = colliders.First(c => c.name.Contains("Foundation_And_Rubber"));
                Physics.SyncTransforms();
                var origin = new Vector3(0, 10, 0);
                if (!foundation.Raycast(new Ray(origin, Vector3.down), out var hit, 20) || Mathf.Abs(hit.point.y) > .20f)
                    throw new InvalidOperationException("Нет коллизии покрытия у центра площадки.");
                if (create)
                {
                    SceneManager.SetActiveScene(scene);
                    var camera = new GameObject("Камера").AddComponent<Camera>();
                    camera.transform.position = bounds.center + new Vector3(32, 38, -40);
                    camera.transform.LookAt(bounds.center); camera.fieldOfView = 55; camera.farClipPlane = 300;
                    camera.clearFlags = CameraClearFlags.SolidColor; camera.backgroundColor = new Color(.36f,.42f,.47f);
                    var light = new GameObject("Солнце").AddComponent<Light>(); light.type = LightType.Directional;
                    light.intensity = 1.15f; light.transform.rotation = Quaternion.Euler(48,-45,0); light.shadows = LightShadows.Soft;
                    RenderSettings.ambientLight = new Color(.42f,.45f,.48f);
                    if (!EditorSceneManager.SaveScene(scene, TestPath)) throw new InvalidOperationException("Не сохранена отдельная тестовая сцена.");
                }
                Debug.Log($"PLAYGROUND_68_PASS: {renderers.Length} модулей, {colliders.Length} коллайдеров, {materials.Length} URP материалов, размер {bounds.size}, покрытие {hit.point.y:F2} м; отдельная сцена {TestPath}.");
                Selection.activeObject = asset;
            }
            finally
            {
                if (previous.IsValid() && previous.isLoaded) SceneManager.SetActiveScene(previous);
                if (opened && scene.IsValid()) EditorSceneManager.CloseScene(scene, true);
            }
        }
    }
}

using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CitySchool34Editor
    {
        private static readonly Vector3 Centre = new(881.94757f, 0, 2173.818f);
        private static Transform Load()
        {
            var city = Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = Object.FindFirstObjectByType<CityWorld>();
            }
            city.ShowArea(Centre, 1);
            var cell = new Vector2Int(0, 2);
            city.Rebuild(cell);
            var model = city.LoadedChunk(cell).Houses.Single(h => h.Id == "-1335532544").Model;
            if (!model || Vector3.Distance(model.position, Centre) > .05f)
                throw new InvalidDataException("Проверьте привязку школы на Шахтёров, 105.");
            return model;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 105 — Школа №34")]
        public static void Focus()
        {
            var model = Load();
            if (model && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(model.TransformPoint(-6.8f, 5, -44),
                    model.rotation * Quaternion.Euler(9, 0, 0), 24);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Школа №34")]
        public static void Verify()
        {
            if (Application.isBatchMode) CityProject.Verify();
            var model = Load();
            if (!model) return;
            Physics.SyncTransforms();
            var meshes = model.GetComponentsInChildren<MeshRenderer>();
            var materials = meshes.SelectMany(m => m.sharedMaterials).Distinct().ToArray();
            if (meshes.Length != 9 || materials.Any(m => !m || !m.shader.name.StartsWith("Universal Render Pipeline/")) ||
                materials.Count(m => m.mainTexture) < 6 ||
                Vector3.Dot(-model.forward, new Vector3(.883f,0,-.47f)) < .999f)
                throw new InvalidDataException("Проверьте импорт школы №34.");

            void Surface(float x, float depth, float y)
            {
                var origin = model.TransformPoint(x + 8.7f, y + 1, -depth - 37.3f);
                if (!Physics.RaycastAll(origin, Vector3.down, 2).Any(h => h.collider.transform.IsChildOf(model)
                    && Mathf.Abs(h.point.y - y) < .045f))
                    throw new InvalidDataException($"Нет покрытия {x}, {depth}, {y}");
            }
            Surface(-15.5f, 10, 1.94f);
            for (int i = 0; i < 12; i++) Surface(-15.5f, 12.16f + .32f*i, 1.94f - .15f*i);
            for (int d = 16; d <= 43; d++) Surface(-17, d, .15f);
            Surface(-84, -25, .15f);
            Surface(-85, -61, .185f);
            Surface(-64, -43, .165f);
            Surface(-10, -15, .14f);
            Surface(-17, -49, 8.19f);
            Surface(-10, -33, .14f);
            Debug.Log("SCHOOL34_PASS");
        }
    }
}

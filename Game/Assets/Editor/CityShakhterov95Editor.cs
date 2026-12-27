using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityShakhterov95Editor
    {
        private static readonly Vector3 Centre = new(920.00446f, 0, 1992.0046f);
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
            var cell = new Vector2Int(0, 1);
            city.Rebuild(cell);
            var model = city.LoadedChunk(cell).Houses.Single(h => h.Id == "89918258176").Model;
            if (!model || Vector3.Distance(model.position, Centre) > .05f)
                throw new InvalidDataException("Проверьте привязку дома на Шахтёров, 95.");
            return model;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 95 — Красное и Белое")]
        public static void Focus()
        {
            var model = Load();
            if (model && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(model.TransformPoint(5.5f, 2.6f, -16),
                    model.rotation * Quaternion.Euler(4, -12, 0), 8);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 95")]
        public static void Verify()
        {
            if (Application.isBatchMode) CityProject.Verify();
            var model = Load();
            if (!model) return;
            Physics.SyncTransforms();
            var meshes = model.GetComponentsInChildren<MeshRenderer>();
            var materials = meshes.SelectMany(m => m.sharedMaterials).Distinct().ToArray();
            if (meshes.Length != 7 || materials.Any(m => !m || !m.shader.name.StartsWith("Universal Render Pipeline/")) ||
                materials.Count(m => m.mainTexture) < 5)
                throw new InvalidDataException("Проверьте меши, текстуры и материалы дома 95.");
            var kb = model.InverseTransformPoint(meshes.Single(m => m.name == "S95_KB").bounds.center);
            Debug.Log($"S95_KB local {kb}, meshes {meshes.Length}, materials {materials.Length}");
            if (kb.x < 3 || kb.x > 9 || kb.z > -15 || Vector3.Dot(-model.forward, new Vector3(.883f,0,-.47f)) < .999f)
                throw new InvalidDataException("Вход КБ развёрнут неверно.");
            void Surface(float x, float depth, float y)
            {
                var origin = model.TransformPoint(x, y + 1, -depth);
                if (!Physics.RaycastAll(origin, Vector3.down, 2).Any(h => h.collider.transform.IsChildOf(model)
                    && Mathf.Abs(h.point.y - y) < .09f))
                    throw new InvalidDataException($"Нет покрытия {x}, {depth}, {y}");
            }
            Surface(-32, 3, 31.38f);
            Surface(0, 8, 31.98f);
            Surface(35, 7, 31.38f);
            Surface(8, 19.8f, .088f);
            Surface(8, 18.85f, .25f);
            Surface(8, 18.52f, .41f);
            Surface(8, 18.3f, .57f);
            Surface(5.25f, 17, .57f);
            Debug.Log("SHAKHTEROV_95_PASS");
        }
    }
}

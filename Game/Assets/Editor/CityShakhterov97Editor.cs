using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityShakhterov97Editor
    {
        private static readonly Vector3 Centre = new(966.24054f, 0, 2070.31266f);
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
            var model = city.LoadedChunk(cell).Houses.Single(h => h.Id == "89918229504").Model;
            if (!model || Vector3.Distance(model.position, Centre) > .05f)
                throw new InvalidDataException("Проверьте привязку дома на Шахтёров, 97.");
            return model;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров, 97 — Сбер и двор")]
        public static void Focus()
        {
            var model = Load();
            if (model && SceneView.lastActiveSceneView)
                SceneView.lastActiveSceneView.LookAtDirect(model.TransformPoint(4, 8, -12),
                    model.rotation * Quaternion.Euler(19, -12, 0), 44);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров, 97")]
        public static void Verify()
        {
            if (Application.isBatchMode) CityProject.Verify();
            var model = Load();
            if (!model) return;
            Physics.SyncTransforms();
            var meshes = model.GetComponentsInChildren<MeshRenderer>();
            var materials = meshes.SelectMany(m => m.sharedMaterials).Distinct().ToArray();
            if (meshes.Length != 11 || meshes.Any(m => m.name == "S97_Parking") || materials.Any(m => !m || !m.shader.name.StartsWith("Universal Render Pipeline/")) ||
                materials.Count(m => m.mainTexture) < 5)
                throw new InvalidDataException("Проверьте меши, текстуры и материалы дома 97.");
            var bank = model.InverseTransformPoint(meshes.Single(m => m.name == "S97_Sber").bounds.center);
            if (bank.x < 23 || bank.x > 32 || bank.z > -12 || Vector3.Dot(-model.forward, new Vector3(.883f,0,-.47f)) < .999f)
                throw new InvalidDataException("Проверьте ориентацию Сбера.");
            void Surface(float x, float depth, float y)
            {
                var origin = model.TransformPoint(x, y + 1, -depth);
                if (!Physics.RaycastAll(origin, Vector3.down, 2).Any(h => h.collider.transform.IsChildOf(model)
                    && Mathf.Abs(h.point.y - y) < .09f))
                    throw new InvalidDataException($"Нет покрытия {x}, {depth}, {y}");
            }
            Surface(-34, 3, 31.44f);
            Surface(0, 8, 32.04f);
            Surface(34, 7, 31.44f);
            Surface(2.9f, 15, .25f);
            Surface(2.9f, 14.62f, .41f);
            Surface(2.9f, 14.36f, .57f);
            for (int i = 0; i <= 12; i++)
                Surface(19.05f + .54f * i, 15, .1f + .47f * i / 12);
            foreach (float x in new[] {-120, -91, -60, -44, -30, 0, 24, 37})
                Surface(x, 19, .094f);
            for (int d = -27; d < 36; d++) Surface(-44, d, .099f);
            Surface(-29, -9.4f, .135f);
            Surface(-10, -5, .135f);
            Surface(10, -5, .135f);
            Surface(28.6f, -16.8f, .135f);
            // The shared Garden keeps all low hedges and grass rectangles, but
            // no tree geometry/physical obstruction may remain in the five pockets.
            var garden = meshes.Single(m => m.name == "S97_Garden");
            var gardenMesh = garden.GetComponent<MeshFilter>().sharedMesh;
            var gardenTriangles = Enumerable.Range(0, gardenMesh.subMeshCount)
                .Sum(i => (long)gardenMesh.GetIndexCount(i) / 3);
            if (gardenTriangles != 3196)
                throw new InvalidDataException($"Ожидалось 3196 сохранённых треугольников газона и кустов: {gardenTriangles}.");
            bool HasGardenSurface(float x, float depth, float min, float max)
            {
                return Physics.RaycastAll(model.TransformPoint(x, 8.5f, -depth), Vector3.down, 9f)
                    .Any(h => h.collider.transform == garden.transform && h.point.y >= min && h.point.y <= max);
            }
            foreach (var t in new[] {new Vector2(-104,-10.4f),new Vector2(-86,-10.4f),
                new Vector2(-74,-10.4f),new Vector2(-25,-8.1f),new Vector2(-4,-5.7f)})
            {
                if (!HasGardenSurface(t.x,t.y,.14f,.24f) || HasGardenSurface(t.x,t.y,.3f,8.5f))
                    throw new InvalidDataException($"Не сохранён свободный газон: {t.x}, {t.y}.");
            }
            if (!HasGardenSurface(-128,30.81f,.42f,1.6f))
                throw new InvalidDataException("Удалена существующая низкая живая изгородь.");
            Debug.Log("SHAKHTEROV_97_PASS: 11 meshes, parking removed, 5 lawn pockets and hedge retained.");
        }
    }
}

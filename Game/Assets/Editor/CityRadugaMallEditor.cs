using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityRadugaMallEditor
    {
        private const string HouseId = "350955214848";
        private static readonly Vector2Int Cell = new(0, 1);
        private static readonly Vector3 Centre = new(800.282f, 0, 1438.004f);
        private static readonly Vector3 ModelOrigin = new(765.5341f, 0, 1468.4088f);

        [MenuItem("pAnos/Кемерово/Переходы по карте/ТЦ Радуга")]
        public static void Focus()
        {
            var city = Prepare();
            if (!city) return;
            CityEditorWindow.Open();
            var view = SceneView.lastActiveSceneView;
            if (!view) return;
            view.LookAtDirect(new Vector3(775, 5, 1430), Quaternion.Euler(21, 118, 0), 116);
            view.Focus();
            view.Repaint();
        }

        private static CityWorld Prepare()
        {
            var city = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            }
            if (!city) throw new InvalidDataException("Карта Кемерова не найдена.");
            city.ShowArea(Centre, 2);
            city.Rebuild(Cell);
            return city;
        }

        [MenuItem("pAnos/Кемерово/Проверки/ТЦ Радуга — модель")]
        public static void Verify()
        {
            // Isolate the check from the user's open scene and streaming state.
            var test = new GameObject("Проверка ТЦ Радуга") { hideFlags = HideFlags.HideAndDontSave };
            try
            {
                var city = test.AddComponent<CityWorld>();
                var palette = new[] { "Grass", "Water", "Sidewalk", "Road", "Marking", "Wall", "Roof", "Paint-Grass", "Paint-Dirt", "Paint-Asphalt", "Paint-Gravel" }
                    .Select(n => AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat")).ToArray();
                var physics = new[] { "Grass", "Dirt", "Asphalt", "Gravel" }
                    .Select(n => AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial")).ToArray();
                var edits = AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");
                city.Configure(null, palette, edits, physics);
                city.ShowArea(Centre, 0);
                VerifyModel(city);
            }
            finally { UnityEngine.Object.DestroyImmediate(test); }
        }

        private static void VerifyModel(CityWorld city)
        {
            var house = city.LoadedChunk(Cell).Houses.Single(h => h.Id == HouseId);
            if (!house.Model || Vector3.Distance(house.Model.position, ModelOrigin) > .05f ||
                Quaternion.Angle(house.Model.rotation, Quaternion.Euler(0, 117.96887f, 0)) > .1f)
                throw new InvalidDataException("Модель ТЦ не установлена на исходной привязке.");
            var renderers = house.Model.GetComponentsInChildren<MeshRenderer>();
            var materials = renderers.SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            if (renderers.Length < 20 || materials.Length < 20 || materials.Any(m => !m || !m.shader || !m.shader.isSupported || !m.shader.name.StartsWith("Universal Render Pipeline/")))
                throw new InvalidDataException("Не импортирован полный фасад или материалы URP.");
            Physics.SyncTransforms();
            foreach (var sample in new[] { new Vector3(-37, 0, 5), new Vector3(75, 0, 5), new Vector3(-24, 0, 90) })
            {
                var world = house.Model.TransformPoint(sample);
                if (!Physics.RaycastAll(world + Vector3.up * 30, Vector3.down, 35)
                    .Any(h => h.collider.transform.IsChildOf(house.Model) && h.point.y > 5))
                    throw new InvalidDataException($"Нет коллизии крыши в точке {sample}.");
            }
            Debug.Log($"RADUGA_MALL_PASS: {renderers.Length} мешей, {materials.Length} материалов URP, привязка и три коллизии крыши.");
        }
    }
}

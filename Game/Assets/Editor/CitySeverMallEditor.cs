using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CitySeverMallEditor
    {
        private const string HouseId = "100378260480";
        private static readonly Vector2Int Cell = new(0, 1);
        private static readonly Vector3 Centre = new(709.2f, 0, 1637.5f);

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

        [MenuItem("pAnos/Кемерово/Переходы по карте/ТЦ Север")]
        public static void Focus()
        {
            var city = Prepare();
            if (!city) return;
            var view = SceneView.lastActiveSceneView;
            if (!view) return;
            // Camera on the avenue, looking back toward the southeast-facing entrance.
            view.LookAtDirect(Centre + new Vector3(12, 4, -7), Quaternion.Euler(19, 297.9f, 0), 85);
            view.Repaint();
        }

        [MenuItem("pAnos/Кемерово/Проверки/ТЦ Север — модель")]
        public static void Verify()
        {
            var city = Prepare();
            if (!city) return;
            var house = city.LoadedChunk(Cell).Houses.Single(h => h.Id == HouseId);
            if (!house.Model || Vector3.Distance(house.Model.position, Centre) > .5f ||
                Quaternion.Angle(house.Model.rotation, Quaternion.Euler(0, 297.9f, 0)) > .1f)
                throw new InvalidDataException("Привязка ТЦ Север не совпала с исходным контуром.");
            var site = city.LoadedChunk(Cell).MallSite;
            var renderers = house.Model.GetComponentsInChildren<MeshRenderer>(true);
            var materials = renderers.SelectMany(r => r.sharedMaterials).Distinct().ToArray();
            if (renderers.Length < 8 || materials.Length < 20 || materials.Any(m => !m || !m.shader || !m.shader.isSupported ||
                    !m.shader.name.StartsWith("Universal Render Pipeline/")))
                throw new InvalidDataException("Не загружены меши или материалы URP ТЦ Север.");
            Physics.SyncTransforms();
            // The replacement includes a real solid building and walkable front plaza.
            foreach (var sample in new[] { Vector3.zero, new Vector3(-15, 0, 0), new Vector3(15, 0, 0) })
            {
                var world = house.Model.TransformPoint(sample);
                if (!Physics.RaycastAll(world + Vector3.up * 30, Vector3.down, 35)
                        .Any(h => h.collider.transform.IsChildOf(house.Model) && h.point.y > 10))
                    throw new InvalidDataException($"Нет коллизии кровли: {sample}.");
            }
            // The FBX bake maps the former Blender front to negative local Z.
            var parking = house.Model.TransformPoint(new Vector3(0, 0, -40));
            if (Vector3.Dot((parking - house.Model.position).normalized, new Vector3(.884f, 0, -.468f)) < .99f)
                throw new InvalidDataException("Парковка не обращена к проспекту Шахтёров.");
            if (!Physics.RaycastAll(parking + Vector3.up * 3, Vector3.down, 4)
                .Any(h => (h.collider.transform.IsChildOf(house.Model) || (site && h.collider.transform.IsChildOf(site))) && h.point.y >= .08f))
                throw new InvalidDataException("Нет коллизии парковки перед ТЦ Север.");
            var glass = materials.SingleOrDefault(m => m.name == "Sever_ReflectiveGlass");
            if (!glass || !glass.mainTexture || glass.GetFloat("_Smoothness") < .8f)
                throw new InvalidDataException("Нет текстуры отражений или гладкого материала витражей.");
            foreach (var sample in new[] {
                new Vector3(15, 0, -37), new Vector3(15, 0, -54),
                new Vector3(15, 0, 25), new Vector3(15, 0, 45),
                new Vector3(-41.5f, 0, 0), new Vector3(43, 0, 0),
                new Vector3(0, 0, 51), new Vector3(0, 0, -44) })
            {
                var world = house.Model.TransformPoint(sample);
                if (!Physics.RaycastAll(world + Vector3.up * 1.5f, Vector3.down, 2)
                    .Any(h => (h.collider.transform.IsChildOf(house.Model) || (site && h.collider.transform.IsChildOf(site))) && h.point.y >= .08f))
                    throw new InvalidDataException($"Нет коллизии покрытия: {sample}.");
            }
            // Verify the actual imported collider, not Blender's source coordinates.
            // FBX may exchange handedness on X; either sign preserves the facade axis.
            bool SculptureHit(float x, float height)
            {
                var start = house.Model.TransformPoint(new Vector3(x, height, -33.2f));
                var direction = house.Model.TransformDirection(Vector3.forward);
                return Physics.RaycastAll(start, direction, 2.2f)
                    .Any(h => h.collider.transform.IsChildOf(house.Model) &&
                        h.collider.name.StartsWith("Sever_07") &&
                        Mathf.Abs(house.Model.InverseTransformPoint(h.point).z + 32.1f) < .35f);
            }
            var sculptureXs = new[] { -30f, -23f, 25f, 32f };
            if (!new[] { 1f, -1f }.Any(sign => sculptureXs.All(x =>
                    SculptureHit(x * sign, .22f) && SculptureHit(x * sign, 4.46f) &&
                    SculptureHit(x * sign, 6.62f))))
                throw new InvalidDataException("Скульптурные стойки смещены либо наклонены в импортированной модели.");
            Debug.Log("SEVER_SCULPTURES_PASS: 4 вертикальные конструкции, 12 попаданий на одной оси.");
            Debug.Log($"SEVER_MALL_PASS: {renderers.Length} мешей, {materials.Length} материалов URP, отражающие витражи, крыша, обе парковки и четыре проезда.");
        }
    }

    internal sealed class CitySeverImportRefresh : AssetPostprocessor
    {
        private const string ModelPath = "Assets/City/Buildings/Sever/TRC_Sever.fbx";
        private static void OnPostprocessAllAssets(string[] importedAssets, string[] deletedAssets,
            string[] movedAssets, string[] movedFromAssetPaths)
        {
            if (!importedAssets.Contains(ModelPath)) return;
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode) return;
                var city = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
                var cell = new Vector2Int(0, 1);
                if (city && city.LoadedChunk(cell))
                {
                    city.Rebuild(cell);
                    SceneView.RepaintAll();
                }
            };
        }
    }
}

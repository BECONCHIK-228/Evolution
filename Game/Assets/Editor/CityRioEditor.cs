using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityRioEditor
    {
        private const string HouseId = "558412733440";
        private static readonly Vector2Int Cell = new(0, 1);
        private static readonly Vector3 Centre = new(741.8f, 0, 1701f);

        [MenuItem("pAnos/Кемерово/Переходы по карте/ТЦ Рио")]
        public static void Focus()
        {
            var city = Object.FindFirstObjectByType<CityWorld>();
            if (!city)
            {
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city = Object.FindFirstObjectByType<CityWorld>();
            }
            if (!city) return;
            city.ShowArea(Centre, 2);
            city.Rebuild(Cell);
            CityEditorWindow.Open();
            var view = SceneView.lastActiveSceneView;
            if (!view) return;
            // Look towards the main north-facing facade from the access road.
            view.LookAtDirect(Centre + new Vector3(8, 5, 6), Quaternion.Euler(25, 208, 0), 95);
            view.Repaint();
        }

        [MenuItem("pAnos/Кемерово/Проверки/ТЦ Рио — модель")]
        public static void Verify()
        {
            var test = new GameObject("Проверка ТЦ Рио") { hideFlags = HideFlags.HideAndDontSave };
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
                var house = city.LoadedChunk(Cell).Houses.Single(h => h.Id == HouseId);
                if (!house.Model || Vector3.Distance(house.Model.position, Centre) > .3f)
                    throw new InvalidDataException("Модель Рио отсутствует или смещена.");
                var site = city.LoadedChunk(Cell).MallSite;
                var renderers = house.Model.GetComponentsInChildren<MeshRenderer>(true);
                var materials = renderers.SelectMany(r => r.sharedMaterials).Distinct().ToArray();
                if (renderers.Length < 85 || materials.Length < 25 || materials.Any(m => !m || !m.shader || !m.shader.isSupported || !m.shader.name.StartsWith("Universal Render Pipeline/")))
                    throw new InvalidDataException("Не импортирован полный фасад или материалы.");
                Physics.SyncTransforms();
                VerifySite(city.LoadedChunk(Cell));
                Vector3 Point(float x, float z) => house.Model.position + Quaternion.Euler(0, 28, 0) * new Vector3(x, 0, z);
                foreach (var sample in new[] { Point(-15, 0), Point(20, 2) })
                    if (!Physics.RaycastAll(sample + Vector3.up * 25, Vector3.down, 26).Any(h => h.collider.transform.IsChildOf(house.Model) && h.point.y > 7))
                        throw new InvalidDataException($"Нет коллизии крыши Рио в {sample}.");
                foreach (var sample in new[] { Point(0, 22), Point(39, 22), Point(40, -3.5f) })
                    if (!Physics.RaycastAll(sample + Vector3.up * 2, Vector3.down, 3).Any(h => (h.collider.transform.IsChildOf(house.Model) || (site && h.collider.transform.IsChildOf(site))) && h.point.y >= .08f && h.point.y <= .3f))
                        throw new InvalidDataException($"Нет покрытия подхода или парковки Рио в {sample}.");
                // New Sever-facing entrance on the recessed facade: landing, ramp and the moved door.
                foreach (var sample in new[] { (Point(8, -21.5f), .27f), (Point(8, -24.5f), .19f), (Point(4, -25.5f), .13f) })
                    if (!Physics.RaycastAll(sample.Item1 + Vector3.up * 1.5f, Vector3.down, 2).Any(h => h.collider.transform.IsChildOf(house.Model) && Mathf.Abs(h.point.y - sample.Item2) < .055f))
                        throw new InvalidDataException($"Нет крыльца или плавного подхода Рио в {sample.Item1}.");
                var door = Point(7.5f, -20.6f) + Vector3.up * 1.4f;
                var towardWall = Quaternion.Euler(0, 28, 0) * Vector3.forward;
                if (!Physics.RaycastAll(door, towardWall, .65f).Any(h => h.collider.transform.IsChildOf(house.Model)))
                    throw new InvalidDataException("Нет перенесённого входа Рио со стороны Севера.");
                var oldCanopy = Point(0, -26.0f) + Vector3.up * 3.6f;
                if (Physics.RaycastAll(oldCanopy, towardWall, .85f).Any(h => h.collider.transform.IsChildOf(house.Model)))
                    throw new InvalidDataException("На старом месте остался козырёк входа Рио.");
                Debug.Log($"RIO_MALL_PASS: {renderers.Length} мешей, {materials.Length} материалов, привязка, крыша, парковка, подходы и новый вход со стороны Севера.");
            }
            finally { Object.DestroyImmediate(test); }
        }

        private static void VerifySite(CityChunk chunk)
        {
            var site = chunk.MallSite;
            if (!site || chunk.GetComponentsInChildren<MeshFilter>().Any(m =>
                m.name is "Sever_04" or "Sever_06" or "Sever_08" or "Domingo_Paving" or "COL_Parking"))
                throw new InvalidDataException("Проверьте общую площадку, старую разметку и машины.");
            var surface = site.GetComponentsInChildren<MeshCollider>().Single(c => c.name == "Surface");
            int count = 0;
            void Route(float x, float y, float endX, float endY)
            {
                var a = new Vector3(x, 0, y);
                var b = new Vector3(endX, 0, endY);
                int steps = Mathf.CeilToInt(Vector3.Distance(a, b) * 4);
                float last = 0;
                for (int i = 0; i <= steps; i++)
                {
                    var p = site.position + Quaternion.Euler(0, 28.36f, 0) * Vector3.Lerp(a, b, (float)i / steps);
                    if (!surface.Raycast(new Ray(p + Vector3.up, Vector3.down), out var hit, 2) ||
                        (i > 0 && Mathf.Abs(hit.point.y - last) > .005f))
                        throw new InvalidDataException($"Разрыв покрытия или перепад у {p}");
                    last = hit.point.y;
                    count++;
                }
            }
            Route(-62, 25, 52, 25);
            Route(52, 67, 52, -96);
            Route(76, 67, 76, 24);
            Route(147, 67, 147, 31);
            Route(71, 33, 146, 33);
            Route(148, 32, 148, -102);
            Route(81, -22, 144, -22);
            Route(56, -106, 170, -106);
            Route(49, 0, 70, 0);
            Debug.Log($"MALL_SITE_PASS: {count} точек, 9 проездов, машины отключены.");
        }
    }
}

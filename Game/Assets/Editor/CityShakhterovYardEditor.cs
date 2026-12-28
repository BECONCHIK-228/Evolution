using System;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    public static class CityShakhterovYardEditor
    {
        private static CityWorld Load()
        {
            var city = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if (!city) throw new InvalidOperationException("Сначала откройте карту Кемерово.");
            city.ShowArea(new Vector3(1015, 0, 1808), 1);
            city.Rebuild(new Vector2Int(0, 1));
            city.Rebuild(new Vector2Int(1, 1));
            return city;
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров 58–64 — двор")]
        public static void Focus()
        {
            Load();
            var view = SceneView.lastActiveSceneView;
            if (view) view.LookAtDirect(new Vector3(1009, 7, 1820), Quaternion.Euler(13, 225, 0), 30);
        }

        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров 58–64 — двор")]
        public static void Verify()
        {
            var city = Load();
            Physics.SyncTransforms();
            var siteMeshes = city.LoadedChunk(new Vector2Int(0, 1)).GetComponentsInChildren<MeshFilter>()
                .Where(m => m.sharedMesh && m.sharedMesh.name.StartsWith("Yard5864_"))
                .Select(m => m.sharedMesh.name).OrderBy(n => n).ToArray();
            if (!siteMeshes.SequenceEqual(new[] {"Yard5864_Furniture", "Yard5864_Kerbs", "Yard5864_Paving"}))
                throw new InvalidOperationException("Состав двора без посадок изменён: " + string.Join(", ", siteMeshes));
            var houses = city.LoadedChunks.SelectMany(c => c.Houses).ToArray();
            foreach (var id in new[] {"191090311168", "250540818432", "250541772800", "250541773824", "101244542976"})
            {
                var house = houses.Single(h => h.Id == id);
                if (!house.Model || house.Height < 29 || !house.Model.GetComponentInChildren<MeshCollider>())
                    throw new InvalidOperationException($"Не загружена модель дома {id}");
            }
            foreach (var p in new[] {new Vector3(1022,2,1882), new Vector3(1046,2,1809),
                         new Vector3(1052,2,1753), new Vector3(966,2,1734), new Vector3(1080,2,1870),
                         new Vector3(1023,2,1804), new Vector3(1025,2,1805),
                         new Vector3(926,2,1785), new Vector3(904,2,1743), new Vector3(952,2,1703),
                         new Vector3(1099,2,1833), new Vector3(1000,2,1798)})
            {
                if (!Physics.Raycast(p, Vector3.down, out var hit, 3) ||
                    !hit.collider.GetComponent<MeshFilter>().sharedMesh.name.StartsWith("Yard5864_Paving"))
                    throw new InvalidOperationException($"Нет покрытия двора в {p} ({hit.collider})");
            }
            var landings = new Vector2[] {
                // Street shops and vestibules at 60.
                new(992.41f,1878.78f), new(985.37f,1866.27f), new(965.18f,1786.59f),
                new(979.38f,1811.76f), new(993.58f,1836.94f), new(1007.78f,1862.11f),
                // Both shopping fronts and the three residential entrances at 58.
                new(932.66f,1720.12f), new(940.36f,1715.91f), new(944.83f,1713.46f),
                new(950.35f,1733.45f), new(939.68f,1740.92f), new(947.47f,1755.18f),
                new(935.44f,1772.08f), new(930.88f,1763.76f), new(921.96f,1747.48f),
                new(918.92f,1741.93f), new(1024.09f,1795.25f), new(1083.96f,1805.69f),
                new(1071.26f,1850.84f)
            };
            foreach (var p in landings)
            {
                if (!Physics.Raycast(new Vector3(p.x, 2, p.y), Vector3.down, out var hit, 2) ||
                    hit.point.y < .48f || !houses.Any(h => h.Model && hit.transform.IsChildOf(h.Model)))
                    throw new InvalidOperationException($"Нет площадки лестницы в {p} ({hit.collider})");
            }
            Debug.Log("YARD_5864_PASS · 5 домов, 19 входных площадок, 12 точек проезда, включая обе стороны границы участков.");
        }
    }
}

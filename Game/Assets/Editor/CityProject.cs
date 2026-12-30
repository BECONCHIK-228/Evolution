using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;

namespace Panos.CityEditor
{
    public static class CityProject
    {
        public const string ScenePath = "Assets/Scenes/Kemerovo.unity";
        private const string Root = "Assets/City";

        [MenuItem("pAnos/Кемерово/Открыть карту", true, 0)]
        internal static bool CanOpen() => !EditorApplication.isPlayingOrWillChangePlaymode;

        [MenuItem("pAnos/Кемерово/Открыть карту", false, 0)]
        public static void Open()
        {
            if (!CanOpen() || !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            EditorSceneManager.OpenScene(ScenePath);
            CityEditorWindow.Open();
        }

        public static void Create()
        {
            EnsureDirectory(Root);
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (!shader) throw new InvalidOperationException("URP Lit не найден.");

            const string rendererPath = Root + "/CityRenderer.asset";
            const string pipelinePath = Root + "/CityPipeline.asset";
            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(rendererPath);
            if (!renderer)
            {
                renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                AssetDatabase.CreateAsset(renderer, rendererPath);
            }

            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pipelinePath);
            if (!pipeline)
            {
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                AssetDatabase.CreateAsset(pipeline, pipelinePath);
            }
            UnityEngine.Rendering.GraphicsSettings.defaultRenderPipeline = pipeline;
            QualitySettings.renderPipeline = pipeline;

            var colors = new[]
            {
                ("Grass", "#758955"), ("Water", "#50848D"), ("Sidewalk", "#A9A7A0"),
                ("Road", "#555861"), ("Marking", "#E6DFCC"), ("Wall", "#C6B9A5"),
                ("Roof", "#797871"), ("Paint-Grass", "#839C60"), ("Paint-Dirt", "#A18565"),
                ("Paint-Asphalt", "#646871"), ("Paint-Gravel", "#BCB39E")
            };
            var palette = new Material[colors.Length];
            for (int i = 0; i < colors.Length; i++)
            {
                var path = $"{Root}/{colors[i].Item1}.mat";
                palette[i] = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (!palette[i])
                {
                    ColorUtility.TryParseHtmlString(colors[i].Item2, out var color);
                    palette[i] = new Material(shader) { color = color };
                    AssetDatabase.CreateAsset(palette[i], path);
                }
                if (i != 1 && i != 4 && !palette[i].mainTexture)
                {
                    palette[i].mainTexture = BaseTexture(colors[i].Item1, i);
                    EditorUtility.SetDirty(palette[i]);
                }
                palette[i].SetFloat("_Smoothness", i == 1 ? .35f : .07f);
                EditorUtility.SetDirty(palette[i]);
            }
            var surfaces = new[] { "Grass", "Dirt", "Asphalt", "Gravel" };
            var friction = new[] { .56f, .43f, .78f, .63f };
            var physics = new PhysicsMaterial[surfaces.Length];
            for (int i = 0; i < surfaces.Length; i++)
            {
                string path = $"{Root}/Surface-{surfaces[i]}.physicMaterial";
                physics[i] = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(path);
                if (physics[i]) continue;
                physics[i] = new PhysicsMaterial(surfaces[i]) { dynamicFriction = friction[i], staticFriction = friction[i] };
                AssetDatabase.CreateAsset(physics[i], path);
            }

            const string editsPath = Root + "/ManualEdits.asset";
            var edits = AssetDatabase.LoadAssetAtPath<CityOverrides>(editsPath);
            if (!edits)
            {
                edits = ScriptableObject.CreateInstance<CityOverrides>();
                AssetDatabase.CreateAsset(edits, editsPath);
            }
            if (!File.Exists(ScenePath))
            {
                Scene scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
                var light = new GameObject("Солнце").AddComponent<Light>();
                light.type = LightType.Directional;
                light.intensity = 1.15f;
                light.shadows = LightShadows.Soft;
                light.transform.rotation = Quaternion.Euler(48, -32, 0);
                RenderSettings.ambientSkyColor = new Color(.64f, .68f, .74f);
                RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
                RenderSettings.ambientLight = new Color(.72f, .75f, .79f);
                RenderSettings.fog = true;
                RenderSettings.fogColor = new Color(.72f, .80f, .88f);
                RenderSettings.fogMode = FogMode.Linear;
                RenderSettings.fogStartDistance = 1500;
                RenderSettings.fogEndDistance = 3900;

                var camera = new GameObject("Камера города").AddComponent<Camera>();
                camera.tag = "MainCamera";
                camera.clearFlags = CameraClearFlags.SolidColor;
                camera.backgroundColor = RenderSettings.fogColor;
                camera.farClipPlane = 4500;
                camera.transform.SetPositionAndRotation(new Vector3(200, 160, 1450), Quaternion.Euler(39, 12, 0));
                camera.gameObject.AddComponent<CityFlight>();
                var world = new GameObject("Кемерово").AddComponent<CityWorld>();
                world.Configure(camera, palette, edits, physics);
                EditorSceneManager.SaveScene(scene, ScenePath);
            }
            else
            {
                var scene = EditorSceneManager.OpenScene(ScenePath);
                var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
                world.Configure(Camera.main, palette, edits, physics);
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
            }

            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            PlayerSettings.productName = "pAnos Evolution";
            PlayerSettings.companyName = "pAnos";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.bundleVersion = "0.1.0";
            AssetDatabase.SaveAssets();
        }

        private static Texture2D BaseTexture(string name, int index)
        {
            var upgraded=name switch{"Sidewalk"=>"Walk","Road" or "Paint-Asphalt"=>"Asphalt","Paint-Gravel"=>"Gravel",_=>null};
            if(upgraded!=null)
            {
                var physical=Resources.Load<Texture2D>("Kemerovo/RoadSurfaces/"+upgraded+"-Color");
                if(physical)return physical;
            }
            string path = $"{Root}/{name}-Texture.asset";
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (texture) return texture;
            const int size = 64;
            texture = new Texture2D(size, size, TextureFormat.RGB24, true)
            {
                name = name, wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear
            };
            var pixels = new Color32[size * size];
            var random = new System.Random(1906 + index);
            int variation = index is 0 or 7 or 8 or 10 ? 48 : 25;
            for (int z = 0; z < size; z++)
            for (int x = 0; x < size; x++)
            {
                int shade = 255 - random.Next(variation);
                if (index == 2 && (x % 16 == 0 || z % 16 == 0)) shade -= 42;
                if (index == 5 && (x % 32 == 0 || z % 32 == 0)) shade -= 25;
                pixels[z * size + x] = new Color32((byte)shade, (byte)shade, (byte)shade, 255);
            }
            texture.SetPixels32(pixels);
            texture.Apply();
            AssetDatabase.CreateAsset(texture, path);
            return texture;
        }

        public static void Verify()
        {
            EditorSceneManager.OpenScene(ScenePath);
            var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if (!world || world.AvailableCount < 500) throw new InvalidDataException("Нет полной карты.");
            world.VerifyData();
            world.ShowArea(new Vector3(600, 330, 850), 1);
            if (world.LoadedCount != 9) throw new InvalidDataException("В центре города ожидалось девять участков.");
            Debug.Log($"KEMEROVO_DATA_PASS: {world.AvailableCount} участков, {world.LoadedCount} вокруг камеры.");
            var destinations = new[]
            {
                new Vector3(1576, 0, 1937), new Vector3(658, 0, 1365), new Vector3(-1797, 0, -1825),
                new Vector3(1580, 0, -2649), new Vector3(-1205, 0, 3753), new Vector3(1351, 0, 3852)
            };
            foreach (var destination in destinations)
            {
                world.ShowArea(destination, 1);
                Physics.SyncTransforms();
                if (!Physics.Raycast(destination + Vector3.up * 600, Vector3.down, out var hit, 650) ||
                    !hit.collider.GetComponentInParent<CityChunk>())
                    throw new InvalidDataException($"Нет поверхности у точки {destination}.");
            }
            Debug.Log("KEMEROVO_DESTINATIONS_PASS: все шесть прежних контрольных точек покрыты.");
            world.Clear();
        }

        // Can be run in the interactive editor or with -executeMethod.
        [MenuItem("pAnos/Кемерово/Проверки/Дорога Радуги")]
        public static void VerifyRaduga()
        {
            var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if (!world)
            {
                if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                EditorSceneManager.OpenScene(ScenePath);
                world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            }
            world.ShowArea(new Vector3(675, 0, 1394), 2);
            world.Rebuild(new Vector2Int(0, 1));
            try
            {
                var chunk = world.LoadedChunk(new Vector2Int(0, 1));
                var paths = chunk.GetComponentsInChildren<CityLanePath>().Where(q=>!q.transform.parent.parent.parent.name.StartsWith("Шахтёров · продолжение")).ToArray();
                var profile = world.Edits.raduga;
                bool extended = profile.extensionEnabled;
                int expected = extended ? 10 : 4;
                if (paths.Length != expected) throw new InvalidDataException($"Ожидалось {expected} траекторий, получено {paths.Length}.");
                if (paths.Count(p => p.Points[^1].z > p.Points[0].z) != expected / 2)
                    throw new InvalidDataException("Направления движения не сбалансированы.");
                Physics.SyncTransforms();
                foreach (var path in paths)
                {
                    if (path.Points.Count < 2) throw new InvalidDataException("Пустая траектория.");
                    float length = Vector3.Distance(path.Points[0], path.Points[^1]);
                    if (length < 20) throw new InvalidDataException("Траектория короче участка.");
                    foreach (var pos in path.Points.Skip(1).Take(path.Points.Count - 2))
                    {
                        var hits = Physics.RaycastAll(path.transform.TransformPoint(pos) + Vector3.up * 2, Vector3.down, 3);
                        if (!hits.Any(h => h.collider.name == "Асфальт · две полосы" ||
                                           h.collider.name == "Асфальт · расширение до трёх полос"))
                            throw new InvalidDataException($"Нет дорожного коллайдера под траекторией {pos}.");
                    }
                }
                if (extended)
                {
                    float Station(Vector3 p) => Vector3.Dot(p - new Vector3(675.1151f, 0, 370.116f), new Vector3(.452590f, 0, .891719f));
                    foreach (float s in new[]{profile.wideningStart + 45, profile.extensionEnd - 35})
                    {
                        var crossing = paths.Where(p => s > Mathf.Min(Station(p.Points[0]), Station(p.Points[^1])) &&
                                                        s < Mathf.Max(Station(p.Points[0]), Station(p.Points[^1]))).ToArray();
                        if (crossing.Length != 6 || crossing.Count(p => p.Points[^1].z > p.Points[0].z) != 3)
                            throw new InvalidDataException($"На отметке {s} м ожидалось 3+3 полосы.");
                    }
                }
                Debug.Log($"RADUGA_PASS: {expected} траекторий, направления, дорожные коллайдеры{(extended ? ", 3+3 полосы после расширения" : "")}.");
            }
            finally { if (Application.isBatchMode) world.Clear(); }
        }

        public static void VerifyEditing()
        {
            EditorSceneManager.OpenScene(ScenePath);
            var world = UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            world.ShowArea(new Vector3(600, 330, 850), 1);
            var chunk = world.LoadedChunks.First(c => c.Houses.Count > 10 && c.Roads.Count > 5);
            var house = chunk.Houses.First(h => h.Height == CityChunk.DefaultHouseHeight &&
                h.Rings[0].Length >= 4 && !world.Edits.buildings.Exists(e => e.id == h.Id));
            string id = house.Id;
            string temporaryId = "verify-" + Guid.NewGuid().ToString("N");
            string folder = Path.GetFullPath(Path.Combine(Application.dataPath, "../..", "work", "Blender", "House_" + temporaryId));
            string assetPath = $"{Root}/Buildings/House_{temporaryId}.fbx";
            CityOverrides.Building building = null;
            CityOverrides.Road roadEdit = null;
            CityOverrides.Surface paint = null;
            try
            {
                house.Id = temporaryId;
                CityBlender.CreateDraft(house);
                var prefab = CityBlender.Apply(temporaryId);
                var bounds = prefab.GetComponentInChildren<MeshRenderer>().bounds;
                if (Mathf.Abs(bounds.size.y - house.Height) > .05f ||
                    !prefab.GetComponentInChildren<MeshCollider>())
                    throw new InvalidDataException($"Blender: неверная высота {bounds.size.y} вместо {house.Height} или нет коллизии.");
                if (prefab.GetComponentInChildren<MeshFilter>().sharedMesh.uv.Length == 0)
                    throw new InvalidDataException("Blender: потеряна UV-развёртка.");
                house.Id = id;
                building = new CityOverrides.Building
                {
                    id = id, model = prefab, blenderModel = true, offset = new Vector3(1, .2f, -1), rotationY = 17
                };
                var authoredRoad = chunk.Roads[0];
                var shifted = (Vector3[])authoredRoad.Points.Clone();
                shifted[0] += Vector3.right * 2;
                roadEdit = new CityOverrides.Road
                {
                    id = authoredRoad.Id, cell = chunk.Cell, width = authoredRoad.Width + 1,
                    points = shifted, flatCoordinates = true
                };
                paint = new CityOverrides.Surface { cell = chunk.Cell, center = new Vector2(40, 40),
                    size = new Vector2(12, 14), material = 2 };
                world.Edits.buildings.Add(building);
                world.Edits.roads.Add(roadEdit);
                world.Edits.surfaces.Add(paint);
                var cell = chunk.Cell;
                world.Rebuild(cell);
                chunk = world.LoadedChunk(cell);
                var placed = chunk.Houses.Find(h => h.Id == id).Model;
                if (!placed)
                    throw new InvalidDataException("Обновлённая модель пропала при пересборке участка.");
                var mesh = placed.GetComponentInChildren<MeshFilter>();
                var positions = mesh.sharedMesh.vertices.Select(mesh.transform.TransformPoint).ToArray();
                var heading = Quaternion.Euler(0, building.rotationY, 0);
                foreach (var corner in house.Rings.SelectMany(r => r))
                {
                    foreach (float y in new[] { 0f, house.Height })
                    {
                        var expected = chunk.transform.position + house.Pivot + building.offset +
                            heading * new Vector3(corner.x, y, corner.y);
                        if (!positions.Any(p => (p - expected).sqrMagnitude < .0004f))
                            throw new InvalidDataException($"Blender: не совпала вершина {expected}.");
                    }
                }
                var road = chunk.Roads.Find(r => r.Id == authoredRoad.Id);
                if (road == null || road.Points[0] != shifted[0] || road.Width != roadEdit.width)
                    throw new InvalidDataException("Правка дороги пропала при пересборке участка.");
                var surface = chunk.transform.Find("Ручное покрытие");
                if (!surface || !surface.GetComponent<MeshCollider>().sharedMaterial)
                    throw new InvalidDataException("Ручное покрытие или его физический материал не применились.");
                Debug.Log($"KEMEROVO_EDITING_PASS: Blender {bounds.size}, все вершины, UV, коллизия, покрытие и точка дороги.");
            }
            finally
            {
                if (building != null) world.Edits.buildings.Remove(building);
                if (roadEdit != null) world.Edits.roads.Remove(roadEdit);
                if (paint != null) world.Edits.surfaces.Remove(paint);
                world.Clear();
                if (File.Exists(assetPath)) AssetDatabase.DeleteAsset(assetPath);
                if (Directory.Exists(folder)) Directory.Delete(folder, true);
                const string models = Root + "/Buildings";
                if (Directory.Exists(models) && !Directory.EnumerateFileSystemEntries(models).Any())
                    AssetDatabase.DeleteAsset(models);
            }
        }

        private static void EnsureDirectory(string path)
        {
            if (!AssetDatabase.IsValidFolder(path)) AssetDatabase.CreateFolder("Assets", "City");
        }
    }
}

using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal sealed class CityEditorWindow : EditorWindow
    {
        private enum Mode { Navigate, House, Road, AddRoad, Brush, Rectangle }
        private static readonly string[] Modes = { "Обзор", "Дом", "Дорога", "Новая дорога", "Кисть", "Прямоугольник" };
        private static readonly string[] Surfaces = { "Трава", "Грунт", "Асфальт", "Гравий" };

        private CityWorld world;
        private Mode mode;
        private Vector2Int cell;
        private string houseId, roadId;
        private int material;
        private bool movingHouse;
        private int moveUndoGroup;
        private int node = -1;
        private float radius = 14;
        private float roadWidth = 6;
        private Vector3? firstCorner;
        private Vector3? lastDab;
        private Vector2 scroll;
        private bool showRaduga;

        internal static void Open() => GetWindow<CityEditorWindow>("Кемерово");

        [MenuItem("pAnos/Кемерово/Переходы по карте/Радуга — детальная дорога")]
        private static void FocusRaduga()
        {
            Open();
            var city = FindFirstObjectByType<CityWorld>();
            var view = SceneView.lastActiveSceneView;
            if (city)
            {
                city.ShowArea(new Vector3(700, 0, 1450), 2);
                city.Rebuild(new Vector2Int(0, 1));
            }
            if (view)
            {
                view.LookAtDirect(new Vector3(738, 0, 1517), Quaternion.Euler(27, 29, 0), 95);
                view.Repaint();
            }
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Радуга — вид с дороги")]
        private static void FocusRadugaStreet()
        {
            FocusRaduga();
            var view = SceneView.lastActiveSceneView;
            if (view)
            {
                view.LookAtDirect(new Vector3(690, 2.1f, 1421), Quaternion.Euler(1, 29, 0), 12);
                view.Repaint();
            }
        }

        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров — перекрёсток и шесть полос")]
        private static void FocusShakhterov()
        {
            FocusRaduga();
            var view = SceneView.lastActiveSceneView;
            if (view)
            {
                view.LookAtDirect(new Vector3(848, 0, 1720), Quaternion.Euler(40, 29, 0), 115);
                view.Repaint();
            }
        }

        private void OnEnable()
        {
            SceneView.duringSceneGui += SceneGui;
            Undo.undoRedoPerformed += Refresh;
        }

        private void OnDisable()
        {
            SceneView.duringSceneGui -= SceneGui;
            Undo.undoRedoPerformed -= Refresh;
            FinishHouseMove();
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode) world.Clear();
        }

        private void Refresh()
        {
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode) world.Clear();
            SceneView.RepaintAll();
            Repaint();
        }

        private void OnGUI()
        {
            world = FindFirstObjectByType<CityWorld>();
            if (!world)
            {
                if (GUILayout.Button("Открыть Кемерово")) CityProject.Open();
                return;
            }
            if (EditorApplication.isPlayingOrWillChangePlaymode) return;

            var view = SceneView.lastActiveSceneView;
            if (view && GUILayout.Button("Перейти к стартовой точке"))
            {
                var camera = Camera.main;
                view.LookAtDirect(camera ? camera.transform.position + camera.transform.forward * 200 : new Vector3(600, 160, 850),
                    camera ? camera.transform.rotation : Quaternion.Euler(39, 12, 0), 130);
                view.Repaint();
            }
            if (view && GUILayout.Button("Участок Шахтёров · Радуга")) FocusRaduga();
            if (view && GUILayout.Button("Шахтёров · перекрёсток")) FocusShakhterov();
            if (GUILayout.Button("Расстановка объектов")) CityRoadLibrary.Open();
            showRaduga = EditorGUILayout.Foldout(showRaduga, "Детальный участок Радуги", true);
            if (showRaduga && world.Edits)
            {
                var asset = new SerializedObject(world.Edits);
                asset.Update();
                EditorGUILayout.PropertyField(asset.FindProperty("raduga"), true);
                if (asset.ApplyModifiedProperties())
                {
                    EditorUtility.SetDirty(world.Edits);
                    AssetDatabase.SaveAssets();
                    world.Rebuild(new Vector2Int(0, 1));
                    SceneView.RepaintAll();
                }
            }
            var next = (Mode)GUILayout.SelectionGrid((int)mode, Modes, 3);
            if (next != mode)
            {
                FinishHouseMove();
                mode = next;
                firstCorner = lastDab = null;
                node = -1;
                SceneView.RepaintAll();
            }

            scroll = EditorGUILayout.BeginScrollView(scroll);
            GUILayout.Label($"Участки в Scene   {world.LoadedCount} / {world.AvailableCount}");
            switch (mode)
            {
                case Mode.House:
                    DrawHouse();
                    break;
                case Mode.Road:
                    DrawRoad();
                    break;
                case Mode.AddRoad:
                    roadWidth = EditorGUILayout.Slider("Ширина", roadWidth, 2, 25);
                    EditorGUILayout.HelpBox("Щёлкни по началу и концу короткого участка дороги.", MessageType.Info);
                    break;
                case Mode.Brush:
                case Mode.Rectangle:
                    material = EditorGUILayout.Popup("Покрытие", material, Surfaces);
                    if (mode == Mode.Brush)
                        radius = EditorGUILayout.Slider("Радиус, м", radius, 2, 96);
                    else
                        EditorGUILayout.HelpBox("Щёлкни по двум противоположным углам участка.", MessageType.Info);
                    break;
            }
            EditorGUILayout.EndScrollView();
        }

        private void DrawHouse()
        {
            var house = world.LoadedChunk(cell)?.Houses.Find(h => h.Id == houseId);
            if (house == null)
            {
                GUILayout.Label("Щёлкни по стене или крыше в Scene.");
                return;
            }
            GUILayout.Label($"Дом   {house.Id}", EditorStyles.boldLabel);
            var edit = world.Edits.buildings.Find(e => e.id == house.Id);
            EditorGUI.BeginChangeCheck();
            var model = (GameObject)EditorGUILayout.ObjectField("Модель", edit?.model, typeof(GameObject), false);
            var position = EditorGUILayout.Vector3Field("Смещение, м", edit?.offset ?? Vector3.zero);
            float rotation = EditorGUILayout.FloatField("Поворот, °", edit?.rotationY ?? 0);
            float height = house.Height;
            using (new EditorGUI.DisabledScope(model))
                height = EditorGUILayout.FloatField("Высота базового дома, м", height);
            GUILayout.Label(model ? "Высоту модели можно изменить в Blender." : "Перетаскивай стрелки X, Y, Z в Scene.", EditorStyles.wordWrappedMiniLabel);
            if (EditorGUI.EndChangeCheck())
            {
                Undo.RecordObject(world.Edits, "Правка дома");
                edit ??= AddHouseEdit(house.Id);
                if (edit.model != model) edit.blenderModel = false;
                edit.model = model;
                edit.offset = position;
                edit.rotationY = rotation;
                if (!model && !Mathf.Approximately(height, house.Height)) edit.height = Mathf.Max(1f, height);
                Save(cell);
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Открыть в Blender"))
                {
                    var requested = house;
                    EditorApplication.delayCall += () => Handle(() => CityBlender.Open(requested));
                }
                if (GUILayout.Button("Применить из Blender"))
                {
                    var requested = house.Id;
                    var requestedCell = cell;
                    EditorApplication.delayCall += () => Handle(() =>
                    {
                        if (!world || EditorApplication.isPlayingOrWillChangePlaymode) return;
                        var prefab = CityBlender.Apply(requested);
                        Undo.RecordObject(world.Edits, "Импорт Blender");
                        var stored = world.Edits.buildings.Find(e => e.id == requested) ?? AddHouseEdit(requested);
                        stored.model = prefab;
                        stored.blenderModel = true;
                        Save(requestedCell);
                    });
                }
            }
        }

        private static void Handle(Action action)
        {
            try { action(); }
            catch (Exception ex) { EditorUtility.DisplayDialog("Кемерово", ex.Message, "Закрыть"); }
        }

        private CityOverrides.Building AddHouseEdit(string id)
        {
            var created = new CityOverrides.Building { id = id };
            world.Edits.buildings.Add(created);
            return created;
        }

        private void DrawRoad()
        {
            var road = world.LoadedChunk(cell)?.Roads.Find(r => r.Id == roadId);
            if (road == null)
            {
                GUILayout.Label("Щёлкни рядом с осью дороги в Scene.");
                return;
            }
            GUILayout.Label($"Дорога   {road.Id}", EditorStyles.boldLabel);
            EditorGUI.BeginChangeCheck();
            float width = EditorGUILayout.Slider("Ширина, м", road.Width, 1, 25);
            if (EditorGUI.EndChangeCheck()) ChangeRoad(road, width, road.Points);
            if (node > 0 && node < road.Points.Length - 1 && GUILayout.Button("Удалить выбранную точку"))
            {
                ChangeRoad(road, width, road.Points.Where((_, i) => i != node).ToArray());
                node = -1;
            }
            GUILayout.Label("Щёлкни по узлу и перетащи его за стрелки.");
        }

        private void ChangeRoad(CityChunk.Road road, float width, Vector3[] points)
        {
            Undo.RecordObject(world.Edits, "Правка дороги");
            var edit = world.Edits.roads.Find(r => r.id == road.Id && r.cell == cell);
            if (edit == null)
            {
                edit = new CityOverrides.Road { id = road.Id, cell = cell };
                world.Edits.roads.Add(edit);
            }
            edit.points = points;
            edit.flatCoordinates = true;
            edit.width = width;
            Save(cell);
        }

        private void Save(Vector2Int changed)
        {
            EditorUtility.SetDirty(world.Edits);
            AssetDatabase.SaveAssetIfDirty(world.Edits);
            world.Rebuild(changed);
            SceneView.RepaintAll();
            Repaint();
        }

        private void SceneGui(SceneView view)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || !world || !view.camera) return;
            Event input = Event.current;
            if (input.rawType == EventType.MouseUp) FinishHouseMove();
            if (input.type == EventType.Repaint)
            {
                int previous = world.LoadedCount;
                world.ShowArea(view.camera.transform.position, 2, 3);
                if (world.LoadedCount != previous) view.Repaint();
            }
            if (mode == Mode.Navigate || input.alt) return;

            var ray = HandleUtility.GUIPointToWorldRay(input.mousePosition);
            bool haveHit = Physics.Raycast(ray, out var hit, 5500);
            var chunk = haveHit ? hit.collider.GetComponentInParent<CityChunk>() : null;
            if (mode == Mode.Road) RoadHandles();
            if (mode == Mode.House) HouseHandles(view.camera);
            if (input.type == EventType.Layout) HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));

            if (input.type == EventType.Repaint && chunk)
            {
                Handles.color = new Color(.8f, .92f, .35f);
                if (mode == Mode.Brush) Handles.DrawWireDisc(hit.point + Vector3.up * .25f, Vector3.up, radius);
                if (mode == Mode.Rectangle && firstCorner.HasValue) DrawRectangle(firstCorner.Value, hit.point);
                if (mode == Mode.AddRoad && firstCorner.HasValue) Handles.DrawDottedLine(firstCorner.Value, hit.point, 4);
            }
            if (input.type == EventType.MouseUp) lastDab = null;
            bool click = input.type == EventType.MouseDown;
            bool paintDrag = mode == Mode.Brush && input.type == EventType.MouseDrag;
            if ((!click && !paintDrag) || input.button != 0 || !chunk || GUIUtility.hotControl != 0) return;

            switch (mode)
            {
                case Mode.House:
                    PickHouse(chunk, hit);
                    break;
                case Mode.Road:
                    PickRoad(chunk, hit.point);
                    break;
                case Mode.AddRoad:
                    if (firstCorner.HasValue)
                    {
                        AddRoad(firstCorner.Value, hit.point);
                        firstCorner = null;
                    }
                    else firstCorner = hit.point;
                    break;
                case Mode.Brush:
                    if (!lastDab.HasValue || Vector3.Distance(lastDab.Value, hit.point) >= radius * .55f)
                    {
                        Paint(hit.point, new Vector2(radius * 2, radius * 2), true);
                        lastDab = hit.point;
                    }
                    break;
                case Mode.Rectangle:
                    if (firstCorner.HasValue)
                    {
                        Vector3 a = firstCorner.Value, b = hit.point;
                        Paint((a + b) * .5f, new Vector2(Mathf.Max(1, Mathf.Abs(a.x - b.x)), Mathf.Max(1, Mathf.Abs(a.z - b.z))), false);
                        firstCorner = null;
                    }
                    else firstCorner = hit.point;
                    break;
            }
            input.Use();
            view.Repaint();
            Repaint();
        }

        private void PickHouse(CityChunk chunk, RaycastHit hit)
        {
            cell = chunk.Cell;
            houseId = null;
            var modelHouse = chunk.Houses.Find(h => h.Model && hit.transform.IsChildOf(h.Model));
            if (modelHouse != null)
            {
                houseId = modelHouse.Id;
                return;
            }

            string mesh = hit.collider.name;
            if (mesh != "Фасады" && mesh != "Крыши") return;
            var local = hit.point - chunk.transform.position;
            float closest = float.PositiveInfinity;
            foreach (var house in chunk.Houses)
            {
                if (house.Model) continue;
                var edit = world.Edits.buildings.Find(e => e.id == house.Id);
                var p = Quaternion.Euler(0, -(edit?.rotationY ?? 0), 0) *
                    (local - house.Pivot - (edit?.offset ?? Vector3.zero));
                var point = new Vector2(p.x, p.z);
                if (p.y < -.02f || p.y > house.Height + .02f) continue;
                bool onWall = mesh == "Фасады" && house.Rings.Any(ring =>
                    Enumerable.Range(0, ring.Length).Any(i =>
                        HandleUtility.DistancePointToLineSegment(point, ring[i], ring[(i + 1) % ring.Length]) <= .03f));
                if (!onWall && !house.Contains(point)) continue;
                float scale = Mathf.Abs(p.y - house.Height);
                if (scale >= closest) continue;
                closest = scale;
                houseId = house.Id;
            }
        }

        private void PickRoad(CityChunk chunk, Vector3 point)
        {
            cell = chunk.Cell;
            roadId = null;
            node = -1;
            float closest = 16;
            foreach (var road in chunk.Roads)
            for (int i = 0; i + 1 < road.Points.Length; i++)
            {
                float distance = HandleUtility.DistancePointToLineSegment(point,
                    chunk.transform.position + road.Points[i], chunk.transform.position + road.Points[i + 1]);
                if (distance >= closest) continue;
                closest = distance;
                roadId = road.Id;
            }
        }

        private void RoadHandles()
        {
            var chunk = world.LoadedChunk(cell);
            var road = chunk?.Roads.Find(r => r.Id == roadId);
            if (road == null) return;
            Handles.color = Color.yellow;
            var points = road.Points.Select(p => chunk.transform.position + p + Vector3.up * .35f).ToArray();
            Handles.DrawAAPolyLine(4, points);
            for (int i = 0; i < points.Length; i++)
            {
                float size = HandleUtility.GetHandleSize(points[i]) * .09f;
                if (i != node && Handles.Button(points[i], Quaternion.identity, size, size, Handles.DotHandleCap))
                {
                    node = i;
                    Repaint();
                }
            }
            if (node < 0 || node >= points.Length) return;
            EditorGUI.BeginChangeCheck();
            var moved = Handles.PositionHandle(points[node], Quaternion.identity);
            if (EditorGUI.EndChangeCheck())
            {
                var updated = (Vector3[])road.Points.Clone();
                updated[node] = moved - chunk.transform.position - Vector3.up * .35f;
                ChangeRoad(road, road.Width, updated);
            }
        }

        private void HouseHandles(Camera camera)
        {
            var chunk = world.LoadedChunk(cell);
            var house = chunk?.Houses.Find(h => h.Id == houseId);
            if (house == null) return;
            var edit = world.Edits.buildings.Find(e => e.id == house.Id);
            var origin = chunk.transform.position + house.Pivot + (edit?.offset ?? Vector3.zero);
            var spin = Quaternion.Euler(0, edit?.rotationY ?? 0, 0);
            var handle = origin + Vector3.up * (house.Height * .5f);
            if (house.Model)
            {
                var renderers = house.Model.GetComponentsInChildren<Renderer>();
                if (renderers.Length > 0)
                {
                    if (Event.current.type == EventType.Repaint)
                        Handles.DrawOutline(renderers, Color.yellow, 0f);
                    var bounds = renderers[0].bounds;
                    foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
                    handle = bounds.center;
                }
            }
            else if (Event.current.type == EventType.Repaint)
                DrawHouseContour(house, origin, spin, camera);

            EditorGUI.BeginChangeCheck();
            var moved = Handles.PositionHandle(handle, Quaternion.identity);
            if (!EditorGUI.EndChangeCheck()) return;
            if (!movingHouse)
            {
                Undo.IncrementCurrentGroup();
                moveUndoGroup = Undo.GetCurrentGroup();
                Undo.SetCurrentGroupName("Перемещение дома");
                movingHouse = true;
            }
            Undo.RecordObject(world.Edits, "Перемещение дома");
            edit ??= AddHouseEdit(house.Id);
            edit.offset += moved - handle;
            EditorUtility.SetDirty(world.Edits);
            world.Rebuild(cell);
            Repaint();
            SceneView.RepaintAll();
        }

        private void FinishHouseMove()
        {
            if (!movingHouse) return;
            movingHouse = false;
            Undo.CollapseUndoOperations(moveUndoGroup);
            if (world) AssetDatabase.SaveAssetIfDirty(world.Edits);
        }

        private static void DrawHouseContour(CityChunk.House house, Vector3 origin, Quaternion spin, Camera camera)
        {
            var savedColor = Handles.color;
            var savedDepth = Handles.zTest;
            Handles.color = Color.yellow;
            Handles.zTest = UnityEngine.Rendering.CompareFunction.LessEqual;
            try
            {
                bool Visible(Vector3 at, Vector3 normal) =>
                    Vector3.Dot(normal, camera.orthographic ? -camera.transform.forward : camera.transform.position - at) > 0;
                foreach (var ring in house.Rings)
                {
                    var lower = ring.Select(p => origin + spin * new Vector3(p.x, 0.015f, p.y)).ToArray();
                    var up = Vector3.up * house.Height;
                    bool roof = Visible(origin + up, Vector3.up);
                    var faces = new bool[lower.Length];
                    for (int i = 0; i < faces.Length; i++)
                    {
                        var a = lower[i];
                        var b = lower[(i + 1) % lower.Length];
                        faces[i] = Visible((a + b + up) * .5f, Vector3.Cross(Vector3.up, b - a));
                        if (faces[i]) Handles.DrawAAPolyLine(3f, a, b);
                        if (faces[i] != roof) Handles.DrawAAPolyLine(3f, a + up, b + up);
                    }
                    for (int i = 0; i < faces.Length; i++)
                        if (faces[i] != faces[(i + faces.Length - 1) % faces.Length])
                            Handles.DrawAAPolyLine(3f, lower[i], lower[i] + up);
                }
            }
            finally
            {
                Handles.color = savedColor;
                Handles.zTest = savedDepth;
            }
        }

        private void AddRoad(Vector3 a, Vector3 b)
        {
            cell = new Vector2Int(Mathf.FloorToInt(a.x / 1024), Mathf.FloorToInt(a.z / 1024));
            var chunk = world.LoadedChunk(cell);
            if (!chunk || Vector3.Distance(a, b) < 1) return;
            int samples = Mathf.Clamp(Mathf.CeilToInt(Vector3.Distance(a, b) / 8), 1, 100);
            var points = new Vector3[samples + 1];
            for (int i = 0; i <= samples; i++)
            {
                var p = Vector3.Lerp(a, b, (float)i / samples) - chunk.transform.position;
                if (p.x < 0 || p.x >= 1024 || p.z < 0 || p.z >= 1024)
                {
                    ShowNotification(new GUIContent("Новый участок должен лежать внутри одного квадрата карты."));
                    return;
                }
                p.y = CityChunk.GroundHeight;
                points[i] = p;
            }
            roadId = "manual-" + Guid.NewGuid().ToString("N");
            Undo.RecordObject(world.Edits, "Новая дорога");
            world.Edits.roads.Add(new CityOverrides.Road { cell = cell, id = roadId, width = roadWidth, points = points, flatCoordinates = true });
            mode = Mode.Road;
            Save(cell);
        }

        private void Paint(Vector3 p, Vector2 size, bool round)
        {
            Undo.RecordObject(world.Edits, "Покрытие участка");
            var affected = world.LoadedChunks.Where(chunk =>
                p.x + size.x / 2 >= chunk.transform.position.x &&
                p.x - size.x / 2 < chunk.transform.position.x + 1024 &&
                p.z + size.y / 2 >= chunk.transform.position.z &&
                p.z - size.y / 2 < chunk.transform.position.z + 1024).ToArray();
            foreach (var chunk in affected)
            {
                var local = p - chunk.transform.position;
                world.Edits.surfaces.Add(new CityOverrides.Surface
                {
                    cell = chunk.Cell, center = new Vector2(local.x, local.z), size = size, round = round, material = material
                });
            }
            EditorUtility.SetDirty(world.Edits);
            AssetDatabase.SaveAssetIfDirty(world.Edits);
            foreach (var chunk in affected) world.Rebuild(chunk.Cell);
        }

        private static void DrawRectangle(Vector3 a, Vector3 b)
        {
            var c = new Vector3(b.x, a.y, a.z);
            var d = new Vector3(a.x, b.y, b.z);
            Handles.DrawAAPolyLine(3, a, c, b, d, a);
        }
    }
}

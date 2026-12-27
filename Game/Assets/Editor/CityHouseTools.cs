using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private bool outlineMode;
        [NonSerialized] private CityOverrides.Building finishSample;
        private int corner = -1;
        private readonly List<Vector3> plan = new();
        private int newFloors = 5;
        private static readonly string[] WallChoices = { "Стандартный", "Кирпич", "Светлая панель", "Песочный", "Голубой" };
        private static readonly string[] BuildingTypes = { "По контуру", "Панельная пятиэтажка", "Кирпичная девятиэтажка", "Башня 12 этажей" };
        private int buildingType;
        private static float Cross(Vector2 a, Vector2 b, Vector2 c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);

        private static bool Triangulate(Vector2[] ring, out Vector2[] roof)
        {
            roof = null;
            if (ring.Length < 3)
                return false;
            float area = 0;
            for (int i = 0; i < ring.Length; i++)
            {
                var a = ring[i];
                var b = ring[(i + 1) % ring.Length];
                if ((a - b).sqrMagnitude < .01f)
                    return false;
                area += a.x * b.y - b.x * a.y;
                for (int j = i + 2; j < ring.Length; j++)
                {
                    if (i == 0 && j == ring.Length - 1)
                        continue;
                    var c = ring[j];
                    var d = ring[(j + 1) % ring.Length];
                    if (Cross(a, b, c) * Cross(a, b, d) <= 0 && Cross(c, d, a) * Cross(c, d, b) <= 0 &&
                       Mathf.Max(Mathf.Min(a.x, b.x), Mathf.Min(c.x, d.x)) <= Mathf.Min(Mathf.Max(a.x, b.x), Mathf.Max(c.x, d.x)) &&
                       Mathf.Max(Mathf.Min(a.y, b.y), Mathf.Min(c.y, d.y)) <= Mathf.Min(Mathf.Max(a.y, b.y), Mathf.Max(c.y, d.y)))
                        return false;
                }
            }
            if (Mathf.Abs(area) < 2)
                return false;
            if (area < 0)
                Array.Reverse(ring);
            var vertices = ring.ToList();
            var triangles = new List<Vector2>();
            while (vertices.Count >= 3)
            {
                int count = vertices.Count;
                for (int i = 0; i < count; i++)
                {
                    var a = vertices[(i + count - 1) % count];
                    var b = vertices[i];
                    var c = vertices[(i + 1) % count];
                    if (Cross(a, b, c) < .00001f)
                        continue;
                    if (vertices.Any(p => p != a && p != b && p != c && Cross(a, b, p) >= 0 && Cross(b, c, p) >= 0 && Cross(c, a, p) >= 0))
                        continue;
                    triangles.AddRange(new[] { a, b, c });
                    vertices.RemoveAt(i);
                    break;
                }
                if (count == vertices.Count)
                    return false;
            }
            roof = triangles.ToArray();
            return true;
        }

        private void NewHousePanel()
        {
            EditorGUI.BeginChangeCheck();
            buildingType = EditorGUILayout.Popup("Тип", buildingType, BuildingTypes);
            if (EditorGUI.EndChangeCheck())
            {
                plan.Clear();
                newFloors = new[] { 5, 5, 9, 12 }[buildingType];
            }
            newFloors = EditorGUILayout.IntSlider("Этажи", newFloors, 1, 50);
            if (buildingType > 0)
            {
                GUILayout.Label("Щёлкни на земле, чтобы поставить дом.");
                return;
            }
            GUILayout.Label("Укажи углы по порядку. Enter — построить, Esc — сбросить.", EditorStyles.wordWrappedLabel);
            using (new EditorGUI.DisabledScope(plan.Count < 3))
                if (GUILayout.Button("Построить дом"))
                    CommitPlan();
            if (GUILayout.Button("Сбросить контур"))
            {
                plan.Clear();
                SceneView.RepaintAll();
            }
        }

        private void HouseSketch(SceneView view, Ray ray)
        {
            var e = Event.current;
            if (e.type == EventType.Layout)
                HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if (e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.Escape || e.keyCode == KeyCode.Backspace))
            {
                if (e.keyCode == KeyCode.Return)
                    CommitPlan();
                else if (e.keyCode == KeyCode.Escape)
                    plan.Clear();
                else if (plan.Count > 0)
                    plan.RemoveAt(plan.Count - 1);
                e.Use();
                view.Repaint();
                Repaint();
                return;
            }
            var p = GroundUnder(ray);
            if (!p.HasValue)
                return;
            if (e.type == EventType.MouseMove)
                view.Repaint();
            if (e.type == EventType.Repaint && plan.Count > 0)
            {
                using var color = new Handles.DrawingScope(Color.yellow);
                Handles.DrawAAPolyLine(4, plan.Append(p.Value).Append(plan[0]).ToArray());
            }
            if (e.type != EventType.MouseDown || e.button != 0 || GUIUtility.hotControl != 0)
                return;
            if (buildingType == 0)
                plan.Add(p.Value);
            else
            {
                plan.Clear();
                float w = buildingType == 3 ? 11 : buildingType == 2 ? 32 : 42;
                float d = buildingType == 3 ? 11 : 7;
                foreach (var v in new[] { new Vector3(-w, 0, -d), new Vector3(w, 0, -d), new Vector3(w, 0, d), new Vector3(-w, 0, d) })
                    plan.Add(p.Value + v);
                CommitPlan();
            }
            e.Use();
            view.Repaint();
            Repaint();
        }

        private void CommitPlan()
        {
            if (plan.Count < 3)
                return;
            var center = plan.Aggregate(Vector3.zero, (a, b) => a + b) / plan.Count;
            var ring = plan.Select(p => new Vector2(p.x - center.x, p.z - center.z)).ToArray();
            if (!Triangulate(ring, out var roof))
            {
                ShowNotification(new GUIContent("Проверь пересечения и длины стен."));
                return;
            }
            if (!PlaceHouse(center, new CityOverrides.Building
            {
                height = newFloors * 3,
                floors = newFloors,
                windows = true,
                entrances = true,
                balconies = buildingType > 0,
                facade = buildingType == 2 ? 1 : 2,
                copy = new CityOverrides.HouseFootprint { rings = new[] { new CityOverrides.HouseRing { vertices = ring } }, roof = roof }
            }))
            {
                ShowNotification(new GUIContent("Выбери участок на видимой карте."));
                return;
            }
            plan.Clear();
            mode = Mode.House;
            outlineMode = false;
        }

        private void BuildingOptions(CityChunk.House house)
        {
            var edit = world.Edits.buildings.Find(e => e.id == house.Id);
            var settings = edit ?? new CityOverrides.Building();
            int floors = settings.floors > 0 ? settings.floors : Mathf.Max(1, Mathf.RoundToInt(house.Height / 3));
            EditorGUI.BeginChangeCheck();
            int count = EditorGUILayout.IntSlider("Этажи", floors, 1, 80);
            int facade = EditorGUILayout.Popup("Фасад", settings.facade, WallChoices);
            bool windows = EditorGUILayout.Toggle("Окна", settings.windows);
            bool balconies = EditorGUILayout.Toggle("Балконы", settings.balconies);
            bool entrances = EditorGUILayout.Toggle("Подъезды", settings.entrances);
            var ring = house.Rings[0];
            bool supportsPitch = house.Rings.Count == 1 && Enumerable.Range(0, ring.Length).All(i => Cross(Vector2.zero, ring[i], ring[(i + 1) % ring.Length]) > 0);
            bool pitched = false;
            using (new EditorGUI.DisabledScope(!supportsPitch))
                pitched = EditorGUILayout.Toggle("Шатровая крыша", supportsPitch && settings.pitched);
            if (EditorGUI.EndChangeCheck())
            {
                Undo.RecordObject(world.Edits, "Параметры здания");
                edit ??= AddHouseEdit(house.Id);
                if (count != floors)
                    edit.height = count * 3;
                edit.floors = count;
                edit.facade = facade;
                edit.windows = windows;
                edit.balconies = balconies;
                edit.entrances = entrances;
                edit.pitched = pitched;
                Save(cell);
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Копировать отделку"))
                    finishSample = SnapshotHouse(house);
                if (finishSample != null && GUILayout.Button("Применить отделку"))
                {
                    Undo.RecordObject(world.Edits, "Перенести отделку");
                    edit ??= AddHouseEdit(house.Id);
                    edit.facade = finishSample.facade;
                    edit.windows = finishSample.windows;
                    edit.balconies = finishSample.balconies;
                    edit.entrances = finishSample.entrances;
                    edit.wallColors = null;
                    Save(cell);
                }
            }
            if (house.Rings.Count != 1)
            {
                GUILayout.Label("Контуры с внутренним двором редактируются в Blender.", EditorStyles.wordWrappedMiniLabel);
                return;
            }
            if (sizeHouse) return;
            outlineMode = GUILayout.Toggle(outlineMode, "Править углы дома", "Button");
            if (!outlineMode || corner < 0 || corner >= ring.Length)
                return;
            int current = edit?.wallColors != null && edit.wallColors.Length == ring.Length ? edit.wallColors[corner] : 0;
            int color = EditorGUILayout.Popup("Стена от угла", current, WallChoices);
            if (color != current)
            {
                Undo.RecordObject(world.Edits, "Цвет стены");
                edit ??= AddHouseEdit(house.Id);
                if (edit.wallColors?.Length != ring.Length)
                    edit.wallColors = new int[ring.Length];
                edit.wallColors[corner] = color;
                Save(cell);
            }
            using var row = new EditorGUILayout.HorizontalScope();
            bool add = GUILayout.Button("Разделить стену");
            if (add || (ring.Length > 3 && GUILayout.Button("Убрать угол")))
            {
                var outline = ring.ToList();
                var colors = edit?.wallColors?.Length == ring.Length ? edit.wallColors.ToList() : new int[ring.Length].ToList();
                if (add)
                {
                    outline.Insert(corner + 1, (ring[corner] + ring[(corner + 1) % ring.Length]) * .5f);
                    colors.Insert(corner + 1, colors[corner]);
                }
                else
                {
                    outline.RemoveAt(corner);
                    colors.RemoveAt(corner);
                }
                var points = outline.ToArray();
                if (!Triangulate(points, out var roof))
                {
                    ShowNotification(new GUIContent("Неверный контур"));
                    return;
                }
                Undo.RecordObject(world.Edits, "Контур дома");
                edit ??= AddHouseEdit(house.Id);
                edit.outline = new[] { new CityOverrides.HouseRing { vertices = points } };
                edit.roof = roof;
                edit.wallColors = colors.ToArray();
                corner = add ? corner + 1 : -1;
                Save(cell);
            }
        }

        private void OutlineHandles(CityChunk.House house, CityOverrides.Building edit, Vector3 origin, Quaternion spin)
        {
            var ring = house.Rings[0];
            var top = origin + Vector3.up * house.Height;
            var points = ring.Select(p => top + spin * new Vector3(p.x, 0, p.y)).ToArray();
            using var color = new Handles.DrawingScope(Color.yellow);
            Handles.DrawAAPolyLine(3, points.Append(points[0]).ToArray());
            for (int i = 0; i < points.Length; i++)
            {
                float size = HandleUtility.GetHandleSize(points[i]) * .075f;
                if (i != corner && Handles.Button(points[i], Quaternion.identity, size, size, Handles.DotHandleCap))
                    corner = i;
            }
            if (corner < 0 || corner >= points.Length)
                return;
            EditorGUI.BeginChangeCheck();
            var moved = Handles.PositionHandle(points[corner], Quaternion.identity);
            if (!EditorGUI.EndChangeCheck())
                return;
            var local = Quaternion.Inverse(spin) * (moved - top);
            var updated = (Vector2[])ring.Clone();
            updated[corner] = new Vector2(local.x, local.z);
            if (!Triangulate(updated, out var roof))
                return;
            BeginHouseDrag("Правка угла");
            edit ??= AddHouseEdit(house.Id);
            edit.outline = new[] { new CityOverrides.HouseRing { vertices = updated } };
            edit.roof = roof;
            EditorUtility.SetDirty(world.Edits);
            QueueHouseRebuild(cell);
        }
    }
}

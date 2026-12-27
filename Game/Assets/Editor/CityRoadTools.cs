using System;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Profile = Panos.City.CityOverrides.RoadProfile;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private readonly List<Vector3> roadPath = new();
        private Profile newProfile = new Profile();
        private bool walkOnly, showLanes;

        private static Profile RoadSettings(Profile profile)
        {
            var next = JsonUtility.FromJson<Profile>(JsonUtility.ToJson(profile));
            next.lanes = EditorGUILayout.IntSlider("Полосы", profile.lanes, 1, 8);
            next.oneWay = EditorGUILayout.Toggle("Односторонняя", profile.oneWay);
            next.left = EditorGUILayout.Slider("Левый тротуар, м", profile.left, 0, 8);
            next.right = EditorGUILayout.Slider("Правый тротуар, м", profile.right, 0, 8);
            next.smooth = EditorGUILayout.Toggle("Плавные изгибы", profile.smooth);
            next.markings = EditorGUILayout.Toggle("Разметка", profile.markings);
            next.curbs = EditorGUILayout.Toggle("Бордюры", profile.curbs);
            next.lamps = EditorGUILayout.Toggle("Фонари", profile.lamps);
            next.fences = EditorGUILayout.Toggle("Ограждения", profile.fences);
            next.crossing = EditorGUILayout.Toggle("Зебра", profile.crossing);
            next.signal = EditorGUILayout.Toggle("Светофор", profile.signal);
            next.sign = EditorGUILayout.Toggle("Дорожный знак", profile.sign);
            next.parking = EditorGUILayout.Toggle("Карман парковки", profile.parking);
            next.stop = EditorGUILayout.Toggle("Остановка", profile.stop);
            if (next.crossing || next.signal || next.sign || next.parking || next.stop)
                next.crossingAt = EditorGUILayout.Slider("Положение на оси", profile.crossingAt, .01f, .99f);
            return next;
        }

        private void NewRoadPanel()
        {
            walkOnly = EditorGUILayout.Toggle("Пешеходная дорожка", walkOnly);
            roadWidth = EditorGUILayout.Slider("Ширина, м", roadWidth, 1, 32);
            if (!walkOnly) newProfile = RoadSettings(newProfile);
            GUILayout.Label("Ставь точки вдоль дороги. Enter — построить, Esc — отменить. Привязка к дорогам в пределах 3 м.", EditorStyles.wordWrappedLabel);
            using (new EditorGUILayout.HorizontalScope())
            {
                using (new EditorGUI.DisabledScope(roadPath.Count < 2))
                    if (GUILayout.Button("Построить")) CommitRoad();
                if (GUILayout.Button("Сбросить")) { roadPath.Clear(); SceneView.RepaintAll(); }
            }
        }

        private Vector3 SnapRoad(Vector3 point)
        {
            float best = 9;
            var target = point;
            foreach (var chunk in world.LoadedChunks)
                foreach (var road in chunk.Roads)
                {
                    var path = road.Route;
                    for (int i = 1; i < path.Length; i++)
                    {
                        var a = chunk.transform.position + path[i - 1];
                        var v = path[i] - path[i - 1];
                        float t = Mathf.Clamp01(Vector3.Dot(point - a, v) / Mathf.Max(.001f, v.sqrMagnitude));
                        var nearest = a + t * v;
                        float dist = (nearest - point).sqrMagnitude;
                        if (dist >= best) continue;
                        best = dist;
                        target = nearest;
                    }
                }
            return target;
        }

        private void RoadSketch(SceneView view, Ray ray)
        {
            var e = Event.current;
            if (e.type == EventType.Layout) HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if (e.type == EventType.KeyDown && (e.keyCode == KeyCode.Return || e.keyCode == KeyCode.Escape || e.keyCode == KeyCode.Backspace))
            {
                if (e.keyCode == KeyCode.Return) CommitRoad();
                else if (e.keyCode == KeyCode.Escape) roadPath.Clear();
                else if (roadPath.Count > 0) roadPath.RemoveAt(roadPath.Count - 1);
                e.Use();
                view.Repaint();
                Repaint();
                return;
            }
            var p = GroundUnder(ray);
            if (!p.HasValue) return;
            if (e.type == EventType.MouseMove) view.Repaint();
            if (e.type == EventType.Repaint && roadPath.Count > 0)
            {
                using var color = new Handles.DrawingScope(Color.cyan);
                Handles.DrawAAPolyLine(4, roadPath.Append(p.Value).ToArray());
            }
            if (e.type != EventType.MouseDown || e.button != 0 || GUIUtility.hotControl != 0) return;
            var target = SnapRoad(p.Value);
            if (world.LoadedChunk(world.CellAt(target)) && (roadPath.Count == 0 || Vector3.Distance(target, roadPath[^1]) > 1))
                roadPath.Add(target);
            e.Use();
            view.Repaint();
            Repaint();
        }

        private void CommitRoad()
        {
            if (roadPath.Count < 2) return;
            var parts = new List<CityOverrides.Road>();
            var current = new List<Vector3>();
            var tile = world.CellAt(roadPath[0]);
            void FinishPart()
            {
                if (current.Count < 2) return;
                var origin = new Vector3(tile.x * 1024, 0, tile.y * 1024);
                parts.Add(new CityOverrides.Road
                {
                    id = "manual-" + Guid.NewGuid().ToString("N"),
                    cell = tile,
                    width = roadWidth,
                    points = current.Select(p => p - origin).ToArray(),
                    flatCoordinates = true,
                    footpath = walkOnly,
                    profile = walkOnly ? null : JsonUtility.FromJson<Profile>(JsonUtility.ToJson(newProfile))
                });
                current.Clear();
            }
            for (int i = 1; i < roadPath.Count; i++)
            {
                Vector3 a = roadPath[i - 1], b = roadPath[i];
                var cuts = new SortedSet<float> { 0, 1 };
                void Cut(float start, float end)
                {
                    for (float v = (Mathf.Floor(Mathf.Min(start, end) / 1024) + 1) * 1024; v < Mathf.Max(start, end); v += 1024)
                        cuts.Add((v - start) / (end - start));
                }
                Cut(a.x, b.x);
                Cut(a.z, b.z);
                float from = 0;
                foreach (float t in cuts)
                {
                    if (t == 0) continue;
                    var next = world.CellAt(Vector3.Lerp(a, b, (from + t) * .5f));
                    if (!world.HasCell(next)) { ShowNotification(new GUIContent("Дорога выходит за карту.")); return; }
                    if (next != tile) { FinishPart(); tile = next; }
                    if (current.Count == 0) current.Add(Vector3.Lerp(a, b, from));
                    var end = Vector3.Lerp(a, b, t);
                    var start = current[^1];
                    int steps = Mathf.Max(1, Mathf.CeilToInt(Vector3.Distance(start, end) / 60));
                    for (int j = 1; j <= steps; j++) current.Add(Vector3.Lerp(start, end, (float)j / steps));
                    from = t;
                }
            }
            FinishPart();
            if (parts.Count == 0) return;
            // A crossing or stop belongs to a single position along the whole sketch.
            if (!walkOnly && parts.Count > 1)
            {
                float Length(CityOverrides.Road part) => part.points.Zip(part.points.Skip(1), Vector3.Distance).Sum();
                float remaining = parts.Sum(Length) * newProfile.crossingAt;
                foreach (var part in parts)
                {
                    float length = Length(part);
                    var style = part.profile;
                    if (remaining >= 0 && remaining < length) style.crossingAt = remaining / length;
                    else style.crossing = style.signal = style.sign = style.stop = style.parking = false;
                    remaining -= length;
                }
            }
            Undo.RecordObject(world.Edits, "Построить дорогу");
            world.Edits.roads.AddRange(parts);
            roadPath.Clear();
            cell = parts[^1].cell;
            roadId = parts[^1].id;
            mode = Mode.Road;
            node = -1;
            foreach (var other in parts.Select(part => part.cell).Distinct()) if (other != cell) world.Rebuild(other);
            Save(cell);
        }
    }
}

using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.CityEditor
{
    internal sealed class CityBuildContour : EditorWindow
    {
        [NonSerialized] readonly List<ContourPoint> points = new();
        [NonSerialized] bool drawing;

        [MenuItem("pAnos/Кемерово/Контур city-build")]
        static void OpenContour() => GetWindow<CityBuildContour>("Контур city-build");

        static bool Busy => EditorApplication.isPlayingOrWillChangePlaymode ||
            HasOpenInstances<CityEditorWindow>() || CityGroundClearWindow.CapturesScene;

        void Stop()
        {
            SceneView.duringSceneGui -= Scene;
            AssemblyReloadEvents.beforeAssemblyReload -= Stop;
            drawing = false;
            points.Clear();
            SceneView.RepaintAll();
        }

        void OnDisable() => Stop();

        void OnGUI()
        {
            if (Busy)
            {
                if (drawing) Stop();
                EditorGUILayout.HelpBox("Выйдите из Play, закройте окно «Кемерово» и отключите очистку земли.", MessageType.Info);
                return;
            }
            if (!drawing)
            {
                if (GUILayout.Button("Начать рисование"))
                {
                    drawing = true;
                    SceneView.duringSceneGui += Scene;
                    AssemblyReloadEvents.beforeAssemblyReload += Stop;
                    SceneView.RepaintAll();
                }
                return;
            }
            GUILayout.Label($"ЛКМ в Scene • Y = 0 м • Вершин: {points.Count}");
            using (new EditorGUI.DisabledScope(points.Count == 0))
            using (new EditorGUILayout.HorizontalScope())
            {
                int count = points.Count;
                if (GUILayout.Button("Убрать последнюю")) points.RemoveAt(count - 1);
                if (GUILayout.Button("Очистить")) points.Clear();
                if (points.Count != count) SceneView.RepaintAll();
            }
            string error = ContourPoint.Validate(points);
            if (error != null) EditorGUILayout.HelpBox(error, MessageType.Info);
            using (new EditorGUI.DisabledScope(error != null))
                if (GUILayout.Button("Скопировать контур"))
                {
                    GUIUtility.systemCopyBuffer = JsonUtility.ToJson(new ContourData(points));
                    ShowNotification(new GUIContent("JSON скопирован"));
                }
            if (GUILayout.Button("Отменить и выйти (Esc)")) Stop();
        }

        void Scene(SceneView view)
        {
            if (!drawing || Busy) { Stop(); Repaint(); return; }
            var e = Event.current;
            if (e.type == EventType.Repaint)
            {
                var depth = Handles.zTest;
                try
                {
                    Handles.zTest = CompareFunction.Always;
                    using var scope = new Handles.DrawingScope(new Color(1f, .32f, .08f));
                    for (int i = 0; i < points.Count; i++)
                    {
                        var p = Position(i);
                        Handles.DotHandleCap(0, p, Quaternion.identity, HandleUtility.GetHandleSize(p) * .06f, EventType.Repaint);
                        if (i > 0) Handles.DrawLine(Position(i - 1), p, 3f);
                    }
                    if (points.Count >= 3) Handles.DrawLine(Position(points.Count - 1), Position(0), 3f);
                }
                finally { Handles.zTest = depth; }
                return;
            }
            if (GUIUtility.hotControl != 0 || e.alt || Tools.viewToolActive) return;
            if (e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape)
            {
                e.Use(); Stop(); Repaint(); return;
            }
            int id = GUIUtility.GetControlID(FocusType.Passive);
            if (e.type == EventType.Layout) HandleUtility.AddDefaultControl(id);
            if (e.type != EventType.MouseDown || e.button != 0 || HandleUtility.nearestControl != id) return;
            e.Use();
            var ray = HandleUtility.GUIPointToWorldRay(e.mousePosition);
            if (!new Plane(Vector3.up, 0).Raycast(ray, out float distance))
            {
                view.ShowNotification(new GUIContent("Направьте вид на плоскость Y = 0"));
                return;
            }
            var hit = ray.GetPoint(distance);
            if (!ContourPoint.Finite(hit.x, hit.z)) return;
            points.Add(new ContourPoint { x = hit.x, z = hit.z });
            Repaint();
            SceneView.RepaintAll();
        }

        Vector3 Position(int i) => new(points[i].x, 0, points[i].z);
    }

    [Serializable]
    internal sealed class ContourData
    {
        public int version = 1;
        public string units = "m";
        public float baseY = 0;
        // CityData is internal to the runtime assembly. Match CityData.CellAt.
        public int cellSize = 1024;
        public BoundsXZ cellBounds;
        public List<ContourPoint> vertices;

        [Serializable]
        public struct BoundsXZ { public int minX, minZ, maxX, maxZ; }

        public ContourData(List<ContourPoint> points)
        {
            vertices = points;
            cellBounds.minX = cellBounds.minZ = int.MaxValue;
            cellBounds.maxX = cellBounds.maxZ = int.MinValue;
            foreach (var p in points)
            {
                int x = (int)Math.Floor(p.x / cellSize), z = (int)Math.Floor(p.z / cellSize);
                cellBounds.minX = Math.Min(cellBounds.minX, x);
                cellBounds.minZ = Math.Min(cellBounds.minZ, z);
                cellBounds.maxX = Math.Max(cellBounds.maxX, x);
                cellBounds.maxZ = Math.Max(cellBounds.maxZ, z);
            }
        }
    }

    [Serializable]
    internal struct ContourPoint
    {
        public float x, z;

        public static bool Finite(float x, float z) => float.IsFinite(x) && float.IsFinite(z);

        static double Cross(ContourPoint a, ContourPoint b, ContourPoint c) =>
            ((double)b.x - a.x) * ((double)c.z - a.z) - ((double)b.z - a.z) * ((double)c.x - a.x);

        static bool Overlap(float a, float b, float c, float d) =>
            Math.Min(a,b) <= Math.Max(c,d) && Math.Min(c,d) <= Math.Max(a,b);

        public static string Validate(List<ContourPoint> points)
        {
            int n = points.Count;
            if (n < 3) return "Добавьте минимум три вершины. Контур замкнётся сам.";
            foreach (var p in points)
                if (!Finite(p.x, p.z))
                    return "Недопустимые координаты.";
            double area = 0;
            for (int i = 0; i < n; i++)
            {
                var a = points[i];
                var b = points[(i + 1) % n];
                if (a.x == b.x && a.z == b.z) return "Уберите повтор вершины.";
                area += Cross(points[0], a, b);
                for (int j = i + 2; j < n; j++)
                {
                    if (i == 0 && j == n - 1) continue;
                    var c = points[j];
                    var d = points[(j + 1) % n];
                    if (Overlap(a.x,b.x,c.x,d.x) && Overlap(a.z,b.z,c.z,d.z) &&
                        Cross(a,b,c) * Cross(a,b,d) <= 0 && Cross(c,d,a) * Cross(c,d,b) <= 0)
                        return "Стороны пересекаются или касаются.";
                }
            }
            return area == 0 ? "Нулевая площадь." : null;
        }
    }
}

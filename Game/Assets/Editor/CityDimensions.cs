using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private bool keepShape, sizeHouse, individualAxes;
        private Vector3 scaleGizmo = Vector3.one;

        // Measure the prefab before the placement rotation, including the FBX axis conversion.
        private static Bounds MeshBounds(MeshFilter[] filters, Matrix4x4 view)
        {
            var bounds = new Bounds();
            bool first = true;
            foreach (var filter in filters)
            {
                if (!filter.sharedMesh) continue;
                var meshBounds = filter.sharedMesh.bounds;
                var matrix = view * filter.transform.localToWorldMatrix;
                for (int i = 0; i < 8; i++)
                {
                    var sign = new Vector3((i & 1) == 0 ? -1 : 1, (i & 2) == 0 ? -1 : 1, (i & 4) == 0 ? -1 : 1);
                    var point = matrix.MultiplyPoint3x4(meshBounds.center + Vector3.Scale(sign, meshBounds.extents));
                    if (first) bounds = new Bounds(point, Vector3.zero);
                    else bounds.Encapsulate(point);
                    first = false;
                }
            }
            return bounds;
        }

        private static Vector3 ModelSize(GameObject model) =>
            model ? MeshBounds(model.GetComponentsInChildren<MeshFilter>(), Matrix4x4.identity).size : Vector3.zero;

        private static Vector2 ModelScale(CityOverrides.Building edit) =>
            edit != null && edit.modelScale.x > 0 && edit.modelScale.y > 0 ? edit.modelScale : Vector2.one;

        private static Vector3 HouseSize(CityChunk.House house, CityOverrides.Building edit)
        {
            if (edit?.model)
            {
                var size = ModelSize(edit.model);
                var scale = ModelScale(edit);
                return new Vector3(size.x * scale.x, house.Height, size.z * scale.y);
            }
            var min = house.Rings[0][0];
            var max = min;
            foreach (var ring in house.Rings)
                foreach (var v in ring)
                {
                    min = Vector2.Min(min, v);
                    max = Vector2.Max(max, v);
                }
            return new Vector3(max.x - min.x, house.Height, max.y - min.y);
        }

        private static void ResizeHouse(CityChunk.House house, CityOverrides.Building edit, Vector3 ratio)
        {
            var horizontal = new Vector2(ratio.x, ratio.z);
            if (edit.model)
            {
                edit.modelScale = Vector2.Scale(ModelScale(edit), horizontal);
                if (ratio.y != 1) edit.modelHeight = house.Height * ratio.y;
                return;
            }
            if (ratio.y != 1) edit.height = house.Height * ratio.y;
            if (horizontal == Vector2.one) return;
            // Keep holes, triangulation, wall indices and the original pivot intact.
            Vector2[] Resize(Vector2[] points) => points.Select(v => Vector2.Scale(v, horizontal)).ToArray();
            edit.outline = house.Rings.Select(r => new CityOverrides.HouseRing { vertices = Resize(r) }).ToArray();
            edit.roof = Resize(house.Roof);
        }

        private static void ApplyModelSize(CityChunk.House house, Vector3 ratio)
        {
            var root = house.Model;
            if (ratio.y != 1)
            {
                var parts = root.GetComponentsInChildren<Renderer>();
                if (parts.Length > 0)
                {
                    float bottom = parts.Min(r => r.bounds.min.y) - root.position.y;
                    root.localPosition += Vector3.up * (bottom * (1 - ratio.y));
                }
            }
            root.localScale = Vector3.Scale(root.localScale, ratio);
            house.Height *= ratio.y;
        }

        private static Vector3 Stretch(Prop p) => p.stretch == Vector3.zero ? Vector3.one : p.stretch;

        private Vector3 PropSize(Prop p)
        {
            var size = p.kind == "@paint" || p.kind.StartsWith("image-")
                ? new Vector3(1, 1, 0) : ModelSize(world.Street.Resolve(p.kind, p.variant));
            return Vector3.Scale(size * p.scale, Stretch(p));
        }

        private static float Dimension(string label, float value)
        {
            if (value <= 0) return value;
            var input = EditorGUILayout.DelayedFloatField(label, value);
            return float.IsFinite(input) && input > 0 ? input : value;
        }

        private Vector3 SizeFields(Vector3 size, bool house)
        {
            keepShape = EditorGUILayout.Toggle("Сохранять пропорции", keepShape);
            float x = Dimension("Ширина X, м", size.x);
            if (house) GUI.SetNextControlName("HouseHeight");
            float y = Dimension(house ? "Высота дома, м" : "Высота Y, м", size.y);
            if (house && focusHeight && Event.current.type == EventType.Repaint)
            {
                EditorGUI.FocusTextInControl("HouseHeight");
                focusHeight = false;
            }
            float z = Dimension("Глубина Z, м", size.z);
            return SizeRatio(size, new Vector3(x, y, z));
        }

        private Vector3 SizeRatio(Vector3 before, Vector3 after)
        {
            var ratio = Vector3.one;
            for (int i = 0; i < 3; i++)
            {
                if (before[i] <= 0 || before[i] == after[i]) continue;
                float factor = after[i] / before[i];
                if (!float.IsFinite(factor) || factor <= 0 || !float.IsFinite((before * factor).sqrMagnitude)) continue;
                if (keepShape) return Vector3.one * factor;
                ratio[i] = factor;
            }
            return ratio;
        }

        private void PropDimensions(List<Prop> items)
        {
            if (items.Count > 1)
                individualAxes = EditorGUILayout.ToggleLeft("Размер каждого без сдвига группы", individualAxes);
            if (items.Count == 1 || individualAxes)
            {
                if (items.Count > 1) GUILayout.Label("Размер первого. Остальные изменятся в той же пропорции.", EditorStyles.wordWrappedMiniLabel);
                var ratio = SizeFields(PropSize(items[0]), false);
                if (ratio != Vector3.one)
                    Modify(items, p => p.stretch = Vector3.Scale(Stretch(p), ratio));
                GUILayout.Label("В Scene тяни за цветную ось или за центр для общего масштаба.", EditorStyles.wordWrappedMiniLabel);
            }
            if (GUILayout.Button("Вернуть размеры модели"))
                Modify(items, p => { p.stretch = Vector3.one; p.scale = 1; });
        }

        private Vector3 DragSize(Vector3 pivot, Quaternion rotation)
        {
            EditorGUI.BeginChangeCheck();
            var next = Handles.ScaleHandle(scaleGizmo, pivot, rotation, HandleUtility.GetHandleSize(pivot));
            if (!EditorGUI.EndChangeCheck()) return Vector3.one;
            var ratio = SizeRatio(scaleGizmo, Vector3.Max(next, Vector3.one * .001f));
            scaleGizmo = Vector3.Scale(scaleGizmo, ratio);
            return ratio;
        }
    }
}

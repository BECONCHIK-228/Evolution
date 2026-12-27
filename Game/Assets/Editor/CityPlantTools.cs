using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private int plantTool, plantSurface;
        private string singleKind = "Linden";
        private float plantYaw, plantScale = 1, plantLift;

        private readonly Dictionary<GameObject, Texture2D> catalogIcons = new();
        private PreviewRenderUtility catalogStudio;
        private readonly Dictionary<GameObject, Hash128> iconVersions = new();

        private static Hash128 IconVersion(GameObject model) =>
            AssetDatabase.GetAssetDependencyHash(AssetDatabase.GetAssetPath(model));

        private void RefreshCatalogIcons()
        {
            // Saving a placement creates a history asset. Keep the icons unless their sources changed.
            if (iconVersions.Any(pair => !pair.Key || IconVersion(pair.Key) != pair.Value))
            {
                ClearCatalogIcons();
                Repaint();
            }
        }

        private void ClearCatalogIcons()
        {
            foreach (var icon in catalogIcons.Values)
                if (icon) DestroyImmediate(icon);
            catalogIcons.Clear();
            if (largeIcon) DestroyImmediate(largeIcon);
            previewModel = null;
            iconVersions.Clear();
            catalogStudio?.Cleanup();
            catalogStudio = null;
        }

        // FBX previews can ignore the root rotation. Use the same transforms as the Scene tool.
        private Texture2D CatalogIcon(GameObject model)
        {
            if (catalogIcons.TryGetValue(model, out var cached)) return cached;
            iconVersions[model] = IconVersion(model);
            return catalogIcons[model] = RenderCatalogModel(model, Quaternion.Euler(12, 156, 0), 144);
        }

        private Texture2D RenderCatalogModel(GameObject model, Quaternion rotation, int resolution)
        {
            var filters = model.GetComponentsInChildren<MeshFilter>();
            var view = Matrix4x4.Rotate(Quaternion.Inverse(rotation));
            var bounds = MeshBounds(filters, view);
            if (bounds.size == Vector3.zero) return null;

            var studio = catalogStudio ??= new PreviewRenderUtility();
            studio.BeginStaticPreview(new Rect(0, 0, resolution, resolution));
            var camera = studio.camera;
            camera.orthographic = true;
            camera.orthographicSize = Mathf.Max(.01f, bounds.extents.x, bounds.extents.y) * 1.09f;
            camera.transform.SetPositionAndRotation(rotation * (bounds.center - Vector3.forward * (bounds.extents.z + 1)), rotation);
            camera.nearClipPlane = .01f;
            camera.farClipPlane = bounds.size.z + 2;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.32f, .34f, .36f);
            studio.lights[0].transform.rotation = Quaternion.Euler(42, rotation.eulerAngles.y - 15, 0);
            studio.lights[0].intensity = 1.4f;
            studio.lights[1].intensity = .55f;
            foreach (var filter in filters)
            {
                if (!filter.sharedMesh || !filter.TryGetComponent<MeshRenderer>(out var renderer)) continue;
                var materials = renderer.sharedMaterials;
                for (int i = 0; i < Mathf.Min(materials.Length, filter.sharedMesh.subMeshCount); i++)
                    if (materials[i]) studio.DrawMesh(filter.sharedMesh, filter.transform.localToWorldMatrix, materials[i], i);
            }
            studio.Render(true);
            var icon = studio.EndStaticPreview();
            icon.hideFlags = HideFlags.HideAndDontSave;
            return icon;
        }

        private void SinglePlantPanel()
        {
            DrawCatalog(Catalog.Where(x => x.category == 3).ToArray(), true);
            plantSurface = EditorGUILayout.Popup("Основание", plantSurface, new[] { "Под курсором", "Уровень земли" });
            plantYaw = EditorGUILayout.Slider("Поворот, °", plantYaw, -180, 180);
            plantScale = EditorGUILayout.Slider("Масштаб", plantScale, .05f, 5);
            plantLift = EditorGUILayout.FloatField("Смещение Y, м", plantLift);
            GUILayout.Label("Один клик — одно растение. Можно ставить даже на дорогу или крышу. Esc — перейти к правке.", EditorStyles.wordWrappedMiniLabel);
            if (GUILayout.Button("Перейти к правке")) { ResetPropTool(); mode = Mode.Objects; }
            if (GUI.changed) SceneView.RepaintAll();
        }

        private Vector3? PlantTarget(Ray ray)
        {
            if (plantSurface == 0)
                foreach (var hit in Physics.RaycastAll(ray, 10000, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore).OrderBy(h => h.distance))
                {
                    if (hit.normal.y < .25f || !hit.transform.IsChildOf(world.transform)) continue;
                    var root = hit.transform;
                    while (root.parent && root.parent != world.transform && !root.parent.TryGetComponent<CityChunk>(out _))
                        root = root.parent;
                    if (CityChunk.Vegetation(root.name)) continue;
                    return world.transform.InverseTransformPoint(hit.point) + Vector3.up * plantLift;
                }
            return GroundUnder(ray) + Vector3.up * plantLift;
        }

        private void SinglePlantScene(SceneView view, Ray ray)
        {
            var evt = Event.current;
            if (evt.type is EventType.MouseMove or EventType.MouseLeaveWindow) view.Repaint();
            bool click = evt.type == EventType.MouseDown && evt.button == 0 && GUIUtility.hotControl == 0;
            if (!click && (evt.type != EventType.Repaint || mouseOverWindow != view)) return;
            var target = PlantTarget(ray);
            if (target is not Vector3 point || !world.HasCell(world.CellAt(point))) return;
            var model = world.Street.Resolve(singleKind);
            if (!model) return;
            if (click)
            {
                PlaceSinglePlant(point);
                evt.Use();
                return;
            }
            // Draw only into this camera. No scene objects or colliders to save or pick.
            var pose = Matrix4x4.TRS(world.transform.TransformPoint(point), Quaternion.Euler(0, plantYaw, 0), Vector3.one * plantScale);
            var filters = model.GetComponentsInChildren<MeshFilter>();
            float bottom = float.PositiveInfinity;
            foreach (var f in filters)
                if (f.sharedMesh && f.TryGetComponent<MeshRenderer>(out var r))
                    bottom = Mathf.Min(bottom, r.bounds.min.y);
            if (!float.IsFinite(bottom)) return;
            pose *= Matrix4x4.Translate(Vector3.down * bottom);
            foreach (var f in filters)
            {
                if (!f.sharedMesh || !f.TryGetComponent<MeshRenderer>(out var r)) continue;
                var slots = r.sharedMaterials;
                for (int i = 0; i < Mathf.Min(slots.Length, f.sharedMesh.subMeshCount); i++)
                    if (slots[i]) Graphics.RenderMesh(new RenderParams(slots[i]) { camera = view.camera },
                        f.sharedMesh, i, pose * f.transform.localToWorldMatrix);
            }
            Handles.color = Color.green;
            Handles.DrawWireDisc(point, Vector3.up, HandleUtility.GetHandleSize(point) * .15f);
        }

        private void PlaceSinglePlant(Vector3 point)
        {
            PlaceBatch(new() { new CityOverrides.Prop { kind = singleKind, position = point, scale = plantScale,
                yaw = plantYaw, elevation = point.y - OnSurface(point).y } });
        }
    }
}

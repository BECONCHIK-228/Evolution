using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        static readonly string[] FloorShapes = { "Круг", "Прямоугольник", "Ромб" };
        static readonly string[] FloorActions = { "Пипетка", "Кисть" };
        static readonly string[] FloorDensity = { "Масштаб образца", "Растянуть" };
        [NonSerialized] Texture2D floorSample;
        [SerializeField] Texture2D savedFloorSample;
        [SerializeField] bool repeatFloor = true;
        [SerializeField] Vector3 floorOrigin;
        [SerializeField] float legacyFloorDiameter = 1;
        [NonSerialized] string floorKind;
        [NonSerialized] int floorControl;
        Vector3? lastFloorPoint;
        [NonSerialized] Material floorOverlay;
        readonly RaycastHit[] floorHits = new RaycastHit[16];
        [NonSerialized] Mesh floorQuad;
        MaterialPropertyBlock floorBlock;
        int floorShape;
        bool pickingFloor = true;
        float sampleRadius = .5f, floorWidth = 1, floorLength = 1, floorAngle, floorSoft = .18f, floorOpacity = 1;
        float FloorLength => floorShape == 0 ? floorWidth : floorLength;

        [MenuItem("pAnos/Кемерово/Клон пола")]
        static void OpenFloorBrush()
        {
            var window = GetWindow<CityEditorWindow>("Кемерово");
            window.SwitchCityMode(Mode.FloorClone);
            window.Repaint();
        }

        void DrawFloorBrush()
        {
            RestoreFloorSample();
            EditorGUI.BeginChangeCheck();
            floorShape = GUILayout.Toolbar(floorShape, FloorShapes);
            pickingFloor = GUILayout.Toolbar(pickingFloor || !floorSample ? 0 : 1, FloorActions) == 0 || !floorSample;
            sampleRadius = EditorGUILayout.Slider("Радиус образца, м", sampleRadius, .05f, 4);
            GUILayout.Label("Пипетка снимает видимое покрытие сверху, включая разметку и тени. Клик по полу включает кисть.", EditorStyles.wordWrappedMiniLabel);
            if (floorSample)
            {
                using (new EditorGUILayout.HorizontalScope())
                {
                    var r = GUILayoutUtility.GetRect(84, 84, GUILayout.Width(84));
                    GUI.DrawTexture(r, floorSample, ScaleMode.ScaleToFit);
                    using (new EditorGUILayout.VerticalScope())
                    {
                        GUILayout.Label($"Образец пола · {sampleDiameter:0.##} м", EditorStyles.boldLabel);
                        if (GUILayout.Button("Размер образца")) floorWidth = floorLength = sampleDiameter;
                        if (GUILayout.Button("Взять новый")) pickingFloor = true;
                    }
                }
            }
            repeatFloor = GUILayout.Toolbar(repeatFloor ? 0 : 1, FloorDensity) == 0;
            GUILayout.Label(repeatFloor ? "Текстура повторяется зеркально в исходном размере; кисть меняет только площадь." :
                "Один образец на весь отпечаток — для уникальных знаков и рисунков.", EditorStyles.wordWrappedMiniLabel);
            floorWidth = EditorGUILayout.Slider(floorShape == 0 ? "Диаметр, м" : "Ширина, м", floorWidth, .1f, 12);
            if (floorShape != 0) floorLength = EditorGUILayout.Slider("Длина, м", floorLength, .1f, 12);
            floorAngle = EditorGUILayout.Slider("Поворот, °", floorAngle, -180, 180);
            floorSoft = EditorGUILayout.Slider("Мягкость края", floorSoft, 0, 1);
            floorOpacity = EditorGUILayout.Slider("Непрозрачность", floorOpacity, .05f, 1);
            GUILayout.Label("ЛКМ — отпечаток, веди мышью для мазка. Shift + клик — новый образец. Отмена убирает весь мазок. Правка и удаление — в «Объектах».", EditorStyles.wordWrappedLabel);
            if (EditorGUI.EndChangeCheck()) SceneView.RepaintAll();
        }

        [SerializeField] float sampleDiameter = 1;

        void RestoreFloorSample()
        {
            if (!floorSample && savedFloorSample) { floorSample = savedFloorSample; pickingFloor = false; }
        }

        static bool IsFloorClone(Prop p) => p.paintStyle is >= 6 and <= 8 && (p.kind?.StartsWith("image-") ?? false);

        void DrawFloorScaleSelection(List<Prop> selection)
        {
            if (!selection.All(IsFloorClone)) return;
            bool allRepeat = selection.All(p => p.floorTileMetres > 0);
            if (allRepeat)
            {
                float m = selection[0].floorTileMetres;
                EditorGUI.showMixedValue = selection.Any(p => !Mathf.Approximately(p.floorTileMetres, m));
                EditorGUI.BeginChangeCheck();
                float next = EditorGUILayout.DelayedFloatField("Размер образца, м", m);
                EditorGUI.showMixedValue = false;
                if (EditorGUI.EndChangeCheck() && float.IsFinite(next))
                    EditProps("Масштаб текстуры пола", selection, p => { p.floorTileMetres = Mathf.Clamp(next, .1f, 8); dirtyCells.Add(world.CellAt(p.position)); });
                if (GUILayout.Button("Растянуть на весь отпечаток"))
                    EditProps("Растянуть образец пола", selection, p => { p.floorTileMetres = 0; dirtyCells.Add(world.CellAt(p.position)); });
            }
            else
            {
                GUILayout.Label("У старых отпечатков размер образца не сохранён. Укажи его для чёткого повторения.", EditorStyles.wordWrappedMiniLabel);
                float next = EditorGUILayout.DelayedFloatField("Диаметр образца, м", legacyFloorDiameter);
                if (float.IsFinite(next)) legacyFloorDiameter = Mathf.Clamp(next, .1f, 8);
                if (GUILayout.Button("Сохранить масштаб образца"))
                {
                    Vector3 origin = selection[0].position;
                    EditProps("Повторять образец пола", selection, p => { p.floorTileMetres = legacyFloorDiameter; p.floorOrigin = origin; dirtyCells.Add(world.CellAt(p.position)); });
                }
            }
        }
        static Quaternion FloorFrame(Vector3 normal) =>
            Quaternion.LookRotation(-normal, Vector3.ProjectOnPlane(Vector3.forward, normal));

        // A shallow orthographic slice also captures procedural materials and mesh seams.
        static Texture2D CaptureFloor(Vector3 point, Vector3 normal, float radius)
        {
            // 256+ texels/metre for ordinary samples, same 512px memory cap.
            int side = Mathf.Clamp(Mathf.NextPowerOfTwo(Mathf.CeilToInt(radius * 2 * 256)), 128, 512);
            var cameraObject = new GameObject("Пипетка пола") { hideFlags = HideFlags.HideAndDontSave };
            var previous = RenderTexture.active;
            var target = RenderTexture.GetTemporary(side, side, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            Texture2D result = null;
            try
            {
                var cam = cameraObject.AddComponent<Camera>();
                cam.enabled = false;
                cam.orthographic = true;
                cam.orthographicSize = radius;
                cam.aspect = 1;
                cam.nearClipPlane = .01f;
                cam.farClipPlane = .4f;
                cam.transform.SetPositionAndRotation(point + normal * .2f, FloorFrame(normal));
                cam.clearFlags = CameraClearFlags.SolidColor;
                cam.backgroundColor = Color.clear;
                cam.allowHDR = cam.allowMSAA = false;
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                RenderPipeline.SubmitRenderRequest(cam, request);
                RenderTexture.active = target;
                result = new Texture2D(side, side, TextureFormat.RGBA32, true)
                    { hideFlags = HideFlags.HideAndDontSave, wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
                result.ReadPixels(new Rect(0, 0, side, side), 0, 0);
                result.Apply();
                return result;
            }
            catch
            {
                if (result) DestroyImmediate(result);
                throw;
            }
            finally
            {
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
                DestroyImmediate(cameraObject);
            }
        }

        void PickFloor(Vector3 point, Vector3 normal)
        {
            var sample = CaptureFloor(point, normal, sampleRadius);
            if (!floorSample && floorWidth == 1 && floorLength == 1)
                floorWidth = floorLength = sampleRadius * 2;
            if (floorSample && !EditorUtility.IsPersistent(floorSample)) DestroyImmediate(floorSample);
            floorSample = sample;
            savedFloorSample = null;
            sampleDiameter = sampleRadius * 2;
            floorOrigin = point;
            floorKind = null;
            pickingFloor = false;
            Repaint();
        }

        void StoreFloorSample()
        {
            if (floorKind != null && world.Street.library.Exists(x => x.kind == floorKind && x.texture == floorSample)) return;
            if (EditorUtility.IsPersistent(floorSample))
            {
                floorKind = RegisterFloorTexture(floorSample);
                savedFloorSample = floorSample;
                return;
            }
            const string folder = "Assets/City/FloorSamples";
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder("Assets/City", "FloorSamples");
            var bytes = floorSample.EncodeToPNG();
            var path = folder + "/" + Hash128.Compute(bytes) + ".png";
            if (!File.Exists(path))
            {
                File.WriteAllBytes(path, bytes);
                AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceSynchronousImport);
                var importer = (TextureImporter)AssetImporter.GetAtPath(path);
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.mipmapEnabled = true;
                importer.alphaIsTransparency = true;
                importer.filterMode = FilterMode.Trilinear;
                importer.anisoLevel = 4;
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.SaveAndReimport();
            }
            var texture = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (!texture) throw new IOException("Не удалось сохранить образец пола.");
            floorKind = RegisterFloorTexture(texture);
            DestroyImmediate(floorSample);
            floorSample = savedFloorSample = texture;
        }

        string RegisterFloorTexture(Texture2D texture)
        {
            var entry = world.Street.library.Find(x => x.texture == texture);
            if (entry == null)
            {
                var revision = CreateInstance<StreetRevision>();
                revision.name = Guid.NewGuid().ToString("N");
                entry = new CityOverrides.Entry { kind = "image-" + revision.name, title = "Образец пола", texture = texture, category = "Декали" };
                revision.models.Add(entry);
                PublishStreet(revision);
                world.Street.library.Add(entry);
            }
            return entry.kind;
        }

        bool FindFloor(Ray ray, out RaycastHit result)
        {
            result = default;
            if (!floorOverlay) floorOverlay = Resources.Load<Material>("StreetOverlay");
            float nearest = float.PositiveInfinity;
            var hits = floorHits;
            int count = Physics.RaycastNonAlloc(ray, hits, 5500, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
            if (count == hits.Length)
            {
                hits = Physics.RaycastAll(ray, 5500, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
                count = hits.Length;
            }
            for (int i = 0; i < count; i++)
            {
                var hit = hits[i];
                if (hit.distance >= nearest) continue;
                if (hit.collider.TryGetComponent<MeshRenderer>(out var renderer) && renderer.sharedMaterial == floorOverlay) continue;
                result = hit;
                nearest = hit.distance;
            }
            return result.collider && result.normal.y > .7f && result.collider.GetComponentInParent<CityChunk>();
        }

        Prop FloorStamp(Vector3 point, Vector3 normal)
        {
            var r = (FloorFrame(normal) * Quaternion.AngleAxis(floorAngle, Vector3.forward)).eulerAngles;
            var p = point + normal * .008f;
            return new Prop
            {
                kind = floorKind, position = p, elevation = p.y, yaw = r.y, tilt = r.x, roll = r.z,
                stretch = new Vector3(floorWidth, FloorLength, 1),
                tint = new Color(1, 1, 1, floorOpacity), paintStyle = 6 + floorShape, soft = floorSoft, layer = "Декали",
                floorTileMetres = repeatFloor ? Mathf.Clamp(sampleDiameter, .1f, 8) : 0, floorOrigin = floorOrigin
            };
        }

        void PreviewFloor(SceneView view, RaycastHit hit, bool pick)
        {
            using var scope = new Handles.DrawingScope(Color.cyan);
            if (pick)
            {
                var center = hit.point + .01f * hit.normal;
                Handles.DrawWireDisc(center, hit.normal, sampleRadius);
                using var frame = new Handles.DrawingScope(Matrix4x4.TRS(center, FloorFrame(hit.normal), Vector3.one));
                Handles.DrawWireCube(Vector3.zero, new Vector3(2 * sampleRadius, 2 * sampleRadius, 0));
                return;
            }
            if (!floorQuad) floorQuad = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var stamp = FloorStamp(hit.point, hit.normal);
            var matrix = Matrix4x4.TRS(stamp.position, stamp.Rotation, stamp.Size);
            floorBlock ??= new MaterialPropertyBlock();
            floorBlock.SetTexture("_MainTex", floorSample);
            floorBlock.SetColor("_Tint", stamp.tint);
            floorBlock.SetFloat("_Style", stamp.paintStyle);
            floorBlock.SetFloat("_Soft", stamp.soft);
            floorBlock.SetFloat("_FloorTileMetres", stamp.floorTileMetres);
            floorBlock.SetVector("_FloorOrigin", stamp.floorOrigin);
            Graphics.RenderMesh(new RenderParams(floorOverlay) { camera = view.camera, matProps = floorBlock,
                shadowCastingMode = ShadowCastingMode.Off }, floorQuad, 0, matrix);
            using var outline = new Handles.DrawingScope(matrix);
            if (floorShape == 0) Handles.DrawWireDisc(Vector3.zero, Vector3.forward, .5f);
            else if (floorShape == 1) Handles.DrawWireCube(Vector3.zero, new Vector3(1, 1, 0));
            else Handles.DrawPolyLine(Vector3.up * .5f, Vector3.right * .5f, Vector3.down * .5f, Vector3.left * .5f, Vector3.up * .5f);
        }

        void PaintFloor(RaycastHit hit)
        {
            if (!world.HasCell(world.CellAt(hit.point))) return;
            if (lastFloorPoint.HasValue)
            {
                var start = lastFloorPoint.Value;
                float spacing = Mathf.Min(floorWidth, FloorLength) * .42f;
                float distance = Vector3.Distance(start, hit.point);
                if (distance < spacing) return;
                // Fill gaps between input events, but never bridge a sudden cursor jump.
                int count = Mathf.FloorToInt(distance / spacing);
                if (count <= 32)
                    for (int i = 1; i < count; i++)
                    {
                        var p = Vector3.Lerp(start, hit.point, (float)i / count);
                        if (!FindFloor(new Ray(p + Vector3.up * .2f, Vector3.down), out var mid) ||
                            Mathf.Abs(mid.point.y - p.y) > .15f || !world.HasCell(world.CellAt(mid.point))) continue;
                        AddProp(FloorStamp(mid.point, mid.normal));
                    }
            }
            AddProp(FloorStamp(hit.point, hit.normal));
            lastFloorPoint = hit.point;
        }

        void EndFloorStroke()
        {
            if (floorControl == 0) return;
            if (GUIUtility.hotControl == floorControl) GUIUtility.hotControl = 0;
            floorControl = 0;
            lastFloorPoint = null;
            FinishProps();
        }

        void ReleaseFloorBrush()
        {
            EndFloorStroke();
            if (floorSample && !EditorUtility.IsPersistent(floorSample)) DestroyImmediate(floorSample);
            floorSample = null;
            floorKind = null;
            floorBlock = null;
        }

        void FloorScene(SceneView view, Ray ray)
        {
            RestoreFloorSample();
            var ev = Event.current;
            int id = GUIUtility.GetControlID(FocusType.Passive);
            if (ev.type == EventType.Layout) { HandleUtility.AddDefaultControl(id); return; }
            if (ev.type == EventType.Ignore || ev.type == EventType.MouseLeaveWindow)
            {
                EndFloorStroke();
                return;
            }
            if (ev.type == EventType.KeyDown && ev.keyCode == KeyCode.Escape)
            {
                EndFloorStroke();
                if (pickingFloor && floorSample) pickingFloor = false;
                else SwitchCityMode(Mode.Navigate);
                ev.Use();
                Repaint();
                view.Repaint();
                return;
            }
            if (ev.type == EventType.MouseMove) { view.Repaint(); return; }
            bool down = ev.type == EventType.MouseDown && ev.button == 0 && GUIUtility.hotControl == 0;
            bool drag = ev.type == EventType.MouseDrag && floorControl != 0 && GUIUtility.hotControl == floorControl;
            if (!down && !drag && ev.type != EventType.Repaint) return;
            if (!FindFloor(ray, out var hit))
            {
                if (drag) lastFloorPoint = null;
                if (down) view.ShowNotification(new GUIContent("Выбери пол или покрытие с небольшим уклоном"));
                return;
            }
            bool pick = !floorSample || pickingFloor || (ev.shift && floorControl == 0);
            if (ev.type == EventType.Repaint) { PreviewFloor(view, hit, pick); return; }
            ev.Use();
            if (down && pick) PickFloor(hit.point, hit.normal);
            else
            {
                if (down)
                {
                    StoreFloorSample();
                    BeginProps("Клон пола");
                    floorControl = GUIUtility.hotControl = id;
                }
                PaintFloor(hit);
            }
            view.Repaint();
        }
    }
}

using System;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Prop = Panos.City.CityOverrides.Prop;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        private Texture2D artwork;
        private int style = 1;
        private float feather = .3f, artW = 2, artH = 2, angle;
        private Color ink = new(.12f, .1f, .09f, .78f);
        private void DrawArt()
        {
            EditorGUI.BeginChangeCheck();
            style = EditorGUILayout.Popup("Отпечаток", style, new[] { "Картинка", "Пятно", "Трещина", "Следы шин", "Стрелка", "Плитка" });
            if (EditorGUI.EndChangeCheck())
                ink = style == 4 || style == 0 ? Color.white : new Color(.15f, .12f, .1f, .8f);
            if (style == 0)
                artwork = (Texture2D)EditorGUILayout.ObjectField("Текстура", artwork, typeof(Texture2D), false);
            ink = EditorGUILayout.ColorField("Цвет и прозрачность", ink);
            feather = EditorGUILayout.Slider("Мягкость", feather, .01f, 1);
            artW = EditorGUILayout.Slider("Ширина", artW, .1f, 25);
            artH = EditorGUILayout.Slider("Длина", artH, .1f, 25);
            angle = EditorGUILayout.FloatField("Поворот", angle);
            GUILayout.Label("Щёлкни по покрытию или стене. Перемещай и удаляй в «Объектах».", EditorStyles.wordWrappedLabel);
        }

        private void ArtScene(SceneView view, Ray ray)
        {
            var evt = Event.current;
            if (evt.type == EventType.Layout)
                HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if (!Physics.Raycast(ray, out var hit, 5000) || !hit.collider.GetComponentInParent<CityChunk>())
                return;
            var up = Mathf.Abs(hit.normal.y) > .9f ? Vector3.forward : Vector3.up;
            var rot = Quaternion.LookRotation(-hit.normal, up) * Quaternion.AngleAxis(angle, Vector3.forward);
            var position = hit.point + hit.normal * .025f;
            if (evt.type == EventType.Repaint)
            {
                using var scope = new Handles.DrawingScope(Color.cyan, Matrix4x4.TRS(position, rot, Vector3.one));
                Handles.DrawWireCube(Vector3.zero, new Vector3(artW, artH, 0));
            }
            if (evt.type == EventType.MouseMove)
                view.Repaint();
            if (evt.type != EventType.MouseDown || evt.button != 0 || GUIUtility.hotControl != 0)
                return;
            evt.Use();
            string kind = "@paint";
            if (style == 0)
            {
                if (!artwork)
                {
                    ShowNotification(new GUIContent("Выбери текстуру из Project"));
                    return;
                }
                var entry = world.Street.library.Find(x => x.texture == artwork);
                if (entry == null)
                {
                    var revision = CreateInstance<StreetRevision>();
                    revision.name = Guid.NewGuid().ToString("N");
                    entry = new CityOverrides.Entry { kind = "image-" + revision.name, title = artwork.name, texture = artwork, category = "Декали" };
                    revision.models.Add(entry);
                    PublishStreet(revision);
                    world.Street.library.Add(entry);
                }
                kind = entry.kind;
            }
            var r = rot.eulerAngles;
            var p = new Prop
            {
                kind = kind,
                position = position,
                elevation = position.y,
                yaw = r.y,
                tilt = r.x,
                roll = r.z,
                stretch = new Vector3(artW, artH, 1),
                tint = ink,
                paintStyle = style,
                soft = feather,
                layer = "Декали"
            };
            BeginProps("Нанести декаль");
            AddProp(p);
            FinishProps();
        }

        private float hour = 15, haze = .12f, rain, cloud;
        private bool simulate;
        private Light sun;
        private Quaternion oldAngle;
        private float oldIntensity;
        private Color oldColor;
        private readonly List<GameObject> temporaryLights = new();

        private void DrawAtmosphere()
        {
            GUILayout.Label("Предпросмотр Scene с освещением сцены. При выходе параметры восстанавливаются.", EditorStyles.wordWrappedLabel);
            EditorGUI.BeginChangeCheck();
            simulate = EditorGUILayout.Toggle("Предпросмотр", simulate);
            hour = EditorGUILayout.Slider("Время суток", hour, 0, 24);
            cloud = EditorGUILayout.Slider("Облачность", cloud, 0, 1);
            haze = EditorGUILayout.Slider("Дымка", haze, 0, 1);
            rain = EditorGUILayout.Slider("Дождь", rain, 0, 1);
            if (!EditorGUI.EndChangeCheck())
                return;
            if (!simulate)
            {
                RestoreAtmosphere();
                return;
            }
            if (!sun)
            {
                sun = FindObjectsByType<Light>(FindObjectsSortMode.None).FirstOrDefault(l => l.type == LightType.Directional);
                if (!sun)
                    return;
                oldIntensity = sun.intensity;
                oldColor = sun.color;
                oldAngle = sun.transform.rotation;
            }
            float altitude = (hour - 6) * 15;
            var day = Mathf.Max(0, Mathf.Sin(altitude * Mathf.Deg2Rad));
            sun.transform.rotation = Quaternion.Euler(altitude, 130, 0);
            sun.intensity = oldIntensity * day * (1 - cloud * .85f);
            sun.color = Color.Lerp(new Color(1, .52f, .28f), oldColor, Mathf.Clamp01(day * 2));
            foreach (var lamp in temporaryLights)
                if (lamp)
                    DestroyImmediate(lamp);
            temporaryLights.Clear();
            if (day < .2f && SceneView.lastActiveSceneView)
            {
                var target = SceneView.lastActiveSceneView.pivot;
                foreach (var pos in world.LoadedChunks.SelectMany(c => c.Props.Values.Concat(c.Fixtures.Keys))
                    .Where(t => t.name == "Lamp").OrderBy(t => (t.position - target).sqrMagnitude).Take(20))
                {
                    var obj = new GameObject("Предпросмотр света") { hideFlags = HideFlags.HideAndDontSave };
                    obj.transform.position = pos.position + Vector3.up * 6;
                    var light = obj.AddComponent<Light>();
                    light.color = new Color(1, .72f, .4f);
                    light.range = 16;
                    light.intensity = 9;
                    temporaryLights.Add(obj);
                }
            }
            SceneView.RepaintAll();
        }

        private void BeforeSave(UnityEngine.SceneManagement.Scene _, string path) => RestoreAtmosphere();
        private void BeforePlay(PlayModeStateChange state)
        {
            if (state == PlayModeStateChange.ExitingEditMode)
            {
                DropRailPreview();
                if (tracks) AssetDatabase.SaveAssetIfDirty(tracks);
                RestoreAtmosphere();
            }
        }

        private void RestoreAtmosphere()
        {
            if (sun)
            {
                sun.transform.rotation = oldAngle;
                sun.intensity = oldIntensity;
                sun.color = oldColor;
                sun = null;
            }
            foreach (var lamp in temporaryLights)
                if (lamp)
                    DestroyImmediate(lamp);
            temporaryLights.Clear();
            simulate = false;
            SceneView.RepaintAll();
        }

        private void AtmosphereScene(SceneView view)
        {
            if (!simulate || Event.current.type != EventType.Repaint)
                return;
            Handles.BeginGUI();
            var size = view.position.size;
            EditorGUI.DrawRect(new Rect(Vector2.zero, size), new Color(.65f, .73f, .78f, haze * .52f));
            using (var color = new Handles.DrawingScope(new Color(.84f, .92f, 1, .45f)))
                for (int i = 0; i < rain * 680; i++)
                {
                    float y = (float)((i * 83 + EditorApplication.timeSinceStartup * 740) % size.y);
                    var a = new Vector3(i * 139 % size.x - y * .12f, y, 0);
                    Handles.DrawLine(a, a + new Vector3(-2, 14, 0));
                }
            Handles.EndGUI();
            if (rain > 0)
                view.Repaint();
        }

        private bool heat;
        private string report = "";
        private void DrawInspection()
        {
            heat = EditorGUILayout.Toggle("Нагрузка по участкам", heat);
            GUILayout.Label("Проверка загруженных объектов", EditorStyles.boldLabel);
            if (GUILayout.Button("Найти пересечения, дубли и пропуски"))
            {
                selectedProps.Clear();
                int missing = 0, overlap = 0, floating = 0;
                var seen = new HashSet<(string, Vector3Int)>();
                var boxes = new List<(string, Bounds)>();
                foreach (var p in world.Street.props)
                {
                    var chunk = world.LoadedChunk(world.CellAt(p.position));
                    if (!chunk)
                        continue;
                    if (!chunk.Props.TryGetValue(p.id, out var obj) || obj.GetComponentsInChildren<Renderer>().Any(r => r.sharedMaterials.Any(m => !m)))
                    {
                        selectedProps.Add(p.id);
                        missing++;
                        continue;
                    }
                    if (p.kind == "@paint" || p.kind.StartsWith("image-") || p.kind == "Cable")
                        continue;
                    if (!seen.Add((p.kind, Vector3Int.RoundToInt(p.position * 100))))
                        selectedProps.Add(p.id);
                    var collider = obj.GetComponentInChildren<Collider>();
                    if (!collider)
                        continue;
                    var bounds = collider.bounds;
                    if (bounds.min.y > OnSurface(p.position).y + .15f && Mathf.Abs(p.elevation) < .01f)
                    {
                        floating++;
                        selectedProps.Add(p.id);
                    }
                    if (CityChunk.Vegetation(p.kind))
                        continue;
                    boxes.Add((p.id, bounds));
                }
                boxes.Sort((a, b) => a.Item2.min.x.CompareTo(b.Item2.min.x));
                for (int i = 0; i < boxes.Count; i++)
                    for (int j = i + 1; j < boxes.Count && boxes[j].Item2.min.x < boxes[i].Item2.max.x; j++)
                        if (boxes[i].Item2.Intersects(boxes[j].Item2))
                        {
                            selectedProps.Add(boxes[i].Item1);
                            selectedProps.Add(boxes[j].Item1);
                            overlap++;
                        }
                report = $"Отмечено {selectedProps.Count}. Нет модели или материала — {missing}. Над землёй — {floating}. Пересечения габаритов — {overlap}.";
                SceneView.RepaintAll();
            }
            GUILayout.Label(report, EditorStyles.wordWrappedLabel);
            if (GUILayout.Button("Открыть выделение"))
            {
                ResetPropTool();
                mode = Mode.Objects;
            }
            GUILayout.Label("История уличных объектов", EditorStyles.boldLabel);
            foreach (var rev in Resources.LoadAll<StreetRevision>("StreetHistory").OrderByDescending(r => r.created).Take(20))
            {
                if (GUILayout.Button($"{rev.author} · {rev.name.Substring(0, 6)} · {rev.changes.Count} правок"))
                    EditorGUIUtility.PingObject(rev);
            }
        }

        private void InspectionScene()
        {
            if (Event.current.type != EventType.Repaint)
                return;
            foreach (var c in world.LoadedChunks)
            {
                if (heat)
                {
                    var center = c.transform.position + new Vector3(512, 1, 512);
                    var shade = Color.Lerp(Color.green, Color.red, c.Props.Count / 500f);
                    shade.a = .22f;
                    using var scope = new Handles.DrawingScope(shade);
                    Handles.DrawSolidRectangleWithOutline(new[] { center + new Vector3(-510, 0, -510), center + new Vector3(510, 0, -510), center + new Vector3(510, 0, 510), center + new Vector3(-510, 0, 510) }, shade, Color.clear);
                    Handles.Label(center, c.Props.Count + " объектов");
                }
                foreach (var pair in c.Props)
                    if (selectedProps.Contains(pair.Key))
                        Handles.DrawOutline(pair.Value.GetComponentsInChildren<Renderer>(), Color.red, 0);
            }
        }
    }
}

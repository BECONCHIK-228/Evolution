using System;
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
        private float stampScale = 1, stampYaw, scatter = 1, clearance = 1, fill = .75f, sag = .7f, cableHeight = 7.6f;
        private int tool, yardType;
        private string editingLine;
        private float bayWidth = 2.65f, bayAngle;
        private string activeLayer = "", caption = "МАГАЗИН", fixtureKey;
        private Color letterColor = Color.white;
        private Transform selectedFixture;
        private Vector2? frameStart;
        private readonly List<Vector3> sketch = new();
        private readonly HashSet<string> invisible = new(), frozen = new();
        private bool onlyStars, layerPanel, replaceMode, preview, wallMount, avoid = true;
        private GameObject previewModel;
        private Texture2D largeIcon;
        private Vector2 previewAngles;
        private static readonly string[] ToolsList = { "Обычный", "Рамка", "Пипетка", "Кисть", "Кривая", "Провода", "Парковка", "Двор", "Линейка" };
        private static readonly string[] YardNames = { "Советский", "Современный", "Заросший", "Частный", "Школа", "Гаражи" };
        private static string Layer(Prop p) => !string.IsNullOrEmpty(p.layer) ? p.layer : CityChunk.Vegetation(p.kind) ? "Зелень" : "Предметы";
        private bool CanPick(Prop p) => !invisible.Contains(Layer(p)) && !frozen.Contains(Layer(p)) &&
            !(world.History?.heads.TryGetValue(p.id, out var tips) == true && tips.Count > 1);
        private static bool Star(string key) => EditorPrefs.GetBool("Panos.star." + key);
        private static string Recent(string key) => EditorPrefs.GetString("Panos.recent." + key, "");

        private void Choose(string key)
        {
            EditorPrefs.SetString("Panos.recent." + key, DateTime.UtcNow.Ticks.ToString());
            var selected = SelectionProps();
            if (replaceMode && selected.Count > 0 && selected.All(p => !p.locked))
            {
                Modify(selected, p => { p.kind = key; p.variant = null; p.caption = null; p.stretch = Vector3.one; });
                replaceMode = false;
                return;
            }
            int previous = tool;
            if (previous == 5 && key is ("Pipe" or "Cable" or "Pole"))
            {
                // Keep both new and existing line drafts when selecting a wire/pipe model.
                FinishProps();
                propPaste = replaceMode = false;
            }
            else
            {
                ResetPropTool();
                if (previous == 3 || previous == 4)
                    tool = previous;
            }
            propKind = key;
            if(CityApprovedPool.TryEntry(key,out var panel)&&!panel.Plant)
                spacing=panel.Step*stampScale;
            selectedProps.Clear();
            selectedFixture = null;
            SceneView.RepaintAll();
        }

        private void Modify(List<Prop> items, Action<Prop> edit)
        {
            if (items.Any(p => p.locked || !CanPick(p)))
                return;
            foreach (var p in items)
                dirtyCells.Add(world.CellAt(p.position));
            EditProps("Изменить объекты", items, p => { edit(p); dirtyCells.Add(world.CellAt(p.position)); });
        }

        private void DrawPreview()
        {
            onlyStars = EditorGUILayout.Toggle("Избранное", onlyStars);
            if (string.IsNullOrEmpty(propKind))
                return;
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button(Star(propKind) ? "Убрать из избранного" : "В избранное"))
                    EditorPrefs.SetBool("Panos.star." + propKind, !Star(propKind));
                preview = GUILayout.Toggle(preview, "3D · тянуть мышью", "Button");
            }
            var model = world.Street.Resolve(propKind);
            if (!preview || !model)
                return;
            var rect = GUILayoutUtility.GetRect(100, 160, GUILayout.ExpandWidth(true));
            EditorGUIUtility.AddCursorRect(rect, MouseCursor.Pan);
            var evt = Event.current;
            int id = GUIUtility.GetControlID(FocusType.Passive);
            if (previewModel != model)
            {
                previewModel = model;
                previewAngles = new Vector2(12, 156);
                if (largeIcon) DestroyImmediate(largeIcon);
            }
            if (evt.type == EventType.MouseDown && evt.button == 0 && rect.Contains(evt.mousePosition))
            {
                GUIUtility.hotControl = id;
                evt.Use();
            }
            if (GUIUtility.hotControl == id && evt.type == EventType.MouseDrag)
            {
                previewAngles.y += evt.delta.x;
                previewAngles.x = Mathf.Clamp(previewAngles.x - evt.delta.y, -89, 89);
                if (largeIcon) DestroyImmediate(largeIcon);
                evt.Use();
                Repaint();
            }
            if (GUIUtility.hotControl == id && evt.type == EventType.MouseUp)
            {
                GUIUtility.hotControl = 0;
                evt.Use();
            }
            if (evt.type != EventType.Repaint) return;
            if (!largeIcon) largeIcon = RenderCatalogModel(model, Quaternion.Euler(previewAngles.x, previewAngles.y, 0), 320);
            if (largeIcon) GUI.DrawTexture(rect, largeIcon, ScaleMode.ScaleToFit);
        }

        private void DrawWorkshop()
        {
            var items = SelectionProps();
            if (selectedFixture)
            {
                if (GUILayout.Button("Отделить " + selectedFixture.name + " от дороги"))
                {
                    var p = new Prop { kind = selectedFixture.name, position = selectedFixture.position, yaw = selectedFixture.eulerAngles.y, roadSource = fixtureKey };
                    PlaceBatch(new() { p });
                    world.Rebuild(world.CellAt(p.position));
                    selectedFixture = null;
                }
            }
            int next = GUILayout.SelectionGrid(tool, ToolsList, 3);
            if (next != tool)
            {
                editingLine = null;
                FinishProps();
                sketch.Clear();
                frameStart = null;
                tool = next;
                lineStart = null;
                propPaste = replaceMode = false;
                SceneView.RepaintAll();
            }
            if (tool == 3)
            {
                vegetationRadius = EditorGUILayout.Slider("Радиус", vegetationRadius, 1, 50);
                density = EditorGUILayout.Slider("На 100 м²", density * 100, .5f, 20) / 100;
                clearance = EditorGUILayout.Slider("Интервал", clearance, .1f, 12);
                scatter = EditorGUILayout.Slider("Разброс размера", scatter, 0, 1);
                avoid = EditorGUILayout.Toggle("Только грунт", avoid);
                BrushSettings();
            }
            if (tool == 4 || tool == 5)
            {
                if (sketch.Count >= 2 && GUILayout.Button("Применить линию"))
                    BuildLine();
                GUILayout.Label("Укажи точки. Enter — построить, Backspace — убрать точку.", EditorStyles.wordWrappedMiniLabel);
                if (tool == 4)
                    spacing = EditorGUILayout.Slider("Интервал", spacing, .5f, 40);
                else
                {
                    cableHeight = EditorGUILayout.Slider("Высота", cableHeight, 1, 15);
                    sag = EditorGUILayout.Slider("Провисание", sag, 0, 3);
                }
            }
            if (tool == 6 || tool == 7)
            {
                GUILayout.Label("Два угла прямоугольника на земле.");
                if (tool == 6)
                {
                    fill = EditorGUILayout.Slider("Заполненность", fill, 0, 1);
                    bayWidth = EditorGUILayout.Slider("Ширина места", bayWidth, 2.4f, 4);
                    bayAngle = EditorGUILayout.Slider("Угол от оси Z", bayAngle, -45, 45);
                }
                else
                    yardType = EditorGUILayout.Popup("Двор", yardType, YardNames);
            }
            if (tool == 8 && sketch.Count >= 2)
                GUILayout.Label($"Расстояние {Vector3.Distance(sketch[0], sketch[1]):F2} м · площадь {Mathf.Abs((sketch[1].x - sketch[0].x) * (sketch[1].z - sketch[0].z)):F1} м²");
            if (propKind != null)
            {
                stampYaw = EditorGUILayout.FloatField("Поворот, °", stampYaw);
                var previousScale=stampScale;
                stampScale = EditorGUILayout.Slider("Масштаб", stampScale, .1f, 10);
                if(CityApprovedPool.TryEntry(propKind,out var approvedPanel)&&!approvedPanel.Plant)
                {
                    if(!Mathf.Approximately(previousScale,stampScale))spacing=approvedPanel.Step*stampScale;
                    GUILayout.Label($"Шов в прямом ряду: шаг {approvedPanel.Step*stampScale:F2} м · поворот 0°",EditorStyles.wordWrappedMiniLabel);
                }
                wallMount = EditorGUILayout.Toggle("К стене или крыше", wallMount);
                GUILayout.Label("Колесо — поворот, Shift + колесо — размер.", EditorStyles.miniLabel);
                if (propKind == "Board")
                {
                    caption = EditorGUILayout.TextField("Надпись", caption);
                    letterColor = EditorGUILayout.ColorField("Буквы", letterColor);
                }
            }
            if (items.Count > 0 && items.All(p => !p.locked) && propKind == null)
            {
                var anchor = items.Find(x => x.path is { Length: >= 2 } && !string.IsNullOrEmpty(x.group));
                if (anchor != null && items.All(x => x.group == anchor.group) && GUILayout.Button("Изменить линию"))
                    StartLineEdit(anchor);
                replaceMode = GUILayout.Toggle(replaceMode, "Заменить выбранные следующей моделью", "Button");
                using (new EditorGUILayout.HorizontalScope())
                {
                    if (GUILayout.Button("Отразить"))
                    {
                        var center = Center(items);
                        Modify(items, p => { p.position.x = 2 * center.x - p.position.x; p.mirror = !p.mirror; p.yaw = -p.yaw; });
                    }
                    if (GUILayout.Button("В ряд X"))
                        Align(items, true);
                    if (GUILayout.Button("В ряд Z"))
                        Align(items, false);
                }
                if (items.Count == 1)
                {
                    var p = items[0];
                    EditorGUI.BeginChangeCheck();
                    var y = EditorGUILayout.DelayedFloatField("Подъём, м", p.elevation);
                    var angles = EditorGUILayout.Vector3Field("Наклон и поворот", new Vector3(p.tilt, p.yaw, p.roll));
                    var size = propTool == 2 ? Stretch(p) : EditorGUILayout.Vector3Field("Пропорции", Stretch(p));
                    var text = p.kind == "Board" ? EditorGUILayout.TextField("Текст", p.caption) : p.caption;
                    if (EditorGUI.EndChangeCheck())
                        Modify(items, v =>
                        {
                            v.position.y += y - v.elevation;
                            v.elevation = y;
                            v.tilt = angles.x;
                            v.yaw = angles.y;
                            v.roll = angles.z;
                            if (size != Stretch(v) && float.IsFinite(size.sqrMagnitude))
                                v.stretch = Vector3.Max(size, Vector3.one * .0001f);
                            v.caption = text;
                        });
                }
            }
            layerPanel = EditorGUILayout.Foldout(layerPanel, "Слои и проверка", true);
            if (!layerPanel)
                return;
            foreach (var name in BaseLayers)
            {
                bool hidden = baseHidden.Contains(name);
                if (EditorGUILayout.ToggleLeft(name, !hidden) != hidden)
                    continue;
                if (hidden)
                    baseHidden.Remove(name);
                else
                    baseHidden.Add(name);
                SceneView.RepaintAll();
            }
            activeLayer = EditorGUILayout.TextField("Слой для новых", activeLayer);
            if (items.Count > 0 && GUILayout.Button("Перенести в слой"))
                Modify(items, p => p.layer = activeLayer);
            foreach (string name in world.Street.props.Select(Layer).Distinct().ToArray())
            {
                using var row = new EditorGUILayout.HorizontalScope();
                GUILayout.Label(name);
                if (GUILayout.Button(invisible.Contains(name) ? "Показать" : "Скрыть"))
                {
                    if (!invisible.Remove(name))
                        invisible.Add(name);
                    SceneView.RepaintAll();
                }
                if (GUILayout.Button(frozen.Contains(name) ? "Разрешить" : "Запереть"))
                    if (!frozen.Remove(name))
                        frozen.Add(name);
            }
            GUILayout.Label($"В сцене {world.LoadedChunks.Sum(c => c.Props.Count)} из {world.Street.props.Count} объектов");
            if (GUILayout.Button("Выбрать дубли и отсутствующие модели"))
            {
                selectedProps.Clear();
                var seen = new HashSet<(string, Vector3Int)>();
                foreach (var p in world.Street.props)
                    if (!seen.Add((p.kind, Vector3Int.RoundToInt(p.position * 100))) || (p.kind != "@paint" && !p.kind.StartsWith("image-") && !world.Street.Resolve(p.kind, p.variant)))
                        selectedProps.Add(p.id);
                ShowNotification(new GUIContent($"Найдено {selectedProps.Count}"));
            }
            if (GUILayout.Button("Камера на высоте глаз"))
            {
                var v = SceneView.lastActiveSceneView;
                if (v)
                    v.LookAtDirect(new Vector3(v.pivot.x, 1.7f, v.pivot.z), Quaternion.Euler(0, v.rotation.eulerAngles.y, 0), 1);
            }
        }

        private void Align(List<Prop> items, bool x)
        {
            if (items.Count < 2)
                return;
            float Axis(Prop p) => x ? p.position.x : p.position.z;
            var order = items.OrderBy(Axis).ToList();
            var center = Center(items);
            float min = Axis(order[0]), max = Axis(order[^1]);
            Modify(items, p =>
            {
                float value = Mathf.Lerp(min, max, (float)order.IndexOf(p) / (items.Count - 1));
                p.position = OnSurface(x ? new Vector3(value, 0, center.z) : new Vector3(center.x, 0, value)) + Vector3.up * p.elevation;
            });
        }

        private readonly HashSet<string> baseHidden = new();
        private static readonly string[] BaseLayers = { "Здания", "Дороги", "Тротуары", "Вода" };
        private static string SurfaceLayer(string name)
        {
            if (name.StartsWith("Дом ") || name is "Фасады" or "Крыши" or "Детали")
                return "Здания";
            if (name is "Дорожное полотно" or "Разметка")
                return "Дороги";
            if (name is "Бордюры" or "Тротуары и дорожки")
                return "Тротуары";
            return name is "Вода" or "Томь · вода" ? "Вода" : null;
        }
        private readonly HashSet<string> appliedBaseLayers = new(), appliedPropLayers = new();
        private readonly HashSet<CityChunk> layerChunks = new();
        private int layerPropCount = -1;

        private void ApplyLayers()
        {
            bool surfaces = baseHidden.Count != 0 || appliedBaseLayers.Count != 0;
            bool objects = invisible.Count != 0 || appliedPropLayers.Count != 0;
            if (!surfaces && !objects) return;

            // Rebuilding a tile can replace it without changing LoadedCount.
            // Flying over a stationary set of tiles should not visit every plant.
            if ((!objects || layerPropCount == world.Street.props.Count) && appliedBaseLayers.SetEquals(baseHidden) &&
                appliedPropLayers.SetEquals(invisible) && layerChunks.SetEquals(world.LoadedChunks)) return;

            if (surfaces)
                foreach (var cell in world.LoadedChunks)
                    foreach (Transform child in cell.transform)
                    {
                        var name = SurfaceLayer(child.name);
                        if (name != null && child.gameObject.activeSelf == baseHidden.Contains(name))
                            child.gameObject.SetActive(!child.gameObject.activeSelf);
                    }
            if (objects)
                foreach (var p in world.Street.props)
                {
                    var chunk = world.LoadedChunk(world.CellAt(p.position));
                    if (chunk && chunk.Props.TryGetValue(p.id, out var root) && root.gameObject.activeSelf == invisible.Contains(Layer(p)))
                        root.gameObject.SetActive(!root.gameObject.activeSelf);
                }

            appliedBaseLayers.Clear();
            appliedBaseLayers.UnionWith(baseHidden);
            appliedPropLayers.Clear();
            appliedPropLayers.UnionWith(invisible);
            layerChunks.Clear();
            if (baseHidden.Count != 0 || invisible.Count != 0) layerChunks.UnionWith(world.LoadedChunks);
            layerPropCount = world.Street.props.Count;
        }

        private void PlaceBatch(List<Prop> batch)
        {
            if (batch.Count == 0 || batch.Any(p => !world.HasCell(world.CellAt(p.position))))
                return;
            BeginProps("Установить набор");
            selectedProps.Clear();
            foreach (var p in batch)
            {
                p.layer = activeLayer;
                AddProp(p);
                selectedProps.Add(p.id);
            }
            FinishProps();
            Repaint();
        }

        private bool WorkshopScene(SceneView view, Ray ray)
        {
            var evt = Event.current;
            if (evt.alt && evt.type == EventType.MouseDown && evt.button == 0 && SelectionProps().Count > 0 &&
                HandleUtility.nearestControl != 0 && Physics.Raycast(ray, out var altHit, 5500) &&
                altHit.transform.GetComponentInParent<CityChunk>() is CityChunk altChunk &&
                altChunk.Props.Any(pair => selectedProps.Contains(pair.Key) && altHit.transform.IsChildOf(pair.Value)))
            {
                if (SelectionProps().Any(p => p.locked))
                    return true;
                var batch = RelativeProps(SelectionProps());
                var center = Center(SelectionProps());
                foreach (var p in batch)
                {
                    p.id = null;
                    p.position += center;
                    p.group = null;
                    p.roadSource = null;
                    p.locked = false;
                }
                PlaceBatch(batch);
                return false;
            }
            if (evt.alt)
                return true;
            if (evt.type == EventType.ScrollWheel && propKind != null)
            {
                if (evt.shift)
                    stampScale = Mathf.Clamp(stampScale - evt.delta.y * .04f, .1f, 10);
                else
                    stampYaw += evt.delta.y * 4;
                evt.Use();
                Repaint();
                view.Repaint();
                return true;
            }
            if (tool == 0 && wallMount && propKind != null && evt.type == EventType.MouseDown && evt.button == 0 && Physics.Raycast(ray, out var face, 5500))
            {
                var p = face.point + face.normal * .08f;
                bool wall = Mathf.Abs(face.normal.y) < .6f;
                if (wall && propKind == "Board")
                    p.y -= stampScale * .5f;
                PlaceBatch(new(){new Prop{kind=propKind,scale=stampScale,position=p,elevation=p.y,
                    yaw=stampYaw+(wall?Quaternion.LookRotation(-face.normal).eulerAngles.y:0),
                    caption=propKind=="Board"?caption:null,tint=letterColor}});
                evt.Use();
                return true;
            }
            if (tool == 0)
                return false;
            if (tool is 4 or 5)
            {
                for (int i = 0; i < sketch.Count; i++)
                {
                    var p = sketch[i];
                    using var color = new Handles.DrawingScope(Color.yellow);
                    EditorGUI.BeginChangeCheck();
                    var moved = Handles.Slider2D(p, Vector3.up, Vector3.right, Vector3.forward, HandleUtility.GetHandleSize(p) * .11f, Handles.DotHandleCap, Vector2.zero);
                    if (EditorGUI.EndChangeCheck())
                    {
                        sketch[i] = moved;
                        view.Repaint();
                    }
                }
                if (GUIUtility.hotControl != 0 || evt.type == EventType.Used)
                    return true;
            }
            if (evt.type == EventType.KeyDown && (tool == 4 || tool == 5))
            {
                if (evt.keyCode == KeyCode.Return)
                {
                    BuildLine();
                    evt.Use();
                }
                else if (evt.keyCode == KeyCode.Backspace && sketch.Count > 0)
                {
                    sketch.RemoveAt(sketch.Count - 1);
                    evt.Use();
                }
                view.Repaint();
                return true;
            }
            var ground = GroundUnder(ray);
            if (!ground.HasValue)
                return true;
            var point = ground.Value;
            if (evt.type == EventType.MouseMove)
                view.Repaint();
            if (evt.type == EventType.Repaint)
            {
                using var scope = new Handles.DrawingScope(Color.cyan);
                if (tool == 3)
                    Handles.DrawWireDisc(point, Vector3.up, vegetationRadius);
                if (sketch.Count > 0)
                    Handles.DrawAAPolyLine(3, (tool == 8 && sketch.Count == 2 ? sketch : sketch.Append(point)).ToArray());
                if (frameStart.HasValue)
                {
                    Handles.BeginGUI();
                    GUI.Box(Frame(evt.mousePosition), "");
                    Handles.EndGUI();
                }
            }
            if (evt.button != 0)
                return true;
            if (tool == 1 && frameStart.HasValue && evt.type == EventType.MouseUp)
            {
                var rect = Frame(evt.mousePosition);
                if (!evt.shift)
                    selectedProps.Clear();
                foreach (var p in world.Street.props)
                    if (CanPick(p) && world.LoadedChunk(world.CellAt(p.position)) && view.camera.WorldToScreenPoint(p.position).z > 0 && rect.Contains(HandleUtility.WorldToGUIPoint(p.position)))
                        selectedProps.Add(p.id);
                frameStart = null;
                tool = 0;
                propKind = null;
                evt.Use();
                Repaint();
                return true;
            }
            if (evt.type != EventType.MouseDown && !(tool == 3 && evt.type == EventType.MouseDrag && lastPlant.HasValue))
                return true;
            switch (tool)
            {
                case 1:
                    frameStart = evt.mousePosition;
                    break;
                case 2:
                    if (Physics.Raycast(ray, out var hit, 5500))
                    {
                        var chunk = hit.transform.GetComponentInParent<CityChunk>();
                        if (chunk)
                        {
                            var id = chunk.Props.FirstOrDefault(pair => hit.transform.IsChildOf(pair.Value)).Key;
                            var obj = world.Street.props.Find(p => p.id == id);
                            if (obj != null)
                            {
                                Choose(obj.kind);
                                stampYaw = obj.yaw;
                                stampScale = obj.scale;
                            }
                        }
                    }
                    break;
                case 3:
                    Scatter(point);
                    break;
                case 4:
                case 5:
                    if (sketch.Count == 0 || Vector3.Distance(sketch[^1], point) > .2f)
                        sketch.Add(point);
                    break;
                case 6:
                case 7:
                    if (sketch.Count == 0)
                        sketch.Add(point);
                    else
                    {
                        BuildArea(sketch[0], point);
                        sketch.Clear();
                    }
                    break;
                case 8:
                    if (sketch.Count == 2)
                        sketch.Clear();
                    sketch.Add(point);
                    break;
            }
            evt.Use();
            view.Repaint();
            Repaint();
            return true;
        }

        private Rect Frame(Vector2 end)
        {
            var a = Vector2.Min(end, frameStart.Value);
            return new Rect(a, Vector2.Max(end, frameStart.Value) - a);
        }
    }
}

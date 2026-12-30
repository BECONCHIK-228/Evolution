using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow : EditorWindow
    {
        private enum Mode { Navigate, House, Road, AddRoad, Brush, Rectangle, Objects, Plants, NewHouse, PaintArt, EnvironmentView, Inspect, Tram, FloorClone, Yard }
        private static readonly (Mode mode, string label)[] CityTools =
        {
            (Mode.Navigate, "Обзор"), (Mode.House, "Дом"), (Mode.AddRoad, "Дорога"),
            (Mode.Brush, "Кисть"), (Mode.Rectangle, "Прямоугольник"), (Mode.Objects, "Объекты"),
            (Mode.Plants, "Зелень"), (Mode.NewHouse, "Новый дом"), (Mode.PaintArt, "Декали"),
            (Mode.EnvironmentView, "Атмосфера"), (Mode.Inspect, "Проверка"), (Mode.Tram, "Трамвай"), (Mode.FloorClone, "Клон пола"), (Mode.Yard, "Дворы")
        };
        private static readonly string[] CityToolNames = CityTools.Select(tool => tool.label).ToArray();
        private static readonly string[] RoadTabs = { "Строительство", "Правка дорог" };
        private static readonly string[] Surfaces = { "Трава", "Грунт", "Асфальт", "Гравий" };

        private CityWorld world;
        private Mode mode;
        private Vector2Int cell;
        private string houseId, roadId;
        // Unity can restore an empty inline Building in place of null after a script reload.
        [NonSerialized] private CityOverrides.Building copiedHouse;
        [NonSerialized] private CityOverrides.Building placingHouse;
        private SceneView cursorView;
        private Vector2? sceneCursor;
        private Vector3? cursorGround;
        private SceneView rightClickView;
        private Vector2 rightClickStart;
        private bool focusHeight;
        private readonly HashSet<Vector2Int> pendingHouseRebuilds = new();
        private int material;
        private bool movingHouse;
        private Vector3? dragHandleOffset;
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
            UnityEditor.SceneManagement.EditorSceneManager.sceneSaving += BeforeSave;
            EditorApplication.projectChanged += RefreshCatalogIcons;
            EditorApplication.playModeStateChanged += BeforePlay;
            SceneView.beforeSceneGui += SceneClipboard;
            SceneView.duringSceneGui += SceneGui;
            Selection.selectionChanged += AdoptUnitySelection;
            Undo.undoRedoPerformed += Refresh;
        }

        private void OnDisable()
        {
            CancelYardMoveDrag();
            ReleaseFloorBrush();
            CancelRoadDrag();
            ResetSketch();
            RestoreAtmosphere();
            UnityEditor.SceneManagement.EditorSceneManager.sceneSaving -= BeforeSave;
            EditorApplication.projectChanged -= RefreshCatalogIcons;
            ClearCatalogIcons();
            ClearRoadSamples();
            DropRailPreview();
            EditorApplication.playModeStateChanged -= BeforePlay;
            SceneView.beforeSceneGui -= SceneClipboard;
            SceneView.duringSceneGui -= SceneGui;
            Selection.selectionChanged -= AdoptUnitySelection;
            Undo.undoRedoPerformed -= Refresh;
            FinishHouseMove();
            FinishProps();
            EditorApplication.delayCall -= FlushHouseRebuilds;
            pendingHouseRebuilds.Clear();
            layerChunks.Clear();
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode) world.Clear();
        }

        private void Refresh()
        {
            RefreshYardMoveSelection();
            if (yardPlan) AssetDatabase.SaveAssetIfDirty(yardPlan);
            CancelRoadDrag();
            DropRailPreview();
            CancelRails();
            if (tracks) AssetDatabase.SaveAssetIfDirty(tracks);
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode)
            {
                SaveStreet();
                AssetDatabase.SaveAssetIfDirty(world.Edits);
                var selected = world.Edits.buildings.Find(e => e.id == houseId);
                if (mode == Mode.House && selected?.copy != null)
                    cell = world.CellAt(selected.copy.pivot + selected.offset);
                world.Clear();
            }
            SceneView.RepaintAll();
            Repaint();
        }

        private void SwitchCityMode(Mode next)
        {
            if (next != mode)
            {
                CityGroundClearWindow.DisableCapture();
                if (mode == Mode.FloorClone) EndFloorStroke();
                if (mode == Mode.Yard) CancelYardMoveDrag();
                CancelRoadDrag();
                FinishHouseMove();
                ResetPropTool();
                CancelRails();
                if (mode == Mode.Tram) DropRailPreview();
                ResetSketch();
                plan.Clear();
                outlineMode=false;
                corner=-1;
                RestoreAtmosphere();
                if (mode == Mode.AddRoad) ClearRoadSamples();
                selectedSurface = null;
                mode = next;
                if (mode == Mode.AddRoad) multiPointRoad = false;
                scroll = Vector2.zero;
                if (mode == Mode.Objects) AdoptUnitySelection();
                rightClickView = null;
                placingHouse = null;
                sceneCursor = null;
                cursorGround = null;
                firstCorner = lastDab = null;
                node = -1;
                SceneView.RepaintAll();
            }

        }

        [MenuItem("pAnos/Кемерово/Дорога/Строительство")]
        private static void OpenRoadBuilder() => OpenRoadSection(Mode.AddRoad);

        [MenuItem("pAnos/Кемерово/Дорога/Правка дорог")]
        private static void OpenRoadEditor() => OpenRoadSection(Mode.Road);

        private static void OpenRoadSection(Mode target)
        {
            var window = GetWindow<CityEditorWindow>("Кемерово");
            window.FinishProps();
            window.SwitchCityMode(target);
            window.Repaint();
        }

        private void DrawRoadNavigation()
        {
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                if (GUILayout.Button("‹ Кемерово", EditorStyles.toolbarButton, GUILayout.Width(100)))
                {
                    SwitchCityMode(Mode.Navigate);
                    GUIUtility.ExitGUI();
                }
                GUILayout.Space(6);
                GUILayout.Label("Дорога", EditorStyles.boldLabel);
            }
            int current = mode == Mode.AddRoad ? 0 : 1;
            int tab = GUILayout.Toolbar(current, RoadTabs, GUILayout.Height(26));
            if (tab == current) return;
            SwitchCityMode(tab == 0 ? Mode.AddRoad : Mode.Road);
            GUIUtility.ExitGUI();
        }

        private void DrawCityNavigation()
        {
            if (GUILayout.Button("Карта города · Адреса и избранное")) CityAtlas.Open();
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
            int current = Array.FindIndex(CityTools, tool => tool.mode == mode);
            int next = GUILayout.SelectionGrid(current, CityToolNames, 3);
            if (next == current || next < 0 || next >= CityTools.Length) return;
            SwitchCityMode(CityTools[next].mode);
            GUIUtility.ExitGUI();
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

            if (mode is Mode.Road or Mode.AddRoad) DrawRoadNavigation();
            else DrawCityNavigation();
            if(GUILayout.Button("Сброс поверхности · кисть")){SwitchCityMode(Mode.Navigate);CityGroundClearWindow.Open();}
            if (mode == Mode.Objects) DrawTransformToolbar();
            if (mode == Mode.Road) RoadToolbar();
            scroll = EditorGUILayout.BeginScrollView(scroll);
            GUILayout.Label($"Участки в Scene   {world.LoadedCount} / {world.AvailableCount}");
            switch (mode)
            {
                case Mode.Navigate:
                    if (selectedSurface && selectedSurface.enabled && surfaceRoad != null)
                    {
                        GUILayout.Label(selectedSurface.name);
                        if (GUILayout.Button("Править всю дорогу этого фрагмента"))
                        {
                            cell = selectedSurface.GetComponentInParent<CityChunk>().Cell;
                            roadId = surfaceRoad.Id;
                            SwitchCityMode(Mode.Road);
                            GUIUtility.ExitGUI();
                        }
                    }
                    break;
                case Mode.House:
                    DrawHouse();
                    break;
                case Mode.Road:
                    DrawRoad();
                    break;
                case Mode.AddRoad:
                    NewRoadPanel();
                    break;
                case Mode.PaintArt: DrawArt(); break;
                case Mode.Yard: DrawYard(); break;
                case Mode.FloorClone: DrawFloorBrush(); break;
                case Mode.EnvironmentView: DrawAtmosphere(); break;
                case Mode.Inspect: DrawInspection(); break;
                case Mode.Tram:
                    try { TrackPanel(); }
                    finally { EndRailGesture(this, Event.current); }
                    break;
                case Mode.Objects:
                    DrawProps();
                    break;
                case Mode.Plants:
                    DrawPlants();
                    break;
                case Mode.NewHouse:
                    NewHousePanel();
                    break;
                case Mode.Brush:
                case Mode.Rectangle:
                    material = EditorGUILayout.Popup("Покрытие", material, Surfaces);
                    if (FinishPanel("brush")) FinishFields("brush", brushFinish, f => brushFinish = f);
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
            string shortcut = Application.platform == RuntimePlatform.OSXEditor ? "⌘" : "Ctrl+";
            GUILayout.Label($"ПКМ — меню дома. {shortcut}C — копировать, {shortcut}V — вставить под курсором в Scene.",
                EditorStyles.wordWrappedMiniLabel);
            var house = world.LoadedChunk(cell)?.Houses.Find(h => h.Id == houseId);
            using (new EditorGUILayout.HorizontalScope())
            {
                using (new EditorGUI.DisabledScope(house == null))
                    if (GUILayout.Button("Копировать")) CopyHouse(house, this);
                using (new EditorGUI.DisabledScope(copiedHouse == null))
                    if (GUILayout.Button("Вставить на карту")) BeginHousePlacement(SceneView.lastActiveSceneView, copiedHouse);
            }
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
            GUILayout.Label("Для плавного поворота тяни зелёное кольцо в Scene.", EditorStyles.wordWrappedMiniLabel);
            bool transformChanged = EditorGUI.EndChangeCheck();
            sizeHouse = GUILayout.Toolbar(sizeHouse ? 1 : 0, new[] { "Сдвиг и поворот", "Размер" }) == 1;
            if (sizeHouse) outlineMode = false;
            if (GUI.changed) SceneView.RepaintAll();
            var ratio = SizeFields(HouseSize(house, edit), true);
            GUILayout.Label("Размеры по осям дома. Смещение Y поднимает весь дом.", EditorStyles.wordWrappedMiniLabel);
            if ((transformChanged || ratio != Vector3.one) && TryHouseCell(edit, position, out var destination))
            {
                var previous = cell;
                Undo.RecordObject(world.Edits, "Правка дома");
                edit ??= AddHouseEdit(house.Id);
                if (edit.model != model)
                {
                    edit.blenderModel = false;
                    edit.modelScale = Vector2.one;
                    edit.modelHeight = 0;
                }
                edit.model = model;
                edit.offset = position;
                edit.rotationY = rotation;
                if (ratio != Vector3.one) ResizeHouse(house, edit, ratio);
                cell = destination;
                Save(previous, cell);
            }
            if (model && edit?.modelHeight > 0)
            {
                GUILayout.Label("При открытии в Blender дом примет высоту с карты. Сохрани файл, чтобы закрепить её в модели.", EditorStyles.wordWrappedMiniLabel);
                if (GUILayout.Button("Вернуть высоту из модели"))
                {
                    Undo.RecordObject(world.Edits, "Высота из модели");
                    edit.modelHeight = 0;
                    Save(cell);
                }
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Открыть в Blender")) OpenBlender(house);
                if (GUILayout.Button("Применить из Blender")) ApplyBlender(house.Id, cell);
            }
            if (model)
                ModelFinish("model" + house.Id, model, edit?.finishes, (slot, f) =>
                {
                    Undo.RecordObject(world.Edits, "Фактура модели");
                    edit ??= AddHouseEdit(house.Id);
                    edit.finishes = ReplaceFinish(edit.finishes, slot, f);
                    Save(cell);
                });
            else if (FinishPanel("house" + house.Id))
            {
                bool roof = GUILayout.Toolbar(finishSlot == "roof" ? 1 : 0, new[] { "Стены", "Крыша" }) == 1;
                FinishFields(roof ? "roof" : "wall", (roof ? edit?.roofFinish : edit?.wallFinish) ?? default, f =>
                {
                    Undo.RecordObject(world.Edits, "Фактура дома");
                    edit ??= AddHouseEdit(house.Id);
                    if (roof) edit.roofFinish = f;
                    else edit.wallFinish = f;
                    Save(cell);
                });
            }
            if (!house.Model && !model) BuildingOptions(house);
            if (blenderFiles.Any(file => file.id == house.Id && CanSync(file)))
                GUILayout.Label("Сохранение в Blender автоматически обновляет дом.", EditorStyles.wordWrappedMiniLabel);
        }

        [Serializable]
        private sealed class BlenderWatch
        {
            public string id;
            public Vector2Int cell;
            public CityOverrides edits;
            public GameObject model;
            public string propId,kind,variant;
            public long processed;
            [NonSerialized] public long pending;
        }

        [SerializeField] private List<BlenderWatch> blenderFiles = new();
        [NonSerialized] private bool exporting;
        private double nextBlenderCheck;

        private void OpenBlender(CityChunk.House house)
        {
            var target = cell;
            EditorApplication.delayCall += () => Handle(() =>
            {
                if (!world || EditorApplication.isPlayingOrWillChangePlaymode) return;
                var edit = world.Edits.buildings.Find(e => e.id == house.Id);
                float mapHeight = edit == null ? 0f : edit.model ? edit.modelHeight : edit.height;
                CityBlender.Open(house, mapHeight, edit);
                WatchBlender(house.Id, target);
                ShowNotification(new GUIContent("Сохрани дом в Blender для обновления карты."));
            });
        }

        private void WatchBlender(string id, Vector2Int target)
        {
            blenderFiles.RemoveAll(file => file.id == id);
            blenderFiles.Add(new BlenderWatch
            {
                id = id, cell = target, edits = world.Edits,
                model = world.Edits.buildings.Find(e => e.id == id)?.model,
                processed = CityBlender.SavedAt(id)
            });
        }

        private bool CanSync(BlenderWatch file)
        {
            if (!world || world.Edits != file.edits || !blenderFiles.Contains(file)) return false;
            if(!string.IsNullOrEmpty(file.propId))
            {
                var prop=world.Street.props.Find(p=>p.id==file.propId);
                return prop!=null && !prop.locked && CanPick(prop) && prop.kind==file.kind && (prop.variant??"")==(file.variant??"");
            }
            var edit = world.Edits.buildings.Find(e => e.id == file.id);
            if (edit == null) return !file.model && !file.id.StartsWith("manual-") && CityBlender.DraftMatches(file.id, null);
            return !edit.deleted && edit.model == file.model && CityBlender.DraftMatches(file.id, edit);
        }

        private void OnInspectorUpdate()
        {
            if (exporting || !world || propUndo>=0 || movingHouse || EditorApplication.isPlayingOrWillChangePlaymode ||
                EditorApplication.isCompiling || EditorApplication.isUpdating ||
                EditorApplication.timeSinceStartup < nextBlenderCheck) return;
            nextBlenderCheck = EditorApplication.timeSinceStartup + .5;
            foreach (var file in blenderFiles)
            {
                if (!CanSync(file)) continue;
                long stamp = CityBlender.SavedAt(file.id);
                if (stamp == 0 || stamp == file.processed) continue;
                // Wait for two matching timestamps so a save in progress is never imported.
                if (file.pending != stamp)
                {
                    file.pending = stamp;
                    continue;
                }
                SyncBlender(file, stamp);
                break;
            }
        }

        private async void SyncBlender(BlenderWatch file, long stamp)
        {
            exporting = true;
            string output = Path.Combine(Application.temporaryCachePath, $"House_{Guid.NewGuid():N}.fbx");
            try
            {
                await CityBlender.ExportAsync(file.id, output);
                if (!this || !CanSync(file) || CityBlender.SavedAt(file.id) != stamp ||
                    EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling ||
                    EditorApplication.isUpdating || movingHouse || propUndo>=0) return;
                if(!string.IsNullOrEmpty(file.propId))
                {
                    string variant=file.propId+"-"+Guid.NewGuid().ToString("N");
                    CityBlender.Import(file.id,stamp,output,variant);
                    if(!CanSync(file))return;
                    CityBlender.RememberDraft(file.propId,variant,file.id);
                    ApplyVariant(world.Street.props.Find(p=>p.id==file.propId),variant);
                    file.variant=variant;
                    file.processed=stamp;
                    ShowNotification(new GUIContent("Объект обновлён из Blender"));
                    return;
                }
                var prefab = CityBlender.Import(file.id, stamp, output);
                AttachModel(file.id, file.cell, prefab);
                file.processed = stamp;
                file.model = prefab;
                ShowNotification(new GUIContent($"Дом {file.id} обновлён из Blender."));
            }
            catch (Exception ex)
            {
                // Retry a failed export on the next save, without interrupting editing on every tick.
                file.processed = stamp;
                Debug.LogError($"Модель {file.id}: {ex.Message}");
                if (this) ShowNotification(new GUIContent("Ошибка импорта. Проверь Console и сохрани модель ещё раз."));
            }
            finally
            {
                exporting = false;
                File.Delete(output);
            }
        }

        private void ApplyBlender(string id, Vector2Int requestedCell)
        {
            EditorApplication.delayCall += () => Handle(() =>
            {
                if (!world || EditorApplication.isPlayingOrWillChangePlaymode) return;
                var edit = world.Edits.buildings.Find(e => e.id == id);
                if (!CityBlender.DraftMatches(id, edit))
                    throw new InvalidOperationException("Модель дома изменилась. Сначала снова открой дом в Blender.");
                AttachModel(id, requestedCell, CityBlender.Apply(id));
                WatchBlender(id, requestedCell);
            });
        }

        private void AttachModel(string id, Vector2Int requestedCell, GameObject prefab)
        {
            Undo.RecordObject(world.Edits, "Импорт Blender");
            var stored = world.Edits.buildings.Find(e => e.id == id) ?? AddHouseEdit(id);
            stored.model = prefab;
            stored.blenderModel = CityBlender.DraftMirrored(id);
            var target = stored.copy == null ? requestedCell : world.CellAt(stored.copy.pivot + stored.offset);
            Save(target);
            // Copies can reference the same FBX in other loaded chunks.
            foreach (var other in world.Edits.buildings.Where(e => e.copy != null && e.model == prefab)
                         .Select(e => world.CellAt(e.copy.pivot + e.offset)).Distinct())
                if (other != target) world.Rebuild(other);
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
                EditorGUILayout.HelpBox("Нажми на полотно. Повторный клик перебирает дороги на перекрёстке.", MessageType.Info);
                return;
            }
            if (GUILayout.Button("Проложить трамвайные пути"))
            {
                SwitchCityMode(Mode.Tram);
                railTool = 2;
                Repaint();
                GUIUtility.ExitGUI();
                return;
            }
            using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
            {
                GUILayout.Label($"{(road.Kind == 0 ? "Дорожка" : "Дорога")}  ·  {road.Id}", EditorStyles.boldLabel);
                using (new EditorGUILayout.HorizontalScope())
                {
                    GUILayout.Label(node < 0 ? $"Точек  {road.Points.Length}" : $"Точка  {node + 1} / {road.Points.Length}");
                    using (new EditorGUI.DisabledScope(node <= 0 || node >= road.Points.Length - 1 || roadDrag != null))
                        if (GUILayout.Button("Удалить точку"))
                        {
                            ChangeRoad(road, road.Width, road.Points.Where((_, i) => i != node).ToArray());
                            node = -1;
                            GUIUtility.ExitGUI();
                        }
                }
            }
            using (new EditorGUI.DisabledScope(roadDrag != null))
            using (new EditorGUILayout.VerticalScope(EditorStyles.helpBox))
            {
                GUILayout.Label("Полотно", EditorStyles.boldLabel);
                EditorGUI.BeginChangeCheck();
                float width = RoadNumber("Ширина, м", road.Width, road.Profile?.MinimumWidth ?? .7f, 32);
                var profile = road.Profile;
                if (road.Kind != 0)
                {
                    var defaults = new CityOverrides.RoadProfile();
                    if (road.Kind == 1) { defaults.left = defaults.right = 0; defaults.lanes = 1; }
                    var curbSelection=CurbSelection(road,node);
                    profile = RoadSettings(profile ?? defaults, ref roadExtras, editing: true,
                        curbLength:curbSelection.length,curbFrom:curbSelection.from,curbTo:curbSelection.to);
                }
                if (EditorGUI.EndChangeCheck()) ChangeRoad(road, width, road.Points, profile);
                if (road.Kind != 0)
                {
                    showLanes = EditorGUILayout.Toggle("Направления полос", showLanes);
                    if (GUI.changed) SceneView.RepaintAll();
                }
            }
            if (FinishPanel("road" + cell + road.Id))
            {
                var edit = world.Edits.roads.Find(r => r.id == road.Id && r.cell == cell);
                bool walk = road.Kind == 0 || GUILayout.Toolbar(finishSlot == "walk" ? 1 : 0, new[] { "Полотно", "Тротуар" }) == 1;
                FinishFields(walk ? "walk" : "road", (walk ? edit?.walk : edit?.pavement) ?? default, f =>
                {
                    Undo.RecordObject(world.Edits, "Фактура дороги");
                    if (edit == null)
                    {
                        edit = new CityOverrides.Road { id = road.Id, cell = cell };
                        world.Edits.roads.Add(edit);
                    }
                    if (walk) edit.walk = f;
                    else edit.pavement = f;
                    Save(cell);
                });
            }
        }

        private void ChangeRoad(CityChunk.Road road, float width, Vector3[] points, CityOverrides.RoadProfile profile = null)
        {
            Undo.RecordObject(world.Edits, "Правка дороги");
            var edit = world.Edits.roads.Find(r => r.id == road.Id && r.cell == cell);
            if (edit == null)
            {
                edit = new CityOverrides.Road { id = road.Id, cell = cell };
                world.Edits.roads.Add(edit);
            }
            edit.profile = profile ?? road.Profile;
            edit.points = points;
            edit.flatCoordinates = true;
            edit.width = width;
            Save(cell);
            foreach (var owner in CityChunk.RoadDetailOwners(cell, road, points, width, world.Edits))
                if (owner != cell) world.Rebuild(owner);
        }

        private void Save(Vector2Int changed, Vector2Int? destination = null)
        {
            EditorUtility.SetDirty(world.Edits);
            AssetDatabase.SaveAssetIfDirty(world.Edits);
            world.Rebuild(changed);
            if (destination.HasValue && destination.Value != changed) world.Rebuild(destination.Value);
            SceneView.RepaintAll();
            Repaint();
        }

        private Collider selectedSurface;
        private CityChunk.Road surfaceRoad;
        private Vector3[] surfaceOutline;

        private void NavigateSelection(Event input)
        {
            if (input.type == EventType.Repaint && selectedSurface && !Selection.activeObject)
            {
                using var scope = new Handles.DrawingScope(new Color(1f, .5f, .06f), selectedSurface.transform.localToWorldMatrix);
                var depth = Handles.zTest;
                try
                {
                    Handles.zTest = UnityEngine.Rendering.CompareFunction.LessEqual;
                    Handles.DrawAAPolyLine(4f, surfaceOutline);
                }
                finally { Handles.zTest = depth; }
            }
            if (input.type == EventType.KeyDown && input.keyCode == KeyCode.Escape && selectedSurface)
            {
                selectedSurface = null;
                input.Use();
                SceneView.RepaintAll();
                Repaint();
                return;
            }
            if (input.type != EventType.MouseDown || input.alt || input.button != 0 || GUIUtility.hotControl != 0) return;
            selectedSurface = null;
            Repaint();
            SceneView.RepaintAll();
            var picked = HandleUtility.PickGameObject(input.mousePosition, false);
            if (!picked || !picked.GetComponentInParent<CityChunk>()) return;
            var ray = HandleUtility.GUIPointToWorldRay(input.mousePosition);
            RaycastHit hit;
            if (picked.TryGetComponent<MeshCollider>(out var mesh))
            {
                if (!mesh.Raycast(ray, out hit, 5500)) return;
            }
            else if (picked.name != "Разметка" || !Physics.Raycast(ray, out hit, 5500)) return;
            var chunk = hit.collider.GetComponentInParent<CityChunk>();
            if (!chunk || !chunk.TryRoadFace(hit, out surfaceRoad, out var corners)) return;

            // Let Unity keep normal selection for props, houses and scene handles.
            Selection.activeObject = null;
            selectedSurface = hit.collider;
            surfaceOutline = new Vector3[corners.Length + 1];
            for (int i = 0; i <= corners.Length; i++)
                surfaceOutline[i] = corners[i % corners.Length] + Vector3.up * .01f;
            input.Use();
        }

        private void SceneGui(SceneView view)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || !view.camera) return;
            if(!world)world=FindFirstObjectByType<CityWorld>();
            if(!world)return;
            Event input = Event.current;
            if (input.rawType == EventType.MouseUp) FinishHouseMove();
            if (input.rawType == EventType.MouseDown || input.rawType == EventType.MouseUp) scaleGizmo = Vector3.one;
            if (input.type == EventType.Repaint)
            {
                ReadRails();
                trackPreview?.Draw(view.camera);
                world.DiscardStaleGroundClearanceEditorChunks();
                int previous = world.LoadedCount;
                world.ShowArea(view.camera.transform.position, 2, 3);
                if (world.LoadingArea || world.LoadedCount != previous) view.Repaint();
            }
            if (mode == Mode.FloorClone && input.rawType == EventType.MouseUp) EndFloorStroke();
            if (input.rawType == EventType.MouseUp && propUndo >= 0) FinishProps();
            if (input.type==EventType.Repaint)ApplyLayers();
            if(CityGroundClearWindow.CapturesScene)return;
            if(mode==Mode.EnvironmentView){AtmosphereScene(view);return;}
            if(mode==Mode.Inspect){InspectionScene();return;}
            if (mode == Mode.Navigate) { NavigateSelection(input); return; }
            if (input.alt && mode!=Mode.Objects && roadDrag == null && sketchControl == 0 && !railDragOwner && yardMoveOriginal==null) return;

            var ray = HandleUtility.GUIPointToWorldRay(input.mousePosition);
            if (mode == Mode.Tram)
            {
                try { TracksScene(view, ray); }
                finally { EndRailGesture(view, input); }
                return;
            }
            if (mode == Mode.Yard) { YardScene(view, ray); return; }
            if (mode == Mode.FloorClone) { FloorScene(view, ray); return; }
            if(mode==Mode.PaintArt){ArtScene(view,ray);return;}
            if (mode is Mode.Objects or Mode.Plants) { PropsScene(view, ray); return; }
            if (mode == Mode.NewHouse) { HouseSketch(view, ray); return; }
            if (mode == Mode.AddRoad) { RoadSketch(view, ray); return; }
            if (mode == Mode.House && cursorView == view && sceneCursor.HasValue &&
                input.rawType is EventType.MouseMove or EventType.MouseDown or EventType.MouseDrag or EventType.MouseUp or EventType.Repaint)
                cursorGround = GroundUnder(HandleUtility.GUIPointToWorldRay(sceneCursor.Value));
            if (mode == Mode.House && placingHouse != null && input.type == EventType.MouseDown &&
                input.button == 0 && GUIUtility.hotControl == 0)
            {
                var position = GroundUnder(ray);
                if (position.HasValue && PlaceHouse(position.Value, placingHouse)) view.RemoveNotification();
                else if (placingHouse != null) view.ShowNotification(new GUIContent("Выбери место на видимом участке карты."));
                input.Use();
                return;
            }
            if (mode == Mode.Road) { RoadScene(view, ray); return; }
            bool haveHit = Physics.Raycast(ray, out var hit, 5500);
            var chunk = haveHit ? hit.collider.GetComponentInParent<CityChunk>() : null;
            if (mode == Mode.House) HouseHandles(view.camera);
            if (input.type == EventType.Layout) HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));

            if (input.type == EventType.Repaint && chunk)
            {
                Handles.color = new Color(.8f, .92f, .35f);
                if (mode == Mode.Brush) Handles.DrawWireDisc(hit.point + Vector3.up * .25f, Vector3.up, radius);
                if (mode == Mode.Rectangle && firstCorner.HasValue) DrawRectangle(firstCorner.Value, hit.point);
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

        private void SceneClipboard(SceneView view)
        {
            if (mode == Mode.Objects && world && !EditorApplication.isPlayingOrWillChangePlaymode)
            {
                if(DropModel(Event.current))return;
                PropCommands();
            }
            if (mode != Mode.House || !world || !view.camera || EditorApplication.isPlayingOrWillChangePlaymode)
                return;
            Event input = Event.current;
            if (HandleHouseMenu(view, input)) return;
            if (input.rawType is EventType.MouseMove or EventType.MouseDown or EventType.MouseDrag or EventType.MouseUp)
            {
                cursorView = view;
                sceneCursor = input.mousePosition;
            }
            if (input.rawType == EventType.MouseLeaveWindow && cursorView == view)
            {
                sceneCursor = null;
                cursorGround = null;
            }
            if (input.type == EventType.KeyDown && input.keyCode == KeyCode.Escape && placingHouse != null)
            {
                placingHouse = null;
                view.RemoveNotification();
                input.Use();
                return;
            }
            if (GUIUtility.hotControl != 0 || EditorGUIUtility.editingTextField || input.alt) return;
            bool commandEvent = input.type is EventType.ValidateCommand or EventType.ExecuteCommand;
            bool shortcut = input.type == EventType.KeyDown && !input.shift &&
                (Application.platform == RuntimePlatform.OSXEditor ? input.command && !input.control : input.control && !input.command);
            bool copy = (commandEvent && input.commandName == "Copy") || (shortcut && input.keyCode == KeyCode.C);
            bool paste = (commandEvent && input.commandName == "Paste") || (shortcut && input.keyCode == KeyCode.V);
            var house = copy ? world.LoadedChunk(cell)?.Houses.Find(h => h.Id == houseId) : null;
            if (house == null && (!paste || copiedHouse == null)) return;

            if (input.type != EventType.ValidateCommand)
            {
                if (house != null) CopyHouse(house, view);
                else if ((cursorView != view || !cursorGround.HasValue || !PasteHouse(cursorGround.Value)) && copiedHouse != null)
                    BeginHousePlacement(view, copiedHouse);
            }
            input.Use();
        }

        private bool HandleHouseMenu(SceneView view, Event input)
        {
            if (input.rawType == EventType.MouseDown)
            {
                rightClickView = input.button == 1 && input.modifiers == EventModifiers.None ? view : null;
                rightClickStart = input.mousePosition;
            }
            if (rightClickView != view) return false;
            if (input.rawType is EventType.MouseLeaveWindow or EventType.KeyDown or EventType.ScrollWheel ||
                (input.rawType == EventType.MouseDrag && (input.mousePosition - rightClickStart).sqrMagnitude > 9))
                rightClickView = null;
            if (input.rawType != EventType.MouseUp || input.button != 1) return false;
            rightClickView = null;
            if (GUIUtility.hotControl != 0 || (input.mousePosition - rightClickStart).sqrMagnitude > 9) return false;

            var ray = HandleUtility.GUIPointToWorldRay(input.mousePosition);
            if (!Physics.Raycast(ray, out var hit, 5500)) return false;
            var chunk = hit.collider.GetComponentInParent<CityChunk>();
            if (!chunk || chunk.GetComponentInParent<CityWorld>() != world) return false;
            PickHouse(chunk, hit);
            var house = chunk.Houses.Find(h => h.Id == houseId);
            var position = GroundUnder(ray);
            if (house == null && copiedHouse == null) return false;
            placingHouse = null;
            var menu = HouseMenu(view, house, chunk.Cell, position);
            input.Use();
            menu.ShowAsContext();
            Repaint();
            view.Repaint();
            return true;
        }

        private GenericMenu HouseMenu(SceneView view, CityChunk.House house, Vector2Int target, Vector3? position)
        {
            var menu = new GenericMenu();
            if (house != null)
                menu.AddItem(new GUIContent("Копировать"), false, () => CopyHouse(house, view));
            var paste = new GUIContent("Вставить здесь");
            if (copiedHouse != null && position.HasValue && world.LoadedChunk(world.CellAt(position.Value)))
                menu.AddItem(paste, false, () => PasteHouse(position.Value));
            else menu.AddDisabledItem(paste);
            if (house == null) return menu;

            menu.AddItem(new GUIContent("Дублировать"), false, () => BeginHousePlacement(view, SnapshotHouse(house)));
            menu.AddItem(new GUIContent("Изменить высоту…"), false, () =>
            {
                focusHeight = true;
                scroll = Vector2.zero;
                Focus();
                Repaint();
            });
            menu.AddItem(new GUIContent("Повернуть вправо на 90°"), false, () => RotateHouse(house.Id, target, 90));
            menu.AddItem(new GUIContent("Повернуть влево на 90°"), false, () => RotateHouse(house.Id, target, -90));
            menu.AddSeparator("");
            menu.AddItem(new GUIContent("Открыть в Blender"), false, () => OpenBlender(house));
            menu.AddItem(new GUIContent("Применить из Blender"), false, () => ApplyBlender(house.Id, target));
            menu.AddSeparator("");
            menu.AddItem(new GUIContent("Удалить"), false, () => DeleteHouse(house.Id, target));
            return menu;
        }

        private void RotateHouse(string id, Vector2Int target, float degrees)
        {
            Undo.RecordObject(world.Edits, "Поворот дома");
            var edit = world.Edits.buildings.Find(e => e.id == id) ?? AddHouseEdit(id);
            edit.rotationY = Mathf.Repeat(edit.rotationY + degrees, 360);
            Save(target);
        }

        private void DeleteHouse(string id, Vector2Int target)
        {
            Undo.RecordObject(world.Edits, "Удаление дома");
            var edit = world.Edits.buildings.Find(e => e.id == id) ?? AddHouseEdit(id);
            if (edit.copy != null) world.Edits.buildings.Remove(edit);
            else edit.deleted = true;
            if (houseId == id) houseId = null;
            Save(target);
        }

        private void BeginHousePlacement(SceneView view, CityOverrides.Building source)
        {
            placingHouse = source;
            if (!view) return;
            view.Focus();
            view.ShowNotification(new GUIContent("Щёлкни на карте, чтобы поставить копию. Esc — отмена."));
        }

        private CityOverrides.Building SnapshotHouse(CityChunk.House house)
        {
            var edit = world.Edits.buildings.Find(e => e.id == house.Id);
            return new CityOverrides.Building
            {
                model = edit?.model,
                blenderModel = house.Model && house.Model.localScale.x < 0,
                floors = edit?.floors ?? 0,
                windows = edit?.windows ?? false,
                balconies = edit?.balconies ?? false,
                entrances = edit?.entrances ?? false,
                pitched = edit?.pitched ?? false,
                facade = edit?.facade ?? 0,
                wallColors = edit?.wallColors?.ToArray(),
                finishes = edit?.finishes?.ToArray(),
                wallFinish = edit?.wallFinish ?? default,
                roofFinish = edit?.roofFinish ?? default,
                height = house.Model ? edit.height : house.Height,
                modelHeight = edit?.modelHeight ?? 0,
                modelScale = ModelScale(edit),
                rotationY = edit?.rotationY ?? 0,
                offset = Vector3.up * (edit?.offset.y ?? 0),
                copy = new CityOverrides.HouseFootprint
                {
                    rings = house.Rings.Select(ring => new CityOverrides.HouseRing { vertices = (Vector2[])ring.Clone() }).ToArray(),
                    roof = (Vector2[])house.Roof.Clone()
                }
            };
        }

        private void CopyHouse(CityChunk.House house, EditorWindow notification)
        {
            copiedHouse = SnapshotHouse(house);
            placingHouse = null;
            notification.ShowNotification(new GUIContent("Дом скопирован."));
            Repaint();
        }

        private Vector3? GroundUnder(Ray ray)
        {
            var ground = new Plane(world.transform.up,
                world.transform.TransformPoint(Vector3.up * CityChunk.GroundHeight));
            return ground.Raycast(ray, out float distance)
                ? world.transform.InverseTransformPoint(ray.GetPoint(distance))
                : null;
        }

        private bool PasteHouse(Vector3 position) => PlaceHouse(position, copiedHouse);

        private bool PlaceHouse(Vector3 position, CityOverrides.Building source)
        {
            if (source?.copy?.rings is not { Length: > 0 } || source.copy.roof is not { Length: > 0 })
            {
                placingHouse = null;
                if (copiedHouse == source) copiedHouse = null;
                ShowNotification(new GUIContent("Выбери дом и скопируй его заново."));
                return false;
            }
            var destination = world.CellAt(position);
            if (!world.LoadedChunk(destination)) return false;
            Undo.RecordObject(world.Edits, "Вставка дома");
            houseId = "manual-" + Guid.NewGuid().ToString("N");
            cell = destination;
            world.Edits.buildings.Add(new CityOverrides.Building
            {
                id = houseId,
                model = source.model,
                blenderModel = source.blenderModel,
                floors = source.floors,
                windows = source.windows,
                balconies = source.balconies,
                entrances = source.entrances,
                pitched = source.pitched,
                facade = source.facade,
                wallColors = source.wallColors?.ToArray(),
                finishes = source.finishes?.ToArray(),
                wallFinish = source.wallFinish,
                roofFinish = source.roofFinish,
                height = source.height,
                modelHeight = source.modelHeight,
                modelScale = ModelScale(source),
                rotationY = source.rotationY,
                offset = source.offset,
                copy = new CityOverrides.HouseFootprint
                {
                    pivot = position,
                    rings = source.copy.rings,
                    roof = source.copy.roof
                }
            });
            placingHouse = null;
            Save(cell);
            return true;
        }

        private bool TryHouseCell(CityOverrides.Building edit, Vector3 offset, out Vector2Int destination)
        {
            destination = edit?.copy == null ? cell : world.CellAt(edit.copy.pivot + offset);
            if (destination == cell || world.HasCell(destination)) return true;
            ShowNotification(new GUIContent("Копия дома должна оставаться на карте."));
            return false;
        }

        private void PickHouse(CityChunk chunk, RaycastHit hit)
        {
            cell = chunk.Cell;
            corner = -1;
            outlineMode = false;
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
                if (p.y < -.02f || p.y > house.Height + (edit?.pitched == true ? 2.52f : .02f)) continue;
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

        private void HouseHandles(Camera camera)
        {
            var chunk = world.LoadedChunk(cell);
            var house = chunk?.Houses.Find(h => h.Id == houseId);
            if (house == null) return;
            var edit = world.Edits.buildings.Find(e => e.id == house.Id);
            var origin = chunk.transform.position + house.Pivot + (edit?.offset ?? Vector3.zero);
            var spin = Quaternion.Euler(0, edit?.rotationY ?? 0, 0);
            if (outlineMode && !house.Model && house.Rings.Count == 1)
            {
                OutlineHandles(house, edit, origin, spin);
                return;
            }
            var handle = origin + Vector3.up * (house.Height * .5f);
            if (house.Model)
            {
                var renderers = house.Model.GetComponentsInChildren<Renderer>();
                if (renderers.Length > 0)
                {
                    if (Event.current.type == EventType.Repaint)
                        Handles.DrawOutline(renderers, Color.yellow, 0f);
                    if (dragHandleOffset.HasValue)
                        handle = origin + dragHandleOffset.Value;
                    else
                    {
                        var bounds = renderers[0].bounds;
                        foreach (var renderer in renderers) bounds.Encapsulate(renderer.bounds);
                        handle = bounds.center;
                    }
                }
            }
            else if (Event.current.type == EventType.Repaint)
                DrawHouseContour(house, origin, spin, camera);

            if (sizeHouse)
            {
                var ratio = DragSize(origin, spin);
                if (ratio == Vector3.one) return;
                BeginHouseDrag("Размер дома");
                edit ??= AddHouseEdit(house.Id);
                ResizeHouse(house, edit, ratio);
                EditorUtility.SetDirty(world.Edits);
                if (house.Model)
                    ApplyModelSize(house, ratio);
                else
                {
                    // More drag events can arrive before the queued mesh rebuild.
                    house.Height *= ratio.y;
                    if (edit.outline is { Length: > 0 })
                    {
                        house.Rings.Clear();
                        foreach (var ring in edit.outline) house.Rings.Add(ring.vertices);
                        house.Roof = edit.roof;
                    }
                    QueueHouseRebuild(cell);
                }
                Repaint();
                SceneView.RepaintAll();
                return;
            }

            EditorGUI.BeginChangeCheck();
            var moved = Handles.PositionHandle(handle, Quaternion.identity);
            if (EditorGUI.EndChangeCheck())
            {
                // Renderer bounds may lag behind the pointer until the next repaint.
                MoveHouse(house, edit, (edit?.offset ?? Vector3.zero) + (moved - handle));
                if (movingHouse && house.Model) dragHandleOffset ??= handle - origin;
            }

            // The renderer bounds can shift sideways as an asymmetric building rotates.
            var pivot = new Vector3(origin.x, handle.y, origin.z);
            float radius = HandleUtility.GetHandleSize(pivot) * 1.35f;
            using (new Handles.DrawingScope(Handles.yAxisColor))
            {
                EditorGUI.BeginChangeCheck();
                var rotated = Handles.Disc(spin, pivot, Vector3.up, radius, false, 0f);
                if (!EditorGUI.EndChangeCheck()) return;

                BeginHouseDrag("Поворот дома");
                edit ??= AddHouseEdit(house.Id);
                edit.rotationY += Mathf.DeltaAngle(edit.rotationY, rotated.eulerAngles.y);
                if (house.Model)
                    house.Model.localRotation = Quaternion.Euler(0, edit.rotationY, 0);
                else
                    QueueHouseRebuild(cell);
                EditorUtility.SetDirty(world.Edits);
                Repaint();
                SceneView.RepaintAll();
            }
        }

        private void BeginHouseDrag(string action)
        {
            if (!movingHouse)
            {
                Undo.IncrementCurrentGroup();
                moveUndoGroup = Undo.GetCurrentGroup();
                Undo.SetCurrentGroupName(action);
                movingHouse = true;
            }
            Undo.RecordObject(world.Edits, action);
        }

        private void MoveHouse(CityChunk.House house, CityOverrides.Building edit, Vector3 offset)
        {
            if (!TryHouseCell(edit, offset, out var destination)) return;
            BeginHouseDrag("Перемещение дома");
            edit ??= AddHouseEdit(house.Id);
            if (house.Model)
                house.Model.localPosition += offset - edit.offset;
            edit.offset = offset;
            EditorUtility.SetDirty(world.Edits);
            if (!house.Model || destination != cell) QueueHouseRebuild(cell);
            if (destination != cell) QueueHouseRebuild(destination);
            cell = destination;
            Repaint();
            SceneView.RepaintAll();
        }

        private void QueueHouseRebuild(Vector2Int target)
        {
            if (pendingHouseRebuilds.Count == 0) EditorApplication.delayCall += FlushHouseRebuilds;
            pendingHouseRebuilds.Add(target);
        }

        private void FlushHouseRebuilds()
        {
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode)
                foreach (var changed in pendingHouseRebuilds) world.Rebuild(changed);
            pendingHouseRebuilds.Clear();
            SceneView.RepaintAll();
        }

        private void FinishHouseMove()
        {
            if (!movingHouse) return;
            movingHouse = false;
            dragHandleOffset = null;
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

        private void Paint(Vector3 p, Vector2 size, bool round)
        {
            // The first corner may be many cells behind the Scene camera by the second click.
            // Persist every intersecting map cell, including those outside the streaming radius.
            const int cellSize = 1024;
            var center = world.transform.InverseTransformPoint(p);
            var half = new Vector3(size.x, 0, size.y) * .5f;
            var min = world.CellAt(center - half);
            var max = world.CellAt(center + half);
            var affected = new List<Vector2Int>();
            for (int z = min.y; z <= max.y; z++)
            for (int x = min.x; x <= max.x; x++)
            {
                var tile = new Vector2Int(x, z);
                if (world.HasCell(tile)) affected.Add(tile);
            }
            if (affected.Count == 0) return;
            Undo.RecordObject(world.Edits, "Покрытие участка");
            foreach (var tile in affected)
            {
                var local = center - new Vector3(tile.x * cellSize, 0, tile.y * cellSize);
                world.Edits.surfaces.Add(new CityOverrides.Surface
                {
                    cell = tile, center = new Vector2(local.x, local.z), size = size, round = round, material = material, finish = brushFinish
                });
            }
            EditorUtility.SetDirty(world.Edits);
            AssetDatabase.SaveAssetIfDirty(world.Edits);
            foreach (var tile in affected) world.Rebuild(tile);
        }

        private static void DrawRectangle(Vector3 a, Vector3 b)
        {
            var c = new Vector3(b.x, a.y, a.z);
            var d = new Vector3(a.x, b.y, b.z);
            Handles.DrawAAPolyLine(3, a, c, b, d, a);
        }
    }
}

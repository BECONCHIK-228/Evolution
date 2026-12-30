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
        private static readonly (string kind, string title, int category)[] Defaults =
        {
            ("YardBalance","Балансир",1),("YardSteps","Бревно и ступени",1),("YardBars","Рукоход",1),
            ("Bench","Скамейка",1), ("Bin","Урна",1), ("Swing","Качели",1),
            ("Lamp","Фонарь",2), ("Fence","Ограда",2), ("Stop","Остановка",2),
            ("Sign","Знак",2), ("Signal","Светофор",2), ("Birch","Берёза",3),
            ("Oak","Дуб",3), ("Pine","Сосна",3), ("Spruce","Ель",3),
            ("Bush","Куст",3), ("Grass","Трава",3),
            ("Linden","Липа",3),("Poplar","Тополь",3),("Rowan","Рябина",3),
            ("Willow","Ива",3),("Lilac","Сирень",3),("Hedge","Изгородь",3),
            ("Meadow","Разнотравье",3),("Daisy","Ромашки",3),("Fireweed","Иван-чай",3),
            ("FieldFescue","Овсяница",3),("FieldTimothy","Тимофеевка",3),("FieldReed","Вейник",3),
            ("LawnBlue","Газон · мятлик",3),("LawnFine","Газон · тонкий",3),("LawnFresh","Газон · сочный",3),
            ("PineForest","Сосна · лесная",3),("PineWide","Сосна · раскидистая",3),("PineOld","Сосна · старая",3),
            ("Pole","Опора",2),("Bollard","Столбик",2),("Cone","Конус",2),("Hydrant","Гидрант",2),
            ("Manhole","Люк",2),("Board","Вывеска",2),("Barrier","Блок",2),
            ("Garage","Гараж",1),("Kiosk","Киоск",1),("Box","Ящик",1),("Container","Контейнер",1),
            ("Substation","Подстанция",1),("Planter","Клумба",1),
            ("Sedan","Седан",4),("Taxi","Такси",4),("Hatch","Хэтчбек",4),
            ("Cable","Провод",2),("Stripe","Разметка",2),("Paving","Плитка",2),("Pipe","Труба",2),
            ("Dirt","Грунт",2),("Sand","Песок",2),("Rock","Камень",1),("AC","Кондиционер",5),
            ("Balcony","Балкон",5),("Canopy","Козырёк",5),("Poster","Объявление",5),
            ("Slide","Горка",1),("Sandbox","Песочница",1),("Gym","Турник",1),
            ("TimberFence","Штакетник",1),("Ladder","Лестница",5),("Antenna","Антенна",5),
            ("Meter","Паркомат",2),("Notice","Стенд",1),("Gate","Ворота",1)
        };
        private static readonly CityRoadKit.Kind[] RoadKinds = (CityRoadKit.Kind[])Enum.GetValues(typeof(CityRoadKit.Kind));
        private static readonly string[] RoadSections = RoadKinds.Select(CityRoadLibrary.Section).Distinct().Prepend("Все дорожные элементы").ToArray();
        private const int RoadCategory = 6;
        private static int ApprovedCategory=>RoadCategory+RoadSections.Length;
        private static int LegacyCategory=>ApprovedCategory+1;
        private string[] Categories => new[] { "Все", "Двор", "Улица", "Зелень", "Машины", "Фасады" }.Concat(RoadSections).Concat(new[]{ CityApprovedPool.Section, CityApprovedPool.LegacySection }).Concat(world.Street.library.Where(x => x.model).Select(x => x.category)).Distinct().ToArray();
        private IEnumerable<(string kind, string title, int category)> Catalog
        {
            get
            {
                var names = Categories;
                return CityApprovedPool.Entries.Select(e=>(e.Kind,e.Title,e.Plant?3:ApprovedCategory))
                    .Concat(Defaults.Select(d=>CityChunk.Vegetation(d.kind)?(d.kind,"Архив · "+d.title,LegacyCategory):d))
                    .Concat(RoadKinds.Select(k => (CityRoadKit.PropPrefix + k, CityRoadKit.Label(k),
                    Array.IndexOf(names, CityRoadLibrary.Section(k))))).Concat(world.Street.library.Where(x => x.model).Select(x => (x.kind, x.title, Array.IndexOf(names, x.category))));
            }
        }
        private static readonly (string path, string[] kinds)[] PlantBrushes =
        {
            ("4K · Сосны/Смесь", new[] { "Park4K_PineYoung","Park4K_PineTall","Park4K_PineSlim","Park4K_PineBroad","Park4K_PineSmall" }),
            ("4K · Сосны/4 м", new[] { "Park4K_PineYoung" }),
            ("4K · Сосны/6 м", new[] { "Park4K_PineTall" }),
            ("4K · Лиственные/Смесь", new[] { "Park4K_Leafy","Park4K_LeafyWide","Park4K_LeafySmall","Park4K_LeafyHigh","Park4K_LeafyRound" }),
            ("4K · Лиственные/4,5 м", new[] { "Park4K_Leafy" }),
            ("4K · Лиственные/5 м", new[] { "Park4K_LeafyWide" }),
            ("4K · Кусты/Смесь", new[] { "Park4K_Shrub","Park4K_Hedge","Park4K_ShrubWide","Park4K_ShrubTall","Park4K_ShrubLow" }),
            ("4K · Кусты/Куст", new[] { "Park4K_Shrub" }),
            ("4K · Кусты/Изгородь", new[] { "Park4K_Hedge" }),
            ("4K · Кусты/Бордовая изгородь", new[] { "Park4K_HedgeBurgundy" }),
            ("Сосна/Смесь сосен", new[] { "PineForest", "PineWide", "PineOld" }),
            ("Сосна/Сосна лесная", new[] { "PineForest" }),
            ("Сосна/Сосна раскидистая", new[] { "PineWide" }),
            ("Сосна/Сосна старая", new[] { "PineOld" }),
            ("Поле/Смесь полевых трав", new[] { "FieldFescue", "FieldTimothy", "FieldReed" }),
            ("Поле/Овсяница", new[] { "FieldFescue" }),
            ("Поле/Тимофеевка", new[] { "FieldTimothy" }),
            ("Поле/Вейник", new[] { "FieldReed" }),
            ("Газон/Смесь газонных трав", new[] { "LawnBlue", "LawnFine", "LawnFresh" }),
            ("Газон/Газон мятлик", new[] { "LawnBlue" }),
            ("Газон/Газон тонкий", new[] { "LawnFine" }),
            ("Газон/Газон сочный", new[] { "LawnFresh" }),
            ("Лиственные/Смесь лиственных", new[] { "Birch", "Oak", "Linden", "Poplar", "Rowan", "Willow" }),
            ("Лиственные/Берёза", new[] { "Birch" }),
            ("Лиственные/Дуб", new[] { "Oak" }),
            ("Лиственные/Липа", new[] { "Linden" }),
            ("Лиственные/Тополь", new[] { "Poplar" }),
            ("Лиственные/Рябина", new[] { "Rowan" }),
            ("Лиственные/Ива", new[] { "Willow" }),
            ("Хвойные/Смесь хвойных", new[] { "Pine", "Spruce" }),
            ("Хвойные/Сосна обыкновенная", new[] { "Pine" }),
            ("Хвойные/Ель", new[] { "Spruce" }),
            ("Кустарники/Смесь кустарников", new[] { "Bush", "Lilac", "Hedge" }),
            ("Кустарники/Куст", new[] { "Bush" }),
            ("Кустарники/Сирень", new[] { "Lilac" }),
            ("Кустарники/Изгородь", new[] { "Hedge" }),
            ("Травы/Смесь трав", new[] { "Grass", "Meadow" }),
            ("Травы/Трава", new[] { "Grass" }),
            ("Травы/Разнотравье", new[] { "Meadow" }),
            ("Цветы/Смесь цветов", new[] { "Daisy", "Fireweed" }),
            ("Цветы/Ромашки", new[] { "Daisy" }),
            ("Цветы/Иван-чай", new[] { "Fireweed" }),
            ("Наборы/Двор", new[] { "Birch", "Bush", "Grass" }),
            ("Наборы/Лес", new[] { "Pine", "Spruce", "Bush" }),
            ("Наборы/Парк", new[] { "Oak", "Birch", "Bush" }),
            ("Наборы/Пустырь", new[] { "Grass", "Grass", "Bush" }),
            ("Наборы/Обочина", new[] { "Grass", "Bush" }),
        };
        private static readonly string[] PlantNames = PlantBrushes.Select(x => x.path).ToArray();
        private readonly HashSet<string> selectedProps = new();
        private readonly List<Prop> propClipboard = new();
        private readonly HashSet<Vector2Int> dirtyCells = new();
        private readonly System.Random random = new();
        private string query = "";
        [NonSerialized] private string propKind;
        private int category, propTool;
        private int plant = Array.IndexOf(PlantNames, "4K · Сосны/Смесь");
        private bool erasePlants, snapProps, snapNeighbors, randomKind, lineProps, propPaste;
        private float spacing = 2, vegetationRadius = 9, density = .05f;
        private Vector3? lineStart, lastPlant;
        private int propUndo = -1;
        private float groupScale = 1, groupYaw;
        private string templateName = "Двор";
        private const string TemplateKey = "Panos.Kemerovo.Templates.";

        [Serializable]
        private class Layout
        {
            public string name; public List<Prop> items;
        }
        [Serializable]
        private class Layouts
        {
            public List<Layout> list = new();
        }
        private Layouts templates;
        private int templateIndex;

        private List<Prop> SelectionProps() => selectedProps.Count == 0 ? new List<Prop>() : world.Street.props.Where(p => selectedProps.Contains(p.id) && CanPick(p)).ToList();

        private string PlacedId(Transform target)
        {
            if (!target || !world || !target.IsChildOf(world.transform)) return null;
            var chunk = target.GetComponentInParent<CityChunk>();
            return chunk ? chunk.Props.FirstOrDefault(pair => pair.Value && target.IsChildOf(pair.Value)).Key : null;
        }

        private void SelectPlaced(string id, bool toggle)
        {
            if (id == null) return;
            var obj = world.Street.props.Find(p => p.id == id);
            if (obj == null || !CanPick(obj)) return;
            bool remove = toggle && selectedProps.Contains(id);
            foreach (var p in world.Street.props)
            {
                if (p.id != id && (string.IsNullOrEmpty(obj.group) || obj.group != p.group)) continue;
                if (remove) selectedProps.Remove(p.id);
                else selectedProps.Add(p.id);
            }
            scroll = Vector2.zero;
        }

        private void AdoptUnitySelection()
        {
            if (mode != Mode.Objects || !world || EditorApplication.isPlayingOrWillChangePlaymode) return;
            var objects = Selection.objects.OfType<GameObject>().ToArray();
            if (objects.Length == 0) return;
            var ids = objects.Select(o => PlacedId(o.transform)).ToArray();
            if (ids.Any(id => id == null)) return;
            ResetPropTool();
            selectedFixture = null;
            selectedProps.Clear();
            foreach (var id in ids) SelectPlaced(id, false);
            // The city owns these temporary transforms. Only its handles persist edits.
            // Unity can restore the old active object while dispatching selectionChanged.
            EditorApplication.update += ReleaseSelection;
            void ReleaseSelection()
            {
                EditorApplication.update -= ReleaseSelection;
                if (this && mode == Mode.Objects && Selection.objects.SequenceEqual(objects))
                    Selection.objects = Array.Empty<UnityEngine.Object>();
            }
            Repaint();
            SceneView.RepaintAll();
        }

        private void DrawTransformToolbar()
        {
            int active = tool == 0 && propKind == null && !propPaste ? propTool : -1;
            int next = GUILayout.Toolbar(active, new[] { "Сдвиг", "Поворот", "Размер" });
            if (next < 0 || next == active) return;
            ResetPropTool();
            propTool = next;
            scroll = Vector2.zero;
            AdoptUnitySelection();
            SceneView.RepaintAll();
        }

        private void DrawProps()
        {
            var selection = SelectionProps();
            if (selection.Count > 0 && propKind == null && !propPaste)
            {
                GUILayout.Label($"Выбрано   {selection.Count}", EditorStyles.boldLabel);
                bool locked = selection.Any(p => p.locked);
                if (propTool == 2 && tool == 0)
                {
                    if (locked) EditorGUILayout.HelpBox("Разблокируйте объект, чтобы изменить размер.", MessageType.Info);
                    else PropDimensions(selection);
                }
                using (new EditorGUILayout.HorizontalScope())
                {
                    if (GUILayout.Button("Копировать"))
                        CopyProps(selection);
                    if (GUILayout.Button(locked ? "Разблокировать" : "Закрепить"))
                        EditProps("Фиксация объектов", selection, p => p.locked = !locked);
                }
                using (new EditorGUI.DisabledScope(locked))
                {
                    DrawFloorScaleSelection(selection);
                    if (selection.All(p => !p.kind.StartsWith("@") && !p.kind.StartsWith("image-")))
                    {
                        var first = selection[0];
                        ModelFinish(string.Join(",", selection.Select(p => p.id)), world.Street.Resolve(first.kind, first.variant),
                            first.finishes, (slot, f) => Modify(selection, p => p.finishes = ReplaceFinish(p.finishes, slot, f)));
                    }
                    if (selection.Count == 1 && !selection[0].kind.StartsWith("@") && !selection[0].kind.StartsWith("image-"))
                    {
                        var prop = selection[0];
                        using var buttons = new EditorGUILayout.HorizontalScope();
                        if (GUILayout.Button("Открыть в Blender"))
                            Handle(() => OpenStreet(prop));
                        if (GUILayout.Button("Применить из Blender"))
                            Handle(() =>
                        {
                            var variant = CityBlender.ApplyProp(prop);
                            ApplyVariant(prop, variant);
                            WatchStreet(prop);
                        });
                    }
                    using (new EditorGUILayout.HorizontalScope())
                    {
                        if (selection.Count > 1 && GUILayout.Button("Группа"))
                        {
                            string group = Guid.NewGuid().ToString("N");
                            EditProps("Группа", selection, p => p.group = group);
                        }
                        if (selection.Any(p => !string.IsNullOrEmpty(p.group)) && GUILayout.Button("Разгруппировать"))
                            EditProps("Разгруппировать", selection, p => p.group = null);
                        if (GUILayout.Button("Удалить"))
                            DeleteProps(selection);
                    }
                }
            }
            if (tool == 0 && propTool == 2 && selection.Count == 0 && propKind == null && !propPaste)
                GUILayout.Label("Щёлкни по предмету в Scene. Для дома выбери «Дом → Размер».", EditorStyles.wordWrappedMiniLabel);
            if (selection.Count == 1 && world.History != null) DrawPast(selection[0]);
            DrawFiles();
            DrawWorkshop();
            if (GUILayout.Button("Выделение и правка")) ResetPropTool();
            GUILayout.Label(propPaste ? "Щёлкни для вставки. Esc — отмена." :
                propKind != null ? "Щёлкни на земле. Esc — к выделению." :
                "Shift + клик — несколько объектов. Delete — удалить.", EditorStyles.wordWrappedMiniLabel);
            if (propClipboard.Count > 0 && GUILayout.Button("Вставить на карту"))
            {
                ResetPropTool();
                propPaste = true;
            }
            DrawLayouts(selection);
            bool roads = category >= RoadCategory && category < RoadCategory + RoadSections.Length;
            bool nextRoads = GUILayout.Toolbar(roads ? 1 : 0, new[] { "Все объекты", "Дорога" }) == 1;
            if (nextRoads != roads)
            {
                ResetPropTool();
                category = nextRoads ? RoadCategory : 0;
                query = "";
                onlyStars = randomKind = lineProps = false;
                roads = nextRoads;
            }
            query = EditorGUILayout.TextField("Поиск", query);
            if (roads)
            {
                category = RoadCategory + EditorGUILayout.Popup("Раздел", category - RoadCategory, RoadSections);
                GUILayout.Label("Здесь ставятся отдельные модели. Для строительства по точкам открой верхнюю вкладку «Дорога».", EditorStyles.wordWrappedMiniLabel);
            }
            else category = EditorGUILayout.Popup("Раздел", Mathf.Clamp(category, 0, Categories.Length - 1), Categories);
            snapProps = EditorGUILayout.Toggle("Привязка к сетке 1 м", snapProps);
            snapNeighbors = EditorGUILayout.Toggle("Привязка к объектам", snapNeighbors);
            if(CityApprovedPool.Coverage(propKind))yardSnap=EditorGUILayout.Toggle(new GUIContent("Стыковать плитки","Подведи курсор к кромке. Cmd или Ctrl временно отключает привязки."),yardSnap);
            lineProps = EditorGUILayout.Toggle("Ряд по двум точкам", lineProps);
            if (lineProps)
                spacing = EditorGUILayout.Slider("Шаг, м", spacing, .5f, 30);
            randomKind = EditorGUILayout.Toggle("Случайная модель", randomKind);
            DrawPreview();
            var entries = Catalog.Where(Matches).Where(x => !onlyStars || Star(x.kind)).OrderByDescending(x => Recent(x.kind)).ToArray();
            DrawCatalog(entries, false);
        }

        private void DrawCatalog((string kind, string title, int category)[] entries, bool plants)
        {
            int cols = Mathf.Max(1, (int)((position.width - 24) / 100));
            const float height = 100;
            var label = new GUIStyle(EditorStyles.centeredGreyMiniLabel)
            {
                fontSize = 12, normal = { textColor = EditorStyles.label.normal.textColor }
            };
            for (int i = 0; i < entries.Length; i += cols)
            {
                var row = EditorGUILayout.GetControlRect(false, height, GUILayout.MinWidth(0));
                float width = (row.width + 4) / cols;
                for (int j = i; j < Mathf.Min(i + cols, entries.Length); j++)
                {
                    var item = entries[j];
                    var model = world.Street.Resolve(item.kind);
                    if (!model) continue;
                    var rect = new Rect(row.x + (j - i) * width, row.y, width - 4, height);
                    var content = new GUIContent("", item.title);
                    if (plants)
                    {
                        if (GUI.Toggle(rect, singleKind == item.kind, content, "Button")) singleKind = item.kind;
                    }
                    else ModelButton(item, content, rect);
                    if (Event.current.type != EventType.Repaint) continue;
                    bool kit = CityRoadKit.IsProp(item.kind) || CityApprovedPool.Contains(item.kind);
                    var preview = CatalogIcon(model) ?? AssetPreview.GetAssetPreview(model);
                    if (!preview && AssetPreview.IsLoadingAssetPreview(model.GetInstanceID())) Repaint();
                    GUI.DrawTexture(new Rect(rect.x + 4, rect.y + 3, rect.width - 8, height - (kit ? 38 : 24)),
                        preview ? preview : AssetPreview.GetMiniThumbnail(model), ScaleMode.ScaleToFit);
                    if (kit)
                    {
                        label.wordWrap = true;
                        GUI.Label(new Rect(rect.x, rect.yMax - 35, rect.width, 34), item.title, label);
                        label.wordWrap = false;
                    }
                    else GUI.Label(new Rect(rect.x, rect.yMax - 21, rect.width, 19), item.title, label);
                }
            }
        }

        private bool Matches((string kind, string title, int category) item) =>
            ((category == 0 && item.category != LegacyCategory) || category == item.category ||
            category == ApprovedCategory && CityApprovedPool.Contains(item.kind) ||
            category == RoadCategory && CityRoadKit.IsProp(item.kind)) && (item.title + " " + item.kind + " " + world.Street.library.Find(m => m.kind == item.kind)?.tags).Replace('ё', 'е').Contains((query ?? "").Trim().Replace('ё', 'е'), StringComparison.OrdinalIgnoreCase);

        private void DrawLayouts(List<Prop> selection)
        {
            string key = TemplateKey + Application.dataPath;
            templates ??= JsonUtility.FromJson<Layouts>(EditorPrefs.GetString(key, "{}")) ?? new Layouts();
            if (selection.Count > 0)
            {
                using var row = new EditorGUILayout.HorizontalScope();
                templateName = EditorGUILayout.TextField(templateName);
                if (GUILayout.Button("Сохранить шаблон") && !string.IsNullOrWhiteSpace(templateName))
                {
                    templates.list.Add(new Layout { name = templateName.Trim(), items = RelativeProps(selection) });
                    templateIndex = templates.list.Count - 1;
                    EditorPrefs.SetString(key, JsonUtility.ToJson(templates));
                }
            }
            if (templates.list.Count == 0)
                return;
            using (new EditorGUILayout.HorizontalScope())
            {
                templateIndex = EditorGUILayout.Popup(Mathf.Clamp(templateIndex, 0, templates.list.Count - 1), templates.list.Select(t => t.name).ToArray());
                if (GUILayout.Button("Разместить шаблон"))
                {
                    ResetPropTool();
                    propClipboard.Clear();
                    propClipboard.AddRange(templates.list[templateIndex].items);
                    propPaste = true;
                }
                if (GUILayout.Button("×", GUILayout.Width(23)))
                {
                    templates.list.RemoveAt(templateIndex);
                    EditorPrefs.SetString(key, JsonUtility.ToJson(templates));
                }
            }
        }

        private float summerDensity;

        private static float DefaultPlantDensity(string kind) =>
            CityChunk.Lawn(kind) ? .52f : CityChunk.FieldGrass(kind) ? .135f : CityChunk.TallPine(kind) ? .014f : 0;

        private void DrawPlants()
        {
            plantTool = GUILayout.Toolbar(plantTool, new[] { "По одному", "Кисть", "Ластик" });
            erasePlants = plantTool == 2;
            if (plantTool == 0) { SinglePlantPanel(); return; }
            if (!erasePlants)
            {
                int next = EditorGUILayout.Popup("Кисть", plant, PlantNames.Select(n=>n.StartsWith("4K")?n:"Архив · "+n).ToArray());
                if (next != plant)
                {
                    plant = next;
                    summerDensity = DefaultPlantDensity(PlantBrushes[plant].kinds[0]);
                }
            }
            vegetationRadius = EditorGUILayout.Slider("Радиус, м", vegetationRadius, 1, 55);
            if (!erasePlants)
            {
                string kind = PlantBrushes[plant].kinds[0];
                if(CityApprovedPool.Plant(kind))PlantVariationPanel();
                if (DefaultPlantDensity(kind) == 0)
                    density = EditorGUILayout.Slider("Штук на 100 м²", density * 100, .5f, 25) / 100;
                else if (CityChunk.Lawn(kind))
                    summerDensity = EditorGUILayout.Slider("Пучков на 100 м²", summerDensity * 100, 38, 65) / 100;
                else if (CityChunk.TallPine(kind))
                    summerDensity = EditorGUILayout.Slider("Сосен на 100 м²", summerDensity * 100, .1f, 3f) / 100;
                else
                    summerDensity = EditorGUILayout.Slider("Пучков на 100 м²", summerDensity * 100, 1, 35) / 100;
            }
            GUILayout.Label("Веди мышью с зажатой левой кнопкой. Один мазок отменяется целиком.", EditorStyles.wordWrappedMiniLabel);
        }

        private void ResetPropTool()
        {
            FinishProps();
            propKind = null;
            tool = 0;
            editingLine = null;
            sketch.Clear();
            frameStart = null;
            propPaste = false;
            replaceMode = false;
            lineStart = lastPlant = null;
            groupScale = 1;
            groupYaw = 0;
        }

        private void BeginProps(string action)
        {
            if (propUndo < 0)
            {
                Undo.IncrementCurrentGroup();
                propUndo = Undo.GetCurrentGroup();
                Undo.RegisterCompleteObjectUndo(world.Street, action);
            }
        }

        private List<Prop> planted;
        private PlantSpace strokeSpace;
        private int strokeStart;

        private void FinishProps()
        {
            lastPlant = null;
            strokeSpace = null;
            var additions = planted;
            planted = null;
            if (propUndo < 0)
                return;
            layerPropCount = -1;
            Undo.CollapseUndoOperations(propUndo);
            propUndo = -1;
            if (world && !EditorApplication.isPlayingOrWillChangePlaymode)
            {
                var street = world.Street;
                if (additions != null && street.props.Count == strokeStart + additions.Count && dirtyCells.Count == 0)
                {
                    if (world.History != null && street != world.Edits && additions.Count > 0)
                        PublishStreet(StreetRevision.Planting(additions));
                }
                else SaveStreet();
                foreach (var tile in dirtyCells)
                    world.Rebuild(tile);
            }
            dirtyCells.Clear();
            SceneView.RepaintAll();
            Repaint();
        }

        private static Vector3 Center(List<Prop> items) => items.Aggregate(Vector3.zero, (sum, p) => sum + p.position) / items.Count;

        private static List<Prop> RelativeProps(List<Prop> items)
        {
            var origin = Center(items);
            var result = items.Select(p => p.Clone()).ToList();
            foreach (var p in result)
                p.position -= origin;
            return result;
        }

        private void CopyProps(List<Prop> selection)
        {
            propClipboard.Clear();
            propClipboard.AddRange(RelativeProps(selection));
            ShowNotification(new GUIContent("Скопировано объектов: " + selection.Count));
            Repaint();
        }

        private void DeleteProps(List<Prop> items)
        {
            if (items.Count == 0 || items.Any(p => p.locked))
                return;
            BeginProps("Удаление объектов");
            foreach (var p in items)
                dirtyCells.Add(world.CellAt(p.position));
            world.Street.props.RemoveAll(p => items.Contains(p));
            selectedProps.Clear();
            FinishProps();
        }

        private void EditProps(string action, List<Prop> items, Action<Prop> change)
        {
            BeginProps(action);
            foreach (var p in items)
                change(p);
            FinishProps();
        }

        private void PropHandles(List<Prop> items)
        {
            // The outline is drawn only during Repaint. Avoid walking every selected
            // object on Layout and mouse/input events; edit handles below remain active.
            if (Event.current.type == EventType.Repaint)
                foreach (var p in items)
                {
                    var chunk = world.LoadedChunk(world.CellAt(p.position));
                    if (chunk && chunk.Props.TryGetValue(p.id, out var obj))
                        Handles.DrawOutline(obj.GetComponentsInChildren<Renderer>(), p.locked ? Color.gray : Color.yellow, 0);
                }
            if (items.Count == 0 || items.Any(p => p.locked))
                return;
            var center = Center(items);
            if (propTool == 2 && (items.Count == 1 || individualAxes))
            {
                var ratio = DragSize(center, items[0].Rotation);
                if (ratio == Vector3.one) return;
                BeginProps("Размер объектов");
                foreach (var item in items)
                {
                    item.stretch = Vector3.Scale(Stretch(item), ratio);
                    var chunk = world.LoadedChunk(world.CellAt(item.position));
                    if (chunk && chunk.Props.TryGetValue(item.id, out var root))
                        root.localScale = item.Size;
                }
                Repaint();
                SceneView.RepaintAll();
                return;
            }
            var translation = Vector3.zero;
            float rotation = 0, factor = 1;
            EditorGUI.BeginChangeCheck();
            if (propTool == 0)
            {
                translation = Handles.PositionHandle(center, Quaternion.identity) - center;
                translation.y = 0;
                if (GUI.changed && (snapProps || snapNeighbors))
                    translation = SnapPoint(center + translation, true) - center;
            }
            else if (propTool == 1)
            {
                using var color = new Handles.DrawingScope(Handles.yAxisColor);
                var spin = Handles.Disc(Quaternion.Euler(0, groupYaw, 0), center, Vector3.up, HandleUtility.GetHandleSize(center), false, 0);
                rotation = Mathf.DeltaAngle(groupYaw, spin.eulerAngles.y);
            }
            else
            {
                var next = Handles.ScaleSlider(groupScale, center, Vector3.right, Quaternion.identity, HandleUtility.GetHandleSize(center), 0);
                factor = Mathf.Clamp(next / groupScale, .1f / items.Min(p => p.scale), 10 / items.Max(p => p.scale));
            }
            if (!EditorGUI.EndChangeCheck())
                return;
            var turn = Quaternion.Euler(0, rotation, 0);
            Vector3 Target(Prop p) => center + translation + turn * ((p.position - center) * factor);
            if (items.Any(p => !world.HasCell(world.CellAt(Target(p)))))
                return;
            BeginProps("Правка объектов");
            groupYaw += rotation;
            groupScale *= factor;
            foreach (var p in items)
            {
                var old = world.CellAt(p.position);
                p.position = OnSurface(Target(p), p.kind) + Vector3.up * p.elevation;
                p.yaw += rotation;
                p.scale *= factor;
                var tile = world.CellAt(p.position);
                dirtyCells.Add(old);
                dirtyCells.Add(tile);
                var chunk = world.LoadedChunk(old);
                if (!chunk || !chunk.Props.TryGetValue(p.id, out var obj))
                    continue;
                obj.SetPositionAndRotation(p.position, p.Rotation);
                obj.localScale = p.Size;
                CityRoadSurfaceMaterials.ScaleKitSurface(obj,p);
                if (old != tile && world.LoadedChunk(tile))
                {
                    chunk.Props.Remove(p.id);
                    var next = world.LoadedChunk(tile);
                    obj.SetParent(next.transform, true);
                    next.Props[p.id] = obj;
                }
            }
            SceneView.RepaintAll();
        }

        private void AddProp(Prop prop)
        {
            var tile = world.CellAt(prop.position);
            if (string.IsNullOrEmpty(prop.id))
                prop.id = Guid.NewGuid().ToString("N");
            world.Street.props.Add(prop);
            world.LoadedChunk(tile)?.SpawnProp(prop);
            if((CityApprovedPool.Coverage(prop.kind)||CityRoadKit.SurfaceLayer(prop.kind)!=0)&&Resources.Load<CityGroundClearance>(CityGroundClearance.Resource))dirtyCells.Add(tile);
        }

        private Vector3 SnapPoint(Vector3 point, bool moving)
        {
            if (snapProps)
                point = new Vector3(Mathf.Round(point.x), point.y, Mathf.Round(point.z));
            if (!snapNeighbors)
                return point;
            // Align each axis independently, preserving the spacing of a group.
            float dx = .5f, dz = .5f;
            var target = point;
            foreach (var p in world.Street.props)
            {
                if (moving && selectedProps.Contains(p.id))
                    continue;
                var delta = p.position - point;
                if (delta.sqrMagnitude > 100)
                    continue;
                if (Mathf.Abs(delta.x) < dx)
                {
                    dx = Mathf.Abs(delta.x);
                    target.x = p.position.x;
                }
                if (Mathf.Abs(delta.z) < dz)
                {
                    dz = Mathf.Abs(delta.z);
                    target.z = p.position.z;
                }
            }
            return target;
        }

        private static float DefaultElevation(string kind) => kind switch
        {
            "RoadKit/ContactWire" or "RoadKit/ContactSpan" => 5.5f,
            "RoadKit/TrafficLightHead" => 5f,
            _ => 0
        };

        private static float LineYaw(string kind, Vector3 delta) =>
            Mathf.Atan2(-delta.z, delta.x) * Mathf.Rad2Deg + (CityRoadKit.IsProp(kind) ? 90 : 0);

        private static RaycastHit[] placementHits = new RaycastHit[16];
        private static Vector3 OnSurface(Vector3 point, string kind = null)
        {
            point.y = CityChunk.GroundHeight;
            var hits = CityCameraCollision.Raycast(point + Vector3.up, Vector3.down, 2, ref placementHits, out int count);
            for (int i = 0; i < count; i++)
            {
                var hit = hits[i];
                var name = hit.collider.name;
                if ((name == "Поверхность" && !CityRoadKit.IsDeck(kind)) ||
                    (name is "Дорожное полотно" or "Тротуары и дорожки" or "Ручное покрытие" or "Бордюры") ||
                    name.StartsWith("Двор · ",System.StringComparison.Ordinal)&&name!="Двор · Ограда" ||
                    name.StartsWith("Бордюры · ",System.StringComparison.Ordinal))
                    point.y = Mathf.Max(point.y, hit.point.y);
            }
            return point;
        }

        private bool SnapParkWalk(string kind,ref Vector3 point,out float angle)
        {
            angle=stampYaw;
            if(!yardSnap||!CityApprovedPool.TryEntry(kind,out var next)||next.Plant)return false;
            float best=magnet*magnet;
            bool found=false;
            var target=point;
            foreach(var p in world.Street.props)
            {
                if(!CityApprovedPool.TryEntry(p.kind,out var other)||other.Plant||p.tilt!=0||p.roll!=0||!string.IsNullOrEmpty(p.variant))continue;
                for(int axis=0;axis<2;axis++)
                {
                    float oldHalf=axis==0?other.Step*Mathf.Abs(p.Size.x)*.5f:other.Radius*Mathf.Abs(p.Size.z);
                    float newHalf=(axis==0?next.Step*.5f:next.Radius)*stampScale;
                    var dir=p.Rotation*(axis==0?Vector3.right:Vector3.forward);
                    var offset=dir*(oldHalf+newHalf);
                    for(int sign=-1;sign<=1;sign+=2)
                    {
                        var candidate=p.position+offset*sign;
                        candidate.y+=other.Height*p.Size.y-next.Height*stampScale;
                        var delta=candidate-target;delta.y=0;
                        var seam=p.position+dir*(oldHalf*sign)-target;seam.y=0;
                        float priority=Mathf.Min(delta.sqrMagnitude,seam.sqrMagnitude);
                        if(priority>best)continue;
                        best=priority;angle=p.yaw;point=candidate;found=true;
                    }
                }
            }
            return found;
        }

        private bool ParkPlacement(string kind,ref Vector3 point,bool bypass,out float angle)
        {
            angle=stampYaw;
            if(bypass)return false;
            if(SnapParkWalk(kind,ref point,out angle))return true;
            point=SnapPoint(point,false);return false;
        }

        private bool ResolveStampPoint(ref Vector3 point,bool bypass,out float angle)
        {
            if(!propPaste&&!randomKind&&!lineProps&&CityApprovedPool.Coverage(propKind))
                return ParkPlacement(propKind,ref point,bypass,out angle);
            point=SnapPoint(point,false);angle=stampYaw;return false;
        }

        private void StampProps(Vector3 point,bool bypass=false)
        {
            bool snapped=ResolveStampPoint(ref point,bypass,out float parkYaw);
            var batch = new List<Prop>();
            if (propPaste)
            {
                var groups = new Dictionary<string, string>();
                foreach (var original in propClipboard)
                {
                    var p = original.Clone();
                    p.position += point;
                    p.locked = false;
                    p.roadSource = null;
                    p.id = null;
                    if (!string.IsNullOrEmpty(p.group))
                    {
                        if (!groups.ContainsKey(p.group))
                            groups[p.group] = Guid.NewGuid().ToString("N");
                        if (p.lineId == p.group)
                            p.lineId = groups[p.group];
                        p.group = groups[p.group];
                    }
                    batch.Add(p);
                }
            }
            else
            {
                if (lineProps && !lineStart.HasValue)
                {
                    lineStart = point;
                    return;
                }
                var start = lineProps ? lineStart.Value : point;
                var delta = point - start;
                float length = delta.magnitude;
                int count = Mathf.Min(500, 1 + Mathf.FloorToInt(length / spacing));
                var pool = Catalog.Where(Matches).ToArray();
                for (int i = 0; i < count; i++)
                {
                    string kind = randomKind && pool.Length > 0 ? pool[random.Next(pool.Length)].kind : propKind;
                    batch.Add(new Prop
                    {
                        kind = kind,
                        position = start + delta.normalized * i * spacing,
                        elevation = DefaultElevation(kind),
                        scale = stampScale,
                        layer = activeLayer,
                        caption = kind == "Board" ? caption : null,
                        tint = letterColor,
                        yaw = snapped?parkYaw:stampYaw + (length > 0 ? LineYaw(kind, delta) : 0)
                    });
                }
            }
            if (batch.Count == 0 || batch.Any(p => !world.HasCell(world.CellAt(p.position))))
                return;
            BeginProps("Размещение объектов");
            selectedProps.Clear();
            Physics.SyncTransforms();
            foreach (var p in batch)
            {
                if(snapped)p.elevation=p.position.y-OnSurface(p.position,p.kind).y;
                else p.position = OnSurface(p.position, p.kind) + Vector3.up * p.elevation;
                AddProp(p);
                selectedProps.Add(p.id);
            }
            groupScale = 1;
            groupYaw = 0;
            lineStart = null;
            propPaste = false;
            FinishProps();
        }

        private readonly RaycastHit[] plantingHits = new RaycastHit[16];
        private enum PlantSurface { Blocked, Ground, Grass }
        private readonly Dictionary<Collider, PlantSurface> plantSurfaces = new();
        private bool checkingPlantColliders;

        // Layer visibility uses SetActive so hidden geometry cannot intercept Scene clicks.
        // Restore its colliders for constrained placement only, once per brush dab or batch.
        // Explicit single-plant placement can still be used on roads and roofs.
        private sealed class PlantColliderScope : IDisposable
        {
            private CityEditorWindow window;
            private readonly List<GameObject> revealed = new();

            public PlantColliderScope(CityEditorWindow owner)
            {
                window = owner;
                owner.checkingPlantColliders = true;
                void Reveal(GameObject obj)
                {
                    if (obj.activeSelf) return;
                    revealed.Add(obj);
                    obj.SetActive(true);
                }
                try
                {
                    if (owner.baseHidden.Count > 0)
                        foreach (var chunk in owner.world.LoadedChunks)
                            foreach (Transform child in chunk.transform)
                                if (owner.baseHidden.Contains(SurfaceLayer(child.name)))
                                    Reveal(child.gameObject);
                    if (owner.invisible.Count > 0)
                        foreach (var prop in owner.world.Street.props)
                        {
                            if (!owner.invisible.Contains(Layer(prop))) continue;
                            var chunk = owner.world.LoadedChunk(owner.world.CellAt(prop.position));
                            if (chunk && chunk.Props.TryGetValue(prop.id, out var root))
                                Reveal(root.gameObject);
                        }
                    Physics.SyncTransforms();
                }
                catch
                {
                    Dispose();
                    throw;
                }
            }

            public void Dispose()
            {
                if (window == null) return;
                try
                {
                    foreach (var obj in revealed)
                        if (obj) obj.SetActive(false);
                    if (revealed.Count > 0) Physics.SyncTransforms();
                }
                finally
                {
                    window.plantSurfaces.Clear();
                    window.checkingPlantColliders = false;
                    window = null;
                }
            }
        }

        private bool TryPlant(ref Vector3 point, bool overlapGrass = false)
        {
            if (!checkingPlantColliders)
            {
                using var collisionScope = new PlantColliderScope(this);
                return TryPlant(ref point, overlapGrass);
            }
            // Check every layer. Painting grass over a road must not make it plantable.
            int hits = Physics.RaycastNonAlloc(point + Vector3.up * 1000, Vector3.down, plantingHits, 1001);
            if (hits == 0 || hits == plantingHits.Length)
                return false;
            bool soil = false;
            for (int i = 0; i < hits; i++)
            {
                var hit = plantingHits[i];
                // The same ground or road can be hit thousands of times in a single dab.
                var collider = hit.collider;
                if (!plantSurfaces.TryGetValue(collider, out var surface))
                {
                    var name = collider.name;
                    surface = CityChunk.Lawn(name) || CityChunk.FieldGrass(name) ? PlantSurface.Grass :
                        world.IsSoil(collider) ? PlantSurface.Ground : PlantSurface.Blocked;
                    plantSurfaces.Add(collider, surface);
                }
                if (overlapGrass && surface == PlantSurface.Grass) continue;
                if (surface != PlantSurface.Ground) return false;
                soil = true;
                point.y = Mathf.Max(point.y, hit.point.y);
            }
            return soil;
        }

        private const int Directions = 16;
        private const float AngleStep = 2 * Mathf.PI / Directions;
        private static readonly Vector2[] PlantAxes = Enumerable.Range(0, Directions)
            .Select(i => new Vector2(Mathf.Cos(i * AngleStep), Mathf.Sin(i * AngleStep))).ToArray();
        private readonly Dictionary<GameObject, (float radius, float height, float[] profile)> plantBounds = new();

        // Mesh data includes the FBX axis conversion and asymmetric crowns, unlike the trunk collider.
        private (float radius, float height, float[] profile) MeasurePlant(GameObject model)
        {
            if (!model) return (0, 0, null);
            if (plantBounds.TryGetValue(model, out var cached)) return cached;
            float radiusSquared = 0, height = 0;
            var profile = new float[Directions];
            foreach (var filter in model.GetComponentsInChildren<MeshFilter>())
            {
                if (!filter.sharedMesh) continue;
                using var data = MeshUtility.AcquireReadOnlyMeshData(filter.sharedMesh);
                using var points = new Unity.Collections.NativeArray<Vector3>(data[0].vertexCount, Unity.Collections.Allocator.Temp);
                data[0].GetVertices(points);
                var matrix = filter.transform.localToWorldMatrix;
                float innerSquared = 0;
                int scanned = 0;
                foreach (var point in points)
                {
                    var v = matrix.MultiplyPoint3x4(point);
                    height = Mathf.Max(height, Mathf.Abs(v.y));
                    float r2 = v.x*v.x + v.z*v.z;
                    // Inside this circle no projection can extend the measured crown.
                    if (r2 < innerSquared) continue;
                    radiusSquared = Mathf.Max(radiusSquared, r2);
                    for (int i = 0; i < Directions; i++)
                        profile[i] = Mathf.Max(profile[i], v.x * PlantAxes[i].x + v.z * PlantAxes[i].y);
                    if ((++scanned & 127) == 0)
                    {
                        float inner = profile[0];
                        for (int i = 1; i < Directions; i++) inner = Mathf.Min(inner, profile[i]);
                        innerSquared = inner * inner * .99999f;
                    }
                }
            }
            return plantBounds[model] = (Mathf.Sqrt(radiusSquared), height, profile);
        }

        // A circle is only the broad phase. Bound the actual reach towards the neighbour
        // using the adjacent support planes of the rotated, scaled model.
        private readonly struct Footprint
        {
            public readonly float radius;
            private readonly float[] profile;
            private readonly float yaw, width, depth;

            public Footprint(float radius, float[] profile = null, float yaw = 0, float width = 1, float depth = 1)
            {
                this.radius = radius;
                this.profile = profile;
                this.yaw = yaw * Mathf.Deg2Rad;
                this.width = width;
                this.depth = depth;
            }

            public float Reach(Vector2 direction)
            {
                if (profile == null) return radius;
                float c = Mathf.Cos(yaw), s = Mathf.Sin(yaw);
                var axis = new Vector2((c*direction.x - s*direction.y)*width,
                    (s*direction.x + c*direction.y)*depth);
                float index = Mathf.Atan2(axis.y, axis.x) / AngleStep + Directions;
                int i = Mathf.FloorToInt(index);
                float a = (index-i) * AngleStep;
                float bound = (profile[i % Directions] * Mathf.Sin(AngleStep-a)
                    + profile[(i+1) % Directions] * Mathf.Sin(a)) / Mathf.Sin(AngleStep);
                return Mathf.Min(radius, bound * axis.magnitude + .015f);
            }
        }

        private sealed class PlantSpace
        {
            private const float CellSize = 5f;
            private readonly Dictionary<Vector2Int, List<(Vector2 point, Footprint shape)>> cells = new();
            private static int Cell(float value) => Mathf.FloorToInt(value / CellSize);

            public bool Add(Vector3 position, Footprint shape, bool existing = false)
            {
                float radius = shape.radius;
                var point = new Vector2(position.x, position.z);
                int left = Cell(point.x-radius), right = Cell(point.x+radius);
                int low = Cell(point.y-radius), high = Cell(point.y+radius);
                if (!existing)
                {
                    for (int x = left; x <= right; x++)
                    for (int z = low; z <= high; z++)
                        if (cells.TryGetValue(new Vector2Int(x,z), out var nearby))
                            foreach (var other in nearby)
                            {
                                var delta = other.point - point;
                                float gap = radius + other.shape.radius;
                                if (delta.sqrMagnitude >= gap*gap) continue;
                                float distance = delta.magnitude;
                                if (distance < .001f) return false;
                                var direction = delta / distance;
                                if (distance < shape.Reach(direction) + other.shape.Reach(-direction)) return false;
                            }
                }
                for (int x = left; x <= right; x++)
                for (int z = low; z <= high; z++)
                {
                    var key = new Vector2Int(x,z);
                    if (!cells.TryGetValue(key, out var list))
                        cells[key] = list = new List<(Vector2, Footprint)>();
                    list.Add((point, shape));
                }
                return true;
            }
        }

        private string[] shuffledPlants;
        private int remainingPlants, previousBrush = -1;

        private int PickPlant(string[] pool)
        {
            if (previousBrush != plant || remainingPlants == 0)
            {
                previousBrush = plant;
                shuffledPlants = (string[])pool.Clone();
                remainingPlants = pool.Length;
            }
            return random.Next(remainingPlants);
        }

        private string TakePlant(int pick)
        {
            string kind = shuffledPlants[pick];
            shuffledPlants[pick] = shuffledPlants[--remainingPlants];
            return kind;
        }

        // A lawn is continuous ground cover. Only the centres need clearance; the
        // blades must meet, including underneath tree crowns and between strokes.
        private void FillLawn(Vector3 center, string[] pool)
        {
            float radius = vegetationRadius;
            float step = Mathf.Sqrt(1f / (.8660254f * summerDensity));
            float row = step * .8660254f;
            var core = new Footprint(step * .30f);
            if (strokeSpace == null)
            {
                strokeSpace = new PlantSpace();
                foreach (var prop in world.Street.props)
                    if (CityChunk.Lawn(prop.kind)) strokeSpace.Add(prop.position, core, true);
            }

            // Stable jitter in map coordinates keeps the same positions across chunk boundaries.
            for (int z = Mathf.FloorToInt((center.z-radius)/row)-1; z <= (center.z+radius)/row+1; z++)
            for (int x = Mathf.FloorToInt((center.x-radius)/step)-1; x <= (center.x+radius)/step+1; x++)
            {
                uint hash = unchecked((uint)x * 73856093u ^ (uint)z * 19349663u);
                hash = unchecked((hash ^ (hash >> 16)) * 0x7feb352du);
                float dx = ((hash & 255) / 255f - .5f) * .14f;
                float dz = (((hash >> 16) & 255) / 255f - .5f) * .14f;
                var p = new Vector3((x + (z & 1)*.5f + dx)*step, center.y, (z+dz)*row);
                if ((p-center).sqrMagnitude > radius*radius || !world.LoadedChunk(world.CellAt(p))) continue;
                if (!strokeSpace.Add(p, core) || !TryPlant(ref p, true)) continue;
                AddPlant(new Prop
                {
                    kind = TakePlant(PickPlant(pool)), position = p, yaw = Rand() * 360, scale = .98f + Rand() * .06f
                });
            }
        }

        private void ScatterPlants(Vector3 center, string[] pool)
        {
            if (CityChunk.Lawn(pool[0]))
            {
                FillLawn(center, pool);
                return;
            }
            var dimensions = new Dictionary<(string, string), (float radius, float height, float[] profile)>();
            Footprint Shape(Prop prop)
            {
                var key = (prop.kind, prop.variant);
                if (!dimensions.TryGetValue(key, out var size))
                    dimensions[key] = size = MeasurePlant(world.Street.Resolve(prop.kind, prop.variant));
                var scale = prop.Size;
                float r = size.radius * Mathf.Max(Mathf.Abs(scale.x), Mathf.Abs(scale.z));
                if (prop.tilt != 0 || prop.roll != 0)
                {
                    var up = prop.Rotation * Vector3.up;
                    r += size.height * Mathf.Abs(scale.y) * new Vector2(up.x, up.z).magnitude;
                    return new Footprint(r + .015f);
                }
                return new Footprint(r + .015f, size.profile, prop.yaw, scale.x, scale.z);
            }

            if (strokeSpace == null)
            {
                strokeSpace = new PlantSpace();
                foreach (var prop in world.Street.props)
                    if (CityChunk.Vegetation(prop.kind)) strokeSpace.Add(prop.position, Shape(prop), true);
            }

            bool summer = DefaultPlantDensity(pool[0]) > 0;
            float radius = vegetationRadius;
            float target = Mathf.PI * radius * radius * (summer ? summerDensity : density);
            // During a drag, only sample the newly exposed crescent of the brush.
            if (lastPlant.HasValue)
            {
                float t = Mathf.Clamp01(Vector3.Distance(center, lastPlant.Value) / (2 * radius));
                target *= 2 / Mathf.PI * (Mathf.Asin(t) + t * Mathf.Sqrt(1-t*t));
            }
            int count = Mathf.Max(1, Mathf.FloorToInt(target + Rand()));
            int budget = count * 8;
            Vector3? anchor = null;
            float anchorRadius = 0;
            var candidate = new Prop();
            for (int attempt = 0; attempt < budget && count > 0; attempt++)
            {
                float angle = Rand() * 2 * Mathf.PI;
                var direction = new Vector3(Mathf.Cos(angle), 0, Mathf.Sin(angle));
                // Alternate open ground and loose groups around a successful placement.
                bool group = anchor.HasValue && Rand() < (summer ? .64f : .48f);
                var p = group ? anchor.Value + direction * anchorRadius * (1.34f + Rand() * 1.4f)
                    : center + direction * radius * Mathf.Sqrt(Rand());
                if ((p-center).sqrMagnitude > radius*radius ||
                    (lastPlant.HasValue && (p-lastPlant.Value).sqrMagnitude < radius*radius)) continue;
                if (!world.LoadedChunk(world.CellAt(p)) || !TryPlant(ref p, summer)) continue;
                int pick = PickPlant(pool);
                candidate.kind = shuffledPlants[pick];
                candidate.position = p;
                candidate.yaw = Rand() * 360;
                candidate.scale = summer ? .72f + Rand() * .42f : .75f + Rand() * .55f;
                candidate.stretch = Vector3.one;
                if (CityChunk.TallPine(candidate.kind))
                {
                    bool young = group && anchorRadius > 3 && Rand() < .38f;
                    if (young) candidate.scale = .43f + Rand() * .24f;
                    float width = .63f + Rand() * .37f;
                    candidate.stretch = new Vector3(width, 1, width);
                }
                if(CityApprovedPool.Plant(candidate.kind)&&plantVariation>0)
                    candidate.stretch=VariationSize(Rand(),Rand(),Rand());
                var shape = Shape(candidate);
                if (!strokeSpace.Add(p, shape)) continue;
                TakePlant(pick);
                AddPlant(candidate);
                candidate = new Prop();
                count--;
                anchor = p;
                anchorRadius = shape.radius;
            }
        }

        private void AddPlant(Prop prop)
        {
            AddProp(prop);
            planted?.Add(prop);
        }

        private void PaintPlants(Vector3 point)
        {
            if (lastPlant.HasValue && Vector3.Distance(lastPlant.Value, point) < vegetationRadius * .45f)
                return;
            if (propUndo < 0 && !erasePlants)
            {
                strokeStart = world.Street.props.Count;
                planted = new List<Prop>();
            }
            if (erasePlants) planted = null;
            BeginProps(erasePlants ? "Удаление зелени" : "Посадка");
            if (erasePlants)
            {
                world.Street.props.RemoveAll(p =>
                {
                    if (!CanPick(p) || p.locked || !CityChunk.Vegetation(p.kind) || (p.position - point).sqrMagnitude > vegetationRadius * vegetationRadius)
                        return false;
                    var tile = world.CellAt(p.position);
                    var chunk = world.LoadedChunk(tile);
                    if (chunk && chunk.Props.Remove(p.id, out var obj))
                        DestroyImmediate(obj.gameObject);
                    selectedProps.Remove(p.id);
                    return true;
                });
            }
            else
            {
                using var collisionScope = new PlantColliderScope(this);
                ScatterPlants(point, PlantBrushes[plant].kinds);
            }
            lastPlant = point;
            SceneView.RepaintAll();
        }

        private void PropCommands()
        {
            var input = Event.current;
            if (GUIUtility.hotControl != 0 || EditorGUIUtility.editingTextField || input.alt)
                return;
            bool command = input.type is EventType.ExecuteCommand or EventType.ValidateCommand;
            bool key = input.type == EventType.KeyDown && EditorGUI.actionKey;
            if (!key && !command)
                return;
            bool copy = command ? input.commandName == "Copy" : input.keyCode == KeyCode.C;
            bool paste = command ? input.commandName == "Paste" : input.keyCode == KeyCode.V;
            var items = SelectionProps();
            bool delete = command && (input.commandName == "Delete" || input.commandName == "SoftDelete");
            if (!(delete && items.Count > 0) && !(copy && items.Count > 0) && !(paste && propClipboard.Count > 0))
                return;
            if (input.type != EventType.ValidateCommand)
            {
                if (delete)
                    DeleteProps(items);
                else if (copy)
                    CopyProps(items);
                else
                {
                    ResetPropTool();
                    propPaste = true;
                    Repaint();
                }
            }
            input.Use();
        }

        private void PropsScene(SceneView view, Ray ray)
        {
            var e = Event.current;
            if (e.type == EventType.Layout)
                HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));

            if (e.type == EventType.KeyDown && e.keyCode == KeyCode.Escape)
            {
                ResetPropTool();
                if (mode == Mode.Plants && plantTool == 0) mode = Mode.Objects;
                e.Use();
                Repaint();
                return;
            }
            if (mode == Mode.Plants && plantTool == 0) { SinglePlantScene(view, ray); return; }
            if (mode == Mode.Objects && WorkshopScene(view, ray))
                return;
            if (mode == Mode.Objects && propKind == null && !propPaste)
            {
                var items = SelectionProps();
                PropHandles(items);
                if (e.type == EventType.KeyDown && (e.keyCode == KeyCode.Delete || e.keyCode == KeyCode.Backspace))
                {
                    DeleteProps(items);
                    e.Use();
                    return;
                }
            }
            if (mode == Mode.Objects && propKind == null && !propPaste &&
                e.type == EventType.MouseDown && e.button == 0 && GUIUtility.hotControl == 0)
            {
                // Pick the visible mesh first. Tree colliders cover only the trunk.
                var picked = HandleUtility.PickGameObject(e.mousePosition, false);
                var id = picked ? PlacedId(picked.transform) : null;
                selectedFixture = null;
                if (id == null && Physics.Raycast(ray, out var hit, 5500))
                {
                    id = PlacedId(hit.transform);
                    var chunk = hit.transform.GetComponentInParent<CityChunk>();
                    if (id == null && chunk)
                    {
                        var fixture = chunk.Fixtures.FirstOrDefault(pair => hit.transform.IsChildOf(pair.Key));
                        selectedFixture = fixture.Key;
                        fixtureKey = fixture.Value;
                    }
                }
                if (!e.shift) selectedProps.Clear();
                SelectPlaced(id, e.shift);
                groupScale = 1;
                groupYaw = 0;
                e.Use();
                view.Repaint();
                Repaint();
                return;
            }
            var ground = GroundUnder(ray);
            if (!ground.HasValue)
                return;
            var point = ground.Value;
            if (e.type == EventType.Repaint)
            {
                Handles.color = mode == Mode.Plants && erasePlants ? Color.red : Color.cyan;
                if (mode == Mode.Plants)
                    Handles.DrawWireDisc(point, Vector3.up, vegetationRadius);
                else if (propPaste || propKind != null)
                {
                    if(!propPaste&&!lineProps&&!randomKind&&CityApprovedPool.TryEntry(propKind,out var coverage)&&!coverage.Plant)
                    {
                        bool joined=ResolveStampPoint(ref point,e.command||e.control,out float angle);
                        if(joined)Handles.color=Color.green;
                        else point=OnSurface(point,propKind);
                        var rot=Quaternion.Euler(0,angle,0);
                        var u=rot*Vector3.right*(coverage.Step*.5f*stampScale);
                        var v=rot*Vector3.forward*(coverage.Radius*stampScale);
                        var centre=point+Vector3.up*(coverage.Height*stampScale+.009f);
                        yardOutline[0]=centre-u-v;yardOutline[1]=centre-u+v;yardOutline[2]=centre+u+v;yardOutline[3]=centre+u-v;
                        Handles.DrawSolidRectangleWithOutline(yardOutline,new Color(0,.8f,.85f,.2f),Handles.color);
                    }
                    else Handles.DrawWireDisc(point,Vector3.up,.6f);
                }
                if (lineProps && lineStart.HasValue)
                    Handles.DrawDottedLine(lineStart.Value, point, 4);
            }
            if (e.type == EventType.MouseMove)
                view.Repaint();
            if (e.button != 0 || GUIUtility.hotControl != 0)
                return;
            if (mode == Mode.Plants && (e.type == EventType.MouseDown || (e.type == EventType.MouseDrag && lastPlant.HasValue)))
                PaintPlants(point);
            else if (e.type == EventType.MouseDown)
            {
                if (propPaste || propKind != null)
                    StampProps(point,e.command||e.control);
            }
            else
                return;
            e.Use();
            view.Repaint();
            Repaint();
        }
    }
}

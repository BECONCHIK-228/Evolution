using System;
using System.IO;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Panos.CityEditor
{
    public sealed class CityRoadLibrary : EditorWindow
    {
        private const string Root = "Assets/Resources/RoadKit";
        private static readonly string[] MaterialNames={"Grass","Water","Sidewalk","Road","Marking"};
        private static readonly string[] PhysicsNames={"Grass","Dirt","Asphalt","Gravel"};
        private enum Group { All, Favorites, Roads, Pedestrian, Markings, Signs, Lighting, Transit, Greenery, Utilities, Other }
        private static readonly Group[] Groups = (Group[])Enum.GetValues(typeof(Group));
        private static readonly CityRoadKit.Kind[] Kinds = (CityRoadKit.Kind[])Enum.GetValues(typeof(CityRoadKit.Kind));
        private const string Prefs = "pAnos.Evolution.RoadLibrary.";
        private readonly HashSet<CityRoadKit.Kind> favorites = new();
        private readonly Dictionary<CityRoadKit.Kind, GameObject> prefabs = new();
        [SerializeField] private Group group = Group.All;
        [SerializeField] private Vector2 scroll, categoryScroll;
        [SerializeField] private string query = "";
        [SerializeField] private float cardSize = 168;
        private CityRoadKit.Kind? dragKind;
        private Vector2 dragStart;
        private bool previewPending;
        private readonly Dictionary<int, double> previewRequests = new();
        [NonSerialized] private GUIStyle cardLabel, sectionLabel, categoryStyle;

        private static string GroupName(Group value) => value switch
        {
            Group.All => "Все объекты", Group.Favorites => "Избранное", Group.Roads => "Дороги и въезды",
            Group.Pedestrian => "Тротуары и ограды", Group.Markings => "Разметка", Group.Signs => "Знаки и светофоры",
            Group.Lighting => "Освещение", Group.Transit => "Транспорт", Group.Greenery => "Зелень и мебель",
            Group.Utilities => "Водоотвод и люки", _ => "Прочее"
        };

        private static Group Category(CityRoadKit.Kind kind) => kind.ToString() switch
        {
            "Road2" or "Road3" or "RoadLane" or "Driveway" or "GravelShoulder" => Group.Roads,
            "Sidewalk" or "Curb" or "Ramp" or "Guardrail" or "PedestrianFence" => Group.Pedestrian,
            "LaneDash" or "EdgeLine" or "StopLine" or "Zebra" or "ArrowStraight" or "ArrowLeft" or "ArrowRight" => Group.Markings,
            "TrafficLight" or "TrafficLightHead" or "CrossingSign" or "LaneLeft" or "LaneStraight" or "LaneRight" or "SignSpan" => Group.Signs,
            "Lamp" => Group.Lighting,
            "TramBed" or "Rail" or "TramPlatform" or "ContactWire" or "ContactSpan" or "TramSign" or "BusSign" or "Shelter" or "RailGroove" => Group.Transit,
            "Verge" or "Pine" or "StreetTree" or "Bench" => Group.Greenery,
            "Manhole" or "Gutter" or "DrainGrate" => Group.Utilities,
            _ => Group.Other
        };

        internal static string Section(CityRoadKit.Kind kind) => GroupName(Category(kind));

        [MenuItem("pAnos/Кемерово/Расстановка объектов", false, 1)]
        public static void Open()
        {
            var window = GetWindow<CityRoadLibrary>("Расстановка объектов");
            window.minSize = new Vector2(560, 340);
            window.RefreshAssets();
            window.Show();
        }

        private void OnEnable()
        {
            minSize = new Vector2(560, 340);
            cardLabel = sectionLabel = categoryStyle = null;
            cardSize = Mathf.Clamp(EditorPrefs.GetFloat(Prefs + "CardSize", 168), 144, 256);
            favorites.Clear();
            foreach (var kind in Kinds)
                if (EditorPrefs.GetBool(Prefs + "Favorite." + kind, false)) favorites.Add(kind);
            RefreshAssets();
        }

        private void OnProjectChange() => RefreshAssets();

        private void RefreshAssets()
        {
            prefabs.Clear();
            previewRequests.Clear();
            foreach (var kind in Kinds)
                prefabs[kind] = AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/{kind}.prefab");
            previewPending = true;
            Repaint();
        }

        private void OnInspectorUpdate()
        {
            if (previewPending) Repaint();
        }

        private void ToggleFavorite(CityRoadKit.Kind kind)
        {
            if (!favorites.Add(kind)) favorites.Remove(kind);
            EditorPrefs.SetBool(Prefs + "Favorite." + kind, favorites.Contains(kind));
            Repaint();
        }

        private bool Matches(CityRoadKit.Kind kind)
        {
            var term = query.Trim();
            return term.Length == 0 || CityRoadKit.Label(kind).IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0
                || kind.ToString().IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0
                || GroupName(Category(kind)).IndexOf(term, StringComparison.OrdinalIgnoreCase) >= 0;
        }

        private bool InGroup(CityRoadKit.Kind kind, Group value) => value == Group.All
            || (value == Group.Favorites ? favorites.Contains(kind) : Category(kind) == value);

        private void InitStyles()
        {
            if (cardLabel != null) return;
            cardLabel = new GUIStyle(EditorStyles.label) { wordWrap = true, fontStyle = FontStyle.Bold, alignment = TextAnchor.UpperLeft, fontSize = 12 };
            sectionLabel = new GUIStyle(EditorStyles.boldLabel) { fontSize = 13 };
            categoryStyle = new GUIStyle(EditorStyles.label) { alignment = TextAnchor.MiddleLeft, wordWrap = true, fontSize = 11, fixedHeight = 0 };
        }

        private void OnGUI()
        {
            InitStyles();
            HandleDrag();
            if (Event.current.type == EventType.Repaint) previewPending = false;
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                GUILayout.Label("Библиотека объектов", EditorStyles.boldLabel, GUILayout.Width(150));
                GUILayout.FlexibleSpace();
                var next = GUILayout.TextField(query, GUI.skin.FindStyle("ToolbarSearchTextField") ?? EditorStyles.textField, GUILayout.MinWidth(120), GUILayout.MaxWidth(420));
                if (next != query) { query = next; scroll = Vector2.zero; }
                if (GUILayout.Button("×", EditorStyles.toolbarButton, GUILayout.Width(24))) { query = ""; scroll = Vector2.zero; GUI.FocusControl(null); }
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                GUILayout.Label("Перетащи карточку в Scene или нажми «В сцену».", EditorStyles.miniLabel);
                if(GUILayout.Button("Пул · 4K и парк",GUILayout.Width(126)))CityEditorWindow.OpenApprovedPool();
                GUILayout.FlexibleSpace();
                GUILayout.Label("Размер", EditorStyles.miniLabel, GUILayout.Width(44));
                float size = GUILayout.HorizontalSlider(cardSize, 144, 256, GUILayout.Width(86));
                if (!Mathf.Approximately(size, cardSize)) { cardSize = size; EditorPrefs.SetFloat(Prefs + "CardSize", size); }
            }

            var matches = Array.FindAll(Kinds, Matches);
            var visible = Array.FindAll(matches, k => InGroup(k, group));
            using (new EditorGUILayout.HorizontalScope(GUILayout.ExpandHeight(true)))
            {
                using (new EditorGUILayout.VerticalScope(GUILayout.Width(175)))
                {
                    categoryScroll = EditorGUILayout.BeginScrollView(categoryScroll, GUILayout.Width(175), GUILayout.ExpandHeight(true));
                    foreach (var value in Groups)
                    {
                        int count = Array.FindAll(matches, k => InGroup(k, value)).Length;
                        if (value == Group.Other && count == 0 && group != value) continue;
                        var row = GUILayoutUtility.GetRect(154, 30, GUILayout.Width(154), GUILayout.Height(30));
                        bool selected = group == value;
                        if (Event.current.type == EventType.Repaint)
                        {
                            bool hover = row.Contains(Event.current.mousePosition);
                            if (selected || hover)
                                EditorGUI.DrawRect(row, selected ? new Color(.22f,.40f,.63f,.85f) : new Color(.50f,.50f,.50f,.16f));
                        }
                        if (GUI.Button(row, new GUIContent("", GroupName(value)), GUIStyle.none) && !selected)
                        { group = value; scroll = Vector2.zero; }
                        GUI.Label(new Rect(row.x+7,row.y,row.width-31,row.height), GroupName(value), categoryStyle);
                        GUI.Label(new Rect(row.xMax-24,row.y+7,22,17), count.ToString(), EditorStyles.miniLabel);
                    }
                    EditorGUILayout.EndScrollView();
                }
                using (new EditorGUILayout.VerticalScope(GUILayout.ExpandWidth(true)))
                {
                    scroll = EditorGUILayout.BeginScrollView(scroll, GUILayout.ExpandHeight(true));
                    float available = Mathf.Max(150, position.width - 208);
                    int columns = Mathf.Max(1, Mathf.FloorToInt((available + 8) / (cardSize + 8)));
                    float width = Mathf.Min(cardSize + 24, (available - (columns - 1) * 8) / columns);
                    if (visible.Length == 0)
                        EditorGUILayout.HelpBox(group == Group.Favorites && string.IsNullOrWhiteSpace(query)
                            ? "Нажми звёздочку на карточке, чтобы добавить объект в избранное."
                            : "Ничего не найдено. Попробуй другое название или категорию.", MessageType.Info);
                    else
                    {
                        foreach (var section in Groups)
                        {
                            if (section == Group.All || section == Group.Favorites) continue;
                            var items = Array.FindAll(visible, k => Category(k) == section);
                            if (items.Length == 0) continue;
                            GUILayout.Space(6);
                            GUILayout.Label($"{GroupName(section)}  ·  {items.Length}", sectionLabel);
                            for (int i = 0; i < items.Length; i += columns)
                            {
                                using (new EditorGUILayout.HorizontalScope())
                                {
                                    for (int j = i; j < Mathf.Min(i + columns, items.Length); j++)
                                    {
                                        if (j > i) GUILayout.Space(4);
                                        DrawCard(items[j], width);
                                    }
                                    GUILayout.FlexibleSpace();
                                }
                                GUILayout.Space(6);
                            }
                        }
                    }
                    EditorGUILayout.EndScrollView();
                }
            }
            using (new EditorGUILayout.HorizontalScope(EditorStyles.toolbar))
            {
                GUILayout.Label($"Показано: {visible.Length} из {Kinds.Length}", EditorStyles.miniLabel);
                GUILayout.FlexibleSpace();
                int missing = 0;
                foreach (var kind in Kinds) if (!prefabs.TryGetValue(kind, out var asset) || !asset) missing++;
                if (missing > 0 && GUILayout.Button($"Создать недостающие ({missing})", EditorStyles.toolbarButton))
                { EnsureCatalog(); RefreshAssets(); }
            }
        }

        private void DrawCard(CityRoadKit.Kind kind, float width)
        {
            var prefab = prefabs.TryGetValue(kind, out var asset) ? asset : null;
            float imageHeight = width * .82f;
            var card = GUILayoutUtility.GetRect(width, imageHeight + 89, GUILayout.Width(width), GUILayout.Height(imageHeight + 89));
            var image = new Rect(card.x + 5, card.y + 5, card.width - 10, imageHeight);
            var name = new Rect(card.x + 7, image.yMax + 6, card.width - 14, 46);
            var actions = new Rect(card.x + 5, card.yMax - 25, card.width - 10, 20);
            bool favorite = favorites.Contains(kind);
            bool dark = EditorGUIUtility.isProSkin;
            if (Event.current.type == EventType.Repaint)
            {
                EditorGUI.DrawRect(card, dark ? new Color(.36f,.36f,.36f) : new Color(.66f,.66f,.66f));
                EditorGUI.DrawRect(new Rect(card.x+1, card.y+1, card.width-2, card.height-2), dark ? new Color(.23f,.23f,.23f) : new Color(.89f,.89f,.89f));
                EditorGUI.DrawRect(image, dark ? new Color(.16f,.17f,.18f) : new Color(.76f,.79f,.81f));
                if (prefab)
                {
                    var preview = AssetPreview.GetAssetPreview(prefab);
                    if (preview) GUI.DrawTexture(image, preview, ScaleMode.ScaleToFit, true);
                    else
                    {
                        int id = prefab.GetInstanceID();
                        if (!previewRequests.TryGetValue(id, out double requested))
                            previewRequests[id] = requested = EditorApplication.timeSinceStartup;
                        bool loading = AssetPreview.IsLoadingAssetPreview(id) || EditorApplication.timeSinceStartup - requested < 5;
                        previewPending |= loading;
                        var thumbnail = AssetPreview.GetMiniThumbnail(prefab);
                        if (thumbnail) GUI.DrawTexture(new Rect(image.center.x-24,image.center.y-30,48,48), thumbnail, ScaleMode.ScaleToFit, true);
                        GUI.Label(new Rect(image.x,image.yMax-23,image.width,20), loading ? "Загрузка превью…" : "Нет 3D-превью", EditorStyles.centeredGreyMiniLabel);
                    }
                }
                else GUI.Label(image, "Префаб отсутствует", EditorStyles.centeredGreyMiniLabel);
            }
            GUI.Label(name, new GUIContent(CityRoadKit.Label(kind), CityRoadKit.Label(kind)), cardLabel);
            var star = new Rect(image.xMax - 26, image.y + 3, 23, 23);
            if (GUI.Button(star, new GUIContent(favorite ? "★" : "☆", favorite ? "Убрать из избранного" : "В избранное"), EditorStyles.miniButton)) ToggleFavorite(kind);
            var ev = Event.current;
            bool canPlace = prefab && !EditorApplication.isPlayingOrWillChangePlaymode;
            if (canPlace)
            {
                EditorGUIUtility.AddCursorRect(image, MouseCursor.Pan);
                if (ev.type == EventType.MouseDown && ev.button == 0 && image.Contains(ev.mousePosition) && !star.Contains(ev.mousePosition))
                {
                    if (ev.clickCount == 2) { dragKind = null; Place(kind); }
                    else { dragKind = kind; dragStart = GUIUtility.GUIToScreenPoint(ev.mousePosition); }
                    ev.Use();
                }
            }
            using (new EditorGUI.DisabledScope(!canPlace))
                if (GUI.Button(new Rect(actions.x, actions.y, actions.width - 60, actions.height), "В сцену")) Place(kind);
            using (new EditorGUI.DisabledScope(!prefab))
                if (GUI.Button(new Rect(actions.xMax - 56, actions.y, 56, actions.height), "Найти"))
                { Selection.activeObject = prefab; EditorGUIUtility.PingObject(prefab); }
        }

        private void HandleDrag()
        {
            var ev = Event.current;
            if (ev.rawType == EventType.MouseUp || ev.type == EventType.MouseDown || EditorApplication.isPlayingOrWillChangePlaymode)
                dragKind = null;
            if (ev.type != EventType.MouseDrag || !dragKind.HasValue || (GUIUtility.GUIToScreenPoint(ev.mousePosition) - dragStart).sqrMagnitude < 16) return;
            var kind = dragKind.Value;
            dragKind = null;
            if (!prefabs.TryGetValue(kind, out var prefab) || !prefab) return;
            DragAndDrop.PrepareStartDrag();
            DragAndDrop.objectReferences = new UnityEngine.Object[] { prefab };
            DragAndDrop.paths = new[] { AssetDatabase.GetAssetPath(prefab) };
            DragAndDrop.StartDrag(CityRoadKit.Label(kind));
            ev.Use();
        }

        [MenuItem("pAnos/Кемерово/Обслуживание/Создать недостающие префабы")]
        public static void EnsureCatalog()
        {
            if(!AssetDatabase.IsValidFolder(Root))AssetDatabase.CreateFolder("Assets/Resources","RoadKit");
            if(!AssetDatabase.IsValidFolder(Root+"/Materials"))AssetDatabase.CreateFolder(Root,"Materials");
            var palette=Array.ConvertAll(MaterialNames,n=>AssetDatabase.LoadAssetAtPath<Material>($"Assets/City/{n}.mat"));
            var physics=Array.ConvertAll(PhysicsNames,n=>AssetDatabase.LoadAssetAtPath<PhysicsMaterial>($"Assets/City/Surface-{n}.physicMaterial"));
            if(Array.Exists(palette,m=>!m))throw new InvalidDataException("Нет материалов базовой карты.");
            Material Resolve(CityRoadKit.Style style)
            {
                string file=$"{Root}/Materials/{style}.mat";
                var mat=AssetDatabase.LoadAssetAtPath<Material>(file);
                if(mat)return mat;
                mat=new Material(palette[CityRoadKit.PaletteIndex(style)]){name=style.ToString(),color=CityRoadKit.Tint(style)};
                AssetDatabase.CreateAsset(mat,file);return mat;
            }
            int created=0;
            foreach(CityRoadKit.Kind kind in Enum.GetValues(typeof(CityRoadKit.Kind)))
            {
                string asset=$"{Root}/{kind}.prefab";
                if(AssetDatabase.LoadAssetAtPath<GameObject>(asset))continue; // Never replace a manually edited prefab.
                var obj=CityRoadKit.Build(kind,palette,physics,Resolve);
                try {PrefabUtility.SaveAsPrefabAsset(obj,asset);created++;}
                finally {DestroyImmediate(obj);}
            }
            AssetDatabase.SaveAssets();
            Debug.Log($"ROAD_KIT_PASS: каталог {Enum.GetValues(typeof(CityRoadKit.Kind)).Length} элементов; создано {created}.");
        }

        private static void Place(CityRoadKit.Kind kind)
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)return;
            var prefab=AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/{kind}.prefab");
            if(!prefab){EnsureCatalog();prefab=AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/{kind}.prefab");}
            var obj=(GameObject)PrefabUtility.InstantiatePrefab(prefab);
            var view=SceneView.lastActiveSceneView;
            Vector3 position=view?view.pivot:Vector3.zero;
            if(Physics.Raycast(new Vector3(position.x,position.y+150,position.z),Vector3.down,out var hit,300))
                position.y=hit.point.y;
            obj.transform.position=position;
            obj.name=CityRoadKit.Label(kind);
            Undo.RegisterCreatedObjectUndo(obj,"Разместить дорожный элемент");
            Selection.activeGameObject=obj;
            EditorSceneManager.MarkSceneDirty(obj.scene);
            SceneView.RepaintAll();
        }

        [MenuItem("pAnos/Кемерово/Проверки/Каталог объектов")]
        public static void Verify()
        {
            EnsureCatalog();
            foreach(CityRoadKit.Kind kind in Enum.GetValues(typeof(CityRoadKit.Kind)))
            {
                var prefab=AssetDatabase.LoadAssetAtPath<GameObject>($"{Root}/{kind}.prefab");
                if(!prefab||prefab.GetComponentsInChildren<MeshRenderer>().Length==0)
                    throw new InvalidDataException($"Пустой префаб {kind}.");
                foreach(var renderer in prefab.GetComponentsInChildren<MeshRenderer>())
                    if(!renderer.sharedMaterial||!AssetDatabase.Contains(renderer.sharedMaterial))
                        throw new InvalidDataException($"Нет сохранённого материала {kind}.");
            }
            Debug.Log("ROAD_KIT_VERIFY_PASS: все префабы сохранены, имеют геометрию и материалы.");
        }
    }
}

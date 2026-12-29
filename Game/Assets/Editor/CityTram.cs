using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Edge = Panos.City.TramNetwork.Edge;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        const string TrackAsset = "Assets/Resources/Kemerovo/TramNetwork.asset";
        TramNetwork tracks;
        TramVisual trackPreview;
        TramNetwork.Curve[] paths;
        readonly List<Vector3> sketchRails = new();
        readonly Edge defaults = new();
        int rail, railTool, snapFrom = -1, snapTo = -1;
        float offsetRails, intervalRails = 3.4f, liftRails = .1f, forkRadius = 35, forkAngle = 35, forkAt = .5f;
        bool pairRails, forkLeft, handlesCurve, editEnd;
        float tangentArm=.33f;
        int pairedRail=-1;float pairDistance=3.4f;
        static readonly string[] Beds = { "Асфальт", "Бетонные плиты", "Щебень", "Трава", "Депо", "Обособленный" };

        [System.NonSerialized] EditorWindow railDragOwner;

        void BeginRailDrag(EditorWindow owner, string title, int sharedNode = -1)
        {
            if (railDragOwner) return;
            Undo.RegisterCompleteObjectUndo(tracks, title);
            trackPreview.BeginDrag(rail, sharedNode);
            railDragOwner = owner;
        }

        void PreviewRailDrag()
        {
            trackPreview.UpdateDrag();
            Repaint();
            SceneView.RepaintAll();
        }

        void EndRailGesture(EditorWindow owner, Event input)
        {
            if (railDragOwner != owner) return;
            if (input.rawType == EventType.MouseUp || (input.rawType == EventType.Ignore && GUIUtility.hotControl == 0) ||
                (input.rawType == EventType.KeyDown && input.keyCode == KeyCode.Escape))
                FinishRailDrag();
        }

        void FinishRailDrag()
        {
            if (!railDragOwner) return;
            railDragOwner = null;
            ChangedRails();
        }

        void DropRailPreview()
        {
            if (railDragOwner)
            {
                railDragOwner = null;
                if (tracks) AssetDatabase.SaveAssetIfDirty(tracks);
            }
            if(tracks) tracks.InvalidateCaches();
            trackPreview?.Dispose();
            trackPreview = null;
            paths = null;
            freeBoundsSource = freeBoundsStamp = null;
            freeBounds = null;
        }

        void ReadRails()
        {
            if (!tracks) tracks = AssetDatabase.LoadAssetAtPath<TramNetwork>(TrackAsset);
            if (!tracks) return;
            if (paths == null)
            {
                paths = tracks.Bake();
                trackPreview = new TramVisual(tracks,paths);
            }
            rail = Mathf.Clamp(rail, 0, Mathf.Max(0, paths.Length - 1));
        }

        void BeginTrackEdit(string title)
        {
            if (!tracks)
            {
                tracks = CreateInstance<TramNetwork>();
                AssetDatabase.CreateAsset(tracks, TrackAsset);
            }
            FinishRailDrag();
            Undo.RecordObject(tracks, title);
        }

        void ChangedRails()
        {
            EditorUtility.SetDirty(tracks);
            AssetDatabase.SaveAssetIfDirty(tracks);
            DropRailPreview();
            Repaint();
            SceneView.RepaintAll();
        }

        void CancelRails()
        {
            sketchRails.Clear();
            snapFrom = snapTo = -1;
        }

        void RailProfile(Edge edge)
        {
            edge.bed = (TramNetwork.Bed)EditorGUILayout.Popup("Основание", (int)edge.bed, Beds);
            edge.surfaceTransition=EditorGUILayout.Slider("Переход основания, м",edge.SurfaceTransition,.5f,8f);
            edge.limit = EditorGUILayout.Slider("Рекомендация, км/ч", edge.limit, 5, 80);
            edge.width = EditorGUILayout.Slider("Головка, мм", edge.width * 1000, 45, 95) / 1000;
            edge.rust = EditorGUILayout.Slider("Ржавчина", edge.rust, 0, 1);
            if (edge.bed is TramNetwork.Bed.Ballast or TramNetwork.Bed.Separate)
                edge.spacing = EditorGUILayout.Slider("Шаг шпал, м", edge.spacing, .4f, 1.2f);
            else edge.groove = EditorGUILayout.Slider("Желоб, мм", edge.groove * 1000, 20, 65) / 1000;
        }

        void DropTracks()
        {
            if (sketchRails.Count < 2) return;
            if (sketchRails.Any(p => !world.HasCell(world.CellAt(p))))
            {
                ShowNotification(new GUIContent("Точки вне карты")); return;
            }
            BeginTrackEdit("Укладка рельсов");
            float half = pairRails ? intervalRails / 2 : 0;
            int first = tracks.Lay(sketchRails, offsetRails + half, defaults, snapFrom, snapTo);
            if (pairRails)
            {
                sketchRails.Reverse();
                tracks.Lay(sketchRails, half - offsetRails, defaults);
            }
            if (first >= 0) rail = first;
            CancelRails();
            railTool = 0;
            ChangedRails();
        }

        void TrackPanel()
        {
            ReadRails();
            int next = GUILayout.Toolbar(railTool, new[] { "Правка", "По точкам", "По дороге" });
            if (railTool != next) { railTool = next; CancelRails(); SceneView.RepaintAll(); }
            GUILayout.Label("Колея 1 524 мм   ·   " + (paths?.Length ?? 0) + " участков", EditorStyles.boldLabel);
            if (railTool != 0)
            {
                using (new EditorGUI.DisabledScope(sketchRails.Count > 0 && railTool == 1))
                {
                    pairRails = EditorGUILayout.Toggle("Встречный путь", pairRails);
                    if (pairRails) intervalRails = EditorGUILayout.Slider("Междупутье, м", intervalRails, 2.9f, 8);
                    offsetRails = EditorGUILayout.Slider("Вправо от оси, м", offsetRails, -16, 16);
                    liftRails = EditorGUILayout.FloatField("Над землёй, м", liftRails);
                }
                RailProfile(defaults);
                GUILayout.Label(railTool == 1 ?
                    "Клик — точка. Начало и конец одиночного пути без смещения прилипают к узлам в радиусе 2 м. Enter — уложить, Esc — отменить." :
                    "Щёлкни по дороге в Scene. Используется ось выбранного участка. Проверь смещение и высоту перед укладкой.", EditorStyles.wordWrappedMiniLabel);
                if (railTool == 2)
                {
                    var chunk = world.LoadedChunk(cell);
                    var road = chunk?.Roads.Find(r => r.Id == roadId);
                    sketchRails.Clear();
                    if (road != null)
                    {
                        GUILayout.Label($"Дорога {road.Id}   ·   {road.Width:F1} м");
                        foreach (var p in road.Route) sketchRails.Add(chunk.transform.position + p + Vector3.up * liftRails);
                        if (Mathf.Abs(offsetRails) + (pairRails ? intervalRails * .5f : 0) + 1.4f > road.Width * .5f)
                            EditorGUILayout.HelpBox("Путь выходит за границу полотна.", MessageType.Warning);
                    }
                }
                else if (sketchRails.Count > 0 && GUILayout.Button("Убрать последнюю точку"))
                {
                    sketchRails.RemoveAt(sketchRails.Count - 1);
                    snapTo = -1; if (sketchRails.Count == 0) snapFrom = -1;
                }
                using (new EditorGUI.DisabledScope(sketchRails.Count < 2))
                    if (GUILayout.Button("Уложить пути")) DropTracks();
                if (GUI.changed) SceneView.RepaintAll();
                return;
            }
            if (paths == null || paths.Length == 0)
            {
                EditorGUILayout.HelpBox("Выбери «По точкам» или «По дороге». Для пробной поездки нужен путь от 13 м.", MessageType.Info);
                return;
            }
            if(GUILayout.Button("Выбрать южное трамвайное кольцо"))
            {
                int first=tracks.edges.FindIndex(e=>e.route==TramNetwork.SouthernCounterLoop);
                if(first>=0)
                {
                    rail=first;pairedRail=-1;var c=paths[first];
                    var view=SceneView.lastActiveSceneView;
                    if(view)view.LookAt(c.At(c.Length*.5f),Quaternion.Euler(65,0,0),45);
                    SceneView.RepaintAll();
                }
                else ShowNotification(new GUIContent("В этой сети нет южного кольца"));
            }
            if (FreePointPanel()) return;
            int pick = EditorGUILayout.IntSlider("Участок", rail + 1, 1, paths.Length) - 1;
            if (pick != rail) { rail = pick; pairedRail=-1; SceneView.RepaintAll(); }
            var edge = tracks.edges[rail];
            var curve = paths[rail];
            if(edge.route==TramNetwork.KemerovoRoute)
                GUILayout.Label("Маршрут №10 · редактируемый путь",EditorStyles.boldLabel);
            else if(edge.route==TramNetwork.SouthernCounterLoop)
                GUILayout.Label("Южное встречное кольцо · редактируемый путь",EditorStyles.boldLabel);
            if(edge.crossings is {Length:>0})
                EditorGUILayout.HelpBox("Здесь встроенный переезд: головка рельса плавно опускается до полотна дороги, балласт и шпалы утоплены под ним.",MessageType.Info);
            if(edge.authoredStage!=0)
            {
                string layer=edge.authoredStage switch
                {
                    1=>"Радуга — южный участок 243 м",
                    2=>"Цимлянская — перекрёсток 157 м",
                    _=>"Шахтёров — южное продолжение 275 м"
                };
                EditorGUILayout.HelpBox("Здесь видимые рельсы совпадают с готовой детализацией дороги. Для правки формы и профиля отключи «"+layer+"» в pAnos → Кемерово → Детализация. Контактная сеть — отдельный слой по исходной геометрии маршрута.",MessageType.Info);
            }
            string radiusText = curve.radius > 10000 ? "прямой" : $"R ≈ {curve.radius:F1} м";
            GUILayout.Label($"{curve.Length:F1} м   ·   {radiusText}   ·   уклон до {curve.grade * 100:F1}%");
            if (curve.radius < 18 || curve.grade > .08f)
                EditorGUILayout.HelpBox("Крутой поворот или уклон. Проверь проезд на малой скорости.", MessageType.Warning);
            if (GUILayout.Button("Показать участок в Scene"))
            {
                var view = SceneView.lastActiveSceneView;
                if (view) view.LookAt(curve.At(curve.Length / 2), Quaternion.Euler(65, 0, 0), Mathf.Clamp(curve.Length * .6f, 20, 300));
            }
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button(tracks.start == rail ? "✓ Старт" : "Сделать стартом"))
                {
                    BeginTrackEdit("Старт трамвая"); tracks.start = rail; ChangedRails(); return;
                }
                if (GUILayout.Button("▶ Проехать отсюда"))
                {
                    SessionState.SetInt(TramDriver.PlayKey, rail);
                    EditorApplication.EnterPlaymode(); return;
                }
            }
            GUILayout.Label("В Play клавиша T открывает выбор маршрута и старта. W / S — тяга и тормоз, A / D — стрелка.", EditorStyles.wordWrappedMiniLabel);
            var settings = edge.Copy();
            EditorGUI.BeginChangeCheck();
            RailProfile(settings);
            if (EditorGUI.EndChangeCheck())
            {
                if (GUIUtility.hotControl != 0 && settings.bed == edge.bed)
                {
                    BeginRailDrag(this, "Профиль пути");
                    tracks.edges[rail] = settings;
                    PreviewRailDrag();
                }
                else
                {
                    BeginTrackEdit("Профиль пути");
                    tracks.edges[rail] = settings;
                    ChangedRails();
                }
                return;
            }
            GUILayout.Label("Согласование двух путей",EditorStyles.boldLabel);
            using(new EditorGUILayout.HorizontalScope())
            {
                pairedRail=EditorGUILayout.IntField("Соседний участок №",pairedRail+1)-1;
                if(GUILayout.Button("Найти встречный"))
                {
                    pairedRail=-1;float best=12f;
                    var p=curve.At(curve.Length*.5f);
                    for(int i=0;i<paths.Length;i++)
                    {
                        if(i==rail)continue;var other=paths[i];float d=float.PositiveInfinity;
                        for(int j=1;j<other.points.Length;j++)d=Mathf.Min(d,HandleUtility.DistancePointToLineSegment(p,other.points[j-1],other.points[j]));
                        if(d>=best||!tracks.CanAlignPair(rail,i))continue;best=d;pairedRail=i;
                    }
                    if(pairedRail<0)ShowNotification(new GUIContent("Нет безопасного соседнего участка."));
                }
            }
            pairDistance=EditorGUILayout.Slider("Междупутье, м",pairDistance,2.9f,8);
            bool safePair=pairedRail>=0&&pairedRail<paths.Length&&pairedRail!=rail&&tracks.CanAlignPair(rail,pairedRail);
            using(new EditorGUI.DisabledScope(!safePair))
            {
                if(GUILayout.Button("Выровнять пару"))
                {
                    BeginTrackEdit("Одинаковое междупутье");
                    if(tracks.AlignPair(rail,pairedRail,pairDistance)){ChangedRails();return;}
                    ShowNotification(new GUIContent("Нельзя выровнять этот стык без нарушения соседних путей."));
                }
                bool flat= safePair && edge.authoredStage==0 && tracks.edges[pairedRail].authoredStage==0 &&
                    Mathf.Abs(tracks.nodes[edge.a].point.y-.1f)<.15f&&Mathf.Abs(tracks.nodes[edge.b].point.y-.1f)<.15f&&
                    Mathf.Abs(tracks.nodes[tracks.edges[pairedRail].a].point.y-.1f)<.15f&&Mathf.Abs(tracks.nodes[tracks.edges[pairedRail].b].point.y-.1f)<.15f;
                using(new EditorGUI.DisabledScope(!flat))
                    if(GUILayout.Button("Одинаковое основание пары"))
                    {
                        BeginTrackEdit("Согласовать основание встречных путей");
                        var mate=tracks.edges[pairedRail];mate.bed=edge.bed;mate.surfaceTransition=edge.SurfaceTransition;ChangedRails();return;
                    }
            }
            if(!safePair)GUILayout.Label("Выбери обычный соседний встречный путь. Стрелки, тупики и небезопасные стыки не меняются.",EditorStyles.wordWrappedMiniLabel);
            editEnd = GUILayout.Toolbar(editEnd ? 1 : 0, new[] { "Начало", "Конец" }) == 1;
            int id = editEnd ? edge.b : edge.a;
            var point = tracks.nodes[id].point;
            var pos = EditorGUILayout.Vector3Field("Координаты узла, м", point);
            if (pos != point && CanMoveNode(id, pos))
            {
                if (GUIUtility.hotControl != 0 && Event.current.rawType == EventType.MouseDrag)
                {
                    BeginRailDrag(this, "Координаты пути", id);
                    tracks.nodes[id].point = pos;
                    PreviewRailDrag();
                }
                else
                {
                    BeginTrackEdit("Координаты пути");
                    tracks.nodes[id].point = pos;
                    ChangedRails();
                }
                return;
            }
            handlesCurve = EditorGUILayout.ToggleLeft("Редактировать изгиб за оранжевые точки", handlesCurve);
            GUILayout.Label("Плавный стык",EditorStyles.boldLabel);
            tangentArm=EditorGUILayout.Slider("Длина касательных, %",tangentArm*100,15,45)/100;
            bool simpleJoint=tracks.edges.Count(e=>e.a==id)==1&&tracks.edges.Count(e=>e.b==id)==1;
            using(new EditorGUI.DisabledScope(!simpleJoint))
                if(GUILayout.Button("Сгладить стык"))
                {
                    BeginTrackEdit("Плавный стык трамвайных путей");
                    if(tracks.SmoothJoint(id,tangentArm)){ChangedRails();return;}
                    ShowNotification(new GUIContent("Стык нельзя сгладить без изменения развилки."));
                }
            if(!simpleJoint)GUILayout.Label("Сглаживание касательных доступно в обычном стыке двух участков, не на стрелке или тупике.",EditorStyles.wordWrappedMiniLabel);
            if (GUILayout.Button("Выпрямить участок"))
            {
                BeginTrackEdit("Прямой путь");
                edge.from = (tracks.nodes[edge.b].point - tracks.nodes[edge.a].point) / 3;
                edge.to = -edge.from; ChangedRails(); return;
            }
            if (tracks.Out(id, true) >= 0)
            {
                int main = tracks.Out(id), branch = tracks.Out(id, true);
                int active = GUILayout.Toolbar(tracks.nodes[id].second ? 1 : 0, new[] { "→ Путь " + (main + 1), "→ Путь " + (branch + 1) });
                if ((active == 1) != tracks.nodes[id].second)
                {
                    BeginTrackEdit("Перевод стрелки"); tracks.nodes[id].second = active == 1; ChangedRails(); return;
                }
            }
            if (editEnd && tracks.Out(id) < 0 && GUILayout.Button("Продолжить от конца"))
            {
                CancelRails(); railTool = 1; pairRails = false; offsetRails = 0;
                snapFrom = id; sketchRails.Add(point); liftRails = point.y;
            }
            GUILayout.Label("Новая стрелка", EditorStyles.boldLabel);
            forkAt = EditorGUILayout.Slider("Положение, %", forkAt * 100, 2, 98) / 100;
            forkLeft = GUILayout.Toolbar(forkLeft ? 0 : 1, new[] { "Налево", "Направо" }) == 0;
            forkRadius = EditorGUILayout.Slider("Радиус, м", forkRadius, 12, 150);
            forkAngle = EditorGUILayout.Slider("Угол, °", forkAngle, 8, 90);
            var split = tracks.Point(edge, forkAt);
            using (new EditorGUI.DisabledScope(Vector3.Distance(split, tracks.nodes[edge.a].point) < .5f ||
                Vector3.Distance(split, tracks.nodes[edge.b].point) < .5f))
            using (new EditorGUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Разделить"))
                {
                    BeginTrackEdit("Разделить путь"); tracks.Split(rail, forkAt); ChangedRails(); return;
                }
                if (GUILayout.Button("Добавить стрелку"))
                {
                    BeginTrackEdit("Стрелка");
                    int junction = tracks.Split(rail, forkAt);
                    tracks.Branch(junction, forkRadius, forkLeft ? -forkAngle : forkAngle, edge);
                    editEnd = true; ChangedRails(); return;
                }
            }
            if (GUILayout.Button("Удалить выбранный участок"))
            {
                BeginTrackEdit("Удаление пути");
                tracks.edges.RemoveAt(rail);
                if (tracks.start > rail) tracks.start--;
                else if (tracks.start == rail) tracks.start = 0;
                tracks.nodes[edge.a].second = false;
                ChangedRails();
            }
            if (GUI.changed) SceneView.RepaintAll();
        }

        bool CanMoveNode(int nodeId, Vector3 p) => float.IsFinite(p.sqrMagnitude) && world.HasCell(world.CellAt(p)) &&
            !tracks.edges.Any(e => (e.a == nodeId || e.b == nodeId) && Vector3.Distance(p, tracks.nodes[e.a == nodeId ? e.b : e.a].point) < .2f);

        // A tram preview selects a source road without starting a road drag or inserting a node.
        // Prefer the actual clicked road face from the detailed road layers; retain the
        // original nearest-route selection for base geometry without a face mapping.
        void PickRailRoad(CityChunk chunk, RaycastHit hit)
        {
            cell = chunk.Cell;
            roadId = null;
            node = -1;
            if (chunk.TryRoadFace(hit, out var selected, out _) &&
                chunk.Roads.Any(road => road.Id == selected.Id))
            {
                roadId = selected.Id;
                return;
            }
            float closest = 16;
            foreach (var road in chunk.Roads)
            {
                var route = road.Route;
                for (int i = 0; i + 1 < route.Length; i++)
                {
                    float distance = HandleUtility.DistancePointToLineSegment(hit.point,
                        chunk.transform.TransformPoint(route[i]), chunk.transform.TransformPoint(route[i + 1]));
                    if (distance >= closest) continue;
                    closest = distance;
                    roadId = road.Id;
                }
            }
        }

        void TracksScene(SceneView view, Ray ray)
        {
            ReadRails();
            var ev = Event.current;
            if (ev.type == EventType.Layout) HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if (ev.type == EventType.KeyDown && ev.keyCode == KeyCode.Escape)
            {
                CancelRails(); railTool = 0; ev.Use(); Repaint(); return;
            }
            if (ev.type == EventType.KeyDown && ev.keyCode == KeyCode.Return && railTool == 1)
            {
                DropTracks(); ev.Use(); Repaint(); return;
            }
            if (railTool==0 && freeRailMode && paths is { Length: >0 })
            {
                FreePointScene(view,ray);return;
            }
            if (ev.type == EventType.MouseMove && railTool != 0) view.Repaint();
            if (railTool == 0 && paths is { Length: > 0 })
            {
                var e = tracks.edges[rail];
                int id = editEnd ? e.b : e.a;
                var origin = tracks.nodes[id].point;
                var handle = origin + (handlesCurve ? (editEnd ? e.to : e.from) : Vector3.zero);
                if (handlesCurve)
                {
                    Handles.color = new Color(1, .55f, 0); Handles.DrawDottedLine(origin, handle, 4);
                    if (ev.type == EventType.Repaint) Handles.SphereHandleCap(0, handle, Quaternion.identity, HandleUtility.GetHandleSize(handle) * .17f, ev.type);
                }
                EditorGUI.BeginChangeCheck();
                var moved = Handles.PositionHandle(handle, Quaternion.identity);
                if (EditorGUI.EndChangeCheck() && (handlesCurve ? (moved - origin).magnitude > .1f : CanMoveNode(id, moved)))
                {
                    BeginRailDrag(view, "Изгиб пути", handlesCurve ? -1 : id);
                    if (!handlesCurve) tracks.nodes[id].point = moved;
                    else if (editEnd) e.to = moved - origin;
                    else e.from = moved - origin;
                    PreviewRailDrag(); return;
                }
                if (ev.type == EventType.Repaint)
                {
                    Handles.color = Color.cyan;
                    Handles.DrawAAPolyLine(4, paths[rail].points);
                    var p = tracks.Point(e, forkAt);
                    Handles.color = Color.yellow;
                    Handles.SphereHandleCap(0, p, Quaternion.identity, HandleUtility.GetHandleSize(p) * .17f, ev.type);
                    Handles.ArrowHandleCap(0, p, Quaternion.LookRotation(tracks.Point(e, forkAt + .01f) - p), HandleUtility.GetHandleSize(p) * .8f, ev.type);
                    for (int i = 0; i < tracks.nodes.Count; i++)
                    {
                        if (tracks.Out(i, true) < 0) continue;
                        int exit = tracks.Next(i);
                        Handles.color = Color.green; Handles.DrawAAPolyLine(5, paths[exit].points);
                        Handles.Label(tracks.nodes[i].point + Vector3.up, $"Стрелка → {exit + 1}");
                    }
                }
            }
            var ground = GroundUnder(ray);
            if (ev.type == EventType.Repaint && railTool != 0 && sketchRails.Count > 0)
            {
                Handles.color = Color.cyan;
                Vector3[] line = sketchRails.ToArray();
                if (railTool == 1 && ground.HasValue) line = line.Append(ground.Value + Vector3.up * liftRails).ToArray();
                for (int sign = 1; sign >= (pairRails ? -1 : 1); sign -= 2)
                {
                    var preview = new Vector3[line.Length];
                    for (int i = 0; i < line.Length; i++) preview[i] = line[i] + Vector3.Cross(Vector3.up, line[Mathf.Min(i + 1, line.Length - 1)] - line[Mathf.Max(0, i - 1)]).normalized * (offsetRails + (pairRails ? sign * intervalRails / 2 : 0));
                    if (preview.Length > 1) Handles.DrawAAPolyLine(4, preview);
                }
            }
            if (ev.type != EventType.MouseDown || ev.button != 0 || GUIUtility.hotControl != 0) return;
            if (railTool == 2)
            {
                if (Physics.Raycast(ray, out var hit, 10000) && hit.collider.GetComponentInParent<CityChunk>() is CityChunk chunk)
                    PickRailRoad(chunk, hit);
            }
            else if (railTool == 1 && ground.HasValue)
            {
                var p = ground.Value + Vector3.up * liftRails;
                if (!pairRails && offsetRails == 0 && tracks && !ev.shift)
                {
                    int best = -1; float distance = 2;
                    foreach (var edge in tracks.edges)
                        foreach (int id in new[] { edge.a, edge.b })
                        {
                            if (sketchRails.Count == 0 && tracks.Out(id, true) >= 0) continue;
                            float d = Vector3.Distance(p, tracks.nodes[id].point);
                            if (d < distance) { distance = d; best = id; }
                        }
                    if (best >= 0)
                    {
                        p = tracks.nodes[best].point;
                        if (sketchRails.Count == 0) snapFrom = best;
                        else snapTo = best;
                    }
                }
                if (sketchRails.Count == 0 || Vector3.Distance(sketchRails[^1], p) > .5f) sketchRails.Add(p);
                if (snapTo >= 0 && sketchRails.Count > 1) DropTracks();
            }
            else if (paths != null)
            {
                float best = 15;
                for (int i = 0; i < paths.Length; i++)
                {
                    var pts = paths[i].points;
                    for (int j = 1; j < pts.Length; j++)
                    {
                        float d = HandleUtility.DistanceToLine(pts[j - 1], pts[j]);
                        if (d < best) { best = d; rail = i; editEnd = j > pts.Length / 2; }
                    }
                }
            }
            ev.Use(); Repaint(); view.Repaint();
        }
    }
}

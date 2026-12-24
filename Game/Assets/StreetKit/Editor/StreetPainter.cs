using UnityEngine;
using UnityEditor;
using UnityEngine.SceneManagement;
using System;
using System.IO;
using System.Linq;

namespace Panos.Editor
{
    internal sealed class StreetPainter : EditorWindow
    {
        const string Folder="Assets/Resources/StreetLayouts";
        const string Kit="Assets/StreetKit/Props/";
        GameObject[] palette=Array.Empty<GameObject>();
        string search="";
        int selected=-1, editGroup=-1;
        bool rotate;
        bool HasSelection => layer && selected>=0 && selected<layer.items.Count;
        readonly StreetPreview preview=new();
        DistrictData district;
        StreetLayout layer;
        GameObject model;
        int location;
        float yaw, offset;
        bool placing;
        [SerializeField] bool mapOnly;
        Vector3 focus;
        Vector2 scroll;
        string error;
        string LayerPath => Folder+"/Props_"+string.Concat(Environment.UserName.Select(c=>char.IsLetterOrDigit(c)||c=='-'?c:'_'))+".asset";

        [MenuItem("pAnos/Расстановка объектов")]
        public static void Open()
        {
            var window=GetWindow<StreetPainter>("Расстановка");
            window.minSize=new Vector2(280,380);
            window.mapOnly=false;
            window.titleContent=new GUIContent("Расстановка");
            if(Ready && !window.preview.Active) window.Jump();
        }
        [MenuItem("pAnos/Предпросмотр карты")]
        public static void OpenMap()
        {
            OpenMap(false);
        }
        internal static void OpenMap(bool reload)
        {
            var window=GetWindow<StreetPainter>("Предпросмотр карты");
            if(reload) window.Stop();
            window.minSize=new Vector2(280,240);
            window.mapOnly=true;
            window.placing=false;
            window.preview.SetGhost(null);
            window.titleContent=new GUIContent("Предпросмотр карты");
            if(Ready && !window.preview.Active) window.Jump();
        }
        static bool Ready => !EditorApplication.isPlayingOrWillChangePlaymode &&
            SceneManager.GetActiveScene().path=="Assets/Scenes/Rudnichny.unity" &&
            UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage()==null;

        void OnEnable()
        {
            SceneView.duringSceneGui+=Draw;
            Undo.undoRedoPerformed+=Restored;
            EditorApplication.playModeStateChanged+=Mode;
            EditorApplication.update+=Watch;
        }
        void OnDisable()
        {
            SceneView.duringSceneGui-=Draw;
            Undo.undoRedoPerformed-=Restored;
            EditorApplication.playModeStateChanged-=Mode;
            EditorApplication.update-=Watch;
            Stop();
        }
        void Mode(PlayModeStateChange change){ Stop(); }
        void Watch(){ if(preview.Active && !Ready) Stop(); }
        void Stop(){ FinishEdit();selected=-1;placing=false;preview.Dispose();SceneView.RepaintAll();Repaint(); }

        void Jump()
        {
            district=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
            var p=district.spawns[location];
            focus=new Vector3(p.x,district.Height(p.x,p.z)+p.lift,p.z);
            ShowArea(focus,p.yaw);
        }
        void ShowArea(Vector3 center,float angle)
        {
            FinishEdit();selected=-1;placing=false;preview.SetGhost(null);error=null;
            try
            {
                layer=AssetDatabase.LoadAssetAtPath<StreetLayout>(LayerPath);
                palette=AssetDatabase.FindAssets("t:Prefab",new[]{Kit.TrimEnd('/')})
                    .Select(g=>AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(g)))
                    .Where(p=>p).OrderBy(p=>p.name).ToArray();
                if(!preview.Active)
                {
                    preview.Load(district);
                    preview.Refresh();
                }
                MoveCamera(center,angle);
                preview.LightSceneViews();
            }
            catch(Exception e){ Stop();error=e.Message;Debug.LogException(e); }
        }
        internal static void MoveCamera(Vector3 center,float angle,float size=19,float pitch=43)
        {
            var view=SceneView.lastActiveSceneView ?? GetWindow<SceneView>();
            var settings=view.cameraSettings;
            settings.dynamicClip=false;settings.farClip=30000;
            view.cameraSettings=settings;
            view.orthographic=false;
            view.LookAtDirect(center,Quaternion.Euler(pitch,angle,0),size);
            view.Show();view.Repaint();
        }

        void SelectModel(GameObject value)
        {
            FinishEdit();selected=-1;
            model=value;
            placing=model!=null;
            preview.SetGhost(model);
            SceneView.RepaintAll();
        }

        void OnGUI()
        {
            if(!Ready)
            {
                EditorGUILayout.HelpBox("Останови Play и открой сцену Rudnichny.",MessageType.Info);
                return;
            }
            scroll=EditorGUILayout.BeginScrollView(scroll);
            if(mapOnly) EditorGUILayout.HelpBox("Вся карта загружается один раз. Выбор точки перемещает только камеру. Можно свободно летать: правая кнопка мыши + WASD.",MessageType.Info);
            GUILayout.Label("Переместиться к точке",EditorStyles.boldLabel);
            if(district!=null)
            {
                EditorGUI.BeginChangeCheck();
                location=EditorGUILayout.Popup(location,district.spawns.Select(p=>p.name).ToArray());
                if(EditorGUI.EndChangeCheck()) Jump();
            }
            if(GUILayout.Button(preview.Active?"Перейти к выбранной точке":"Загрузить всю карту",GUILayout.Height(26))) Jump();
            if(error!=null) EditorGUILayout.HelpBox(error,MessageType.Warning);
            if(preview.Active)
            {
                GUILayout.Label("Вся карта · "+preview.MeshCount+" сеток",EditorStyles.miniLabel);
                if(GUILayout.Button("Обзор всей карты"))
                {
                    var e=district.extent;
                    MoveCamera(new Vector3((e[0]+e[2])*.5f,0,(e[1]+e[3])*.5f),0,
                        Mathf.Max(e[2]-e[0],e[3]-e[1])*.6f,65);
                }
                if(mapOnly)
                {
                    if(GUILayout.Button("Перейти к расстановке объектов"))
                    {
                        mapOnly=false;
                        titleContent=new GUIContent("Расстановка");
                        Repaint();
                    }
                }
                else
                {
                    GUILayout.Space(8);
                    EditorGUILayout.HelpBox("Камера: наведи курсор на Scene, удерживай правую кнопку мыши и нажимай WASD (английская раскладка).\nОбъекты: выбери картинку ниже и щёлкни по земле. Esc — закончить установку и выбирать свои объекты.",MessageType.Info);
                    if(GUILayout.Button("Выбирать и двигать объекты")) SelectModel(null);
                    DrawSelection();
                    GUILayout.Label("Объекты двора",EditorStyles.boldLabel);
                    search=EditorGUILayout.TextField("Поиск",search);
                    var visible=palette.Where(p=>p && p.name.IndexOf(search,StringComparison.OrdinalIgnoreCase)>=0).ToArray();
                    for(int i=0;i<visible.Length;i++)
                    {
                        if(i%2==0) EditorGUILayout.BeginHorizontal();
                        var prefab=visible[i];
                        var thumb=AssetPreview.GetAssetPreview(prefab);
                        if(!thumb && AssetPreview.IsLoadingAssetPreview(prefab.GetInstanceID())) Repaint();
                        var style=new GUIStyle(GUI.skin.button){imagePosition=ImagePosition.ImageAbove};
                        if(GUILayout.Toggle(placing && model==prefab,new GUIContent(prefab.name,thumb),style,GUILayout.Height(86)))
                            if(!placing || model!=prefab) SelectModel(prefab);
                        if(i%2==1 || i==visible.Length-1) EditorGUILayout.EndHorizontal();
                    }
                    var custom=(GameObject)EditorGUILayout.ObjectField("Свой префаб",model,typeof(GameObject),false);
                    if(custom!=model) SelectModel(custom);
                    yaw=EditorGUILayout.Slider("Поворот",yaw,0,360);
                    offset=EditorGUILayout.FloatField("Смещение вверх, м",offset);
                    if(GUILayout.Button(placing?"Закончить расстановку (Esc)":"Ставить выбранный объект"))
                    {
                        FinishEdit();selected=-1;
                        placing=!placing && model;
                        preview.SetGhost(placing?model:null);
                    }
                    EditorGUILayout.HelpBox("Щелчок ставит объект. Esc включает выбор своих объектов щелчком. Перемещение и поворот выбираются кнопками в окне. Delete — удалить, ⌘Z / Ctrl+Z — отмена. В расстановке: R — 15°, Shift + щелчок — удалить.",MessageType.Info);
                    GUILayout.Label("Сохранено в твоём слое: "+(layer?layer.items.Count:0));
                }
                if(GUILayout.Button("Скрыть предпросмотр")) Stop();
            }
            EditorGUILayout.EndScrollView();
        }

        void DrawSelection()
        {
            if(!HasSelection) return;
            var item=layer.items[selected];
            GUILayout.Label("Выбрано: "+(item.prefab?item.prefab.name:"объект"),EditorStyles.boldLabel);
            rotate=GUILayout.Toolbar(rotate?1:0,new[]{"Перемещение","Поворот"})==1;
            EditorGUI.BeginChangeCheck();
            item.position=EditorGUILayout.Vector3Field("Положение, м",item.position);
            item.yaw=EditorGUILayout.FloatField("Поворот, °",item.yaw);
            if(EditorGUI.EndChangeCheck()){ Edit(item);FinishEdit(); }
            EditorGUILayout.BeginHorizontal();
            if(GUILayout.Button("Дублировать"))
            {
                FinishEdit();
                var copy=layer.items[selected];copy.position+=Vector3.right;
                Change(layer,copy);selected=layer.items.Count-1;preview.Refresh();
            }
            if(GUILayout.Button("Удалить")) DeleteSelected();
            EditorGUILayout.EndHorizontal();
        }

        internal static void Replace(StreetLayout data,int index,StreetLayout.Item item)
        {
            Undo.RegisterCompleteObjectUndo(data,"Изменить объект двора");
            data.items[index]=item;
            EditorUtility.SetDirty(data);
        }
        void Edit(StreetLayout.Item item)
        {
            if(!HasSelection) return;
            if(editGroup<0){Undo.IncrementCurrentGroup();editGroup=Undo.GetCurrentGroup();}
            Replace(layer,selected,item);
            preview.UpdateItem(layer,selected);
            Repaint();SceneView.RepaintAll();
        }
        void FinishEdit()
        {
            if(editGroup<0)return;
            Undo.CollapseUndoOperations(editGroup);editGroup=-1;
            if(layer) AssetDatabase.SaveAssetIfDirty(layer);
        }
        void DeleteSelected()
        {
            FinishEdit();
            if(!HasSelection)return;
            Change(layer,default,selected);selected=-1;preview.Refresh();Repaint();SceneView.RepaintAll();
        }
        internal void EditingKey(Event e)
        {
            if(e.type!=EventType.KeyDown || e.alt || e.control || e.command) return;
            if(e.keyCode==KeyCode.Escape){FinishEdit();selected=-1;e.Use();Repaint();}
            else if(HasSelection && (e.keyCode==KeyCode.Delete || e.keyCode==KeyCode.Backspace))
            {DeleteSelected();e.Use();}
        }
        void DrawEditing(SceneView view)
        {
            var e=Event.current;
            if(e.rawType==EventType.MouseUp) FinishEdit();
            EditingKey(e);
            if(e.type==EventType.Used || e.isKey) return;
            int id=GUIUtility.GetControlID(FocusType.Passive);
            if(e.type==EventType.Layout) HandleUtility.AddDefaultControl(id);
            if(HasSelection)
            {
                var item=layer.items[selected];
                if(preview.Bounds(layer,selected,out var bounds))
                {Handles.color=Color.cyan;Handles.DrawWireCube(bounds.center,bounds.size);}
                Handles.color=Color.white;
                EditorGUI.BeginChangeCheck();
                if(rotate)
                {
                    var rotation=Handles.Disc(Quaternion.Euler(0,item.yaw,0),item.position,Vector3.up,
                        HandleUtility.GetHandleSize(item.position),false,15);
                    item.yaw=rotation.eulerAngles.y;
                }
                else item.position=Handles.PositionHandle(item.position,Quaternion.identity);
                if(EditorGUI.EndChangeCheck()) Edit(item);
            }
            if(e.type==EventType.MouseDown && e.button==0 && !e.alt && !e.control && !e.command &&
               GUIUtility.hotControl==0 && HandleUtility.nearestControl==id)
            {
                FinishEdit();
                selected=preview.Pick(layer,HandleUtility.GUIPointToWorldRay(e.mousePosition));
                e.Use();Repaint();view.Repaint();
            }
        }

        internal static void Change(StreetLayout data, StreetLayout.Item item,int remove=-1)
        {
            Undo.IncrementCurrentGroup();
            Undo.RegisterCompleteObjectUndo(data,remove<0?"Поставить объект":"Убрать объект");
            if(remove<0) data.items.Add(item);
            else data.items.RemoveAt(remove);
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssetIfDirty(data);
        }
        void Restored()
        {
            if(!preview.Active)return;
            editGroup=-1;selected=-1;
            if(layer) AssetDatabase.SaveAssetIfDirty(layer);
            preview.Refresh();Repaint();SceneView.RepaintAll();
        }
        void Draw(SceneView view)
        {
            if(!Ready || mapOnly || !preview.Active)return;
            // Scene navigation owns its input, including keyboard events during RMB flight.
            if(Event.current.alt || Tools.viewToolActive || Event.current.button==1 || Event.current.button==2 ||
               Event.current.type==EventType.ScrollWheel)
            {
                FinishEdit();
                if(preview.ghost) preview.ghost.SetActive(false);
                return;
            }
            if(!placing){DrawEditing(view);return;}
            if(!preview.ghost)return;
            var e=Event.current;
            if(e.type==EventType.KeyDown && e.keyCode==KeyCode.Escape)
            { SelectModel(null);Repaint();e.Use();return; }
            if(e.alt || e.control || e.command || e.button==1 || e.button==2) return;
            if(e.type==EventType.KeyDown && e.keyCode==KeyCode.R)
            { yaw=(yaw+15)%360; e.Use();Repaint(); }
            int id=GUIUtility.GetControlID(FocusType.Passive);
            if(e.type==EventType.Layout) HandleUtility.AddDefaultControl(id);
            if(e.type==EventType.MouseMove || e.type==EventType.KeyDown || e.type==EventType.KeyUp) view.Repaint();
            bool hit=preview.Hit(HandleUtility.GUIPointToWorldRay(e.mousePosition),out var h);
            preview.ghost.SetActive(hit && !e.shift);
            if(!hit)return;
            Vector3 point=h.point+Vector3.up*offset;
            preview.ghost.transform.SetPositionAndRotation(point,Quaternion.Euler(0,yaw,0));
            int nearest=-1;
            if(e.shift && layer)
            {
                float best=1.5f;
                for(int i=0;i<layer.items.Count;i++)
                {
                    float d=Vector3.Distance(point,layer.items[i].position);
                    if(d<best){best=d;nearest=i;}
                }
            }
            Handles.color=e.shift?Color.red:Color.cyan;
            Handles.DrawWireDisc(nearest>=0?layer.items[nearest].position:point,Vector3.up,.6f);
            if(e.type!=EventType.MouseDown || e.button!=0 || HandleUtility.nearestControl!=id) return;
            e.Use();
            if(e.shift && nearest<0)return;
            if(!layer)
            {
                if(!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Resources","StreetLayouts");
                if(File.Exists(LayerPath)) throw new IOException("Не удалось открыть "+LayerPath);
                layer=CreateInstance<StreetLayout>();
                AssetDatabase.CreateAsset(layer,LayerPath);
            }
            Change(layer,new StreetLayout.Item{prefab=model,position=point,yaw=yaw},nearest);
            preview.Refresh();Repaint();view.Repaint();
        }
    }
}

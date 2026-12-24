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
        bool buildingMode=true;
        bool hasBuildingSelection;
        bool contextProp;
        BuildingReplacement contextBuilding;
        Bounds buildingBounds;
        Mesh selectionMesh;
        Vector3 buildingAnchor;
        readonly System.Collections.Generic.List<Vector3> roofPoints=new System.Collections.Generic.List<Vector3>();
        string buildingError;
        BuildingReplacement building;
        [SerializeField] string propFolder;
        [SerializeField] StreetLayout propLayout;
        [SerializeField] GameObject propOriginal;
        [SerializeField] int propIndex=-1;
        string BuildingFolder(BuildingReplacement b)=>Path.GetFullPath("../work/Blender/"+b.name);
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
            window.buildingMode=false;
            window.hasBuildingSelection=false;
            window.contextProp=false;
            window.titleContent=new GUIContent("Расстановка");
            if(Ready && !window.preview.Active) window.Jump();
        }
        [MenuItem("pAnos/Предпросмотр карты")]
        public static void OpenMap()
        {
            var window=GetWindow<StreetPainter>("Предпросмотр карты");
            window.minSize=new Vector2(280,240);
            window.mapOnly=true;
            window.buildingMode=true;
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
            ClearHighlight();
            SceneView.duringSceneGui-=Draw;
            Undo.undoRedoPerformed-=Restored;
            EditorApplication.playModeStateChanged-=Mode;
            EditorApplication.update-=Watch;
            Stop();
        }
        void Mode(PlayModeStateChange change){ Stop(); }
        void Watch(){ if(preview.Active && !Ready) Stop(); }
        void Stop(){ FinishEdit();selected=-1;placing=false;hasBuildingSelection=false;ClearHighlight();preview.Dispose();SceneView.RepaintAll();Repaint(); }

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
                palette=AssetDatabase.FindAssets("t:Prefab",new[]{Kit.TrimEnd('/'),"Assets/StreetKit/Buildings"})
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
            ClearHighlight();
            buildingMode=false;hasBuildingSelection=false;contextProp=false;contextBuilding=null;roofPoints.Clear();
            FinishEdit();selected=-1;
            model=value;
            placing=model!=null;
            preview.SetGhost(model);
            SceneView.RepaintAll();
        }
        readonly BuildingOutline buildingOutline = new();
        readonly System.Collections.Generic.List<BuildingOutline> propOutlines = new();
        MapFurnitureSelection.Item selectedFurniture;
        StreetLayout outlinedLayer;
        int outlinedIndex;
        GameObject outlinedSceneObject;
        bool moveMapObject;
        BuildingReplacement movedReplacement;
        void ClearHighlight()
        {
            if(selectionMesh)DestroyImmediate(selectionMesh);
            selectionMesh=null;
            buildingOutline.Invalidate();
            selectedFurniture=null;
            outlinedLayer=null;
            outlinedSceneObject=null;
            moveMapObject=false;
            propOutlines.Clear();
        }
        void DrawObjectOutlines(System.Collections.Generic.IEnumerable<MeshFilter> filters,Camera camera)
        {
            int index=0;
            foreach(var filter in filters)
            {
                if(!filter.sharedMesh)continue;
                if(index==propOutlines.Count)propOutlines.Add(new BuildingOutline());
                propOutlines[index++].Draw(filter.sharedMesh,filter.transform.localToWorldMatrix,camera);
            }
        }

        bool TryGetOutlinedObject(out string title, out Bounds bounds)
        {
            if(selectedFurniture!=null)
            {
                title=selectedFurniture.Name;
                bounds=selectedFurniture.bounds;
                return true;
            }
            if(outlinedLayer && preview.Bounds(outlinedLayer,outlinedIndex,out bounds))
            {
                title=outlinedLayer.items[outlinedIndex].prefab.name;
                return true;
            }
            if(outlinedSceneObject)
            {
                var renderers=outlinedSceneObject.GetComponentsInChildren<Renderer>();
                if(renderers.Length>0)
                {
                    title=outlinedSceneObject.name;
                    bounds=renderers[0].bounds;
                    for(int i=1;i<renderers.Length;i++)bounds.Encapsulate(renderers[i].bounds);
                    return true;
                }
            }
            title=null;
            bounds=default;
            return false;
        }

        void DrawOutlinedObjectMenu(SceneView view, string title, Bounds bounds)
        {
            if(view.camera.WorldToViewportPoint(bounds.center).z<=0f)return;
            const float width=224f;
            bool editable=selectedFurniture!=null;
            float height=editable?150f:100f;
            var screen=HandleUtility.WorldToGUIPoint(bounds.center);
            var rect=new Rect(
                Mathf.Clamp(screen.x+14f,4f,Mathf.Max(4f,view.position.width-width-4f)),
                Mathf.Clamp(screen.y-34f,24f,Mathf.Max(24f,view.position.height-height-24f)),width,height);
            var evt=Event.current;
            bool inside=rect.Contains(evt.mousePosition);
            Handles.BeginGUI();
            try
            {
                GUI.Box(rect,GUIContent.none,GUI.skin.window);
                GUI.Label(new Rect(rect.x+8f,rect.y+18f,width-16f,20f),new GUIContent(title,title),EditorStyles.boldLabel);
                if(GUI.Button(new Rect(rect.x+8f,rect.y+42f,width-16f,20f),"Приблизить объект"))
                    view.Frame(bounds,false);
                if(editable && GUI.Button(new Rect(rect.x+8f,rect.y+68f,width-16f,20f),"Открыть в Blender"))
                    QueueMapAction(false);
                if(editable && GUI.Button(new Rect(rect.x+8f,rect.y+94f,width-16f,20f),"Переместить (X, Y, Z)"))
                    QueueMapAction(true);
                if(GUI.Button(new Rect(rect.x+8f,rect.y+height-32f,width-16f,20f),"Снять выделение"))
                {
                    ClearHighlight();
                    Repaint();
                    view.Repaint();
                }
            }
            finally { Handles.EndGUI(); }
            if(inside && !evt.alt && evt.isMouse && evt.button==0)evt.Use();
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
                GUILayout.Space(6);
                GUILayout.Label("Выбор объектов карты",EditorStyles.boldLabel);
                bool selecting=GUILayout.Toggle(buildingMode,"Выбирать объекты щелчком",GUI.skin.button);
                if(selecting!=buildingMode){buildingMode=selecting;roofPoints.Clear();hasBuildingSelection=false;ClearHighlight();}
                if(buildingMode)
                {
                    EditorGUILayout.HelpBox("Щёлкни по объекту в Scene. Shift + щелчок добавляет часть здания.",MessageType.Info);
                    GUILayout.Label(selectedFurniture!=null?selectedFurniture.Name:
                        outlinedSceneObject?outlinedSceneObject.name:
                        outlinedLayer && outlinedIndex<outlinedLayer.items.Count && outlinedLayer.items[outlinedIndex].prefab?
                        outlinedLayer.items[outlinedIndex].prefab.name:
                        hasBuildingSelection?"Здание выбрано":contextProp && HasSelection?layer.items[selected].prefab.name:"Объект не выбран");
                    using(new EditorGUI.DisabledScope(roofPoints.Count==0))
                        if(GUILayout.Button("Создать модель здания")) CreateBuildingSelection();
                    if(GUILayout.Button("Очистить выбор")){roofPoints.Clear();hasBuildingSelection=false;ClearHighlight();}
                }
                if(building)
                {
                    GUILayout.Label(building.name);
                    if(building.model && File.Exists(Path.Combine(BuildingFolder(building),"source.json")) &&
                       GUILayout.Button("Показать место правки"))
                    {
                        var edit=building;
                        EditorApplication.delayCall+=()=>{if(this && edit) ShowBuildingEdit(edit);};
                    }
                    try
                    {
                        if(GUILayout.Button("Открыть в Blender"))
                        {
                            OpenBuildingInBlender();
                        }
                        if(GUILayout.Button("Применить из Blender"))
                        {
                            ImportBuilding();
                        }
                        if(GUILayout.Button("Восстановить оригинал"))
                        {
                            building.model=null;building.offset=Vector3.zero;
                            hasBuildingSelection=false;contextBuilding=null;ClearHighlight();
                            EditorUtility.SetDirty(building);AssetDatabase.SaveAssets();
                            ReloadPreview();
                        }
                    }
                    catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);}
                }
                foreach(var edit in Resources.LoadAll<BuildingReplacement>("BuildingEdits"))
                    if(GUILayout.Button(string.IsNullOrEmpty(edit.displayName)?"Здание · "+edit.name:edit.displayName))
                        building=edit;
                if(buildingError!=null) EditorGUILayout.HelpBox(buildingError,MessageType.Warning);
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
            try
            {
                if(GUILayout.Button("Открыть объект в Blender") && item.prefab)
                {
                    OpenPropInBlender(item);
                }
                if(propFolder!=null && propLayout==layer && propIndex==selected && item.prefab==propOriginal)
                {
                    if(GUILayout.Button("Применить из Blender"))
                        ImportProp(item);
                }
            }
            catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);Repaint();}
        }
        void OpenPropInBlender(StreetLayout.Item item)
        {
            if(propFolder!=null && propLayout==layer && propIndex==selected && propOriginal==item.prefab &&
               File.Exists(Path.Combine(propFolder,"Building.blend")))
            {
                BuildingBridge.Blender(propFolder,false);
                return;
            }
            string folder=Path.GetFullPath("../work/Blender/Prop_"+Guid.NewGuid().ToString("N"));
            BuildingBridge.ExportProp(item.prefab,folder);
            BuildingBridge.Blender(folder,false);
            propFolder=folder;propLayout=layer;propIndex=selected;propOriginal=item.prefab;
        }
        void ImportProp(StreetLayout.Item item)
        {
            string path=AssetDatabase.GenerateUniqueAssetPath("Assets/StreetKit/Buildings/"+propOriginal.name+".asset");
            item.prefab=BuildingBridge.Import(propFolder,Path.ChangeExtension(path,null),true);
            Replace(layer,selected,item);AssetDatabase.SaveAssetIfDirty(layer);
            propOriginal=item.prefab;
            preview.Refresh();Repaint();SceneView.RepaintAll();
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
            if(movedReplacement)
            {
                AssetDatabase.SaveAssetIfDirty(movedReplacement);
                movedReplacement=null;
            }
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
            if(contextBuilding)AssetDatabase.SaveAssetIfDirty(contextBuilding);
            preview.Refresh();Repaint();SceneView.RepaintAll();
        }
        void CreateBuildingSelection()
        {
            try
            {
                string buildingControl="Building_"+Guid.NewGuid().ToString("N");
                string folder=Path.GetFullPath("../work/Blender/"+buildingControl);
                var data=BuildingBridge.Extract(roofPoints,folder);data.name=buildingControl;
                AssetDatabase.CreateAsset(data,"Assets/Resources/BuildingEdits/"+buildingControl+".asset");
                building=data;buildingMode=false;roofPoints.Clear();hasBuildingSelection=false;buildingError=null;
            }
            catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);}
            Repaint();
        }
        void ShowBuildingEdit(BuildingReplacement edit)
        {
            try
            {
                string folder=BuildingFolder(edit);
                var source=JsonUtility.FromJson<BuildingBridge.Flat>(File.ReadAllText(Path.Combine(folder,"source.json")));
                var mesh=edit.model.GetComponent<MeshFilter>().sharedMesh;
                var vertices=mesh.vertices;
                var indices=mesh.triangles;
                Vector3Int Key(Vector3 v)=>Vector3Int.RoundToInt(v*100f);
                var imported=new System.Collections.Generic.HashSet<Vector3Int>();
                for(int i=0;i<indices.Length;i+=3)
                    imported.Add(Key((vertices[indices[i]]+vertices[indices[i+1]]+vertices[indices[i+2]])/3f));

                var bounds=new Bounds();
                var outward=Vector3.zero;
                int removed=0;
                for(int i=0;i<source.indices.Count;i+=3)
                {
                    var a=source.vertices[source.indices[i]];
                    var b=source.vertices[source.indices[i+1]];
                    var c=source.vertices[source.indices[i+2]];
                    var center=(a+b+c)/3f;
                    if(imported.Contains(Key(center)))continue;
                    if(removed++==0)bounds=new Bounds(center,Vector3.zero);
                    else bounds.Encapsulate(center);
                    var normal=Vector3.Cross(b-a,c-a);
                    normal.y=0f;
                    if(normal.sqrMagnitude>outward.sqrMagnitude)outward=normal;
                }
                if(!preview.Active)Jump();
                buildingError=null;
                if(removed==0)
                    MoveCamera(edit.Position,0f);
                else
                {
                    float angle=Mathf.Atan2(-outward.x,-outward.z)*Mathf.Rad2Deg;
                    MoveCamera(edit.Position+bounds.center,angle,Mathf.Max(6f,bounds.size.magnitude),20f);
                }
            }
            catch(Exception ex){buildingError=ex.Message;}
            Repaint();
        }
        void OpenBuildingInBlender()
        {
            try
            {
                string folder=BuildingFolder(building);
                if(building.model && !File.Exists(Path.Combine(folder,"Building.blend")) &&
                   !File.Exists(Path.Combine(folder,"source.json")))
                    BuildingBridge.ExportMapModel(building.model,folder);
                BuildingBridge.Blender(folder,false);
            }
            catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);Repaint();}
        }
        void QueueMapAction(bool move)
        {
            var requestedEdit=contextBuilding;
            var requestedFurniture=selectedFurniture;
            var requestedMesh=selectionMesh;
            EditorApplication.delayCall+=()=>
            {
                if(!this || !Ready || !preview.Active || contextBuilding!=requestedEdit ||
                   selectedFurniture!=requestedFurniture || selectionMesh!=requestedMesh)return;
                try
                {
                    if(!contextBuilding)
                    {
                        var furniture=selectedFurniture;
                        if(furniture!=null)
                        {
                            var source=furniture.source[0];
                            building=Resources.LoadAll<BuildingReplacement>("BuildingEdits")
                                .FirstOrDefault(edit=>!edit.model && edit.displayName==furniture.Name &&
                                    File.Exists(Path.Combine(BuildingFolder(edit),"source.json")) &&
                                    edit.cuts.Any(cut=>cut.tile==source.tile && cut.triangles.Contains(source.index)));
                            if(!building)
                            {
                                string id="Object_"+Guid.NewGuid().ToString("N");
                                var edit=BuildingBridge.ExtractFurniture(furniture,
                                    Path.GetFullPath("../work/Blender/"+id));
                                AssetDatabase.CreateAsset(edit,"Assets/Resources/BuildingEdits/"+id+".asset");
                                building=edit;
                            }
                            buildingAnchor=furniture.bounds.center;
                        }
                        else
                        {
                            var previous=building;
                            CreateBuildingSelection();
                            if(!building || building==previous)return;
                        }
                        selectedFurniture=null;
                        if(furniture!=null && selectionMesh)
                        {
                            buildingBounds=furniture.bounds;
                            var vertices=selectionMesh.vertices;
                            for(int i=0;i<vertices.Length;i++)vertices[i]-=buildingBounds.center;
                            selectionMesh.vertices=vertices;
                            selectionMesh.RecalculateBounds();
                        }
                        contextBuilding=building;
                        buildingMode=true;
                        hasBuildingSelection=true;
                    }
                    building=contextBuilding;
                    if(move)
                    {
                        if(!building.model)
                        {
                            building.model=BuildingBridge.SaveModel(BuildingFolder(building),"source.json",
                                NewModelPath(building));
                            EditorUtility.SetDirty(building);
                            AssetDatabase.SaveAssets();
                            ReloadPreview();
                        }
                        moveMapObject=true;
                    }
                    else OpenBuildingInBlender();
                    Repaint();SceneView.RepaintAll();
                }
                catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);Repaint();}
            };
        }

        static string NewModelPath(BuildingReplacement edit)=>
            Path.ChangeExtension(AssetDatabase.GenerateUniqueAssetPath("Assets/StreetKit/Buildings/"+edit.name+".asset"),null);
        void ReloadPreview()
        {
            preview.Dispose();
            try {preview.Load(district);preview.Refresh();preview.LightSceneViews();}
            catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);}
            SceneView.RepaintAll();Repaint();
        }
        void ImportBuilding()
        {
            try
            {
                bool alreadyPlaced=building.model;
                building.model=BuildingBridge.Import(BuildingFolder(building),NewModelPath(building),existing:building.model);
                EditorUtility.SetDirty(building);AssetDatabase.SaveAssets();
                buildingOutline.Invalidate();
                hasBuildingSelection=true;contextBuilding=building;
                buildingError=null;
                if(alreadyPlaced)preview.Refresh();
                else ReloadPreview();
                palette=palette.Concat(new[]{building.model}).Where(p=>p).Distinct().ToArray();
                Repaint();SceneView.RepaintAll();
            }
            catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);Repaint();}
        }
        void Draw(SceneView view)
        {
            if(!Ready || !preview.Active)return;
            if(Event.current.type==EventType.Repaint && HasSelection && !placing && (!buildingMode || contextProp))
                DrawObjectOutlines(preview.SelectionMeshes(layer,selected),view.camera);
            if(buildingMode)
            {
                var buildingEvent=Event.current;
                if(selectedFurniture!=null && buildingEvent.type==EventType.Repaint)
                    buildingOutline.Draw(selectionMesh,Matrix4x4.identity,view.camera,twoSided:true);
                if(buildingEvent.type==EventType.Repaint)
                {
                    if(outlinedLayer)DrawObjectOutlines(preview.SelectionMeshes(outlinedLayer,outlinedIndex),view.camera);
                    if(outlinedSceneObject)DrawObjectOutlines(outlinedSceneObject.GetComponentsInChildren<MeshFilter>(),view.camera);
                }
                if(TryGetOutlinedObject(out var objectTitle,out var objectBounds))
                    DrawOutlinedObjectMenu(view,objectTitle,objectBounds);
                if(contextProp && HasSelection)
                {
                    var screen=HandleUtility.WorldToGUIPoint(buildingAnchor);
                    var rect=new Rect(Mathf.Clamp(screen.x+14,4,Mathf.Max(4,view.position.width-224)),
                        Mathf.Clamp(screen.y-48,24,Mathf.Max(24,view.position.height-140)),220,132);
                    Handles.BeginGUI();GUILayout.BeginArea(rect,GUI.skin.window);
                    GUILayout.Label(layer.items[selected].prefab.name,EditorStyles.boldLabel);
                    try
                    {
                        if(GUILayout.Button("Открыть в Blender"))OpenPropInBlender(layer.items[selected]);
                        else if(propFolder!=null && propLayout==layer && propIndex==selected &&
                            propOriginal==layer.items[selected].prefab && GUILayout.Button("Применить из Blender"))
                            ImportProp(layer.items[selected]);
                    }
                    catch(Exception ex){buildingError=ex.Message;Debug.LogException(ex);Repaint();}
                    if(GUILayout.Button("Переместить (X, Y, Z)"))
                    {
                        contextProp=false;buildingMode=false;mapOnly=false;
                        rotate=false;
                        titleContent=new GUIContent("Расстановка");Repaint();
                    }
                    GUILayout.EndArea();Handles.EndGUI();
                }
                if(hasBuildingSelection)
                {
                    if(moveMapObject && contextBuilding && contextBuilding.model)
                    {
                        EditorGUI.BeginChangeCheck();
                        var position=Handles.PositionHandle(contextBuilding.Position,Quaternion.identity);
                        if(EditorGUI.EndChangeCheck())
                        {
                            Undo.RecordObject(contextBuilding,"Переместить объект карты");
                            Vector3 delta=position-contextBuilding.Position;
                            contextBuilding.offset=position-contextBuilding.origin;
                            buildingAnchor+=delta;
                            EditorUtility.SetDirty(contextBuilding);
                            movedReplacement=contextBuilding;
                            preview.UpdateReplacementPosition(contextBuilding);
                            view.Repaint();
                        }
                        if(buildingEvent.rawType==EventType.MouseUp)FinishEdit();
                    }
                    if(buildingEvent.type==EventType.Repaint)
                    {
                        if(contextBuilding && contextBuilding.model &&
                           contextBuilding.model.TryGetComponent<MeshFilter>(out var filter))
                            buildingOutline.Draw(filter.sharedMesh,Matrix4x4.Translate(contextBuilding.Position),view.camera,twoSided:true);
                        else if(selectionMesh)
                            buildingOutline.Draw(selectionMesh,Matrix4x4.Translate(buildingBounds.center),view.camera,twoSided:true);
                    }
                    var screen=HandleUtility.WorldToGUIPoint(buildingAnchor);
                    var rect=new Rect(Mathf.Clamp(screen.x+14,4,Mathf.Max(4,view.position.width-224)),
                        Mathf.Clamp(screen.y-48,24,Mathf.Max(24,view.position.height-172)),220,160);
                    Handles.BeginGUI();
                    GUILayout.BeginArea(rect,GUI.skin.window);
                    string title=contextBuilding && !string.IsNullOrEmpty(contextBuilding.displayName)
                        ?contextBuilding.displayName:"Выбранное здание";
                    GUILayout.Label(title,EditorStyles.boldLabel);
                    if(GUILayout.Button("Открыть в Blender"))QueueMapAction(false);
                    if(contextBuilding && File.Exists(Path.Combine(BuildingFolder(contextBuilding),"Building.blend")) &&
                       GUILayout.Button("Применить из Blender"))
                    {
                        var edit=contextBuilding;
                        EditorApplication.delayCall+=()=>
                        {
                            if(this && contextBuilding==edit && preview.Active){building=edit;ImportBuilding();}
                        };
                    }
                    if(GUILayout.Button(moveMapObject?"Закончить перемещение":"Переместить (X, Y, Z)"))
                    {
                        if(moveMapObject){FinishEdit();moveMapObject=false;}
                        else QueueMapAction(true);
                    }
                    if(GUILayout.Button("Снять выделение"))
                    {hasBuildingSelection=false;contextBuilding=null;roofPoints.Clear();ClearHighlight();Repaint();SceneView.RepaintAll();}
                    GUILayout.EndArea();
                    Handles.EndGUI();
                }
                if(buildingEvent.alt)return;
                int control=GUIUtility.GetControlID(FocusType.Passive);
                if(buildingEvent.type==EventType.Layout) HandleUtility.AddDefaultControl(control);
                if(buildingEvent.type==EventType.MouseDown && buildingEvent.button==0 && GUIUtility.hotControl==0)
                {
                    var ray=HandleUtility.GUIPointToWorldRay(buildingEvent.mousePosition);
                    bool hitBuilding=preview.PickBuilding(ray,out var buildingPoint,out var replacement,out _);
                    float limit=hitBuilding?Vector3.Distance(ray.origin,buildingPoint):2000f;
                    var prop=preview.PickProp(ray,limit);
                    if(prop.owner && preview.Bounds(prop.owner,prop.index,out var propBounds))
                    {
                        ClearHighlight();
                        contextProp=prop.owner==layer;
                        if(contextProp)selected=prop.index;
                        else {outlinedLayer=prop.owner;outlinedIndex=prop.index;}
                        hasBuildingSelection=false;contextBuilding=null;
                        roofPoints.Clear();buildingAnchor=propBounds.center;buildingEvent.Use();Repaint();return;
                    }
                    contextProp=false;
                    var furniture=preview.PickFurniture(ray,limit);
                    if(furniture!=null)
                    {
                        ClearHighlight();
                        selectedFurniture=furniture;
                        selectionMesh=furniture.CreateSelectionMesh();
                        hasBuildingSelection=false;
                        contextBuilding=null;
                        roofPoints.Clear();
                        buildingError=null;
                        buildingEvent.Use();
                        Repaint();
                        view.Repaint();
                        return;
                    }
                    if(hitBuilding)
                    {
                        if(replacement)
                        {
                            ClearHighlight();
                            roofPoints.Clear();
                            building=contextBuilding=replacement;
                            moveMapObject=true;
                            buildingAnchor=buildingPoint;
                            hasBuildingSelection=true;
                            buildingError=null;
                            buildingEvent.Use();
                            Repaint();
                            SceneView.RepaintAll();
                            return;
                        }
                        contextBuilding=null;
                        if(!buildingEvent.shift)roofPoints.Clear();
                        roofPoints.Add(buildingPoint);
                        try
                        {
                            ClearHighlight();
                            var selection=BuildingBridge.Extract(roofPoints,null);
                            selectionMesh=BuildingBridge.SelectionMesh;
                            buildingBounds=BuildingBridge.SelectionBounds;
                            DestroyImmediate(selection);
                            buildingAnchor=buildingPoint;hasBuildingSelection=true;buildingError=null;
                        }
                        catch(Exception ex){roofPoints.Clear();hasBuildingSelection=false;buildingError=ex.Message;}
                    }
                    else if(!buildingEvent.shift)
                    {
                        roofPoints.Clear();
                        hasBuildingSelection=false;
                        ClearHighlight();
                        var sceneObject=HandleUtility.PickGameObject(buildingEvent.mousePosition,true);
                        if(sceneObject && (sceneObject.hideFlags & HideFlags.DontSaveInEditor)==0)
                            outlinedSceneObject=sceneObject;
                    }
                    buildingEvent.Use();
                    Repaint();
                }
                if(buildingEvent.type==EventType.Repaint)
                    foreach(var p in roofPoints)
                    {
                        Handles.color=Color.yellow;
                        Handles.SphereHandleCap(0,p,Quaternion.identity,HandleUtility.GetHandleSize(p)*.06f,EventType.Repaint);
                    }
                return;
            }
            if(mapOnly)return;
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

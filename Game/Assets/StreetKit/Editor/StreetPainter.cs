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
        static readonly string[] Names={"Лавка","Урна","Клумба","Столбик"};
        readonly StreetPreview preview=new();
        DistrictData district;
        StreetLayout layer;
        GameObject model;
        int location;
        float yaw, offset;
        bool placing;
        Vector3 focus;
        Vector2 scroll;
        string error;
        string LayerPath => Folder+"/Props_"+string.Concat(Environment.UserName.Select(c=>char.IsLetterOrDigit(c)||c=='-'?c:'_'))+".asset";

        [MenuItem("pAnos/Расстановка объектов")]
        public static void Open()
        {
            var window=GetWindow<StreetPainter>("Расстановка");
            window.minSize=new Vector2(280,380);
            if(Ready) window.Jump();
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
        void Stop(){ placing=false;preview.Dispose();SceneView.RepaintAll();Repaint(); }

        void Jump()
        {
            district=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
            var p=district.spawns[location];
            focus=new Vector3(p.x,district.Height(p.x,p.z)+p.lift,p.z);
            ShowArea(focus,p.yaw);
        }
        void ShowArea(Vector3 center,float angle)
        {
            Stop();error=null;
            try
            {
                layer=AssetDatabase.LoadAssetAtPath<StreetLayout>(LayerPath);
                preview.Load(district,center);
                preview.Refresh();
                var view=SceneView.lastActiveSceneView ?? GetWindow<SceneView>();
                view.orthographic=false; view.LookAtDirect(center,Quaternion.Euler(43,angle,0),19);
                view.Show();view.Repaint();
            }
            catch(Exception e){ Stop();error=e.Message;Debug.LogException(e); }
        }
        void SelectModel(GameObject value)
        {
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
            GUILayout.Label("Участок карты",EditorStyles.boldLabel);
            if(district!=null)
            {
                EditorGUI.BeginChangeCheck();
                location=EditorGUILayout.Popup(location,district.spawns.Select(p=>p.name).ToArray());
                if(EditorGUI.EndChangeCheck()) Jump();
            }
            if(GUILayout.Button(preview.Active?"Вернуться к старту":"Показать район",GUILayout.Height(26))) Jump();
            if(error!=null) EditorGUILayout.HelpBox(error,MessageType.Warning);
            if(preview.Active)
            {
                if(GUILayout.Button("Загрузить вокруг центра Scene") && SceneView.lastActiveSceneView)
                {
                    var v=SceneView.lastActiveSceneView;
                    var p=v.pivot;
                    p.y=district.Height(p.x,p.z);
                    ShowArea(p,v.rotation.eulerAngles.y);
                }
                GUILayout.Space(8);
                GUILayout.Label("Выбери объект",EditorStyles.boldLabel);
                for(int i=0;i<4;i++)
                {
                    if(i%2==0) EditorGUILayout.BeginHorizontal();
                    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(Kit+Names[i]+".prefab");
                    var thumb=prefab?AssetPreview.GetAssetPreview(prefab):null;
                    if(!thumb && prefab && AssetPreview.IsLoadingAssetPreview(prefab.GetInstanceID())) Repaint();
                    var style=new GUIStyle(GUI.skin.button){imagePosition=ImagePosition.ImageAbove};
                    if(GUILayout.Toggle(placing && model==prefab,new GUIContent(Names[i],thumb),style,GUILayout.Height(86)))
                        if(!placing || model!=prefab) SelectModel(prefab);
                    if(i%2==1) EditorGUILayout.EndHorizontal();
                }
                var custom=(GameObject)EditorGUILayout.ObjectField("Свой префаб",model,typeof(GameObject),false);
                if(custom!=model) SelectModel(custom);
                yaw=EditorGUILayout.Slider("Поворот",yaw,0,360);
                offset=EditorGUILayout.FloatField("Смещение вверх, м",offset);
                if(GUILayout.Button(placing?"Закончить расстановку (Esc)":"Ставить выбранный объект"))
                {
                    placing=!placing && model;
                    preview.SetGhost(placing?model:null);
                }
                EditorGUILayout.HelpBox("В окне Scene нажми ЛКМ для установки. R поворачивает на 15°. Shift + ЛКМ убирает ближайший свой объект. ⌘Z отменяет действие.",MessageType.Info);
                GUILayout.Label("Сохранено в твоём слое: "+(layer?layer.items.Count:0));
                if(GUILayout.Button("Скрыть предпросмотр")) Stop();
            }
            EditorGUILayout.EndScrollView();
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
            if(layer) AssetDatabase.SaveAssetIfDirty(layer);
            preview.Refresh();Repaint();SceneView.RepaintAll();
        }
        void Draw(SceneView view)
        {
            if(!Ready || !placing || !preview.Active || !preview.ghost)return;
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

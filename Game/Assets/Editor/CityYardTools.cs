using System;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Tool=Panos.City.CityYardPlan.Tool;
using Item=Panos.City.CityYardPlan.Item;
using Finish=Panos.City.CityYardPlan.Finish;
using Line=Panos.City.CityYardPlan.Line;
using Spec=Panos.City.CityOverrides.CurbSpec;
using Style=Panos.City.CityOverrides.CurbStyle;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        static readonly string[] YardModes={"Тротуар","Плитка","Проезд","Ограда","Разметка","Бордюр"};
        static readonly string[] YardLooks={"Парковая крошка","Брусчатка","Розовая плитка","Песочная плитка","Квадратная плитка","Бетон","Асфальт","Старый асфальт","Гравий","Грунт","Песок","Резина","Газон"};
        const string YardPath="Assets/Resources/Kemerovo/YardPlan.asset";
        CityYardPlan yardPlan;
        Item yardDraft=new();
        bool yardSnap=true,yardPick,followRoad=true;
        float magnet=.65f;
        int yardNode;
        string yardNotice;
        [MenuItem("pAnos/Кемерово/Конструктор дворов")]
        static void OpenYard()=>OpenRoadSection(Mode.Yard);

        static Item NewItem(Tool tool)
        {
            var item=new Item{tool=tool};
            if(tool==Tool.Road){item.finish=Finish.Asphalt;item.level=.085f;item.width=5.5f;}
            if(tool==Tool.Fence){item.color=new Color(.14f,.29f,.22f);item.level=.02f;}
            if(tool==Tool.Mark){item.level=.09f;item.width=3;item.color=new Color(.94f,.93f,.87f);}
            if(tool==Tool.Curb){item.left=Spec.Preset(Style.Beveled);item.level=.075f;}
            return item;
        }
        void ClearYardDraft()
        {
            yardDraft.id=null;yardDraft.points.Clear();yardNode=0;yardPick=false;yardNotice=null;
            SceneView.RepaintAll();Repaint();
        }
        void DrawYard()
        {
            if(!yardPlan)yardPlan=AssetDatabase.LoadAssetAtPath<CityYardPlan>(YardPath);
            yardDraft??=new Item();
            int editMode=GUILayout.Toolbar(yardMoving?1:0,new[]{"Создать / править точки","Переместить целиком"});
            if((editMode==1)!=yardMoving)SetYardMoveMode(editMode==1);
            if(yardMoving){DrawYardMovePanel();return;}
            int tool=GUILayout.SelectionGrid((int)yardDraft.tool,YardModes,3);
            if(tool!=(int)yardDraft.tool){yardDraft=NewItem((Tool)tool);ClearYardDraft();}
            using(new EditorGUILayout.HorizontalScope())
            {
                if(GUILayout.Button("Новый"))ClearYardDraft();
                yardPick=GUILayout.Toggle(yardPick,"Выбрать в Scene","Button");
                if(GUILayout.Button("Зелень 4K")){SwitchCityMode(Mode.Plants);plantTool=0;GUIUtility.ExitGUI();}
            }
            if(GUILayout.Button("Площадка · балансир, бревно, рукоход"))
            {
                SwitchCityMode(Mode.Objects);category=1;propTool=0;onlyStars=randomKind=lineProps=false;query="Yard";GUIUtility.ExitGUI();
            }
            if(yardPlan&&yardPlan.items.Count>0)
            {
                var labels=yardPlan.items.Select((v,i)=>$"{i+1} · {YardModes[(int)v.tool]} · {v.points[0].x:F0}, {v.points[0].z:F0}").ToArray();
                int current=yardPlan.items.FindIndex(v=>v.id==yardDraft.id);
                int next=EditorGUILayout.Popup("На карте",current,labels);
                if(next!=current&&next>=0)SelectYard(yardPlan.items[next]);
            }
            if(yardDraft.Strip)
            {
                yardDraft.finish=(Finish)EditorGUILayout.Popup("Покрытие",(int)yardDraft.finish,YardLooks);
                DrawYardFinishPalette();
                yardDraft.repeat=RoadNumber("Повтор, м",yardDraft.repeat,.1f,40);
            }
            if(yardDraft.tool==Tool.Mark)
            {
                var line=(Line)EditorGUILayout.Popup("Линия",(int)yardDraft.line,new[]{"Сплошная","Прерывистая","Двойная","Зебра","Парковочные места"});
                if(line!=yardDraft.line){yardDraft.line=line;yardDraft.dash=line==Line.Crossing?.5f:3;yardDraft.gap=line==Line.Crossing?.5f:1.5f;}
                if(line!=Line.Crossing)yardDraft.stroke=RoadNumber("Ширина линии, м",yardDraft.stroke,.03f,1);
                if(line==Line.Broken||line==Line.Crossing)
                {
                    yardDraft.dash=RoadNumber("Штрих, м",yardDraft.dash,.1f,20);
                    yardDraft.gap=RoadNumber("Пробел, м",yardDraft.gap,.05f,20);
                }
                if(line==Line.Parking)yardDraft.spacing=RoadNumber("Место, м",yardDraft.spacing,.4f,8);
                followRoad=EditorGUILayout.Toggle("Высота по 1-й точке",followRoad);
            }
            if(yardDraft.tool==Tool.Fence)
            {
                yardDraft.fence=(CityYardPlan.Barrier)EditorGUILayout.Popup("Секции",(int)yardDraft.fence,new[]{"Две перекладины","Прутья","Крестовины"});
                yardDraft.height=RoadNumber("Высота, м",yardDraft.height,.2f,3);
                yardDraft.spacing=RoadNumber("Пролёт до, м",yardDraft.spacing,.4f,8);
                if(yardDraft.fence==CityYardPlan.Barrier.Picket)yardDraft.barStep=RoadNumber("Шаг прутьев, м",yardDraft.barStep,.08f,1);
            }
            if(yardDraft.tool!=Tool.Curb)yardDraft.color=EditorGUILayout.ColorField("Оттенок",yardDraft.color);
            if(yardDraft.Strip||yardDraft.tool==Tool.Mark&&(yardDraft.line==Line.Crossing||yardDraft.line==Line.Parking))
                yardDraft.width=RoadNumber("Ширина, м",yardDraft.width,.1f,40);
            if(yardDraft.Tile)
            {
                yardDraft.length=RoadNumber("Длина, м",yardDraft.length,.1f,80);
                yardDraft.angle=EditorGUILayout.Slider("Поворот, °",yardDraft.angle,-180,180);
            }
            else yardDraft.smoothing=EditorGUILayout.IntSlider("Скругление",yardDraft.smoothing,0,3);
            yardDraft.level=RoadNumber(yardDraft.tool==Tool.Fence?"Основание, м":"Уровень, м",yardDraft.level,.005f,.45f);
            if(yardDraft.Strip||yardDraft.tool==Tool.Curb)
            {
                if(yardDraft.tool==Tool.Curb)
                {
                    yardDraft.left=CurbFields("Профиль",yardDraft.left,false);
                    if(yardDraft.left.style is Style.Default or Style.None)yardDraft.left=Spec.Preset(Style.Concrete);
                }
                else
                {
                    GUILayout.Label("Бордюры от начала линии · «Как раньше» оставляет край свободным",EditorStyles.wordWrappedMiniLabel);
                    yardDraft.left=CurbFields("Слева",yardDraft.left,false);
                    yardDraft.right=CurbFields("Справа",yardDraft.right,false);
                    if(GUILayout.Button("Скопировать левый вправо"))yardDraft.right=yardDraft.left;
                }
                if(yardDraft.level+Mathf.Max(yardDraft.left.height,yardDraft.right.height)>.49f)EditorGUILayout.HelpBox("Верх бордюра ограничен высотой 0,49 м для кисти сброса.",MessageType.Info);
            }
            yardSnap=EditorGUILayout.Toggle("Стыковка",yardSnap);
            if(yardSnap)magnet=EditorGUILayout.Slider("Радиус, м",magnet,.05f,3);
            GUILayout.Label(yardPick?"Щёлкни по покрытию, бордюру или линии; при наложении выбирается верхний элемент.":yardDraft.Tile?
                "Клик ставит плитку. Q/E ±1°, Shift ±15°. Подведи курсор к середине общей кромки или к центру будущей плитки. Cmd или Ctrl отключает стыковку.":
                "ЛКМ добавляет точки. Потяни маркер для правки. Enter применяет, Backspace убирает точку, Esc отменяет черновик.",EditorStyles.wordWrappedLabel);
            if(yardDraft.points.Count>0)
            {
                yardNode=yardDraft.points.Count==1?0:EditorGUILayout.IntSlider("Точка",Mathf.Clamp(yardNode,0,yardDraft.points.Count-1)+1,1,yardDraft.points.Count)-1;
                Vector3 p=yardDraft.points[yardNode];
                var coord=EditorGUILayout.Vector2Field("Координаты X/Z",new Vector2(p.x,p.z));
                if(float.IsFinite(coord.sqrMagnitude))yardDraft.points[yardNode]=new Vector3(coord.x,0,coord.y);
                if(!yardDraft.Tile&&GUILayout.Button("Убрать точку"))RemoveYardNode();
            }
            using(new EditorGUI.DisabledScope(!yardDraft.Valid()))
                if(GUILayout.Button("Применить · Enter",GUILayout.Height(26)))CommitYard(false);
            if(!string.IsNullOrEmpty(yardDraft.id))
            {
                if(GUILayout.Button("Сделать копию")){yardDraft.id=null;for(int i=0;i<yardDraft.points.Count;i++)yardDraft.points[i]+=Vector3.right;}
                if(GUILayout.Button("Удалить с карты"))CommitYard(true);
            }
            if(!string.IsNullOrEmpty(yardNotice))EditorGUILayout.HelpBox(yardNotice,MessageType.Info);
            if(GUI.changed)SceneView.RepaintAll();
        }

        void DrawYardFinishPalette()
        {
            var atlas=CityYardFinishes.PreviewAtlas;
            const int columns=5;
            for(int start=0;start<YardLooks.Length;start+=columns)
            {
                using var row=new EditorGUILayout.HorizontalScope();
                for(int c=0;c<columns;c++)
                {
                    int i=start+c;
                    var r=GUILayoutUtility.GetRect(22,32,GUILayout.ExpandWidth(true));
                    if(i>=YardLooks.Length)continue;
                    if(GUI.Button(r,new GUIContent("",YardLooks[i])))yardDraft.finish=(Finish)i;
                    if(Event.current.type!=EventType.Repaint)continue;
                    if(yardDraft.finish==(Finish)i)EditorGUI.DrawRect(new Rect(r.x+1,r.y+1,r.width-2,r.height-2),new Color(.25f,.72f,.98f));
                    if(atlas)GUI.DrawTextureWithTexCoords(new Rect(r.x+3,r.y+3,r.width-6,r.height-6),atlas,CityYardFinishes.PreviewUV((Finish)i));
                }
            }
        }

        static Item CopyItem(Item source)=>JsonUtility.FromJson<Item>(JsonUtility.ToJson(source));
        void SelectYard(Item item)
        {
            yardDraft=CopyItem(item);yardNode=0;yardPick=false;yardNotice=null;Repaint();SceneView.RepaintAll();
        }
        void RemoveYardNode()
        {
            if(yardDraft.points.Count==0)return;
            yardDraft.points.RemoveAt(Mathf.Clamp(yardNode,0,yardDraft.points.Count-1));
            yardNode=Mathf.Max(0,yardDraft.points.Count-1);Repaint();SceneView.RepaintAll();
        }
        bool CommitYard(bool delete)
        {
            if(!delete&&!yardDraft.CanPlace(out yardNotice)){Repaint();return false;}
            if(!delete&&yardDraft.Route().Any(p=>!world.HasCell(world.CellAt(p)))){yardNotice="За пределами участков карты.";Repaint();return false;}
            if(!yardPlan)
            {
                yardPlan=AssetDatabase.LoadAssetAtPath<CityYardPlan>(YardPath);
                if(!yardPlan&&!delete)
                {
                    yardPlan=CreateInstance<CityYardPlan>();
                    AssetDatabase.CreateAsset(yardPlan,YardPath);
                }
            }
            if(!yardPlan)return false;
            int index=yardPlan.items.FindIndex(x=>x.id==yardDraft.id);
            if(index<0&&!string.IsNullOrEmpty(yardDraft.id)){yardNotice="Элемент изменён или отменён. Выбери его снова.";Repaint();return false;}
            if(!delete&&yardDraft.Tile&&yardPlan.OverlapsTile(yardDraft,yardDraft.points[0]))
            {yardNotice="Плитки перекрываются на одной высоте. Подведи курсор к свободной кромке.";Repaint();return false;}
            Bounds area=index>=0?yardPlan.items[index].Area():yardDraft.Area();
            Bounds target=delete?area:yardDraft.Area();
            if(delete&&index<0)return false;
            Undo.RegisterCompleteObjectUndo(yardPlan,yardMoving?"Переместить элемент двора":delete?"Удалить элемент двора":"Построить во дворе");
            if(delete)yardPlan.items.RemoveAt(index);
            else
            {
                var saved=CopyItem(yardDraft);
                if(index<0){saved.id=Guid.NewGuid().ToString("N");yardPlan.items.Add(saved);}
                else yardPlan.items[index]=saved;
            }
            EditorUtility.SetDirty(yardPlan);
            AssetDatabase.SaveAssetIfDirty(yardPlan);
            var oldMin=world.CellAt(area.min);var oldMax=world.CellAt(area.max);
            var newMin=world.CellAt(target.min);var newMax=world.CellAt(target.max);
            bool Inside(Vector2Int p,Vector2Int min,Vector2Int max)=>p.x>=min.x&&p.x<=max.x&&p.y>=min.y&&p.y<=max.y;
            // Do not touch intervening cells when moving an element over a long distance.
            foreach(var ch in world.LoadedChunks.ToArray())
                if(ch&&(Inside(ch.Cell,oldMin,oldMax)||Inside(ch.Cell,newMin,newMax)))world.Rebuild(ch.Cell);
            Physics.SyncTransforms();
            ClearYardDraft();
            var masks=Resources.Load<CityGroundClearance>(CityGroundClearance.Resource);
            if(!delete&&masks&&masks.stamps.Any(s=>s!=null&&s.Footprint.Overlaps(Rect.MinMaxRect(target.min.x,target.min.z,target.max.x,target.max.z))))
                yardNotice="Рядом есть сохранённые маски сброса. Они действуют и на новое покрытие.";
            return true;
        }
        void YardScene(SceneView view,Ray ray)
        {
            if(yardMoving){YardMoveScene(view,ray);return;}
            var ev=Event.current;
            if(ev.type==EventType.Layout)HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if(ev.type==EventType.MouseMove)view.Repaint();
            if(ev.type==EventType.KeyDown&&!EditorGUIUtility.editingTextField&&!ev.command&&!ev.control)
            {
                if(ev.keyCode==KeyCode.Escape)ClearYardDraft();
                else if(ev.keyCode==KeyCode.Backspace)RemoveYardNode();
                else if(ev.keyCode is KeyCode.Return or KeyCode.KeypadEnter)CommitYard(false);
                else if(yardDraft.Tile&&ev.keyCode is KeyCode.Q or KeyCode.E)
                    yardDraft.angle=Mathf.DeltaAngle(0,yardDraft.angle+(ev.keyCode==KeyCode.Q?-1:1)*(ev.shift?15f:1f));
                else return;
                ev.Use();view.Repaint();Repaint();return;
            }
            if(GroundUnder(ray) is not Vector3 point)return;
            bool click=ev.type==EventType.MouseDown&&ev.button==0;
            if(yardPick)
            {
                if(yardPlan&&(click||ev.type==EventType.Repaint))
                {
                    var near=PickYardFace(yardPlan,point,.45f);
                    if(near!=null)
                    {
                        if(ev.type==EventType.Repaint)DrawYardPreview(near,near.Route(),near.level,Color.yellow);
                        if(click)SelectYard(near);
                    }
                }
                if(click)ev.Use();return;
            }
            bool hover=mouseOverWindow==view;
            bool canSnap=yardSnap&&!ev.control&&!ev.command&&yardPlan;
            for(int i=0;i<yardDraft.points.Count;i++)
            {
                Vector3 pos=yardDraft.points[i]+Vector3.up*.52f;
                Handles.color=i==yardNode?Color.yellow:Color.white;
                EditorGUI.BeginChangeCheck();
                var moved=Handles.Slider2D(pos,Vector3.up,Vector3.right,Vector3.forward,HandleUtility.GetHandleSize(pos)*.085f,Handles.DotHandleCap,Vector2.zero);
                if(EditorGUI.EndChangeCheck())
                {
                    moved.y=0;
                    if(canSnap)yardPlan.Snap(yardDraft,ref moved,magnet);
                    yardNode=i;yardDraft.points[i]=moved;Repaint();
                }
            }
            if(click&&ev.type!=EventType.Used&&GUIUtility.hotControl==0)
            {
                if(canSnap)yardPlan.Snap(yardDraft,ref point,magnet);
                if(yardDraft.tool==Tool.Mark&&followRoad&&yardDraft.points.Count==0)
                {
                    float top=OnSurface(point).y;
                    foreach(var hit in Physics.RaycastAll(point+Vector3.up*.51f,Vector3.down,.55f,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore))
                        if(hit.normal.y>.95f&&hit.collider.GetComponentInParent<CityChunk>()&&hit.point.y<=.45f)
                            top=Mathf.Max(top,hit.point.y);
                    yardDraft.level=Mathf.Clamp(top+.009f,.009f,.45f);
                }
                if(yardDraft.Tile&&yardDraft.points.Count!=0)yardDraft.points[0]=point;
                else yardDraft.points.Add(point);
                yardNode=yardDraft.points.Count-1;
                if(yardDraft.Tile&&string.IsNullOrEmpty(yardDraft.id))CommitYard(false);
                ev.Use();view.Repaint();Repaint();return;
            }
            if(ev.type!=EventType.Repaint)return;
            bool ghost=hover&&GUIUtility.hotControl==0;
            bool replace=ghost&&yardDraft.Tile&&yardDraft.points.Count!=0;
            bool append=ghost&&!replace;
            float angle=yardDraft.angle,level=yardDraft.level,previewLevel;
            Vector3 oldCentre=replace?yardDraft.points[0]:default;
            bool snapped=ghost&&canSnap&&yardPlan.Snap(yardDraft,ref point,magnet);
            if(append)yardDraft.points.Add(point);
            if(replace)yardDraft.points[0]=point;
            Vector3[] path;
            try {path=yardDraft.Route();previewLevel=yardDraft.level;}
            finally
            {
                if(append)yardDraft.points.RemoveAt(yardDraft.points.Count-1);
                if(replace)yardDraft.points[0]=oldCentre;
                yardDraft.angle=angle;yardDraft.level=level;
            }
            var color=snapped?Color.green:Color.cyan;
            if(ghost)
            {
                Handles.color=color;
                Handles.DrawWireDisc(point+Vector3.up*(previewLevel+.02f),Vector3.up,snapped?.24f:.12f);
            }
            DrawYardPreview(yardDraft,path,previewLevel,color);
        }
    }
}

using System;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Edge = Panos.City.TramNetwork.Edge;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        bool freeRailMode, freeLink = true, freeIncoming;
        int freeEdge = -1, freeNode = -1, freeOp;
        float freeT = .5f;
        Quaternion freeTurnBasis = Quaternion.identity;
        static readonly string[] RailEditTabs = { "Узлы участка", "Точка на пути" };
        static readonly string[] RailOps = { "Сдвиг", "Поворот", "Изгиб" };
        static readonly string[] RailSides = { "По ходу", "До узла" };
        Bounds[] freeBounds;
        TramNetwork.Curve[] freeBoundsSource;
        TramNetwork.Curve[] freeBoundsStamp;

        void ForgetFreePoint()
        {
            freeEdge = freeNode = -1;
        }

        bool FreeAnchorValid => tracks && freeEdge == rail && (uint)rail < (uint)tracks.edges.Count &&
            (uint)freeNode < (uint)tracks.nodes.Count && (tracks.edges[rail].a == freeNode || tracks.edges[rail].b == freeNode);

        bool FreePointPanel()
        {
            bool enabled = GUILayout.Toolbar(freeRailMode ? 1 : 0, RailEditTabs) == 1;
            if(enabled != freeRailMode) { FinishRailDrag(); freeRailMode=enabled; ForgetFreePoint(); SceneView.RepaintAll(); }
            if(!enabled) return false;
            if(freeEdge != rail || (freeNode >= 0 && !FreeAnchorValid)) ForgetFreePoint();
            GUILayout.Label("Щёлкни в Scene по оси нужной колеи. Клик выбирает место, но не меняет путь.",EditorStyles.wordWrappedMiniLabel);
            if(freeEdge < 0) return true;
            var edge=tracks.edges[rail];
            if(edge.authoredStage!=0)
                EditorGUILayout.HelpBox("Здесь видна авторская модель дороги. Если она закрывает нативный путь, временно отключи слой этого участка в меню детализации.",MessageType.Info);
            if(!FreeAnchorValid)
            {
                GUILayout.Label($"Точка на участке {rail+1} · параметр кривой {freeT:P1}");
                if(GUILayout.Button("Редактировать здесь (Enter)")) ActivateFreePoint();
                GUILayout.Label("Внутри участка будет вставлен узел без изменения формы кривой. У конца используется существующий узел.", EditorStyles.wordWrappedMiniLabel);
            }
            else
            {
                bool ordinary = tracks.CanSmoothJoint(freeNode);
                GUILayout.Label($"Участок {rail+1} · узел {freeNode}", EditorStyles.boldLabel);
                freeOp=GUILayout.Toolbar(freeOp,RailOps);
                if(freeOp==2 && ordinary)
                {
                    freeIncoming=GUILayout.Toolbar(freeIncoming?1:0,RailSides)==1;
                    freeLink=EditorGUILayout.ToggleLeft("Держать обе касательные на одной прямой",freeLink);
                }
                GUILayout.Label(freeOp switch {
                    0=>"Тяни стрелки или плоскость манипулятора. Соседние концы остаются на месте.",
                    1=>"Поверни кольцо в Scene, чтобы изменить направление пути вокруг точки, не меняя длины касательных.",
                    _=>"Тяни оранжевую касательную: направление и длина задают форму изгиба."
                },EditorStyles.wordWrappedMiniLabel);
                if(!ordinary) GUILayout.Label("На стрелке и тупике поворот и изгиб меняют только выбранную ветвь. Общий узел стрелки здесь защищён от сдвига.",EditorStyles.wordWrappedMiniLabel);
                using(new EditorGUI.DisabledScope(!ordinary))
                {
                    if(GUILayout.Button("Сгладить стык в этой точке"))
                    {
                        BeginTrackEdit("Сгладить выбранный стык");
                        if(tracks.SmoothJoint(freeNode,tangentArm)) ChangedRails();
                    }
                }
            }
            if(GUI.changed) SceneView.RepaintAll();
            return true;
        }

        static int AnchorAt(TramNetwork map,int index,float t,out bool created)
        {
            created=false;
            var e=map.edges[index];var p=map.Point(e,t);
            float da=Vector3.Distance(p,map.nodes[e.a].point),db=Vector3.Distance(p,map.nodes[e.b].point);
            if(Mathf.Min(da,db)<=.20f) return da<=db?e.a:e.b;
            created=true;
            return map.Split(index,t); // exact de Casteljau; full edge metadata and original index retained.
        }

        void ActivateFreePoint()
        {
            if(freeEdge!=rail || FreeAnchorValid) return;
            var e=tracks.edges[rail];
            var p=tracks.Point(e,freeT);
            bool insert=Vector3.Distance(p,tracks.nodes[e.a].point)>.20f && Vector3.Distance(p,tracks.nodes[e.b].point)>.20f;
            if(insert) BeginTrackEdit("Вставить узел в выбранной точке");
            freeNode=AnchorAt(tracks,rail,freeT,out bool created);
            editEnd=freeNode==e.b;
            freeT=editEnd?1:0;
            freeIncoming=editEnd;
            if(created) ChangedRails(); else { Repaint();SceneView.RepaintAll(); }
        }

        static Vector3 Arm(Edge e,int node) => e.a==node?e.from:e.to;
        static void SetArm(Edge e,int node,Vector3 arm)
        {
            if(e.a==node)e.from=arm;else e.to=arm;
        }

        static bool WriteRailArm(Edge selected,Edge opposite,int node,Vector3 arm,bool link)
        {
            if(!float.IsFinite(arm.sqrMagnitude)||arm.sqrMagnitude<.0004f) return false;
            SetArm(selected,node,arm);
            if(link && opposite!=null)
                SetArm(opposite,node,-arm.normalized*Arm(opposite,node).magnitude);
            return true;
        }

        static void TurnRailArms(Edge selected,Edge opposite,int node,Quaternion turn)
        {
            SetArm(selected,node,turn*Arm(selected,node));
            if(opposite!=null) SetArm(opposite,node,turn*Arm(opposite,node));
        }

        void FreePointScene(SceneView view,Ray ray)
        {
            var ev=Event.current;
            if(freeEdge==rail && (uint)rail < (uint)paths.Length)
            {
                var e=tracks.edges[rail];
                if(ev.type==EventType.Repaint)
                {
                    Handles.color=Color.cyan; Handles.DrawAAPolyLine(3f,paths[rail].points);
                    var p=FreeAnchorValid?tracks.nodes[freeNode].point:tracks.Point(e,freeT);
                    Handles.color=Color.yellow; Handles.SphereHandleCap(0,p,Quaternion.identity,HandleUtility.GetHandleSize(p)*.11f,EventType.Repaint);
                }
                if(FreeAnchorValid) FreeAnchorHandles(view,e);
                else if(ev.type==EventType.KeyDown && (ev.keyCode==KeyCode.Return||ev.keyCode==KeyCode.KeypadEnter))
                { ActivateFreePoint(); ev.Use();return; }
            }
            if(ev.type!=EventType.MouseDown || ev.button!=0 || ev.alt || GUIUtility.hotControl!=0)return;
            if(PickFreeRail(view.camera,ray,ev.mousePosition,out int edge,out float t))
            {
                rail=freeEdge=edge;freeNode=-1;freeT=t;pairedRail=-1;editEnd=t>.5f;
                if(ev.clickCount>=2) ActivateFreePoint();
            }
            else ForgetFreePoint();
            ev.Use();Repaint();view.Repaint();
        }

        void FreeAnchorHandles(SceneView view,Edge selected)
        {
            var p=tracks.nodes[freeNode].point;
            Edge before=null,after=null;int incoming=0,outgoing=0;
            foreach(var e in tracks.edges)
            {
                if(e.a==freeNode){after=e;outgoing++;}
                if(e.b==freeNode){before=e;incoming++;}
            }
            bool simple=incoming==1&&outgoing==1;
            var active=simple?(freeIncoming?before:after):selected;
            var other=simple?(freeIncoming?after:before):null;
            var arm=Arm(active,freeNode);
            Handles.color=Color.white;
            if(freeOp==0)
            {
                if(incoming>1||outgoing>1)return;
                EditorGUI.BeginChangeCheck();
                var moved=Handles.PositionHandle(p,Quaternion.identity);
                if(EditorGUI.EndChangeCheck() && CanMoveNode(freeNode,moved))
                { BeginRailDrag(view,"Подвинуть точку пути",freeNode); tracks.nodes[freeNode].point=moved; PreviewRailDrag(); }
            }
            else if(freeOp==1)
            {
                // Capture zero roll only on idle; keep the exact handle basis while dragging.
                if(!railDragOwner)
                {
                    var forward=active.a==freeNode?arm:-arm;
                    if(forward.sqrMagnitude<1e-8f)return;
                    forward.Normalize();
                    freeTurnBasis=Quaternion.LookRotation(forward,Mathf.Abs(forward.y)>.98f?Vector3.right:Vector3.up);
                }
                EditorGUI.BeginChangeCheck();
                var turned=Handles.RotationHandle(freeTurnBasis,p);
                if(EditorGUI.EndChangeCheck())
                {
                    var delta=turned*Quaternion.Inverse(freeTurnBasis);
                    BeginRailDrag(view,"Повернуть путь вокруг точки",freeNode);
                    TurnRailArms(active,other,freeNode,delta);freeTurnBasis=turned;PreviewRailDrag();
                }
            }
            else
            {
                if(Event.current.type==EventType.Repaint)
                {
                    if(other!=null){Handles.color=Color.cyan;Handles.DrawDottedLine(p,p+Arm(other,freeNode),3f);}
                    Handles.color=new Color(1f,.55f,.08f); Handles.DrawDottedLine(p,p+arm,3f);
                    Handles.SphereHandleCap(0,p+arm,Quaternion.identity,HandleUtility.GetHandleSize(p+arm)*.11f,EventType.Repaint);
                }
                EditorGUI.BeginChangeCheck();
                var target=Handles.PositionHandle(p+arm,Quaternion.identity)-p;
                if(EditorGUI.EndChangeCheck() && float.IsFinite(target.sqrMagnitude) && target.sqrMagnitude>=.0004f)
                {
                    BeginRailDrag(view,"Изменить касательную пути",freeNode);
                    WriteRailArm(active,other,freeNode,target,freeLink);PreviewRailDrag();
                }
            }
        }

        // Closest point on a perspective-projected line. Linear interpolation of
        // screen distance alone is wrong on steeply foreshortened track.
        static void TryRailSegment(Vector3 a,Vector3 b,Vector2 mouse,bool ortho,int j,int count,int i,
            ref float best,ref float depth,ref int edge,ref float t)
        {
            if(a.z<=0 || b.z<=0) return;
            Vector2 start=a,dir=(Vector2)b-start;
            float u=Mathf.Clamp01(Vector2.Dot(mouse-start,dir)/Mathf.Max(1e-9f,dir.sqrMagnitude));
            float d=(start+dir*u-mouse).sqrMagnitude;
            float k=ortho?u:u*a.z/Mathf.Max(1e-8f,(1-u)*b.z+u*a.z);
            float z=Mathf.Lerp(a.z,b.z,k);
            if(d>best || (d==best && z>=depth))return;
            best=d;depth=z;edge=i;t=(j+k)/count;
        }

        bool PickFreeRail(Camera cam,Ray ray,Vector2 mouse,out int edge,out float t)
        {
            edge=-1;t=0;float best=14f*14f,depth=float.PositiveInfinity;
            if(freeBoundsSource!=paths)
            {
                freeBoundsSource=paths;freeBounds=new Bounds[paths.Length];freeBoundsStamp=new TramNetwork.Curve[paths.Length];
            }
            float pixelToWorld=2*Mathf.Tan(cam.fieldOfView*Mathf.Deg2Rad*.5f);
            float picks=15f*EditorGUIUtility.pixelsPerPoint/Mathf.Max(1f,cam.pixelHeight);
            for(int i=0;i<paths.Length;i++)
            {
                var c=paths[i];Vector3 lift=Vector3.up*tracks.edges[i].RailHeight;
                if(freeBoundsStamp[i]!=c)
                {
                    var hull=new Bounds(c.points[0]+lift,Vector3.zero);
                    foreach(var pos in c.points) hull.Encapsulate(pos+lift);
                    freeBounds[i]=hull;freeBoundsStamp[i]=c;
                }
                var box=freeBounds[i];
                float z=Vector3.Dot(box.center-cam.transform.position,cam.transform.forward)+box.extents.magnitude;
                if(z<=cam.nearClipPlane)continue;
                box.Expand(2*picks*(cam.orthographic?2*cam.orthographicSize:z*pixelToWorld)+.01f);
                if(!box.IntersectRay(ray))continue;
                Vector3 a=HandleUtility.WorldToGUIPointWithDepth(c.points[0]+lift);
                for(int j=1;j<c.points.Length;j++)
                {
                    var b=HandleUtility.WorldToGUIPointWithDepth(c.points[j]+lift);
                    TryRailSegment(a,b,mouse,cam.orthographic,j-1,c.points.Length-1,i,ref best,ref depth,ref edge,ref t);
                    a=b;
                }
            }
            return edge>=0;
        }
    }
}

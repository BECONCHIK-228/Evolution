using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Item=Panos.City.CityYardPlan.Item;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        bool yardMoving;
        Item yardDrawBackup, yardMoveOriginal;
        SceneView yardMoveView;
        int yardMoveControl;
        Vector3 yardMoveGrab;
        Vector2 yardMoveTarget;
        bool yardMoveDragged;
        string yardMoveBaseline;
        Item SavedYard(string id)=>!yardPlan||string.IsNullOrEmpty(id)?null:yardPlan.items.Find(v=>v!=null&&v.id==id);

        static Vector3 YardCenter(Item item)
        {
            var bounds=new Bounds(item.points[0],Vector3.zero);
            for(int i=1;i<item.points.Count;i++)bounds.Encapsulate(item.points[i]);
            var p=bounds.center;p.y=0;return p;
        }

        void SetYardMoveMode(bool on)
        {
            CancelYardMoveDrag();
            if(on)
            {
                var saved=SavedYard(yardDraft.id);
                if(saved!=null&&JsonUtility.ToJson(saved)!=JsonUtility.ToJson(yardDraft))
                {yardNotice="Сначала примени изменения выбранного элемента или нажми «Новый».";return;}
                yardDrawBackup=yardDraft;yardMoving=true;yardPick=false;
                PickForMove(saved);
            }
            else
            {
                yardMoving=false;
                var saved=SavedYard(yardDrawBackup?.id);
                yardDraft=saved!=null?CopyItem(saved):yardDrawBackup??new Item();
                yardDrawBackup=null;yardNotice=null;
            }
            SceneView.RepaintAll();Repaint();
        }

        void PickForMove(Item saved)
        {
            yardNotice=null;
            if(saved==null){yardDraft=new Item();yardMoveTarget=default;}
            else
            {
                yardDraft=CopyItem(saved);var p=YardCenter(saved);
                yardMoveTarget=new Vector2(p.x,p.z);
            }
            Repaint();SceneView.RepaintAll();
        }

        void OpenYardPropMove()
        {
            SwitchCityMode(Mode.Objects);ResetPropTool();propTool=0;snapProps=snapNeighbors=false;
        }

        void DrawYardMovePanel()
        {
            if(GUILayout.Button("Переместить предмет, растение или модуль площадки"))
            {
                OpenYardPropMove();GUIUtility.ExitGUI();
            }
            EditorGUILayout.HelpBox("Зажми ЛКМ на плитке, дорожке, бордюре, ограде или разметке и потяни. Обычно сдвиг свободный; Shift задаёт шаг 0,25 м. Отпусти, чтобы применить; Esc отменяет перенос. Отдельный клик только выделяет.",MessageType.Info);
            if(yardPlan&&yardPlan.items.Count>0)
            {
                var labels=yardPlan.items.Select((v,i)=>$"{i+1} · {YardModes[(int)v.tool]} · {v.points[0].x:F1}, {v.points[0].z:F1}").ToArray();
                int current=yardPlan.items.FindIndex(v=>v.id==yardDraft.id);
                int next=EditorGUILayout.Popup("На карте",current,labels);
                if(next!=current&&next>=0){CancelYardMoveDrag();PickForMove(yardPlan.items[next]);}
            }
            if(!string.IsNullOrEmpty(yardDraft.id))
            {
                using var disabled=new EditorGUI.DisabledScope(yardMoveOriginal!=null);
                yardMoveTarget=EditorGUILayout.Vector2Field("Центр X/Z, м",yardMoveTarget);
                if(GUILayout.Button("Перенести центр в X/Z"))
                {
                    var item=SavedYard(yardDraft.id);var dest=new Vector3(yardMoveTarget.x,0,yardMoveTarget.y);
                    if(!float.IsFinite(dest.sqrMagnitude))yardNotice="Введи конечные координаты X/Z.";
                    else if(item!=null&&BeginYardMove(item,YardCenter(item)))
                    {PreviewYardMove(dest);EndYardMove(true);}
                }
            }
            if(!string.IsNullOrEmpty(yardNotice))EditorGUILayout.HelpBox(yardNotice,MessageType.Info);
        }

        // All drag samples use the same immutable points and grab offset. Nothing is written
        // to the plan, meshes, colliders or BuildingOverrides until a valid mouse-up.
        bool BeginYardMove(Item item,Vector3 grab)
        {
            if(item?.points==null||item.points.Count==0||SavedYard(item.id)==null||!float.IsFinite(grab.sqrMagnitude))return false;
            PickForMove(item);
            yardMoveOriginal=CopyItem(item);yardMoveBaseline=JsonUtility.ToJson(item);
            yardMoveGrab=grab;yardMoveDragged=false;return true;
        }

        void PreviewYardMove(Vector3 point,bool quarterStep=false)
        {
            if(yardMoveOriginal==null||!float.IsFinite(point.sqrMagnitude))return;
            var delta=point-yardMoveGrab;delta.y=0;
            if(quarterStep){delta.x=Mathf.Round(delta.x*4f)*.25f;delta.z=Mathf.Round(delta.z*4f)*.25f;}
            for(int i=0;i<yardMoveOriginal.points.Count;i++)
                yardDraft.points[i]=yardMoveOriginal.points[i]+delta;
            yardMoveDragged=delta.sqrMagnitude>.000001f;
            var center=YardCenter(yardDraft);yardMoveTarget=new Vector2(center.x,center.z);
        }

        bool EndYardMove(bool apply)
        {
            if(yardMoveOriginal==null)return false;
            var id=yardMoveOriginal.id;var saved=SavedYard(id);
            bool changed=yardMoveDragged;string baseline=yardMoveBaseline;
            yardMoveOriginal=null;yardMoveBaseline=null;yardMoveDragged=false;
            if(yardMoveControl!=0&&GUIUtility.hotControl==yardMoveControl)GUIUtility.hotControl=0;
            yardMoveControl=0;yardMoveView=null;
            string message=null;bool committed=false;
            if(apply&&changed)
            {
                if(saved==null||JsonUtility.ToJson(saved)!=baseline)
                    message="Элемент изменился во время переноса. Выбери его заново.";
                else
                {
                    Undo.IncrementCurrentGroup();
                    committed=CommitYard(false);message=yardNotice;
                }
            }
            PickForMove(SavedYard(id));yardNotice=message;
            return committed;
        }
        void CancelYardMoveDrag(){if(yardMoveOriginal!=null)EndYardMove(false);}
        void RefreshYardMoveSelection()
        {
            if(!yardMoving)return;
            var id=yardDraft?.id;
            CancelYardMoveDrag();PickForMove(SavedYard(id));
        }

        Item PickYardMoveTarget(Ray worldRay,Vector3 flat)
        {
            if(!yardPlan)return null;
            // A ground-plane ray can land metres behind the top of a tall fence in
            // an oblique Scene view. Resolve the visible yard mesh first. Asking the
            // face picker at the hit X/Z still keeps markings selectable over tiles.
            if(Physics.Raycast(worldRay,out var hit,Mathf.Infinity,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore)&&
                hit.collider.name.StartsWith("Двор · ",System.StringComparison.Ordinal)&&hit.transform.IsChildOf(world.transform))
            {
                var physical=PickYardFace(yardPlan,world.transform.InverseTransformPoint(hit.point),.08f);
                if(physical!=null)return physical;
            }
            return PickYardFace(yardPlan,flat,.45f);
        }

        void YardMoveScene(SceneView view,Ray ray)
        {
            var ev=Event.current;
            int id=GUIUtility.GetControlID("CityYardMove".GetHashCode(),FocusType.Passive);
            if(ev.type==EventType.Layout&&!ev.alt)HandleUtility.AddDefaultControl(id);
            bool mine=yardMoveOriginal!=null&&yardMoveView==view;
            if(mine&&(GUIUtility.hotControl!=yardMoveControl||ev.type==EventType.Ignore))
            {CancelYardMoveDrag();return;}
            if(mine&&ev.type==EventType.KeyDown&&ev.keyCode==KeyCode.Escape)
            {CancelYardMoveDrag();ev.Use();return;}
            Vector3? point=GroundUnder(ray);
            if(mine&&ev.rawType==EventType.MouseUp&&ev.button==0)
            {
                // Ignore mouse jitter on a pure click, but sample the final position after a drag.
                if(yardMoveDragged&&point.HasValue)PreviewYardMove(point.Value,ev.shift);
                EndYardMove(point.HasValue);if(ev.type!=EventType.Used)ev.Use();return;
            }
            if(mine&&ev.type==EventType.MouseDrag&&ev.button==0)
            {
                if(point.HasValue)PreviewYardMove(point.Value,ev.shift);
                ev.Use();view.Repaint();Repaint();return;
            }
            if(ev.type==EventType.MouseMove){view.Repaint();return;}
            bool over=mouseOverWindow==view;
            if(view==SceneView.lastActiveSceneView&&yardMoveOriginal!=null&&!yardMoveView)
            {CancelYardMoveDrag();return;}
            if(ev.type==EventType.MouseDown&&ev.button==0&&!ev.alt&&GUIUtility.hotControl==0&&HandleUtility.nearestControl==id&&yardMoveOriginal==null)
            {
                var pick=point.HasValue?PickYardMoveTarget(ray,point.Value):null;
                if(pick!=null&&BeginYardMove(pick,point.Value))
                {yardMoveControl=id;yardMoveView=view;GUIUtility.hotControl=id;GUIUtility.keyboardControl=0;}
                else PickForMove(null);
                ev.Use();return;
            }
            if(ev.type!=EventType.Repaint)return;
            using var scope=new Handles.DrawingScope(world.transform.localToWorldMatrix);
            if(yardMoveOriginal!=null)DrawYardPreview(yardMoveOriginal,yardMoveOriginal.Route(),yardMoveOriginal.level,new Color(.8f,.8f,.8f,.65f));
            if(!string.IsNullOrEmpty(yardDraft.id))
                DrawYardPreview(yardDraft,yardDraft.Route(),yardDraft.level,Color.cyan);
            if(over&&yardMoveOriginal==null&&yardPlan&&point.HasValue)
            {
                var pick=PickYardMoveTarget(ray,point.Value);
                if(pick!=null&&pick.id!=yardDraft.id)DrawYardPreview(pick,pick.Route(),pick.level,Color.yellow);
            }
        }
    }
}

using System;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Stamp=Panos.City.CityGroundClearance.Stamp;
using Layer=Panos.City.CityGroundClearance.Layer;

namespace Panos.CityEditor
{
    internal sealed class CityGroundClearWindow : EditorWindow
    {
        internal const string AssetPath="Assets/Resources/Kemerovo/GroundClearance.asset";
        static CityGroundClearWindow current;
        public static void DisableCapture(){if(current){current.active=false;current.painting=false;current.pending.Clear();current.Repaint();SceneView.RepaintAll();}}
        public static bool CapturesScene=>current&&current.active&&!EditorApplication.isPlayingOrWillChangePlaymode;
        [SerializeField] float radius=5;
        [SerializeField] bool square,active=true;
        [SerializeField] Layer layers=Layer.All;
        readonly List<Stamp> pending=new();
        bool painting,rejected;
        Vector2 last;
        const int StrokeLimit=256,TileLimit=4096;
        [MenuItem("pAnos/Кемерово/Кисть сброса поверхности")]
        internal static void Open()
        {
            var w=GetWindow<CityGroundClearWindow>("Сброс поверхности");
            w.minSize=new Vector2(280,235);w.active=true;w.Show();w.Focus();SceneView.RepaintAll();
        }
        void OnEnable(){current=this;SceneView.beforeSceneGui+=Scene;Undo.undoRedoPerformed+=Repaint;}
        void OnDisable(){SceneView.beforeSceneGui-=Scene;Undo.undoRedoPerformed-=Repaint;pending.Clear();painting=false;if(current==this)current=null;}
        void OnGUI()
        {
            EditorGUILayout.HelpBox("Сброс до исходного рельефа: ЛКМ/мазок удаляет только покрытие в выбранной области, вместе с коллизией. Не удаляет исходные дороги из каталога, здания, реку, мосты и трамвайные пути. Границы и история сохраняются. Пока маска активна, новые покрытия выбранных слоёв в её пределах тоже скрываются; маски можно восстановить.",MessageType.Info);
            active=EditorGUILayout.ToggleLeft("Кисть активна в Scene",active);
            radius=EditorGUILayout.Slider("Радиус, м",radius,.5f,80f);
            square=GUILayout.Toolbar(square?1:0,new[]{"Круг","Квадрат"})==1;
            layers=(Layer)EditorGUILayout.EnumFlagsField("Сбрасывать",layers);
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(AssetPath);
            GUILayout.Label($"Сохранённых отпечатков: {asset?.stamps.Count??0}");
            using(new EditorGUILayout.HorizontalScope())
            {
                if(GUILayout.Button("Отменить последнее"))Undo.PerformUndo();
                if(GUILayout.Button("Повторить"))Undo.PerformRedo();
            }
            using(new EditorGUI.DisabledScope(!asset||asset.stamps.Count==0))
                if(GUILayout.Button("Восстановить все сбросы…")&&EditorUtility.DisplayDialog("Восстановление","Убрать все маски сброса? Это действие можно отменить.","Восстановить","Отмена"))
                    CityGroundClearanceEditor.RestoreAll(asset);
            if(rejected)EditorGUILayout.HelpBox("Красные отпечатки не применены (защита трамвая, воды, или лимит мазка).",MessageType.Warning);
            if(!active&&painting){painting=false;pending.Clear();SceneView.RepaintAll();}
        }
        bool GroundPoint(Event e,out Vector2 q)
        {
            var ray=HandleUtility.GUIPointToWorldRay(e.mousePosition);
            if(new Plane(Vector3.up,Vector3.zero).Raycast(ray,out float d)&&d<3000)
            {var p=ray.GetPoint(d);q=new Vector2(p.x,p.z);return true;}
            q=default;return false;
        }
        Stamp Make(Vector2 p)=>new Stamp{center=p,radius=radius,square=square,layers=layers&Layer.All};
        bool Safe(Stamp stamp)
        {
            if(!stamp.Valid)return false;
            var w=FindFirstObjectByType<CityWorld>();if(!w)return false;
            if(CityGroundClearance.RailsProtected(stamp,Resources.Load<TramNetwork>(TramNetwork.Resource)))return false;
            // Do not store a brush that could silently affect a later unloaded bridge tile.
            Rect b=stamp.Footprint;
            var lo=w.CellAt(new Vector3(b.xMin,0,b.yMin));var hi=w.CellAt(new Vector3(b.xMax,0,b.yMax));
            for(int z=lo.y;z<=hi.y;z++)for(int x=lo.x;x<=hi.x;x++)
            {
                var chunk=w.LoadedChunk(new Vector2Int(x,z));
                if(!chunk||chunk.GroundClearanceProtectedTerrain)return false;
            }
            return true;
        }
        void Queue(Vector2 p)
        {
            if(pending.Count>=StrokeLimit){rejected=true;return;}
            var stamp=Make(p);if(!Safe(stamp)){rejected=true;return;}pending.Add(stamp);
        }
        void Outline(Stamp stamp,Color color)
        {
            Handles.color=color;var polygon=stamp.Polygon();var pts=new Vector3[polygon.Length+1];
            for(int i=0;i<pts.Length;i++){var p=polygon[i%polygon.Length];pts[i]=new Vector3(p.x,.32f,p.y);}
            Handles.DrawAAPolyLine(3f,pts);
        }
        void Scene(SceneView view)
        {
            if(!CapturesScene||current!=this)return;
            var e=Event.current;if(e==null)return;
            bool point=GroundPoint(e,out var q);
            if(e.type==EventType.Layout&&!e.alt)HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if(e.type==EventType.Repaint)
            {
                foreach(var pendingStamp in pending)Outline(pendingStamp,new Color(.2f,.85f,.9f,.6f));
                if(point){var stamp=Make(q);Outline(stamp,Safe(stamp)?new Color(.2f,1f,.75f):new Color(1f,.2f,.18f));}
            }
            if(e.type==EventType.KeyDown&&e.keyCode==KeyCode.Escape)
            {pending.Clear();painting=false;active=false;e.Use();Repaint();return;}
            if(e.alt||e.button!=0)return;
            if(!point&&e.type!=EventType.MouseUp)return;
            if(e.type==EventType.MouseDown)
            {pending.Clear();painting=true;rejected=false;last=q;Queue(q);e.Use();view.Repaint();Repaint();}
            else if(e.type==EventType.MouseDrag&&painting)
            {
                float step=Mathf.Max(.2f,radius*.35f),length=Vector2.Distance(last,q);
                if(length>=step)
                {
                    int count=Mathf.Min(StrokeLimit-pending.Count,Mathf.FloorToInt(length/step));
                    var direction=(q-last).normalized;
                    for(int i=0;i<count;i++){last+=direction*step;Queue(last);}
                    if(count==0)rejected=true;
                }
                e.Use();view.Repaint();Repaint();
            }
            else if(e.type==EventType.MouseUp&&painting)
            {
                if(point&&Vector2.Distance(last,q)>.25f*radius)Queue(q);
                painting=false;
                if(pending.Count>0)
                {
                    var existing=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(AssetPath);
                    if((existing?.stamps.Count??0)+pending.Count<=TileLimit)
                        CityGroundClearanceEditor.Append(pending);
                    else rejected=true;
                }
                pending.Clear();e.Use();view.Repaint();Repaint();
            }
            else if(e.type==EventType.MouseMove){view.Repaint();}
        }
    }

    [InitializeOnLoad] internal static class CityGroundClearanceEditor
    {
        static int signature;
        static Rect[] previous=Array.Empty<Rect>();
        static Rect[] Footprints(CityGroundClearance a)=>a? a.stamps.Where(s=>s!=null&&s.Valid).Select(s=>s.Footprint).ToArray():Array.Empty<Rect>();
        static CityGroundClearanceEditor()
        {
            var a=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);signature=Signature(a);previous=Footprints(a);
            Undo.undoRedoPerformed+=UndoRefresh;
        }
        static int Signature(CityGroundClearance a)
        {
            unchecked{
                int h=17;if(!a||a.stamps==null)return h;
                foreach(var s in a.stamps)if(s!=null){h=h*31+s.center.GetHashCode();h=h*31+s.radius.GetHashCode();h=h*31+(int)s.layers;h=h*31+(s.square?1:0);}
                return h;
            }
        }
        static void UndoRefresh()
        {
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            int next=Signature(asset);if(next==signature)return;signature=next;
            if(asset){EditorUtility.SetDirty(asset);AssetDatabase.SaveAssetIfDirty(asset);}
            var nextRects=Footprints(asset);var affected=previous.Concat(nextRects).ToArray();previous=nextRects;
            RebuildLoaded(affected);
        }
        internal static CityGroundClearance LoadOrCreate()
        {
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            if(asset)return asset;
            asset=ScriptableObject.CreateInstance<CityGroundClearance>();
            AssetDatabase.CreateAsset(asset,CityGroundClearWindow.AssetPath);
            return asset;
        }
        internal static void Append(IEnumerable<Stamp> stamps)
        {
            var a=LoadOrCreate();var list=stamps.Where(s=>s!=null&&s.Valid).ToArray();
            if(list.Length==0)return;
            Undo.IncrementCurrentGroup();
            Undo.SetCurrentGroupName("Сброс поверхности");
            Undo.RecordObject(a,"Сброс поверхности");
            a.stamps.AddRange(list);
            Undo.FlushUndoRecordObjects();
            Commit(a,list.Select(s=>s.Footprint).ToArray());
        }
        internal static void RestoreAll(CityGroundClearance a)
        {
            var changed=Footprints(a);Undo.IncrementCurrentGroup();Undo.RecordObject(a,"Восстановить поверхность");a.stamps.Clear();Undo.FlushUndoRecordObjects();Commit(a,changed);
        }
        static void Commit(CityGroundClearance a,Rect[] changed)
        {
            signature=Signature(a);previous=Footprints(a);EditorUtility.SetDirty(a);AssetDatabase.SaveAssetIfDirty(a);RebuildLoaded(changed);
        }
        // Geometry may extend beyond the cell that owns it. Do not approximate that
        // with a fixed tile margin: rebuild loaded chunks once per completed stroke/Undo.
        internal static void RebuildLoaded(Rect[] changed=null)
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)return;
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(!w)return;
            bool Affected(CityChunk c)
            {
                if(changed==null)return true;
                // Actual world renderer bounds include overhanging meshes owned by neighbouring cells.
                foreach(var renderer in c.GetComponentsInChildren<Renderer>(true))
                {
                    Bounds b=renderer.bounds;var r=Rect.MinMaxRect(b.min.x,b.min.z,b.max.x,b.max.z);
                    if(changed.Any(a=>a.xMin<=r.xMax&&a.xMax>=r.xMin&&a.yMin<=r.yMax&&a.yMax>=r.yMin))return true;
                }
                return false;
            }
            var cells=w.LoadedChunks.Where(c=>c&&Affected(c)).Select(c=>c.Cell).ToArray();
            foreach(var cell in cells)w.Rebuild(cell);
            Physics.SyncTransforms();SceneView.RepaintAll();
        }
    }
}

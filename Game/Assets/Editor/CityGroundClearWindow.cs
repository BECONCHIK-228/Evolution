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
        SceneView cursorView;
        Vector2? cursorPosition;
        CityWorld areaWorld;
        Vector2Int? areaCell;
        public static void DisableCapture(){if(current){current.active=false;current.painting=false;current.pending.Clear();current.cursorView=null;current.cursorPosition=null;current.preview.Reset();current.Repaint();SceneView.RepaintAll();}}
        public static bool CapturesScene=>current&&current.active&&!EditorApplication.isPlayingOrWillChangePlaymode;
        [SerializeField] float radius=5;
        [SerializeField] float rectWidth,rectLength,rotation;
        readonly CityGroundClearPreview preview=new();
        CityWorld cachedWorld;
        Stamp lastSafety;
        bool cachedSafety;
        double safetyAt;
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
            w.minSize=new Vector2(300,390);w.active=true;w.Show();w.Focus();SceneView.RepaintAll();
        }
        void OnEnable()
        {
            current=this;
            // Rendering and GUIPointToWorldRay must use the Scene view camera/Handles
            // context. beforeSceneGui is too early and its drawing can disappear.
            SceneView.duringSceneGui+=Scene;Undo.undoRedoPerformed+=Repaint;
            SceneView.RepaintAll();
        }
        void OnDisable(){SceneView.duringSceneGui-=Scene;Undo.undoRedoPerformed-=Repaint;pending.Clear();preview.Reset();painting=false;cursorView=null;cursorPosition=null;if(current==this)current=null;}
        void OnGUI()
        {
            EditorGUILayout.HelpBox("Сброс до исходного рельефа: ЛКМ/мазок удаляет только покрытие в выбранной области, вместе с коллизией. Не удаляет исходные дороги из каталога, здания, реку, мосты и трамвайные пути. Границы и история сохраняются. Пока маска активна, новые покрытия выбранных слоёв в её пределах тоже скрываются; маски можно восстановить.",MessageType.Info);
            EditorGUI.BeginChangeCheck();
            active=EditorGUILayout.ToggleLeft("Кисть активна в Scene",active);
            square=GUILayout.Toolbar(square?1:0,new[]{"Круг","Прямоугольник"})==1;
            if(square)
            {
                if(rectWidth<=0)rectWidth=radius*2;if(rectLength<=0)rectLength=radius*2;
                rectWidth=Mathf.Clamp(EditorGUILayout.FloatField("Ширина, м",rectWidth),.5f,160f);
                rectLength=Mathf.Clamp(EditorGUILayout.FloatField("Длина, м",rectLength),.5f,160f);
                rotation=EditorGUILayout.Slider("Поворот, °",rotation,-180,180);
                GUILayout.Label($"{rectWidth:0.##} × {rectLength:0.##} м · Q/E ±1° · Shift + Q/E ±15°",EditorStyles.wordWrappedMiniLabel);
            }
            else radius=EditorGUILayout.Slider("Диаметр, м",radius*2,.5f,160f)*.5f;
            EditorGUILayout.HelpBox("Зелёный предпросмотр показывает только реальные выбранные поверхности, которые будут убраны. Контур на земле соответствует точному размеру и углу.",MessageType.None);
            layers=(Layer)EditorGUILayout.EnumFlagsField("Сбрасывать",layers);
            if(EditorGUI.EndChangeCheck()){lastSafety=null;SceneView.RepaintAll();}
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(AssetPath);
            GUILayout.Label($"Сохранённых отпечатков: {asset?.stamps.Count??0}");
            if(CityGroundClearanceEditor.Awaiting.Count>0)GUILayout.Label("Обновление покрытия…",EditorStyles.miniLabel);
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
        bool GroundPoint(Vector2 mouse,out Vector2 q)
        {
            var ray=HandleUtility.GUIPointToWorldRay(mouse);
            // Prefer a real ground-level collider when the chunk is available;
            // the construction plane remains a valid *preview* even before streaming.
            if(Physics.Raycast(ray,out var hit,10000)&&hit.collider.GetComponentInParent<CityChunk>()&&hit.point.y>=-.30f&&hit.point.y<=.50f)
            {q=new Vector2(hit.point.x,hit.point.z);return true;}
            if(new Plane(Vector3.up,Vector3.zero).Raycast(ray,out float d)&&d<10000)
            {var p=ray.GetPoint(d);q=new Vector2(p.x,p.z);return true;}
            q=default;return false;
        }
        Stamp Make(Vector2 p)=>new Stamp{center=p,radius=radius,square=square,width=square?(rectWidth>0?rectWidth:radius*2):0,length=square?(rectLength>0?rectLength:radius*2):0,rotation=square?rotation:0,layers=layers&Layer.All};
        CityWorld World(){if(!cachedWorld)cachedWorld=FindFirstObjectByType<CityWorld>();return cachedWorld;}
        void EnsureArea(SceneView view,CityWorld world)
        {
            if(!world||!view.camera)return;
            world.DiscardStaleGroundClearanceEditorChunks();
            var cell=world.CellAt(view.camera.transform.position);
            if(areaWorld!=world||areaCell!=cell||world.LoadedCount==0||world.LoadingArea)
            {
                int before=world.LoadedCount;
                world.ShowArea(view.camera.transform.position,2,3);
                areaWorld=world;areaCell=cell;
                if(world.LoadedCount!=before){lastSafety=null;Repaint();}
                if(world.LoadingArea)view.Repaint();
            }
        }
        bool CachedSafe(Stamp s){double now=EditorApplication.timeSinceStartup;if(lastSafety==null||!lastSafety.Same(s)||now-safetyAt>.25){cachedSafety=Safe(s);lastSafety=s;safetyAt=now;}return cachedSafety;}
        bool Safe(Stamp stamp)
        {
            if(!stamp.Valid)return false;
            var w=World();if(!w)return false;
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
            var stamp=Make(p);if(!Safe(stamp)){rejected=true;return;}
            if(pending.Count==0||!pending[^1].Same(stamp))pending.Add(stamp);
        }
        void Outline(Stamp stamp,Color color)
        {
            var polygon=stamp.Polygon();var pts=new Vector3[polygon.Length+1];
            for(int i=0;i<pts.Length;i++){var p=polygon[i%polygon.Length];pts[i]=new Vector3(p.x,.07f,p.y);}
            var depth=Handles.zTest;var old=Handles.color;var matrix=Handles.matrix;
            try
            {
                Handles.matrix=Matrix4x4.identity;
                Handles.zTest=UnityEngine.Rendering.CompareFunction.Always;
                // Black halo + saturated border remain legible on both asphalt and grass.
                Handles.color=new Color(.025f,.03f,.025f,.96f);Handles.DrawAAPolyLine(10f,pts);
                Handles.color=color;Handles.DrawAAPolyLine(6f,pts);
            }
            finally{Handles.color=old;Handles.zTest=depth;Handles.matrix=matrix;}
        }
        void Scene(SceneView view)
        {
            if(!CapturesScene||current!=this||!view||!view.camera)return;
            var e=Event.current;if(e==null)return;
            view.wantsMouseMove=true;view.wantsMouseEnterLeaveWindow=true;
            if(e.rawType is EventType.MouseMove or EventType.MouseEnterWindow or EventType.MouseDown or EventType.MouseDrag or EventType.MouseUp)
            {cursorView=view;cursorPosition=e.mousePosition;}
            if(e.rawType==EventType.MouseLeaveWindow&&cursorView==view&&!painting)
            {cursorView=null;cursorPosition=null;view.Repaint();}
            if(e.type==EventType.KeyDown&&square&&!e.alt&&!e.command&&!e.control&&(e.keyCode==KeyCode.Q||e.keyCode==KeyCode.E)&&!EditorGUIUtility.editingTextField)
            {rotation=Mathf.DeltaAngle(0,rotation+(e.keyCode==KeyCode.Q?-1:1)*(e.shift?15f:1f));lastSafety=null;e.Use();view.Repaint();Repaint();return;}
            if(e.type==EventType.Layout&&!e.alt)HandleUtility.AddDefaultControl(GUIUtility.GetControlID(FocusType.Passive));
            if(e.type==EventType.Repaint)
            {
                var world=World();EnsureArea(view,world);
                // Repaint's Event.mousePosition is not always the last scene mouse
                // position (floating/docked windows and domain reload). Capture real
                // mouse events and project this same GUI point through the live camera.
                Vector2? mouse=cursorView==view?cursorPosition:null;
                if(!mouse.HasValue&&EditorWindow.mouseOverWindow==view)mouse=e.mousePosition;
                var stamp=mouse.HasValue&&GroundPoint(mouse.Value,out var hoverPoint)?Make(hoverPoint):null;
                bool safe=stamp!=null&&CachedSafe(stamp);
                preview.Draw(world,stamp,safe,pending,CityGroundClearanceEditor.Awaiting,CityGroundClearanceEditor.PreviewRevision);
                if(stamp!=null)Outline(stamp,safe?new Color(.2f,1f,1f,1):new Color(1f,.28f,.18f,1));
                return;
            }
            if(e.type==EventType.KeyDown&&e.keyCode==KeyCode.Escape)
            {pending.Clear();preview.ClearStroke();painting=false;active=false;e.Use();Repaint();return;}
            if(e.alt||e.button!=0)return;
            if(e.type==EventType.MouseDown&&GUIUtility.hotControl!=0)return;
            if(e.type==EventType.MouseMove){view.Repaint();return;}
            if(e.type is not (EventType.MouseDown or EventType.MouseDrag or EventType.MouseUp))return;
            bool point=GroundPoint(e.mousePosition,out var q);
            if(!point&&e.type!=EventType.MouseUp)return;
            if(e.type==EventType.MouseDown)
            {pending.Clear();preview.ClearStroke();painting=true;rejected=false;last=q;Queue(q);e.Use();view.Repaint();Repaint();}
            else if(e.type==EventType.MouseDrag&&painting)
            {
                float step=Mathf.Max(.10f,Make(q).ShortRadius*.50f),length=Vector2.Distance(last,q);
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
                if(point&&Vector2.Distance(last,q)>.25f*Make(q).ShortRadius)Queue(q);
                painting=false;
                if(pending.Count>0)
                {
                    var existing=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(AssetPath);
                    if((existing?.stamps.Count??0)+pending.Count<=TileLimit)
                        CityGroundClearanceEditor.AppendDeferred(pending);
                    else rejected=true;
                }
                pending.Clear();preview.ClearStroke();e.Use();view.Repaint();Repaint();
            }
        }
    }

    [InitializeOnLoad] internal static class CityGroundClearanceEditor
    {
        static int signature;
        static Stamp[] previous=Array.Empty<Stamp>();
        static readonly List<Stamp> awaiting=new();
        static bool scheduled;
        public static IReadOnlyList<Stamp> Awaiting=>awaiting;
        public static int PreviewRevision{get;private set;}
        static Stamp[] Snapshot(CityGroundClearance a)=>a? a.stamps.Where(s=>s!=null&&s.Valid).Select(s=>new Stamp{center=s.center,radius=s.radius,square=s.square,width=s.width,length=s.length,rotation=s.rotation,layers=s.layers}).ToArray():Array.Empty<Stamp>();
        static Rect[] Footprints(CityGroundClearance a)=>Snapshot(a).Select(x=>x.Footprint).ToArray();
        static CityGroundClearanceEditor()
        {
            var a=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);signature=Signature(a);previous=Snapshot(a);
            Undo.undoRedoPerformed+=UndoRefresh;
            AssemblyReloadEvents.beforeAssemblyReload+=FlushAwaiting;
            EditorApplication.playModeStateChanged+=state=>{if(state==PlayModeStateChange.ExitingEditMode)FlushAwaiting();};
        }
        static int Signature(CityGroundClearance a)
        {
            unchecked{
                int h=17;if(!a||a.stamps==null)return h;
                foreach(var s in a.stamps)if(s!=null){h=h*31+s.center.GetHashCode();h=h*31+s.radius.GetHashCode();h=h*31+(int)s.layers;h=h*31+(s.square?1:0);h=h*31+s.width.GetHashCode();h=h*31+s.length.GetHashCode();h=h*31+s.rotation.GetHashCode();}
                return h;
            }
        }
        static void UndoRefresh()
        {
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            int next=Signature(asset);if(next==signature)return;signature=next;
            if(asset){EditorUtility.SetDirty(asset);AssetDatabase.SaveAssetIfDirty(asset);}
            var nextStamps=Snapshot(asset);int common=0;
            while(common<previous.Length&&common<nextStamps.Length&&previous[common].Same(nextStamps[common]))common++;
            var affected=previous.Skip(common).Concat(nextStamps.Skip(common)).Concat(awaiting).Select(s=>s.Footprint).ToArray();
            previous=nextStamps;CancelAwaiting();PreviewRevision++;RebuildLoaded(affected);
        }
        internal static CityGroundClearance LoadOrCreate()
        {
            var asset=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            if(asset)return asset;
            asset=ScriptableObject.CreateInstance<CityGroundClearance>();
            AssetDatabase.CreateAsset(asset,CityGroundClearWindow.AssetPath);
            return asset;
        }
        internal static void Append(IEnumerable<Stamp> stamps)=>AppendCore(stamps,false);
        internal static void AppendDeferred(IEnumerable<Stamp> stamps)=>AppendCore(stamps,true);
        static void AppendCore(IEnumerable<Stamp> stamps,bool defer)
        {
            var a=LoadOrCreate();var added=new List<Stamp>();
            foreach(var s in stamps)
                if(s!=null&&s.Valid&&!a.stamps.Any(x=>x!=null&&x.Same(s))&&!added.Any(x=>x.Same(s)))added.Add(s);
            if(added.Count==0)return;
            Undo.IncrementCurrentGroup();
            Undo.SetCurrentGroupName("Сброс поверхности");
            Undo.RecordObject(a,"Сброс поверхности");
            a.stamps.AddRange(added);
            Undo.FlushUndoRecordObjects();
            Save(a);awaiting.AddRange(added);
            if(defer)
            {
                if(!scheduled){scheduled=true;EditorApplication.delayCall+=FlushAwaiting;}
                SceneView.RepaintAll();
            }
            else FlushAwaiting();
        }
        internal static void FlushAwaiting()
        {
            EditorApplication.delayCall-=FlushAwaiting;scheduled=false;
            if(awaiting.Count==0)return;
            var masks=awaiting.ToArray();awaiting.Clear();
            if(!Application.isPlaying)
            {
                var world=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
                if(world)world.ApplyGroundClearanceAppend(masks);
            }
            PreviewRevision++;SceneView.RepaintAll();
        }
        static void CancelAwaiting(){EditorApplication.delayCall-=FlushAwaiting;scheduled=false;awaiting.Clear();}
        internal static void RestoreAll(CityGroundClearance a)
        {
            var changed=Footprints(a).Concat(awaiting.Select(s=>s.Footprint)).ToArray();Undo.IncrementCurrentGroup();Undo.RecordObject(a,"Восстановить поверхность");a.stamps.Clear();Undo.FlushUndoRecordObjects();CancelAwaiting();Save(a);PreviewRevision++;RebuildLoaded(changed);
        }
        static void Save(CityGroundClearance a)
        {
            signature=Signature(a);previous=Snapshot(a);EditorUtility.SetDirty(a);AssetDatabase.SaveAssetIfDirty(a);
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
                if(c.GroundClearanceOriginalIntersects(changed))return true;
                // Actual world renderer bounds include overhanging meshes owned by neighbouring cells.
                foreach(var renderer in c.GetComponentsInChildren<Renderer>(true))
                {
                    Bounds b=renderer.bounds;var r=Rect.MinMaxRect(b.min.x,b.min.z,b.max.x,b.max.z);
                    if(changed.Any(a=>a.xMin<=r.xMax&&a.xMax>=r.xMin&&a.yMin<=r.yMax&&a.yMax>=r.yMin))return true;
                }
                return false;
            }
            var cells=w.LoadedChunks.Where(c=>c&&Affected(c)).Select(c=>c.Cell).ToArray();
            w.InvalidateGroundClearanceWarmCache();
            foreach(var cell in cells)w.Rebuild(cell);
            Physics.SyncTransforms();SceneView.RepaintAll();
        }
    }
}

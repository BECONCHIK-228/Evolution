// Run in a disposable copy: copy into Assets/StreetKit/Editor and use
// -executeMethod Panos.Editor.StreetKitChecks.Run (Unity 6000.3.31f1).
using System;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Object=UnityEngine.Object;
namespace Panos.Editor
{
    public static class StreetKitChecks
    {
        static void Check(bool value,string message){if(!value)throw new Exception(message);}
        public static void Run()
        {
            var window=ScriptableObject.CreateInstance<StreetPainter>();
            try
            {
                // Camera flight keys must remain available to Scene, even when no prop is selected.
                foreach(var key in new[]{KeyCode.W,KeyCode.A,KeyCode.S,KeyCode.D,KeyCode.Q,KeyCode.E})
                {
                    var input=new Event{type=EventType.KeyDown,keyCode=key};
                    window.EditingKey(input);
                    Check(input.type==EventType.KeyDown,"Editor consumed navigation key "+key);
                }
            }
            finally{Object.DestroyImmediate(window);}
            Debug.Log("COURTYARD NAVIGATION KEYS PASS");
            int triangles=0;
            foreach(string file in new[]{"Rudnichny","RudnichnyEast"})
                CityReader.Read(System.IO.File.ReadAllBytes("Assets/Resources/"+file+".bytes"),
                    (x,z,solid,vertices,indices)=>{triangles+=indices.Length/3;});
            Check(triangles==4621151,"Map triangle count changed");
            var scene=EditorSceneManager.OpenScene("Assets/Scenes/Rudnichny.unity");
            var data=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
            var pipelineBefore=QualitySettings.renderPipeline;
            using(var preview=new StreetPreview())
            {
                var timer=System.Diagnostics.Stopwatch.StartNew();
                preview.Load(data);
                timer.Stop();
                var lighting=QualitySettings.renderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
                Check(lighting && lighting!=pipelineBefore && lighting.shadowDistance>=2200,"Preview shadow pipeline missing");
                var sceneView=EditorWindow.GetWindow<SceneView>();
                sceneView.sceneLighting=false;
                preview.LightSceneViews();
                Check(sceneView.sceneLighting,"Scene lighting not enabled");
                bool sunlight=false;
                foreach(var light in Resources.FindObjectsOfTypeAll<Light>())
                    if(light.name=="Летнее солнце · предпросмотр") sunlight=light.type==LightType.Directional && light.shadows==LightShadows.Soft;
                Check(sunlight,"Preview sun missing");
                Check(preview.MeshCount==3188 && preview.Triangles==4621151,"Preview is missing map sectors");
                int colliders=preview.Count;
                Debug.Log("FULL MAP PASS meshes="+preview.MeshCount+" triangles="+preview.Triangles+
                    " loadMs="+timer.ElapsedMilliseconds+" allocatedMiB="+
                    UnityEngine.Profiling.Profiler.GetTotalAllocatedMemoryLong()/1048576);
                foreach(var start in data.spawns)
                {
                    var center=new Vector3(start.x,data.Height(start.x,start.z)+start.lift,start.z);
                    StreetPainter.MoveCamera(center,start.yaw);
                    Check(Vector3.Distance(SceneView.lastActiveSceneView.pivot,center)<.01f,"Camera did not reach "+start.name);
                    preview.Load(data);
                    Check(preview.Count==colliders && preview.MeshCount==3188,"Navigation changed loaded map");
                    Check(preview.Count>0,"Missing ground: "+start.name);
                    Check(preview.Hit(new Ray(new Vector3(start.x,data.Height(start.x,start.z)+start.lift+100,start.z),Vector3.down),out _),"No start surface: "+start.name);
                    Debug.Log("COURTYARD START PASS "+start.name);
                }
                var extent=data.extent;
                var overview=new Vector3((extent[0]+extent[2])*.5f,0,(extent[1]+extent[3])*.5f);
                StreetPainter.MoveCamera(overview,0,Mathf.Max(extent[2]-extent[0],extent[3]-extent[1])*.6f,65);
                Check(SceneView.lastActiveSceneView.size>6000 && SceneView.lastActiveSceneView.cameraSettings.farClip>=30000,
                    "Overview does not cover the map");
                var p=data.spawns[0];
                // Above all map geometry so picking tests are independent of map details.
                var point=new Vector3(p.x,500,p.z);
                preview.Load(data);
                var layer=ScriptableObject.CreateInstance<StreetLayout>();
                const string path="Assets/Resources/StreetLayouts/CourtyardCheck.asset";
                AssetDatabase.CreateAsset(layer,path);
                try
                {
                    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/StreetKit/Props/Лавка.prefab");
                    Check(prefab,"Missing bench");
                    var item=new StreetLayout.Item{prefab=prefab,position=point,yaw=0};
                    StreetPainter.Change(layer,item);
                    preview.Refresh();
                    Check(preview.Bounds(layer,0,out var bounds),"Missing preview bounds");
                    Check(preview.Pick(layer,new Ray(bounds.center+Vector3.up*10,Vector3.down))==0,"Cannot pick own prop");
                    var other=ScriptableObject.CreateInstance<StreetLayout>();
                    Check(preview.Pick(other,new Ray(bounds.center+Vector3.up*10,Vector3.down))==-1,"Picked another owner's prop");
                    Object.DestroyImmediate(other);
                    Undo.IncrementCurrentGroup();
                    item.position+=new Vector3(3,2,4);item.yaw=90;
                    int group=Undo.GetCurrentGroup();
                    var intermediate=item;intermediate.position+=Vector3.right;
                    StreetPainter.Replace(layer,0,intermediate);
                    StreetPainter.Replace(layer,0,item);
                    Undo.CollapseUndoOperations(group);
                    AssetDatabase.SaveAssetIfDirty(layer);
                    preview.UpdateItem(layer,0);
                    Check(preview.Bounds(layer,0,out var moved) && Vector3.Distance(moved.center,bounds.center)>4,"Preview did not move");
                    Undo.PerformUndo();
                    Check(layer.items[0].position==point && layer.items[0].yaw==0,"Move undo failed");
                    Undo.PerformRedo();
                    Check(layer.items[0].position==item.position && layer.items[0].yaw==90,"Move redo failed");
                    AssetDatabase.SaveAssetIfDirty(layer);
                    Check(System.IO.File.ReadAllText(path).Contains("yaw: 90"),"Rotation not saved");
                    var spawned=StreetLayout.Spawn(layer.items[0],null);
                    Check(spawned.transform.position==item.position && Quaternion.Angle(spawned.transform.rotation,Quaternion.Euler(0,90,0))<.01f,"Play transform mismatch");
                    Object.DestroyImmediate(spawned);
                    StreetPainter.Change(layer,layer.items[0]);
                    Check(layer.items.Count==2,"Duplicate failed");
                    StreetPainter.Change(layer,default,1);
                    Check(layer.items.Count==1,"Delete failed");
                    Undo.PerformUndo();Check(layer.items.Count==2,"Delete undo failed");
                    foreach(string name in new[]{"Песочница","Стол со скамьями","Ограда 2 м","Велопарковка"})
                    {
                        var prop=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/StreetKit/Props/"+name+".prefab");
                        Check(prop && prop.GetComponentsInChildren<Collider>().Length>0,"Missing prop/collision "+name);
                        foreach(var renderer in prop.GetComponentsInChildren<Renderer>()) Check(renderer.sharedMaterial,"Missing material "+name);
                    }
                }
                finally{Undo.ClearUndo(layer);AssetDatabase.DeleteAsset(path);}
                preview.Dispose();Check(!preview.Active,"Preview leaked");
            }
            Check(QualitySettings.renderPipeline==pipelineBefore,"Pipeline not restored");
            Check(!SceneView.lastActiveSceneView.sceneLighting,"Scene lighting not restored");
            foreach(var light in Resources.FindObjectsOfTypeAll<Light>())
                Check(light.name!="Летнее солнце · предпросмотр","Preview light leaked");
            Debug.Log("PREVIEW LIGHTING LIFECYCLE PASS");
            Check(!scene.isDirty,"Editing dirtied shared scene");
            Debug.Log("COURTYARD CHECKS COMPLETE");
        }
    }
}

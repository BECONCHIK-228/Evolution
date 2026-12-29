using System;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Style= Panos.City.CityOverrides.CurbStyle;
using Spec= Panos.City.CityOverrides.CurbSpec;
using Range= Panos.City.CityOverrides.CurbRange;
using Profile= Panos.City.CityOverrides.RoadProfile;

namespace Panos.CityEditor
{
    internal static class CityCustomCurbChecks
    {
        static void Require(bool good,string description)
        {
            if(!good)throw new InvalidOperationException("CUSTOM CURBS: "+description);
            Debug.Log("CUSTOM_CURB_PASS: "+description);
        }
        static bool Near(float a,float b,float tolerance=.003f)=>Mathf.Abs(a-b)<tolerance;
        static MeshFilter[] Curbs(GameObject root)=>root.GetComponentsInChildren<MeshFilter>()
            .Where(x=>x.name.StartsWith("Бордюры · ")).ToArray();
        static bool HasPoint(MeshFilter[] meshes,float x,float z)
        {
            // Horizontal coverage of an actual triangle, including the long quad
            // interiors, not merely the vertices or the bounds of a combined mesh.
            var p=new Vector2(x,z);
            float Cross(Vector2 u,Vector2 v)=>u.x*v.y-u.y*v.x;
            foreach(var m in meshes)
            {
                var v=m.sharedMesh.vertices;var t=m.sharedMesh.triangles;
                for(int i=0;i<t.Length;i+=3)
                {
                    Vector2 A=new(v[t[i]].x,v[t[i]].z),B=new(v[t[i+1]].x,v[t[i+1]].z),C=new(v[t[i+2]].x,v[t[i+2]].z);
                    float det=Cross(B-A,C-A);
                    if(Mathf.Abs(det)<.00001f)continue;
                    float u=Cross(p-A,C-A)/det,w=Cross(B-A,p-A)/det;
                    if(u>=0&&w>=0&&u+w<=1.0001f)return true;
                }
            }
            return false;
        }
        static Profile Example()
        {
            return new Profile{curbs=false,lanes=2,left=2,right=2,
                leftCurb=new Spec{style=Style.Beveled,width=.30f,height=.22f},
                rightCurb=new Spec{style=Style.RedStone,width=.20f,height=.08f},
                curbRanges=new[]{new Range{from=.25f,to=.50f,left=Spec.Preset(Style.None),
                    right=new Spec{style=Style.Low,width=.40f,height=0}}}};
        }
        public static void Run()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Batch check only");
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var world=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            var sample=new GameObject("Curb QA sample");var old=new GameObject("Legacy QA sample");
            var edit=ScriptableObject.CreateInstance<CityOverrides>();
            const string assetPath="Assets/__CurbQA.asset";
            if(AssetDatabase.LoadMainAssetAtPath(assetPath))throw new InvalidOperationException("QA asset already exists");
            bool created=false;
            try
            {
                var profile=Example();var road=new CityChunk.Road{Id="qa-curb",Kind=2,Width=8,
                    Points=new[]{Vector3.zero,Vector3.forward*40},Profile=profile};
                var chunk=sample.AddComponent<CityChunk>();chunk.Roads.Add(road);
                chunk.Roads.Add(new CityChunk.Road{Id="qa-junction",Kind=2,Width=6,
                    Points=new[]{new Vector3(-15,0,30),new Vector3(15,0,30)}});
                world.BuildRoadSample(chunk,road);
                var meshes=Curbs(sample);
                Require(meshes.Length==3,"three configured styles batched into three meshes");
                MeshFilter M(string name)=>meshes.Single(m=>m.name.Contains(name));
                var bevel=M("фаской").sharedMesh.bounds;var red=M("красные").sharedMesh.bounds;var low=M("Пониженные").sharedMesh.bounds;
                Require(Near(bevel.min.x,-4.30f)&&Near(bevel.max.y,.295f),"left .30m width, .22m above asphalt; bevel built");
                var redStart=M("красные").sharedMesh.vertices.Where(v=>Near(v.z,0)).ToArray();
                Require(Near(redStart.Max(v=>v.x),4.20f)&&Near(redStart.Max(v=>v.y),.155f),"right .20m width, .08m above asphalt; red stone built");
                var lowCore=M("Пониженные").sharedMesh.vertices.Where(v=>v.z>=10.649f&&v.z<=19.351f).ToArray();
                Require(Near(lowCore.Max(v=>v.x),4.40f)&&Near(lowCore.Max(v=>v.y),.075f),"flush interval .40m wide at road height");
                Require(HasPoint(meshes,-4.15f,5)&&!HasPoint(meshes,-4.12f,15)&&HasPoint(meshes,-4.15f,23),"local left remove only within selected arc-length range");
                Require(HasPoint(meshes,4.32f,15)&&!HasPoint(meshes,4.32f,5),"local right width and flush style independent of left");
                Require(!HasPoint(meshes,-4.12f,30)&&!HasPoint(meshes,4.10f,30),"junction gaps preserved");
                var asphalt=sample.GetComponentsInChildren<MeshFilter>().Single(m=>m.name=="Дорожное полотно").sharedMesh.bounds;
                Require(Near(asphalt.min.x,-4)&&Near(asphalt.max.x,4)&&Near(asphalt.max.z,40),"roadway limits and original path unchanged");
                world.BuildRoadSample(old.AddComponent<CityChunk>(),new CityChunk.Road{Id="qa-legacy",Kind=2,Width=8,
                    Points=road.Points,Profile=new Profile{curbs=true}});
                Require(Curbs(old).Length==0&&old.GetComponentsInChildren<MeshFilter>().Any(m=>m.name=="Бордюры"),"legacy saves preserve original renderer");
                edit.roads.Add(new CityOverrides.Road{id="manual-qa",cell=Vector2Int.zero,width=8,points=road.Points,profile=profile});
                AssetDatabase.CreateAsset(edit,assetPath);created=true;AssetDatabase.SaveAssets();AssetDatabase.ImportAsset(assetPath,ImportAssetOptions.ForceUpdate);
                var restored=AssetDatabase.LoadAssetAtPath<CityOverrides>(assetPath);
                Require(restored.roads[0].profile.CurbAt(1,.375f).style==Style.None&&Near(restored.roads[0].profile.CurbAt(-1,.375f).width,.4f),"Unity asset serializes independent local side profiles");
                Undo.RecordObject(restored,"QA curb dimensions");restored.roads[0].profile.leftCurb=Spec.Preset(Style.Granite);Undo.FlushUndoRecordObjects();
                Undo.PerformUndo();Require(restored.roads[0].profile.leftCurb.style==Style.Beveled,"Undo restores old left curb dimensions");
                Undo.PerformRedo();Require(restored.roads[0].profile.leftCurb.style==Style.Granite,"Redo restores changed curb style");
                // Direct actual tile build, using only a temporary in-memory edit asset.
                var scratch=ScriptableObject.CreateInstance<CityOverrides>();var prior=world.Edits;
                scratch.raduga.enabled=false;
                // A short explicit test road at the original cell origin, with its
                // profile isolated from the existing live edits (which are not saved).
                scratch.roads.Add(new CityOverrides.Road{id="manual-curb-qa-physics",cell=Vector2Int.zero,width=8,
                    flatCoordinates=true,points=new[]{new Vector3(840,0,840),new Vector3(840,0,880)},profile=Example()});
                try
                {
                    using(var serialized=new SerializedObject(world))
                    {serialized.FindProperty("edits").objectReferenceValue=scratch;serialized.ApplyModifiedPropertiesWithoutUndo();}
                    world.ShowArea(new Vector3(840,0,840),0);world.Rebuild(Vector2Int.zero);Physics.SyncTransforms();
                    var physical=world.LoadedChunk(Vector2Int.zero).GetComponentsInChildren<MeshCollider>()
                        .Where(c=>c.name.StartsWith("Бордюры · ")).ToArray();
                    Require(physical.Length>=3&&physical.All(c=>c.enabled&&c.sharedMesh!=null),"actual city tile builds solid mesh colliders for custom styles");
                    var hit=Physics.RaycastAll(new Vector3(844.32f,2,855),Vector3.down,3)
                        .Any(h=>h.collider.name.Contains("Пониженные")&&Near(h.point.y,.075f,.01f));
                    Require(hit,"flush edge collision at the measured surface height");
                }
                finally
                {
                    using(var serialized=new SerializedObject(world))
                    {serialized.FindProperty("edits").objectReferenceValue=prior;serialized.ApplyModifiedPropertiesWithoutUndo();}
                    UnityEngine.Object.DestroyImmediate(scratch);
                }
                Debug.Log("KEMEROVO_CUSTOM_CURBS_PASS");
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(sample);UnityEngine.Object.DestroyImmediate(old);
                Undo.ClearUndo(edit);
                if(created)AssetDatabase.DeleteAsset(assetPath);else UnityEngine.Object.DestroyImmediate(edit);
            }
        }
    }
}

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    // OSM 87810762 (service building, power=substation, 1 level, height 6m).
    // Exact mapped shell + roof as seen in satellite. Facade is not claimed to be a
    // photographically exact copy; intentionally no fabricated sign/doors/interior.
    public static class CityAuroraUtilityEditor
    {
        const string Id="89918220288",Folder="Assets/City/Buildings/AuroraUtility",Prefab=Folder+"/AuroraUtility.prefab";
        static readonly Vector3 Centre=new(892.6782227f,0,2024.0814819f);
        static readonly Vector2[] Ring={new(878.080849f,2023.697428f),new(900.825814f,2011.975432f),new(907.275597f,2024.454404f),new(884.524307f,2036.187531f)};
        static Vector3 At(int j,float y)=>new(Ring[j].x-Centre.x,y,Ring[j].y-Centre.z);
        static Mesh Save(Mesh m,string path)
        {
            var previous=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(previous){EditorUtility.CopySerialized(m,previous);Object.DestroyImmediate(m);EditorUtility.SetDirty(previous);return previous;}
            AssetDatabase.CreateAsset(m,path);return m;
        }
        static Mesh Make(string name,bool render,bool far)
        {
            var v=new List<Vector3>();var idx=new List<int>();var uv=new List<Vector2>();
            void Q(Vector3 a,Vector3 b,Vector3 c,Vector3 d,int tile)
            {
                int p=v.Count;v.AddRange(new[]{a,b,c,d});idx.AddRange(new[]{p,p+1,p+2,p,p+2,p+3});
                float u=tile%8/8f+.006f,w=1f-tile/8/8f-.006f;
                uv.AddRange(new[]{new Vector2(u,w-.113f),new Vector2(u,w),new Vector2(u+.113f,w),new Vector2(u+.113f,w-.113f)});
            }
            for(int i=0;i<4;i++)
            {
                var a=At(i,0);var b=At((i+1)%4,0);float len=Vector3.Distance(a,b);int n=!render||far?1:Mathf.CeilToInt(len/3.2f);
                for(int s=0;s<n;s++)
                {
                    Vector3 l=Vector3.Lerp(a,b,s/(float)n),r=Vector3.Lerp(a,b,(s+1f)/n);
                    if(render){Q(l,l+Vector3.up*.45f,r+Vector3.up*.45f,r,32);Q(l+Vector3.up*.45f,l+Vector3.up*5.82f,r+Vector3.up*5.82f,r+Vector3.up*.45f,43);Q(l+Vector3.up*5.82f,l+Vector3.up*6f,r+Vector3.up*6f,r+Vector3.up*5.82f,35);}
                    else Q(l,l+Vector3.up*6f,r+Vector3.up*6f,r,43);
                }
            }
            Q(At(0,6),At(3,6),At(2,6),At(1,6),35);
            var mesh=new Mesh{name=name};mesh.SetVertices(v);mesh.SetTriangles(idx,0);mesh.SetUVs(0,uv);mesh.RecalculateNormals();mesh.RecalculateBounds();return mesh;
        }
        public static void Install()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Выйдите из Play Mode.");
            if(!AssetDatabase.IsValidFolder(Folder))AssetDatabase.CreateFolder("Assets/City/Buildings","AuroraUtility");
            var mat=AssetDatabase.LoadAssetAtPath<Material>("Assets/City/Buildings/Aurora6/Aurora6Atlas.mat");if(!mat)throw new InvalidDataException("Нет общего атласа Авроры");
            var data=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");if(!data)throw new InvalidDataException("Нет ManualEdits");
            var old=data.buildings.SingleOrDefault(x=>x.id==Id);var existing=AssetDatabase.LoadAssetAtPath<GameObject>(Prefab);
            if(old!=null&&(old.deleted||old.copy!=null||old.outline is {Length:>0}||old.model&&old.model!=existing||old.offset!=Vector3.zero||Mathf.Abs(old.rotationY)>.001f))throw new InvalidDataException("Технический корпус уже изменён вручную");
            var root=new GameObject("AuroraUtility");
            try
            {
                Mesh n=Save(Make("AuroraUtility_LOD0",true,false),Folder+"/Near.asset"),f=Save(Make("AuroraUtility_LOD1",true,true),Folder+"/Far.asset"),c=Save(Make("AuroraUtility_Hull",false,true),Folder+"/Hull.asset");
                MeshRenderer Render(Mesh m){var g=new GameObject(m.name);g.transform.SetParent(root.transform,false);g.AddComponent<MeshFilter>().sharedMesh=m;var rr=g.AddComponent<MeshRenderer>();rr.sharedMaterial=mat;return rr;}
                var lod=root.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.11f,new Renderer[]{Render(n)}),new LOD(.01f,new Renderer[]{Render(f)})});lod.RecalculateBounds();
                var shell=new GameObject("AuroraUtility_Collision");shell.transform.SetParent(root.transform,false);shell.AddComponent<MeshCollider>().sharedMesh=c;
                var prefab=PrefabUtility.SaveAsPrefabAsset(root,Prefab);if(!prefab)throw new InvalidDataException("Не сохранён техкорпус");
                Undo.RecordObject(data,"Техкорпус Авроры");if(old==null){old=new CityOverrides.Building{id=Id,modelScale=Vector2.one};data.buildings.Add(old);}old.model=prefab;old.blenderModel=false;old.modelHeight=0;EditorUtility.SetDirty(data);AssetDatabase.SaveAssets();AssetDatabase.TryGetGUIDAndLocalFileIdentifier(prefab,out string guid,out long fileId);
                Debug.Log($"AURORA_UTILITY_PASS {Id} guid={guid} fileID={fileId} near={n.triangles.Length/3} far={f.triangles.Length/3}, exact 4 corners, height6, shared atlas, one hull");
            }
            finally{Object.DestroyImmediate(root);}
        }
        public static void Verify()
        {
            var city=Object.FindFirstObjectByType<CityWorld>();if(!city){EditorSceneManager.OpenScene(CityProject.ScenePath);city=Object.FindFirstObjectByType<CityWorld>();}
            var cell=new Vector2Int(0,1);city.ShowArea(Centre,1);city.Rebuild(cell);var h=city.LoadedChunk(cell).Houses.Single(x=>x.Id==Id);
            if(!h.Model||Vector3.Distance(h.Model.position,Centre)>.03f||h.Rings[0].Length!=4||Mathf.Abs(h.Height-6)>.01f)throw new InvalidDataException("Точная привязка техкорпуса");
            var hull=h.Model.GetComponentsInChildren<MeshCollider>();if(hull.Length!=1||h.Model.GetComponentInChildren<LODGroup>().GetLODs().Length!=2)throw new InvalidDataException("Техкорпус: коллизия/LOD");
            Physics.SyncTransforms();var ray=Physics.RaycastAll(Centre+Vector3.up*9,Vector3.down,8).Any(x=>x.collider==hull[0]&&Mathf.Abs(x.point.y-6)<.04f);if(!ray)throw new InvalidDataException("Техкорпус: нет крыши");
            Debug.Log("AURORA_UTILITY_VERIFY_PASS");
        }
    }
}

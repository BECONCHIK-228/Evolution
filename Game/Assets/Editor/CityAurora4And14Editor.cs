using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using Unity.Collections;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    // Build scoped prefabs ONLY. The integrator registers the two KMC ids in the
    // current ManualEdits independently; this command never rewrites that asset.
    public static class CityAurora4And14Editor
    {
        const string Base="Assets/City/Buildings/";
        public const string KindergartenId="194199488512", Aurora4Id="89918318592";
        static readonly Vector3 KGPosition=new(734.585876f,0,1923.921326f),A4Position=new(672.718567f,0,1875.190979f);
        [Serializable] sealed class Plant {public string kind;public float x,z,yaw,width,depth,height;}
        [Serializable] sealed class Plants {public Plant[] plants;}
        [MenuItem("pAnos/Кемерово/Обслуживание/Собрать префабы Авроры 4 и 4А")]
        public static void BuildPrefabs()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Build("Aurora14",true);Build("Aurora4",false);AssetDatabase.SaveAssets();
        }
        static void Build(string name,bool garden)
        {
            string path=Base+name+"/"+name+".fbx";
            var importer=AssetImporter.GetAtPath(path) as ModelImporter;
            Need(importer&&!importer.addCollider,"FBX missing or automatic visual colliders enabled: "+path);
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(path);Need(asset,"Missing FBX "+path);
            var root=new GameObject(name);
            try
            {
                var obj=Object.Instantiate(asset,root.transform,false);obj.name="Geometry";
                var near=new List<Renderer>();var far=new List<Renderer>();int colliders=0;
                foreach(var mf in obj.GetComponentsInChildren<MeshFilter>(true))
                {
                    if(!mf.sharedMesh)continue;
                    var rr=mf.GetComponent<MeshRenderer>();
                    Need(rr,"Missing renderer "+mf.name);
                    if(mf.name.StartsWith("Collision_",StringComparison.Ordinal))
                    {
                        rr.enabled=false;var mc=mf.GetComponent<MeshCollider>();if(!mc)mc=mf.gameObject.AddComponent<MeshCollider>();
                        mc.sharedMesh=mf.sharedMesh;mc.convex=false;mc.isTrigger=false;colliders++;
                        continue;
                    }
                    Need(mf.GetComponent<Collider>()==null,"Visual collider: "+mf.name);
                    Need(rr.sharedMaterials.All(m=>m&&m.shader.name=="Universal Render Pipeline/Lit"&&AssetDatabase.GetAssetPath(m).StartsWith(Base+"AuroraShared/",StringComparison.Ordinal)),
                        "Material remap failed "+name+" "+mf.name);
                    if(mf.name.StartsWith("Near_",StringComparison.Ordinal))near.Add(rr);
                    else if(mf.name.StartsWith("Far_",StringComparison.Ordinal))far.Add(rr);
                    else throw new InvalidDataException("Unknown geometry group "+mf.name);
                }
                Need(near.Count>2&&far.Count>2&&colliders>1,"Incomplete mesh inventory "+name);
                var lod=root.AddComponent<LODGroup>();lod.fadeMode=LODFadeMode.None;
                lod.SetLODs(new[]{new LOD(garden ? .36f : .27f,near.ToArray()),new LOD(.001f,far.ToArray())});lod.RecalculateBounds();
                int plants=garden?BuildVegetation(root.transform):0;
                // Meshes use shared materials and imported asset references.
                string prefabPath=Base+name+"/"+name+".prefab";
                var saved=PrefabUtility.SaveAsPrefabAsset(root,prefabPath);
                Need(saved,"Couldn't create prefab "+name);
                Need(AssetDatabase.TryGetGUIDAndLocalFileIdentifier(saved,out string guid,out long fileId),"Prefab registration ID unavailable");
                Debug.Log($"AURORA_BUILD {name} GUID={guid} rootFileID={fileId} near={Triangles(near)} far={Triangles(far)} colliders={colliders} plants={plants}");
            }
            finally{Object.DestroyImmediate(root);}
        }
        static int BuildVegetation(Transform parent)
        {
            var json=AssetDatabase.LoadAssetAtPath<TextAsset>(Base+"Aurora14/Vegetation.json");
            Need(json,"Vegetation manifest missing");
            var list=JsonUtility.FromJson<Plants>(json.text)?.plants;Need(list!=null&&list.Length>0,"No confirmed greenery positions");
            var plantRoot=new GameObject("KG_ReusedVegetation").transform;plantRoot.SetParent(parent,false);
            foreach(var p in list)
            {
                Need(p.kind=="Hedge"||p.kind=="Birch","Unexpected plant type");
                var prefab=Resources.Load<GameObject>("Street/"+p.kind);Need(prefab,"Missing existing plant "+p.kind);
                var holder=new GameObject(p.kind).transform;holder.SetParent(plantRoot,false);
                var model=Object.Instantiate(prefab,holder,false);model.name="Shared";
                var rs=model.GetComponentsInChildren<Renderer>(true);Need(rs.Length>0,"No plant mesh");
                var b=rs[0].bounds;foreach(var rr in rs)b.Encapsulate(rr.bounds);
                Need(b.size.x>.01f&&b.size.y>.01f&&b.size.z>.01f,"Invalid plant bounds");
                var scale=new Vector3(p.width/b.size.x,p.height/b.size.y,p.depth/b.size.z);
                model.transform.localScale=Vector3.Scale(model.transform.localScale,scale);
                model.transform.localPosition=new Vector3(-b.center.x*scale.x,-b.min.y*scale.y,-b.center.z*scale.z);
                foreach(var collider in model.GetComponentsInChildren<Collider>(true))Object.DestroyImmediate(collider);
                holder.localPosition=new Vector3(p.x,0,p.z);holder.localRotation=Quaternion.Euler(0,p.yaw,0);
                if(p.kind=="Birch")
                {
                    var c=holder.gameObject.AddComponent<CapsuleCollider>();c.direction=1;c.radius=.13f;c.height=2.2f;c.center=new Vector3(0,1.1f,0);
                }
            }
            return list.Length;
        }
        static void Need(bool condition,string error){if(!condition)throw new InvalidDataException(error);}
        static ulong Triangles(IEnumerable<Renderer> rr)
        {
            ulong count=0;foreach(var r in rr){var f=r.GetComponent<MeshFilter>();if(f&&f.sharedMesh)for(int j=0;j<f.sharedMesh.subMeshCount;j++)count+=f.sharedMesh.GetIndexCount(j)/3;}
            return count;
        }
        [MenuItem("pAnos/Кемерово/Проверки/Авроры 4 и детсад 14")]
        public static void Verify()
        {
            if(Application.isBatchMode)EditorSceneManager.OpenScene(CityProject.ScenePath);
            var world=Object.FindFirstObjectByType<CityWorld>();Need(world,"City missing");
            world.ShowArea(KGPosition,1);Physics.SyncTransforms();
            var ch=world.LoadedChunk(new Vector2Int(0,1));Need(ch,"Tile 0,1 missing");
            var kg=ch.Houses.Single(h=>h.Id==KindergartenId);var a4=ch.Houses.Single(h=>h.Id==Aurora4Id);
            VerifyHouse(kg,KGPosition,"KG",12);
            VerifyHouse(a4,A4Position,"A4",22);
            bool Hit(Transform m,Vector3 position,string collider)
                =>Physics.RaycastAll(position+Vector3.up*2,Vector3.down,4).Any(h=>h.collider&&h.collider.transform.IsChildOf(m)&&h.collider.name.StartsWith(collider,StringComparison.Ordinal));
            foreach(var p in new[]{new Vector3(787.5f,0,1922.8f),new Vector3(778.2f,0,1924.5f),new Vector3(717.8f,0,1956.7f),new Vector3(748.0f,0,1953.2f)})
                Need(Hit(kg.Model,p,"Collision_KG_Paving"),"Missing actual kindergarten approach "+p);
            // Closed reference gate: the road is present up to this boundary and
            // the simple perimeter collider blocks exactly at the physical fence.
            var g=new Vector3(796.209782f,.86f,1918.894230f);var n=new Vector3(.865f,0,.502f);
            Need(Physics.RaycastAll(g+n*2,-n,4).Any(h=>h.collider&&h.collider.transform.IsChildOf(kg.Model)&&h.collider.name=="Collision_KG_Fence"),"Fence has no collision at reference gate");
            Debug.Log("AURORA_4_14_PASS original world footprints, scoped LOD, materials, physical approach and closed fence");
        }
        static void VerifyHouse(CityChunk.House h,Vector3 p,string token,int corners)
        {
            Need(h.Model&&h.Rings.Count==1&&h.Rings[0].Length==corners&&Vector3.Distance(h.Model.position,p)<.04f,"Wrong imported pivot / KMC ring "+h.Id);
            Need(Mathf.Abs(Mathf.DeltaAngle(h.Model.eulerAngles.y,0))<.04f&&Vector3.Distance(h.Model.localScale,Vector3.one)<.04f,"Unexpected transform "+h.Id);
            var f=h.Model.GetComponentsInChildren<MeshFilter>(true).Single(m=>m.name=="Collision_"+token+"_Shell");
            Need(f.GetComponent<MeshCollider>()&&!f.GetComponent<MeshRenderer>().enabled,"Hull must have collider only");
            using(var data=MeshUtility.AcquireReadOnlyMeshData(f.sharedMesh))
            using(var pos=new NativeArray<Vector3>(data[0].vertexCount,Allocator.Temp))
            {
                data[0].GetVertices(pos);
                var actual=pos.ToArray().Select(v=>f.transform.TransformPoint(v)).ToArray();
                foreach(var v in h.Rings[0])
                {
                    var q=p+new Vector3(v.x,0,v.y);
                    Need(actual.Any(x=>Vector2.Distance(new Vector2(x.x,x.z),new Vector2(q.x,q.z))<.045f&&Mathf.Abs(x.y)<.045f),"Hull failed source corner "+h.Id+" "+q);
                }
            }
            var lod=h.Model.GetComponentsInChildren<LODGroup>(true).First(l=>l.name.StartsWith("Aurora",StringComparison.Ordinal));
            var ls=lod.GetLODs();Need(ls.Length==2&&Triangles(ls[1].renderers)<Triangles(ls[0].renderers),"LOD not reducing geometry "+h.Id);
            Need(!h.Model.GetComponentsInChildren<MeshCollider>(true).Any(m=>!m.name.StartsWith("Collision_",StringComparison.Ordinal)),"Unnecessary detailed visual collider "+h.Id);
            foreach(var rr in ls.SelectMany(l=>l.renderers))
                Need(rr.sharedMaterials.All(m=>m&&m.shader.name=="Universal Render Pipeline/Lit"),"Bad URP material "+rr.name);
            // Every longer exposed wall retains its original physical edge.
            var ring=h.Rings[0];float sign=Mathf.Sign(Enumerable.Range(0,ring.Length).Sum(i=>ring[i].x*ring[(i+1)%ring.Length].y-ring[i].y*ring[(i+1)%ring.Length].x));
            for(int i=0;i<ring.Length;i++)
            {
                var a=ring[i];var b=ring[(i+1)%ring.Length];var v=b-a;if(v.magnitude<2)continue;
                var m=(a+b)*.5f;var side=new Vector2(v.y,-v.x).normalized*sign;
                var n=new Vector3(side.x,0,side.y);var start=p+new Vector3(m.x,3.8f,m.y)+n*2;
                Need(Physics.RaycastAll(start,-n,2.1f).Any(x=>x.collider==f.GetComponent<MeshCollider>()&&Mathf.Abs(x.distance-2)<.05f),"Hull edge failed "+h.Id+":"+i);
            }
            Debug.Log($"AURORA_VERIFY {h.Id} {corners} exact corners; near={Triangles(ls[0].renderers)} far={Triangles(ls[1].renderers)}");
        }
    }
}

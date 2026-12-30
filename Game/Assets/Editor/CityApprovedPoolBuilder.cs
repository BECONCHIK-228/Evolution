using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    public static class CityApprovedPoolBuilder
    {
        const string Base="Assets/City/ApprovedPool", Streets="Assets/Resources/Street";
        // Exact original surface materials are referenced directly. Instanced plant material variants
        // change only the instancing switch and keep the original atlas's texture GUID.
        static Material PlantMat(string name)
        {
            var path=Base+"/PlantMaterials/"+name+".mat"; var existing=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(existing)return existing;
            var input=name=="FP_Branches"?Resources.Load<Material>("Kemerovo/FriendshipBranches"):
                Resources.Load<Material>("Kemerovo/FriendshipParkMaterials/"+name);
            if(!input)throw new InvalidDataException("нет исходного материала "+name);
            var result=new Material(input){name=name+"_Approved",enableInstancing=true};
            AssetDatabase.CreateAsset(result,path);return result;
        }
        static Material SurfaceMat(string name) =>
            Resources.Load<Material>(name=="Gravel"?"Kemerovo/FriendshipGravel":"Kemerovo/FriendshipParkMaterials/FP_"+name);
        // Colour variant: reuse the approved geometry, existing alpha atlas, LODs and bark.
        static void BuildBurgundyHedge(CityApprovedPool.Entry e)
        {
            var source=AssetDatabase.LoadAssetAtPath<GameObject>(Streets+"/Park4K_Hedge.prefab");
            if(!source)throw new InvalidDataException("missing approved hedge");
            var root=Object.Instantiate(source);root.name=e.Kind;
            try {
                foreach(var t in root.GetComponentsInChildren<Transform>(true))
                    if(t.name.StartsWith("Park4K_Hedge",StringComparison.Ordinal)&&t.name!=e.Kind)
                        t.name=e.Kind+t.name.Substring("Park4K_Hedge".Length);
                foreach(var r in root.GetComponentsInChildren<Renderer>(true))
                    r.sharedMaterials=r.sharedMaterials.Select(m=>{
                        var stem=Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(m));
                        if(stem=="FP_bark")return m;
                        var tint=AssetDatabase.LoadAssetAtPath<Material>(Base+"/PlantMaterials/"+stem+"_Burgundy.mat");
                        if(!tint)throw new InvalidDataException("missing shared hedge tint "+stem);
                        if(tint.mainTexture!=m.mainTexture)throw new InvalidDataException("hedge atlas drift");
                        return tint;
                    }).ToArray();
                var result=PrefabUtility.SaveAsPrefabAsset(root,Streets+"/"+e.Kind+".prefab");
                if(!result)throw new InvalidDataException("failed approved hedge variant");
            }finally{Object.DestroyImmediate(root);}
        }
                static void BuildPlant(CityApprovedPool.Entry e,bool play=false)
        {
            if(e.Kind=="Park4K_HedgeBurgundy"){BuildBurgundyHedge(e);return;}
            var path=Base+"/Models/"+e.Kind+".fbx";
            var importer=AssetImporter.GetAtPath(path) as ModelImporter;
            if(!importer)throw new InvalidDataException("missing "+path);
            importer.isReadable=false;importer.importCameras=false;importer.importLights=false;importer.importAnimation=false;
            importer.addCollider=false;importer.meshCompression=ModelImporterMeshCompression.Off;
            importer.materialImportMode=ModelImporterMaterialImportMode.ImportStandard;
            importer.SaveAndReimport();
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(path);if(!asset)throw new InvalidDataException(path);
            var root=new GameObject(e.Kind);
            try
            {
                var art=Object.Instantiate(asset,root.transform,false);art.name=play?"Playground":"Botany";
                foreach(var group in art.GetComponentsInChildren<LODGroup>(true))Object.DestroyImmediate(group);
                var high=new List<Renderer>();var low=new List<Renderer>();
                foreach(var rend in art.GetComponentsInChildren<MeshRenderer>())
                {
                    var mesh=rend.GetComponent<MeshFilter>().sharedMesh;
                    if(!mesh)throw new InvalidDataException("mesh");
                    var label=mesh.name+" "+rend.name;
                    if(label.Contains("_LOD0"))high.Add(rend);else if(label.Contains("_LOD1"))low.Add(rend);
                    else throw new InvalidDataException("Неопределённый LOD "+label);
                    rend.sharedMaterials=rend.sharedMaterials.Select(m=>play?SurfaceMat(m.name.Substring(3)):PlantMat(m.name)).ToArray();
                }
                if(high.Count!=1||low.Count!=1)throw new InvalidDataException("два независимых LOD обязательны:"+e.Kind);
                var lod=root.AddComponent<LODGroup>();lod.fadeMode=LODFadeMode.None;
                // Individual trees preserve the detailed 4K representation at nearby walk
                // distance, then lower geometry; both thresholds are per model, not global.
                lod.SetLODs(new[]{new LOD(e.Tree?.065f:.08f,high.ToArray()),new LOD(e.Tree?.005f:.018f,low.ToArray())});
                lod.RecalculateBounds();
                if(play)PlayPhysics(root,e.Kind);
                else if(e.Tree)
                {
                    float r=Mathf.Max(.035f,e.Height*(e.Kind.Contains("Pine")?.018f:.021f));
                    var trunk=root.AddComponent<CapsuleCollider>();trunk.radius=r;
                    trunk.height=e.Height*(e.Kind.Contains("Pine")?.85f:.73f);
                    trunk.center=Vector3.up*(trunk.height*.5f);
                }
                Save(root,e.Kind);
            }finally{Object.DestroyImmediate(root);}
        }
        public static void BuildYardAssets()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Только в копии проекта");
            foreach(var e in CityApprovedPool.Entries)
                if(e.Plant&&!File.Exists(Streets+"/"+e.Kind+".prefab"))BuildPlant(e);
            foreach(string kind in new[]{"YardBalance","YardSteps","YardBars"})
                BuildPlant(new CityApprovedPool.Entry(kind,kind,0,0,false),true);
            AssetDatabase.SaveAssets();
        }
        static void PlayPhysics(GameObject root,string kind)
        {
            void Box(float x,float y,float z,float w,float h,float d)
            {
                var c=root.AddComponent<BoxCollider>();c.center=new(x,y,z);c.size=new(w,h,d);
            }
            if(kind=="YardSteps")
            {
                for(int i=-3;i<=3;i++)
                {
                    float h=.186f+.075f*(3-Mathf.Abs(i));
                    Box(i*.65f,h/2,0,.36f,h,.36f);
                }
                // FBX export maps Blender Y to Unity -Z.
                Box(0,.96f,-.48f,3.9f,.07f,.07f);
                for(int i=-1;i<=1;i++)Box(i*1.95f,.52f,-.48f,.11f,1.04f,.11f);
            }
            else if(kind=="YardBalance")
            {
                Box(0,.55f,0,3.04f,.12f,.22f);
                Box(0,.28f,0,.28f,.56f,.40f);
                foreach(int i in new[]{-1,1})
                {
                    Box(i*1.29f,.645f,0,.47f,.08f,.38f);
                    Box(i*1.5f,.725f,0,.065f,.22f,.38f);
                    Box(i*.96f,.75f,0,.06f,.32f,.06f); // vertical handle stem
                    Box(i*1.28f,.40f,0,.155f,.18f,.155f); // rubber stop
                    Box(i*.96f,.91f,0,.06f,.06f,.48f);
                }
            }
            else
            {
                foreach(int i in new[]{-1,1})
                {
                    Box(0,2.07f,i*.43f,2.8f,.1f,.1f);
                    foreach(int j in new[]{-1,1})Box(i*1.4f,1.09f,j*.43f,.11f,2.18f,.11f);
                    for(int j=1;j<=4;j++)Box(i*1.4f,j*.27f,0,.048f,.048f,.86f);
                }
                for(int j=-4;j<=4;j++)Box(j*.31f,2.07f,0,.044f,.044f,.86f);
            }
        }
        // Collider.Raycast deliberately isolates each test from the active city's geometry.
        // Also check open space; an oversized solid bounds box cannot pass.
        public static void VerifyYardPlayPhysics()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("Только в отдельной batch-копии");
            int probes=0;
            foreach(string kind in new[]{"YardBalance","YardBars","YardSteps"})
            {
                var asset=Resources.Load<GameObject>("Street/"+kind);
                if(!asset)throw new InvalidDataException("Нет модели: "+kind);
                var go=Object.Instantiate(asset);
                try
                {
                    go.transform.position=new Vector3(12,20,-7);
                    go.transform.rotation=Quaternion.Euler(0,37,0);
                    var boxes=go.GetComponentsInChildren<Collider>();
                    if(boxes.Length==0||boxes.Any(c=>c is not BoxCollider||c.isTrigger||!c.enabled))
                        throw new InvalidDataException("Неверные коллайдеры: "+kind);
                    Physics.SyncTransforms();
                    void Probe(Vector3 at,Vector3 direction,float range,bool expected)
                    {
                        probes++;
                        var ray=new Ray(go.transform.TransformPoint(at),go.transform.TransformDirection(direction));
                        if(boxes.Any(c=>c.Raycast(ray,out _,range))!=expected)
                            throw new InvalidDataException(kind+" физика: "+at+" / "+direction);
                    }
                    if(kind=="YardSteps")
                    {
                        for(int i=-3;i<=3;i++)
                        {
                            float h=.186f+.075f*(3-Mathf.Abs(i));
                            Probe(new Vector3(i*.65f,h+.1f,0),Vector3.down,.15f,true);
                            if(i<3)Probe(new Vector3(i*.65f+.325f,1,0),Vector3.down,1.1f,false);
                        }
                        Probe(new Vector3(.65f,1.12f,-.48f),Vector3.down,.22f,true);
                    }
                    else if(kind=="YardBalance")
                    {
                        Probe(new Vector3(0,1.1f,0),Vector3.down,.55f,true);
                        foreach(int i in new[]{-1,1})
                        {
                            Probe(new Vector3(i*1.29f,.85f,.13f),Vector3.down,.24f,true);
                            Probe(new Vector3(i*.96f,.75f,.2f),Vector3.back,.25f,true);
                            Probe(new Vector3(i*1.28f,.4f,.25f),Vector3.back,.28f,true);
                        }
                        Probe(new Vector3(.5f,.34f,.3f),Vector3.back,.6f,false);
                    }
                    else
                    {
                        for(int i=-4;i<=4;i++)Probe(new Vector3(i*.31f,2.24f,0),Vector3.down,.25f,true);
                        Probe(new Vector3(0,1.5f,.65f),Vector3.back,1.3f,false);
                        foreach(int i in new[]{-1,1})Probe(new Vector3(i*1.4f,1.22f,0),Vector3.down,.2f,true);
                    }
                }
                finally{Object.DestroyImmediate(go);}
            }
            Debug.Log("YARD_PLAY_PHYSICS_PASS probes="+probes);
        }

        static void Save(GameObject root,string kind)
        {
            var p=PrefabUtility.SaveAsPrefabAsset(root,Streets+"/"+kind+".prefab");
            if(!p)throw new InvalidDataException("не сохранён "+kind);
        }
        // One 4m gravel panel, or one 4.64m × 2.32m panel reproducing
        // the patterned circle's .29m period/.016m micro-seams exactly.
        static void BuildSurface(CityApprovedPool.Entry e)
        {
            var root=new GameObject(e.Kind);var v=new List<Vector3>();var uv=new List<Vector2>();var sub=new[]{new List<int>(),new List<int>(),new List<int>(),new List<int>()};
            bool gravel=e.Kind=="ParkWalkGravel",pattern=e.Kind=="ParkWalkPaving";
            float halfX=e.Step*.5f,halfZ=e.Radius,top=e.Height,bottom=-.025f;
            void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d,int mat)
            {
                int i=v.Count;v.AddRange(new[]{a,b,c,d});uv.AddRange(new[]{a,b,c,d}.Select(p=>new Vector2(p.x*.25f,p.z*.25f)));
                sub[mat].AddRange(new[]{i,i+1,i+2,i,i+2,i+3});
            }
            void Floor(float x1,float z1,float x2,float z2,float y,int mat)
                =>Quad(new(x1,y,z1),new(x1,y,z2),new(x2,y,z2),new(x2,y,z1),mat);
            Floor(-halfX,-halfZ,halfX,halfZ,gravel?top:top-.003f,0);
            Quad(new(-halfX,bottom,-halfZ),new(-halfX,bottom,halfZ),new(-halfX,top,halfZ),new(-halfX,top,-halfZ),0);
            Quad(new(halfX,bottom,halfZ),new(halfX,bottom,-halfZ),new(halfX,top,-halfZ),new(halfX,top,halfZ),0);
            Quad(new(halfX,bottom,-halfZ),new(-halfX,bottom,-halfZ),new(-halfX,top,-halfZ),new(halfX,top,-halfZ),0);
            Quad(new(-halfX,bottom,halfZ),new(halfX,bottom,halfZ),new(halfX,top,halfZ),new(-halfX,top,halfZ),0);
            if(!gravel)
                for(int j=0;j<8;j++)for(int i=-1;i<16;i++)
                {
                    float x=-halfX+i*.29f+(j%2)*.145f,z=-halfZ+j*.29f;
                    float a=Mathf.Max(x+.008f,-halfX),b=Mathf.Min(x+.282f,halfX);
                    if(b-a>.001f)
                    {
                        int code=pattern?new[]{1,2,1,3}[(i/3+j/2+8)%4]:2;
                        Floor(a,z+.008f,b,z+.282f,top,code);
                    }
                }
            var mesh=new Mesh{name=e.Kind+"_MetricMesh"};mesh.SetVertices(v);mesh.SetUVs(0,uv);
            var mats=gravel?new[]{SurfaceMat("Gravel")}:new[]{SurfaceMat("sand"),SurfaceMat("pavingA"),SurfaceMat("pavingB"),SurfaceMat("pavingC")};
            // Remove empty submeshes on single-colour selection while retaining material correspondence.
            var used=Enumerable.Range(0,mats.Length).Where(i=>sub[i].Count>0).ToArray();
            mesh.subMeshCount=used.Length;for(int n=0;n<used.Length;n++)mesh.SetTriangles(sub[used[n]],n);
            mesh.RecalculateNormals();mesh.RecalculateBounds();
            var assetPath=Base+"/"+mesh.name+".asset";
            if(AssetDatabase.LoadAssetAtPath<Mesh>(assetPath))throw new InvalidDataException("already exists; intentional rebuild requires explicit staged replacement: "+assetPath);
            AssetDatabase.CreateAsset(mesh,assetPath);
            root.AddComponent<MeshFilter>().sharedMesh=mesh;
            root.AddComponent<MeshRenderer>().sharedMaterials=used.Select(i=>mats[i]).ToArray();
            var box=root.AddComponent<BoxCollider>();box.center=new(0,(top+bottom)*.5f,0);box.size=new(e.Step,top-bottom,halfZ*2);
            try{Save(root,e.Kind);}finally{Object.DestroyImmediate(root);}
        }
        public static void BuildWalkLooks()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("строить в отдельной копии");
            const string dir="Assets/Resources/Kemerovo/ApprovedWalks";
            if(!AssetDatabase.IsValidFolder(dir))AssetDatabase.CreateFolder("Assets/Resources/Kemerovo","ApprovedWalks");
            var source=SurfaceMat("Gravel");
            if(!source || !source.mainTexture)throw new InvalidDataException("missing original park path");
            foreach(var pair in new[]{
                ("Walk",new Color(.84f,.82f,.79f)),("CourtWalk",new Color(1.18f,1.14f,1.07f)),("Entry",new Color(1.08f,1.03f,.96f))})
            {
                string path=dir+"/"+pair.Item1+".mat";
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(!m){m=new Material(source){name="Парк · "+pair.Item1};AssetDatabase.CreateAsset(m,path);}
                else m.CopyPropertiesFromMaterial(source);
                m.color=pair.Item2;
                m.mainTextureScale=new Vector2(.5f,.5f);// authored quarter yard UV x/2,z/2; park x/4,z/4
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
            Debug.Log("APPROVED_WALK_LOOKS_BUILT");
        }
        public static void Build()
        {
            if(!Application.isBatchMode)throw new InvalidOperationException("строить в отдельной копии проекта");
            if(!AssetDatabase.IsValidFolder(Base+"/PlantMaterials"))AssetDatabase.CreateFolder(Base,"PlantMaterials");
            foreach(var e in CityApprovedPool.Entries)
            {if(e.Plant)BuildPlant(e);else BuildSurface(e);}
            AssetDatabase.SaveAssets();AssetDatabase.Refresh();
            Debug.Log("APPROVED_POOL_BUILT "+CityApprovedPool.Entries.Length);
        }
    }
}

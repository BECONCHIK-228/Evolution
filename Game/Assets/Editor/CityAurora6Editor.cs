using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using Panos.City;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    // Explicit editor-time construction of one address-specific prefab from the surveyed
    // model. No scene changes, auto hooks, or runtime binary decoder. Mesh/texture assets
    // are shared by both render LODs; the independent hull and steps remain always solid.
    public static class CityAurora6Editor
    {
        const string Id="89918233600";
        const string Dir="Assets/City/Buildings/Aurora6";
        const string Source="Assets/Editor/CityBuild/Aurora6Facade.bytes";
        const string Prefab=Dir+"/Aurora6.prefab";
        static readonly Vector3 Centre=new(784.1796264648438f,0,2013.3001098632812f);
        static readonly Vector2Int Cell=new(0,1);
        // Source survey ring in original XZ, no coordinate cycling or mirroring.
        static readonly Vector2[] World={new(729.027668f,2002.680182f),new(763.401213f,2065.442398f),new(848.791267f,2018.721394f),new(856.113663f,2032.079794f),new(777.091190f,2075.316483f),new(775.048759f,2071.598392f),new(757.628025f,2081.127388f),new(712.245590f,1998.271910f),new(808.733061f,1945.472832f),new(814.461985f,1955.925781f)};
        const float ArchH=5.55f,ArchW=4.7f;
        static readonly Dictionary<int,float> Arch=new(){{0,5.24229424f},{6,77.51326677f}};
        static Vector3 Edge(int i,float u,float y,float off=0)
        {
            var a=World[i];var v=(World[(i+1)%10]-a).normalized;var n=new Vector2(v.y,-v.x);var p=a+v*u+n*off;
            return new Vector3(p.x-Centre.x,y,p.y-Centre.z);
        }
        static Vector3 At(int i,float y)=>new(World[i].x-Centre.x,y,World[i].y-Centre.z);
        static float Len(int i)=>Vector2.Distance(World[i],World[(i+1)%10]);
        static Vector3 Jamb(int edge,float sign,float y)=>Edge(edge,Arch[edge]+sign*ArchW/2,y);
        static Mesh Save(Mesh mesh,string suffix)
        {
            string path=Dir+"/Aurora6_"+suffix+".asset";
            var previous=AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if(previous){EditorUtility.CopySerialized(mesh,previous);Object.DestroyImmediate(mesh);EditorUtility.SetDirty(previous);return previous;}
            AssetDatabase.CreateAsset(mesh,path);return mesh;
        }
        static Mesh ReadMesh(BinaryReader r,string name)
        {
            int nv=r.ReadInt32(),ni=r.ReadInt32();if(nv<4||nv>1000000||ni<6||ni>2000000||ni%3!=0)throw new InvalidDataException("Invalid Aurora6 mesh counts");
            var v=new Vector3[nv];var uv=new Vector2[nv];
            for(int i=0;i<nv;i++){v[i]=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());uv[i]=new Vector2(r.ReadSingle(),r.ReadSingle());}
            var idx=new List<int>(ni);
            for(int i=0;i<ni;i+=3){int a=r.ReadInt32(),b=r.ReadInt32(),c=r.ReadInt32();if((uint)a>=(uint)nv||(uint)b>=(uint)nv||(uint)c>=(uint)nv)throw new InvalidDataException("Invalid Aurora6 index");if(Vector3.Cross(v[b]-v[a],v[c]-v[a]).sqrMagnitude>1e-12f){idx.Add(a);idx.Add(b);idx.Add(c);}}
            var mesh=new Mesh{name=name,indexFormat=nv>65535?IndexFormat.UInt32:IndexFormat.UInt16};mesh.vertices=v;mesh.uv=uv;mesh.SetTriangles(idx,0);mesh.RecalculateNormals();mesh.RecalculateBounds();return mesh;
        }
        static float Cross(Vector2 a,Vector2 b,Vector2 c)=>(b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x);
        static bool InTriangle(Vector2 p,Vector2 a,Vector2 b,Vector2 c)=>Cross(a,b,p)>=-.0001f&&Cross(b,c,p)>=-.0001f&&Cross(c,a,p)>=-.0001f;
        static List<int> Triangulate()
        {
            // CCW in XZ; reverse each face for upward Unity Y normals.
            var polygon=Enumerable.Range(0,World.Length).ToList();var tri=new List<int>();
            while(polygon.Count>3)
            {
                bool clipped=false;
                for(int i=0;i<polygon.Count;i++)
                {
                    int a=polygon[(i+polygon.Count-1)%polygon.Count],b=polygon[i],c=polygon[(i+1)%polygon.Count];
                    if(Cross(World[a],World[b],World[c])<=0)continue;
                    if(polygon.Any(k=>k!=a&&k!=b&&k!=c&&InTriangle(World[k],World[a],World[b],World[c])))continue;
                    tri.Add(a);tri.Add(c);tri.Add(b);polygon.RemoveAt(i);clipped=true;break;
                }
                if(!clipped)throw new InvalidDataException("Aurora6 degenerate footprint");
            }
            tri.Add(polygon[0]);tri.Add(polygon[2]);tri.Add(polygon[1]);return tri;
        }
        static Mesh Hull(float height,bool roofOnly,bool tunnel=true)
        {
            var vertices=new List<Vector3>();var indices=new List<int>();var uv=new List<Vector2>();
            void V(Vector3 p){vertices.Add(p);uv.Add(new Vector2((14%8+.5f)/8f,1f-(14/8+.5f)/8f));}
            void Q(Vector3 a,Vector3 b,Vector3 c,Vector3 d){int i=vertices.Count;V(a);V(b);V(c);V(d);indices.AddRange(new[]{i,i+1,i+2,i,i+2,i+3});}
            foreach(var p in World)V(new(p.x-Centre.x,height,p.y-Centre.z));indices.AddRange(Triangulate());
            if(!roofOnly)
            {
                void Wall(int i,float a,float b,float lo,float hi){if(b-a>.001f&&hi-lo>.001f)Q(Edge(i,a,lo),Edge(i,a,hi),Edge(i,b,hi),Edge(i,b,lo));}
                for(int i=0;i<10;i++)
                {
                    float length=Len(i);
                    if(Arch.TryGetValue(i,out var centre))
                    {float a=centre-ArchW/2,b=centre+ArchW/2;Wall(i,0,a,0,height);Wall(i,b,length,0,height);Wall(i,a,b,ArchH,height);}
                    else Wall(i,0,length,0,height);
                }
                if(tunnel)
                {
                    Q(Jamb(0,-1,0),Jamb(0,-1,ArchH),Jamb(6,1,ArchH),Jamb(6,1,0));
                    Q(Jamb(6,-1,0),Jamb(6,-1,ArchH),Jamb(0,1,ArchH),Jamb(0,1,0));
                    Q(Jamb(0,-1,ArchH),Jamb(0,1,ArchH),Jamb(6,-1,ArchH),Jamb(6,1,ArchH));
                }
            }
            var m=new Mesh{name=roofOnly?"Aurora6_Roof":"Aurora6_CollisionShell"};m.SetVertices(vertices);m.SetTriangles(indices,0);m.SetUVs(0,uv);m.RecalculateNormals();m.RecalculateBounds();return m;
        }
        [MenuItem("pAnos/Кемерово/Обслуживание/Собрать Авроры 6")]
        public static void BuildPrefab()
        {
            if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Выйдите из Play Mode.");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            var data=AssetDatabase.LoadAssetAtPath<TextAsset>(Source);var material=AssetDatabase.LoadAssetAtPath<Material>(Dir+"/Aurora6Atlas.mat");
            if(!data||!material||!material.mainTexture)throw new InvalidDataException("Не найдены исходники Авроры 6.");
            if(material.mainTexture.width!=4096||material.mainTexture.height!=4096)throw new InvalidDataException("Не импортирован 4K atlas Авроры 6");
            var root=new GameObject("Aurora6");
            try
            {
                using var r=new BinaryReader(new MemoryStream(data.bytes));
                if(new string(r.ReadChars(4))!="AUR6")throw new InvalidDataException("Aurora6 source signature");
                float height=r.ReadSingle();if(height<27||height>30)throw new InvalidDataException("Aurora6 height");
                Mesh near=Save(ReadMesh(r,"Aurora6_LOD0"),"LOD0"),far=Save(ReadMesh(r,"Aurora6_LOD1"),"LOD1");
                // Render the original opaque shell under the facade as well as the roof. The
                // thin cladding can meet corners and portal jambs without daylight gaps.
                // No duplicated tunnel interior faces; collider call remains identical.
                Mesh roof=Save(Hull(height,false,false),"Roof"),shell=Save(Hull(height,false),"Collider");
                MeshRenderer Render(string name,Mesh mesh)
                {
                    var g=new GameObject(name);g.transform.SetParent(root.transform,false);g.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var m=g.AddComponent<MeshRenderer>();m.sharedMaterial=material;return m;
                }
                var lod0=Render("Aurora6_LOD0",near);var lod1=Render("Aurora6_LOD1",far);var roofRenderer=Render("Aurora6_Roof",roof);
                var lod=root.AddComponent<LODGroup>();lod.SetLODs(new[]{new LOD(.16f,new Renderer[]{lod0,roofRenderer}),new LOD(.005f,new Renderer[]{lod1,roofRenderer})});lod.RecalculateBounds();
                // Full site width is 145 m: cap screen-size reference so distance switches
                // near detail at several hundred metres rather than preserving it for miles.
                lod.size=Mathf.Min(lod.size,76f);
                var hull=new GameObject("Aurora6_CollisionShell");hull.transform.SetParent(root.transform,false);hull.AddComponent<MeshCollider>().sharedMesh=shell;
                int boxes=r.ReadInt32();if(boxes!=25)throw new InvalidDataException("Ожидаются 22 ступенчатые площадки + 3 элемента магазинов: "+boxes);
                for(int i=0;i<boxes;i++)
                {
                    var g=new GameObject("Aurora6_Physical_"+i.ToString("D2"));g.transform.SetParent(root.transform,false);
                    g.transform.localPosition=new(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());var size=new Vector3(r.ReadSingle(),r.ReadSingle(),r.ReadSingle());g.transform.localRotation=Quaternion.Euler(0,r.ReadSingle(),0);
                    g.AddComponent<BoxCollider>().size=size;
                }
                if(r.BaseStream.Position!=r.BaseStream.Length)throw new InvalidDataException("Лишние данные Авроры 6");
                var prefab=PrefabUtility.SaveAsPrefabAsset(root,Prefab);if(!prefab)throw new InvalidDataException("Не сохранён prefab Авроры 6");
                AssetDatabase.SaveAssets();AssetDatabase.TryGetGUIDAndLocalFileIdentifier(prefab,out string guid,out long fileId);
                Debug.Log($"AURORA6_PREFAB_PASS id={Id} guid={guid} fileID={fileId} near={near.triangles.Length/3} far={far.triangles.Length/3} collision={shell.triangles.Length/3} boxes={boxes} material=1, atlas=4096, LOD=2");
            }
            finally{Object.DestroyImmediate(root);}
        }
        // Explicit method for the integrator ONLY. Refuses to overwrite a different model.
        public static void Install()
        {
            BuildPrefab();var model=AssetDatabase.LoadAssetAtPath<GameObject>(Prefab);var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");
            if(!edits||!model)throw new InvalidDataException("Не найдена модель/ManualEdits Авроры 6");
            var b=edits.buildings.SingleOrDefault(x=>x.id==Id);
            if(b!=null && (b.deleted||b.copy!=null||b.outline is {Length:>0}||b.model&&b.model!=model||b.offset!=Vector3.zero||Mathf.Abs(b.rotationY)>.001f||(b.modelScale!=Vector2.one&&b.modelScale!=Vector2.zero)))
                throw new InvalidDataException("У Авроры 6 появились отдельные ручные правки: сохраните их перед установкой.");
            Undo.RecordObject(edits,"Авроры 6 — точная модель");
            if(b==null){b=new CityOverrides.Building{id=Id,modelScale=Vector2.one};edits.buildings.Add(b);}
            b.model=model;b.blenderModel=false;b.modelHeight=0;EditorUtility.SetDirty(edits);AssetDatabase.SaveAssets();
            Debug.Log("AURORA6_INSTALL_PASS only="+Id);
        }
        public static void Verify()
        {
            var city=Object.FindFirstObjectByType<CityWorld>();
            if(!city){EditorSceneManager.OpenScene(CityProject.ScenePath);city=Object.FindFirstObjectByType<CityWorld>();}
            if(!city)throw new InvalidDataException("Авроры 6: нет города");
            city.ShowArea(Centre,1);city.Rebuild(Cell);var house=city.LoadedChunk(Cell).Houses.Single(h=>h.Id==Id);
            if(!house.Model||Vector3.Distance(house.Model.position,Centre)>.03f||house.Rings[0].Length!=10)throw new InvalidDataException("Авроры 6: неверная привязка");
            var model=house.Model;var colliders=model.GetComponentsInChildren<Collider>();var lod=model.GetComponentInChildren<LODGroup>();
            if(colliders.Length!=26||colliders.Count(c=>c is MeshCollider)!=1||!lod||lod.GetLODs().Length!=2)throw new InvalidDataException("Авроры 6: коллизии или LOD");
            Physics.SyncTransforms();
            bool Own(RaycastHit hit)=>hit.collider&&hit.collider.transform.IsChildOf(model);
            var from=Centre+Edge(0,Arch[0],0,4);var to=Centre+Edge(6,Arch[6],0,4);var v=to-from;
            // Actual city passage, positive/negative controls and ceiling support.
            for(int side=-1;side<=1;side++)
            {
                var across=Vector3.Cross(Vector3.up,v.normalized)*(1.3f*side);
                foreach(var y in new[]{.5f,1.8f,5.1f})
                    if(Physics.RaycastAll(from+across+Vector3.up*y,v.normalized,v.magnitude).Any(Own))throw new InvalidDataException("Авроры 6: перекрытый сквозной проезд");
            }
            if(!Physics.RaycastAll(from+Vector3.up*6.05f,v.normalized,v.magnitude).Any(Own))throw new InvalidDataException("Авроры 6: нет перемычки над аркой");
            var middle=(from+to)/2;
            if(!Physics.RaycastAll(middle+Vector3.up*5.0f,Vector3.up,1f).Any(Own))throw new InvalidDataException("Авроры 6: нет потолка проезда");
            foreach(var c in colliders.OfType<BoxCollider>())
            {
                var p=c.bounds.center;var y=c.bounds.max.y;
                if(!Physics.RaycastAll(new Vector3(p.x,y+.6f,p.z),Vector3.down,.68f).Any(h=>h.collider==c&&h.normal.y>.9f&&Mathf.Abs(h.point.y-y)<.02f))throw new InvalidDataException("Авроры 6: ступень/площадка не физическая: "+c.name);
            }
            // Positive wall and roof controls prove hull is not a visual-only shell.
            for(int i=0;i<World.Length;i++)
            {
                float s=Len(i)/2;var a=Centre+Edge(i,s,5,3);var b=Centre+Edge(i,s,5,-2);var k=b-a;
                if(!Physics.RaycastAll(a,k.normalized,k.magnitude).Any(Own))throw new InvalidDataException("Авроры 6: отсутствует стена "+i);
            }
            Debug.Log("AURORA6_VERIFY_PASS 10 footprint vertices, 2 LOD, 25 boxes, 9 arch rays + solid header/ceiling + 10 walls + 25 step tops");
        }
    }
}

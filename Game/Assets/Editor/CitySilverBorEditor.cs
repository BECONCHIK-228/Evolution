using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Object = UnityEngine.Object;

namespace Panos.CityEditor
{
    // All placement is addressed to existing KMC1 records. Nothing here mutates the OSM
    // tiles, shared scene, base roads or instances during normal game operation.
    public static class CitySilverBorEditor
    {
        const string Manifest = "../Tools/City/SilverBor/site.json";
        const string Edits = "Assets/City/ManualEdits.asset";
        static readonly string[] Ids = {"247203755008","326935139328","326935141376","326935138304","505042349056","326935140352","380873851904","846162293760","1240244360192","846162292736","1240244361216","1371541043200","1494122104832"};
        static readonly Vector3 Centre = new(1650,0,2710);
        [Serializable] public sealed class Site { public Building[] buildings; public Shot[] views; public Probe[] probes; public RayProbe[] rays; public bool requireYard; }
        [Serializable] public sealed class Building { public string id,address,prefab; public float x,z,minHeight,maxHeight,roofHeight; public bool blenderModel; }
        [Serializable] public sealed class Shot { public string name; public float[] eye,target; public float fov=56; }
        [Serializable] public sealed class Probe { public string name, owner, colliderContains; public string[] allowedGround; public float x,z, minY,maxY; }
        [Serializable] public sealed class RayProbe { public string label,owner;public float[] origin,direction;public float distance,expectedY,toleranceY;public bool hit; }
        [Serializable] public sealed class Inventory { public int houses, renderers, meshes, colliders, lodGroups, materialSlots; public long residentTriangles; public string unity; public string[] details; }
        static void Check(bool ok,string s) { if(!ok)throw new InvalidDataException("Серебряный бор · Шахтёров 86–92: "+s); }
        static Site Read()
        {
            var s=JsonUtility.FromJson<Site>(File.ReadAllText(Path.GetFullPath(Path.Combine(Application.dataPath,"..",Manifest))));
            Check(s?.buildings!=null&&s.buildings.Length is (12 or 13)&&s.buildings.Select(b=>b.id).Distinct().Count()==s.buildings.Length&&Ids.Take(12).All(id=>s.buildings.Any(b=>b.id==id))&&s.buildings.All(b=>Ids.Contains(b.id)), "неверный список исходных ID");
            return s;
        }
        static CityWorld Load()
        {
            var w=Object.FindFirstObjectByType<CityWorld>();
            if(!w&&Application.isBatchMode){EditorSceneManager.OpenScene(CityProject.ScenePath);w=Object.FindFirstObjectByType<CityWorld>();}
            Check(w!=null,"откройте сцену Кемерова");
            w.ShowArea(Centre,1); Physics.SyncTransforms(); return w;
        }
        static string Arg(string key)
        {
            var args=Environment.GetCommandLineArgs();int i=Array.IndexOf(args,key);
            return i<0||i+1>=args.Length?null:args[i+1];
        }
        static string Dir()
        {
            var p=Arg("-silverEvidence"); Check(!string.IsNullOrWhiteSpace(p),"укажите отдельный каталог -silverEvidence");
            var d=Path.GetFullPath(p); Check(!d.StartsWith(Path.GetFullPath(Application.dataPath)+Path.DirectorySeparatorChar,StringComparison.Ordinal),"не сохраняйте отчёт в Assets");Directory.CreateDirectory(d); return d;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Серебряный бор · Шахтёров 86–92 — квартал")]
        public static void Focus()
        {
            var w=Load();var v=SceneView.lastActiveSceneView;
            if(v) v.LookAt(Centre+Vector3.up*4,Quaternion.Euler(38,40,0),165,false);SceneView.RepaintAll();
        }
        // Only new records are installed, and only in a purpose-built staging project.
        public static void Assign() => AssignModels(false);
        static void AssignModels(bool availableOnly)
        {
            Check(Application.isBatchMode,"назначение префабов только в изолированной копии");
            var s=Read();var o=AssetDatabase.LoadAssetAtPath<CityOverrides>(Edits);Check(o,"нет ManualEdits");
            var pending=new List<CityOverrides.Building>();
            foreach(var b in s.buildings)
            {
                Check(!string.IsNullOrWhiteSpace(b.prefab)&&b.prefab.StartsWith("Assets/City/Buildings/",StringComparison.Ordinal)&&b.prefab.EndsWith(".prefab",StringComparison.Ordinal)&&!b.prefab.Contains(".."),"неверный путь "+b.address);
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(b.prefab);if(availableOnly&&!model)continue;Check(model,"нет префаба "+b.prefab);
                var matches=o.buildings.Where(t=>t.id==b.id).ToArray();
                if(matches.Length>0){Check(matches.Length==1&&matches[0].model==model&&!matches[0].deleted,"не перезаписываем прежнюю правку "+b.id);continue;}
                pending.Add(new CityOverrides.Building{id=b.id,model=model,blenderModel=b.blenderModel,modelScale=Vector2.one});
            }
            if(pending.Count>0){o.buildings.AddRange(pending);EditorUtility.SetDirty(o);AssetDatabase.SaveAssetIfDirty(o);}
            Debug.Log("SILVERBOR_ASSIGN new="+pending.Count);
        }
        static Vector3 V(float[] xyz){Check(xyz?.Length==3,"неверный вектор кадра");return new(xyz[0],xyz[1],xyz[2]);}
        static Vector2 RoofPoint(Vector2[] tris)
        {
            float best=-1;var p=Vector2.zero;
            for(int i=0;i+2<tris.Length;i+=3){var a=tris[i];var b=tris[i+1];var c=tris[i+2];var d=b-a;var e=c-a;float area=Mathf.Abs(d.x*e.y-d.y*e.x);if(area>best){best=area;p=(a+b+c)/3;}}
            Check(best>0,"нет контрольного треугольника кровли");return p;
        }
        static Inventory Inspect(CityWorld w, Site s,bool installed,bool availableOnly=false)
        {
            var c=w.LoadedChunk(new Vector2Int(1,2)); Check(c,"нет чанка (1,2)"); Check(w.AvailableCount==924,"изменилось покрытие KMC1");
            var report=new Inventory{unity=Application.unityVersion};var detail=new List<string>();
            foreach(var b in s.buildings)
            {
                var h=c.Houses.Single(t=>t.Id==b.id);var p=c.transform.TransformPoint(h.Pivot);
                Check(Vector2.Distance(new(p.x,p.z),new(b.x,b.z))<.035f&&Mathf.Abs(p.y)<.035f,"ошибка геопривязки "+b.address);
                report.houses++;
                if(!installed||(availableOnly&&!h.Model))continue;
                Check(h.Model&&Vector3.Distance(h.Model.position,p)<.04f,"нет подмены или смещён дом "+b.address);
                if(b.minHeight>0)Check(h.Height>=b.minHeight&&h.Height<=b.maxHeight,"выстроенная высота вне сверенного диапазона "+b.address+" "+h.Height);

                var render=h.Model.GetComponentsInChildren<MeshRenderer>(true).Where(t=>t.enabled).ToArray();
                var coll=h.Model.GetComponentsInChildren<Collider>(true).Where(t=>t.enabled).ToArray();var lod=h.Model.GetComponentsInChildren<LODGroup>(true);
                Check(render.Length>0&&coll.Length>0,"нет рендеров или физики "+b.address);
                Check(render.All(r=>r.sharedMaterials.Length>0&&r.sharedMaterials.All(m=>m&&m.shader&&m.shader.isSupported&&m.shader.name.StartsWith("Universal Render Pipeline/",StringComparison.Ordinal))),"нет рабочих URP материалов "+b.address);
                Check(lod.Length>0&&lod.All(g=>g.GetLODs().Length>=2&&g.GetLODs().All(l=>l.renderers.Length>0&&l.renderers.All(r=>r))),"LOD отсутствует или пуст "+b.address);
                var rr=RoofPoint(h.Roof);var origin=p+new Vector3(rr.x,130,rr.y);
                var hits=Physics.RaycastAll(origin,Vector3.down,180,~0,QueryTriggerInteraction.Ignore);
                Check(hits.Any(hit=>hit.collider.transform.IsChildOf(h.Model)&&hit.point.y>.35f),"контроль крыши не попал в коллайдер дома "+b.address);
                if(b.roofHeight>0)Check(hits.Any(hit=>hit.collider.transform.IsChildOf(h.Model)&&Mathf.Abs(hit.point.y-b.roofHeight)<.55f),"физическая основная кровля вне оценки "+b.address);
                long triangles(Mesh mesh) {long count=0;if(!mesh)return 0;for(int j=0;j<mesh.subMeshCount;j++)if(mesh.GetTopology(j)==MeshTopology.Triangles)count+=(long)mesh.GetIndexCount(j)/3;return count;}
                long Level(int n)=>lod.Sum(g=>g.GetLODs()[n].renderers.Sum(r=>r.TryGetComponent<MeshFilter>(out var f)?triangles(f.sharedMesh):0));
                var near=Level(0);var far=Level(1);
                Check(lod.Length==1&&near>=far&&far>0,"неправильные ближний/дальний LOD "+b.address);
                long physics=coll.OfType<MeshCollider>().Sum(m=>triangles(m.sharedMesh));
                detail.Add(b.address+"; id="+b.id+"; yHeight="+h.Height.ToString("F2")+"; near="+near+"; far="+far+"; collisionTriangles="+physics+"; materials="+render.SelectMany(r=>r.sharedMaterials).Distinct().Count()+"; renderers="+render.Length+"; colliders="+coll.Length+"; LODGroups="+lod.Length);
            }
            var failedProbes=new List<string>();
            if(installed&&s.requireYard)Check(typeof(CityChunk).GetProperty("SilverBorYardActive")?.GetValue(c) is true,"покрытие не активировалось");
            if(installed)
            foreach(var t in s.probes??Array.Empty<Probe>())
            {
                var hits=Physics.RaycastAll(new(t.x,t.maxY+.07f,t.z),Vector3.down,t.maxY-t.minY+.14f,~0,QueryTriggerInteraction.Ignore);
                bool Ok(RaycastHit hit) {
                    if(hit.point.y<t.minY||hit.point.y>t.maxY||hit.normal.y<.24f)return false;
                    if(t.allowedGround!=null&&Array.Exists(t.allowedGround,n=>hit.collider.name==n)&&hit.collider.GetComponentInParent<CityChunk>()==c)return true;
                    if(!string.IsNullOrEmpty(t.colliderContains)&&hit.collider.name.IndexOf(t.colliderContains,StringComparison.OrdinalIgnoreCase)<0)return false;
                    if(string.IsNullOrEmpty(t.owner))return hit.collider.GetComponentInParent<CityChunk>()==c;
                    var m=c.Houses.Single(h=>h.Id==t.owner).Model;return m&&hit.collider.transform.IsChildOf(m);
                }
                if(!hits.Any(Ok)) failedProbes.Add(t.name+" ["+string.Join(",",hits.Select(hit=>hit.collider.name+"@"+hit.point.y.ToString("F3")))+"]");
            }
            if(installed)
            foreach(var ray in s.rays??Array.Empty<RayProbe>())
            {
                var m=c.Houses.Single(h=>h.Id==ray.owner).Model;
                var hits=Physics.RaycastAll(V(ray.origin),V(ray.direction).normalized,ray.distance,~0,QueryTriggerInteraction.Ignore)
                          .Where(h=>m&&h.collider.transform.IsChildOf(m)).OrderBy(h=>h.distance).ToArray();
                var hit=hits.Length>0;
                if(hit!=ray.hit || (hit&&ray.hit&&ray.toleranceY>0 && (Mathf.Abs(hits[0].point.y-ray.expectedY)>ray.toleranceY||hits[0].normal.y<.24f)))
                    failedProbes.Add(ray.label+" hits="+hits.Length+" actual="+(hit?hits[0].point.y.ToString("F3"):"none"));
            }
            if(failedProbes.Count>0)throw new InvalidDataException("Провалены "+failedProbes.Count+" проверок покрытия/входов: "+string.Join("; ",failedProbes));
            report.renderers=c.GetComponentsInChildren<Renderer>(true).Length;report.colliders=c.GetComponentsInChildren<Collider>(true).Length;report.lodGroups=c.GetComponentsInChildren<LODGroup>(true).Length;
            foreach(var f in c.GetComponentsInChildren<MeshFilter>(true)){var m=f.sharedMesh;if(!m)continue;report.meshes++;for(int i=0;i<m.subMeshCount;i++)if(m.GetTopology(i)==MeshTopology.Triangles)report.residentTriangles+=(long)m.GetIndexCount(i)/3;}
            report.materialSlots=c.GetComponentsInChildren<Renderer>(true).Sum(r=>r.sharedMaterials.Length);report.details=detail.ToArray();return report;
        }
        [MenuItem("pAnos/Кемерово/Проверки/Серебряный бор · Шахтёров 86–92 — здания и территория")]
        public static void Verify()
        {
            var w=Load();var s=Read();var inv=Inspect(w,s,true);Debug.Log("SILVERBOR_PASS "+JsonUtility.ToJson(inv));
        }
        static void Capture(bool installed,bool availableOnly=false)
        {
            Check(Application.isBatchMode,"пакетная проверка");var output=Dir();var s=Read();var w=Load();var inv=Inspect(w,s,installed,availableOnly);
            File.WriteAllText(Path.Combine(output,"cell-inventory.json"),JsonUtility.ToJson(inv,true));
            if(availableOnly&&!installed&&Arg("-silverDiagnosticNoShadows")=="yes"){foreach(var light in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))light.shadows=LightShadows.None;}
            var obj=new GameObject("Review only: quarter walk");var cam=obj.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new(.67f,.8f,.93f);cam.nearClipPlane=.07f;cam.farClipPlane=2100;cam.allowHDR=false;cam.allowMSAA=false;
            const int width=1440,height=900;var rt=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32);rt.Create();var old=RenderTexture.active;var tex=new Texture2D(width,height,TextureFormat.RGB24,false);
            try {foreach(var shot in s.views){if(availableOnly&&!installed&&Arg("-silverShotOnly") is string wanted&&shot.name!=wanted)continue;Check(shot.name==Path.GetFileName(shot.name)&&!string.IsNullOrWhiteSpace(shot.name),"неверное имя кадра");cam.transform.position=V(shot.eye);
                cam.transform.LookAt(V(shot.target));cam.fieldOfView=shot.fov;cam.aspect=(float)width/height;
                var render=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};Check(RenderPipeline.SupportsRenderRequest(cam,render),"native URP недоступна");
                for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,render);
                RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,width,height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(output,shot.name+".png"),tex.EncodeToPNG());}}
            finally {RenderTexture.active=old;rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(tex);Object.DestroyImmediate(obj);w.Clear();}
            Debug.Log("SILVERBOR_"+(availableOnly?(installed?"PARTIAL_REVIEW":"DIAGNOSTIC_ONLY"):installed?"NATIVE_PASS":"BASELINE")+" buildings="+inv.houses+" shots="+s.views.Length+" probes="+(s.probes?.Length??0)+" rays="+(s.rays?.Length??0));
        }
        // Compare the same native collider-enabled chunk in isolated baseline/candidate
        // checkouts. Measures synchronous Editor build CPU+wall only. Not FPS/GPU.
        public static void ProfileSectorBuild()
        {
            Check(Application.isBatchMode,"benchmark only in isolated Unity");
            var directory=Dir();var mode=Arg("-silverMode");Check(!string.IsNullOrEmpty(mode),"нужен идентификатор измерения");
            long sentinelBefore=GC.GetAllocatedBytesForCurrentThread();
            var sentinel=new byte[4096];GC.KeepAlive(sentinel);
            bool gcVerified=GC.GetAllocatedBytesForCurrentThread()-sentinelBefore>=4096;
            Debug.Log("SILVERBOR_GC_BYTES_COUNTER_VERIFIED="+gcVerified);
            var rows=new List<string>{"iteration,elapsed_ms,allocated_main_bytes,renderers,colliders"};
            EditorSceneManager.OpenScene(CityProject.ScenePath);var w=Object.FindFirstObjectByType<CityWorld>();Check(w,"missing world");
            for(int i=-1;i<12;i++)
            {
                w.Clear();var sw=new System.Diagnostics.Stopwatch();long before=GC.GetAllocatedBytesForCurrentThread();sw.Start();
                w.ShowArea(Centre,0);Physics.SyncTransforms();sw.Stop();long allocated=GC.GetAllocatedBytesForCurrentThread()-before;
                Check(!gcVerified||allocated>=0,"wrong main-thread counter");
                var c=w.LoadedChunk(new Vector2Int(1,2));Check(c&&w.LoadedCount==1,"замер не изолировал одну ячейку");
                var models=c.Houses.Count(h=>Ids.Contains(h.Id)&&h.Model);
                Check(mode.StartsWith("A",StringComparison.Ordinal)?models==0&&!(typeof(CityChunk).GetProperty("SilverBorYardActive")?.GetValue(c) is true):models==Read().buildings.Length&&(!Read().requireYard||typeof(CityChunk).GetProperty("SilverBorYardActive")?.GetValue(c) is true),"неверный вариант A/B");
                if(i>=0) rows.Add(i+","+sw.Elapsed.TotalMilliseconds.ToString("F4",System.Globalization.CultureInfo.InvariantCulture)+","+(gcVerified?allocated.ToString():"unverified")+","+c.GetComponentsInChildren<Renderer>(true).Length+","+c.GetComponentsInChildren<Collider>(true).Length);
            }
            w.Clear();File.WriteAllLines(Path.Combine(directory,mode+".csv"),rows);Debug.Log("SILVERBOR_PROFILE "+mode+" iterations=12");
        }

        [Serializable] public sealed class RoadDump{public string id,profile;public byte kind;public float width;public Vector3[] local,world,route;}
        [Serializable] public sealed class HouseDump{public string id;public Vector3 pivot;public float height;public bool overridden;public Vector2[] outer;}
        [Serializable] public sealed class PropDump{public string id,kind;public Vector3 position,size;public float yaw;}
        [Serializable] public sealed class TileDump{public RoadDump[] roads;public HouseDump[] houses;public PropDump[] props,existingVegetation;public int loadedCount;}
        public static void CaptureRuntime()
        {
            var w=Load();try{
            var c=w.LoadedChunk(new Vector2Int(1,2));Check(c,"нет ячейки");
            var d=new TileDump{loadedCount=w.LoadedCount,
                roads=c.Roads.Select(r=>new RoadDump{id=r.Id,kind=r.Kind,width=r.Width,
                    profile=r.Profile==null?null:JsonUtility.ToJson(r.Profile),local=r.Points,world=r.Points.Select(p=>c.transform.TransformPoint(p)).ToArray(),route=r.Route.Select(p=>c.transform.TransformPoint(p)).ToArray()}).ToArray(),
                houses=c.Houses.Select(h=>new HouseDump{id=h.Id,pivot=c.transform.TransformPoint(h.Pivot),height=h.Height,overridden=!!h.Model,outer=h.Rings[0]}).ToArray(),
                props=w.Street.props.Where(p=>w.CellAt(p.position)==new Vector2Int(1,2)).Select(p=>new PropDump{id=p.id,kind=p.kind,position=p.position,size=p.Size,yaw=p.yaw}).ToArray(),
                existingVegetation=c.GetComponentsInChildren<Transform>().Where(t=>CityChunk.Vegetation(t.name)||t.name=="RoadKit/Pine"||t.name=="RoadKit/StreetTree").Where(t=>!t.parent||!CityChunk.Vegetation(t.parent.name)).Select(t=>new PropDump{id="",kind=t.name,position=t.position,size=t.lossyScale,yaw=t.eulerAngles.y}).ToArray()};
            File.WriteAllText(Path.Combine(Dir(),"runtime-tile.json"),JsonUtility.ToJson(d,true));Debug.Log("SILVERBOR_RUNTIME roads="+d.roads.Length+" houses="+d.houses.Length);
            }finally{w.Clear();}
        }
        // Preserve the actual physical source roads, not a reconstruction of their
        // centre lines. Sample only positive, currently visible stock road/path hits
        // with interior offsets, then certify that the new stage did not overlie them.
        [Serializable] public sealed class RoadWitness{public string road,owner;public Vector3 point;public float y;public string[] existing;}
        [Serializable] public sealed class Witnesses{public RoadWitness[] samples;}
        static bool Stock(Collider c)=>c.name=="Дорожное полотно"||c.name=="Тротуары и дорожки";
        static RaycastHit[] GroundHits(Vector3 p)=>Physics.RaycastAll(new Vector3(p.x,2.5f,p.z),Vector3.down,3.5f,~0,QueryTriggerInteraction.Ignore)
            .Where(h=>h.normal.y>.35f).OrderByDescending(h=>h.point.y).ToArray();
        public static void CaptureRoadBefore()
        {
            var w=Load();try{
            var c=w.LoadedChunk(new Vector2Int(1,2));var rows=new List<RoadWitness>();
            foreach(var road in c.Roads)
            {
                var route=road.Route;
                for(int j=1;j<route.Length;j++){
                    var a=c.transform.TransformPoint(route[j-1]);var b=c.transform.TransformPoint(route[j]);var d=b-a;d.y=0;float len=d.magnitude;if(len<.1f)continue;
                    var right=Vector3.Cross(Vector3.up,d/len);int steps=Mathf.CeilToInt(len/3.5f);
                    var offsets=road.Kind==0?new[]{0f}:new[]{0f,-road.Width*.29f,road.Width*.29f};
                    for(int i=0;i<steps;i++)foreach(float side in offsets){
                        var sample=Vector3.Lerp(a,b,(i+.5f)/steps)+right*side;
                        if(sample.x<1335||sample.x>1945||sample.z<2520||sample.z>2895)continue;
                        var hits=GroundHits(sample);var first=hits.FirstOrDefault(h=>Stock(h.collider)&&h.collider.GetComponentInParent<CityChunk>()==c);
                        if(!first.collider||hits.Any(h=>h.point.y>first.point.y+.02f))continue;
                        rows.Add(new RoadWitness{road=road.Id,owner=first.collider.name,point=sample,y=first.point.y,
                            existing=hits.Where(h=>Mathf.Abs(h.point.y-first.point.y)<.04f).Select(h=>h.collider.name).Distinct().ToArray()});
                    }
                }
            }
            Check(rows.Count>150,"слишком мало контрольных точек физических дорог");
            File.WriteAllText(Path.Combine(Dir(),"road-witness.json"),JsonUtility.ToJson(new Witnesses{samples=rows.ToArray()},true));
            Debug.Log("SILVERBOR_ROADS_BASELINE samples="+rows.Count);
            }finally{w.Clear();}
        }
        public static void VerifyRoads()
        {
            var w=Load();try{
            var file=Arg("-silverWitness");Check(!string.IsNullOrEmpty(file),"нет -silverWitness");
            var list=JsonUtility.FromJson<Witnesses>(File.ReadAllText(file)).samples;var c=w.LoadedChunk(new Vector2Int(1,2));var fail=new List<string>();
            foreach(var s in list){
                var hits=GroundHits(s.point);
                if(!hits.Any(h=>h.collider.name==s.owner&&h.collider.GetComponentInParent<CityChunk>()==c&&Mathf.Abs(h.point.y-s.y)<.012f))
                    fail.Add(s.road+" source "+s.point);
                var news=hits.Where(h=>h.point.y>=s.y-.005f&&!s.existing.Contains(h.collider.name)).ToArray();
                if(news.Length>0)fail.Add(s.road+" blocked "+s.point+" "+string.Join(",",news.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));
            }
            Check(fail.Count==0,"Нарушена прежняя дорожная поверхность: "+string.Join(";",fail.Take(20)));
            Debug.Log("SILVERBOR_ROADS_PASS samples="+list.Length);
            }finally{w.Clear();}
        }
        public static void BuildAndAssign() {CitySilverBorModels.Build();Assign();}
        public static void ValidateFull()
        {
            Check(Application.isBatchMode,"только в QA-копии");
            // Exercise the same entry point as the authoring menu. Batchmode
            // supports execution but not an active graphical SceneView.
            EditorSceneManager.OpenScene(CityProject.ScenePath);
            var menuInvoked=EditorApplication.ExecuteMenuItem("pAnos/Кемерово/Переходы по карте/Серебряный бор · Шахтёров 86–92 — квартал");
            if(!menuInvoked)Focus();
            var w=Object.FindFirstObjectByType<CityWorld>();
            Check(w&&w.LoadedChunk(new Vector2Int(1,2)),"переход не привёл к нужному кварталу");
            Debug.Log("SILVERBOR_MENU_FOCUS_PASS menuDispatched="+menuInvoked);
            w.Clear();CaptureInstalled();VerifyRoads();VerifyPlantedTrees();CaptureRuntime();
        }
        static void VerifyPlantedTrees()
        {
            var w=Load();try{
                var c=w.LoadedChunk(new Vector2Int(1,2));
                var stage=c.transform.Find("Серебряный бор · дворы");Check(stage,"нет двора для проверки посадок");
                var atlas=Resources.Load<Texture2D>("Kemerovo/FriendshipBranches");Check(atlas&&atlas.width==4096&&atlas.height==2048,"исходный атлас парка");
                var trees=stage.GetComponentsInChildren<Transform>().Where(t=>CityApprovedPool.Plant(t.name)).ToArray();
                foreach(var t in trees)
                {
                    var lod=t.GetComponentsInChildren<LODGroup>();Check(lod.Length==1&&lod[0].GetLODs().Length==2,"неверный authored LOD "+t.position);
                    Check(lod[0].GetLODs().All(l=>l.renderers.Any(r=>r.sharedMaterials.Any(m=>m&&m.mainTexture==atlas))),"не исходный атлас "+t.position);
                    var collars=t.GetComponentsInChildren<Collider>().Where(x=>x.enabled).ToArray();
                    Check(CityApprovedPool.Tree(t.name)?collars.Length==1&&collars[0] is CapsuleCollider:collars.Length==0,"лишняя физика кроны "+t.position);
                    bool hard(Collider h) => Stock(h)||new[]{"SBY_Road","SBY_Walk","SBY_Entry","SBY_CourtWalk","SBY_PavedEntry","SBY_Rubber","SBY_Curb","SBY_RetailTile","SBY_RetailAsphalt"}.Any(k=>h.name.StartsWith(k,StringComparison.Ordinal));
                    Check(!GroundHits(t.position).Any(h=>hard(h.collider)),"ствол на существующей дороге/твёрдом покрытии "+t.position);
                }
                Debug.Log("SILVERBOR_PLANTS_PASS count="+trees.Length+" sharedAtlas="+atlas.width+"x"+atlas.height);
            }finally{w.Clear();}
        }
        // A/B of these TWO render-only overlays; never changes the authored collision or stock roads.
        public static void DiagnosticSurfaceLines()
        {
            Check(Application.isBatchMode,"overlay A/B only in isolated Unity");
            var dir=Dir();var w=Load();var c=w.LoadedChunk(new Vector2Int(1,2));var stage=c.transform.Find("Серебряный бор · дворы");Check(stage,"no yard");
            var groups=stage.GetComponentsInChildren<MeshRenderer>().Where(r=>r.name.Contains("RetailGrout")||r.name.Contains("ParkingPaint")).ToArray();
            Check(groups.Any(r=>r.name.Contains("RetailGrout"))&&groups.Any(r=>r.name.Contains("ParkingPaint"))&&groups.All(r=>!r.GetComponent<Collider>()),"exact render-only layers not found");
            var orig=groups.Select(r=>r.transform.localPosition).ToArray();var obj=new GameObject("Review only overlays");var cam=obj.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new(.67f,.8f,.93f);cam.nearClipPlane=.07f;cam.farClipPlane=2100;cam.allowHDR=false;cam.allowMSAA=false;
            const int width=1440,height=900;var rt=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32);rt.Create();var old=RenderTexture.active;var tex=new Texture2D(width,height,TextureFormat.RGB24,false);
            string[] names={"store-1494122104832-2","store-326935139328-2","ref-24k4-court"};
            try {
                foreach(var mode in new[]{"hidden","lift"}) {
                    for(int i=0;i<groups.Length;i++){groups[i].enabled=mode=="lift";groups[i].transform.localPosition=orig[i]+(mode=="lift"?Vector3.up*.025f:Vector3.zero);}
                    foreach(var shot in Read().views.Where(x=>Array.Exists(names,n=>n==x.name))){
                        cam.transform.position=V(shot.eye);cam.transform.LookAt(V(shot.target));cam.fieldOfView=shot.fov;cam.aspect=(float)width/height;
                        var render=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};Check(RenderPipeline.SupportsRenderRequest(cam,render),"native URP недоступна");
                        for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,render);
                        RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,width,height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(dir,mode+"-"+shot.name+".png"),tex.EncodeToPNG());
                    }
                }
            }finally{for(int i=0;i<groups.Length;i++){groups[i].enabled=true;groups[i].transform.localPosition=orig[i];}RenderTexture.active=old;rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(tex);Object.DestroyImmediate(obj);w.Clear();}
            Debug.Log("SILVERBOR_OVERLAY_DIAGNOSTIC_PASS groups="+groups.Length);
        }
        public static void InspectStaged() {AssignModels(true);Capture(true,true);}
        // Diagnostic screenshot only; deliberately no gate receipt. Never use as accepted outputs.
        public static void DiagnosticViews()=>Capture(false,true);
        public static void CaptureBaseline()=>Capture(false);
        public static void CaptureInstalled()=>Capture(true);
    }
}

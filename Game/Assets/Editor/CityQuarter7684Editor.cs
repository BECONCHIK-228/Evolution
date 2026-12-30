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
    public static class CityQuarter7684Editor
    {
        const string Manifest = "../Tools/City/Quarter7684/site.json";
        const string Edits = "Assets/City/ManualEdits.asset";
        static readonly string[] Ids = { "505042350080","155832279040","157899694080","157900721152","157423711232","247203751936","157900722176","247203753984" };
        static readonly Vector3 Centre = new(1430,0,2450);
        [Serializable] public sealed class Site { public Building[] buildings; public Shot[] views; public Probe[] probes; public RayProbe[] rays; }
        [Serializable] public sealed class Building { public string id,address,prefab; public float x,z; public bool blenderModel; }
        [Serializable] public sealed class Shot { public string name; public float[] eye,target; public float fov=56; }
        [Serializable] public sealed class Probe { public string name, owner, colliderContains; public string[] allowedGround; public float x,z, minY,maxY; }
        [Serializable] public sealed class RayProbe { public string label,owner;public float[] origin,direction;public float distance,expectedY,toleranceY;public bool hit; }
        [Serializable] public sealed class Inventory { public int houses, renderers, meshes, colliders, lodGroups, materialSlots; public long residentTriangles; public string unity; public string[] details; }
        static void Check(bool ok,string s) { if(!ok)throw new InvalidDataException("Шахтёров 76–84А: "+s); }
        static Site Read()
        {
            var s=JsonUtility.FromJson<Site>(File.ReadAllText(Path.GetFullPath(Path.Combine(Application.dataPath,"..",Manifest))));
            Check(s?.buildings?.Length==8&&Ids.OrderBy(x=>x).SequenceEqual(s.buildings.Select(b=>b.id).OrderBy(x=>x)), "неверный список исходных ID");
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
            var p=Arg("-quarterEvidence"); Check(!string.IsNullOrWhiteSpace(p),"укажите отдельный каталог -quarterEvidence");
            var d=Path.GetFullPath(p); Check(!d.StartsWith(Path.GetFullPath(Application.dataPath)+Path.DirectorySeparatorChar,StringComparison.Ordinal),"не сохраняйте отчёт в Assets");Directory.CreateDirectory(d); return d;
        }
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров 76–84А — квартал")]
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
            Debug.Log("QUARTER7684_ASSIGN new="+pending.Count);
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
                var render=h.Model.GetComponentsInChildren<MeshRenderer>(true).Where(t=>t.enabled).ToArray();
                var coll=h.Model.GetComponentsInChildren<Collider>(true).Where(t=>t.enabled).ToArray();var lod=h.Model.GetComponentsInChildren<LODGroup>(true);
                Check(render.Length>0&&coll.Length>0,"нет рендеров или физики "+b.address);
                Check(render.All(r=>r.sharedMaterials.Length>0&&r.sharedMaterials.All(m=>m&&m.shader&&m.shader.isSupported&&m.shader.name.StartsWith("Universal Render Pipeline/",StringComparison.Ordinal))),"нет рабочих URP материалов "+b.address);
                Check(lod.Length>0&&lod.All(g=>g.GetLODs().Length>=2&&g.GetLODs().All(l=>l.renderers.Length>0&&l.renderers.All(r=>r))),"LOD отсутствует или пуст "+b.address);
                var rr=RoofPoint(h.Roof);var origin=p+new Vector3(rr.x,130,rr.y);
                var hits=Physics.RaycastAll(origin,Vector3.down,180,~0,QueryTriggerInteraction.Ignore);
                Check(hits.Any(hit=>hit.collider.transform.IsChildOf(h.Model)&&hit.point.y>.35f),"контроль крыши не попал в коллайдер дома "+b.address);
                detail.Add(b.address+"; id="+b.id+"; renderers="+render.Length+"; colliders="+coll.Length+"; LODGroups="+lod.Length);
            }
            var failedProbes=new List<string>();
            if(installed&&s.probes?.Length>0)Check(c.Quarter7684YardActive,"покрытие не активировалось");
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
        [MenuItem("pAnos/Кемерово/Проверки/Шахтёров 76–84А — здания и территория")]
        public static void Verify()
        {
            var w=Load();var s=Read();var inv=Inspect(w,s,true);Debug.Log("QUARTER7684_PASS "+JsonUtility.ToJson(inv));
        }
        static void Capture(bool installed,bool availableOnly=false)
        {
            Check(Application.isBatchMode,"пакетная проверка");var output=Dir();var s=Read();var w=Load();var inv=Inspect(w,s,installed,availableOnly);
            File.WriteAllText(Path.Combine(output,"cell-inventory.json"),JsonUtility.ToJson(inv,true));
            if(availableOnly&&!installed&&Arg("-quarterDiagnosticNoShadows")=="yes"){foreach(var light in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))light.shadows=LightShadows.None;}
            var obj=new GameObject("Review only: quarter walk");var cam=obj.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;
            cam.backgroundColor=new(.67f,.8f,.93f);cam.nearClipPlane=.07f;cam.farClipPlane=2100;cam.allowHDR=false;cam.allowMSAA=false;
            const int width=1440,height=900;var rt=new RenderTexture(width,height,24,RenderTextureFormat.ARGB32);rt.Create();var old=RenderTexture.active;var tex=new Texture2D(width,height,TextureFormat.RGB24,false);
            try {foreach(var shot in s.views){if(availableOnly&&!installed&&Arg("-quarterShotOnly") is string wanted&&shot.name!=wanted)continue;Check(shot.name==Path.GetFileName(shot.name)&&!string.IsNullOrWhiteSpace(shot.name),"неверное имя кадра");cam.transform.position=V(shot.eye);
                cam.transform.LookAt(V(shot.target));cam.fieldOfView=shot.fov;cam.aspect=(float)width/height;
                var render=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};Check(RenderPipeline.SupportsRenderRequest(cam,render),"native URP недоступна");
                for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,render);
                RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,width,height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(output,shot.name+".png"),tex.EncodeToPNG());}}
            finally {RenderTexture.active=old;rt.Release();Object.DestroyImmediate(rt);Object.DestroyImmediate(tex);Object.DestroyImmediate(obj);w.Clear();}
            Debug.Log("QUARTER7684_"+(availableOnly?(installed?"PARTIAL_REVIEW":"DIAGNOSTIC_ONLY"):installed?"NATIVE_PASS":"BASELINE")+" buildings="+inv.houses+" shots="+s.views.Length+" probes="+(s.probes?.Length??0)+" garage="+(s.rays?.Length??0));
        }
        // Compare the same native collider-enabled chunk in isolated baseline/candidate
        // checkouts. Measures synchronous Editor build CPU+wall only. Not FPS/GPU.
        public static void ProfileSectorBuild()
        {
            Check(Application.isBatchMode,"benchmark only in isolated Unity");
            var directory=Dir();var mode=Arg("-quarterMode");Check(!string.IsNullOrEmpty(mode),"нужен идентификатор измерения");
            var rows=new List<string>{"iteration,elapsed_ms,renderers,colliders"};
            EditorSceneManager.OpenScene(CityProject.ScenePath);var w=Object.FindFirstObjectByType<CityWorld>();Check(w,"missing world");
            for(int i=-1;i<12;i++)
            {
                w.Clear();var sw=System.Diagnostics.Stopwatch.StartNew();
                w.ShowArea(Centre,0);Physics.SyncTransforms();sw.Stop();
                var c=w.LoadedChunk(new Vector2Int(1,2));Check(c&&w.LoadedCount==1,"замер не изолировал одну ячейку");
                var models=c.Houses.Count(h=>Ids.Contains(h.Id)&&h.Model);
                Check(mode.StartsWith("A",StringComparison.Ordinal)?models==0&&!c.Quarter7684YardActive:models==8&&c.Quarter7684YardActive,"неверный вариант A/B");
                if(i>=0) rows.Add(i+","+sw.Elapsed.TotalMilliseconds.ToString("F4",System.Globalization.CultureInfo.InvariantCulture)+","+c.GetComponentsInChildren<Renderer>(true).Length+","+c.GetComponentsInChildren<Collider>(true).Length);
            }
            w.Clear();File.WriteAllLines(Path.Combine(directory,mode+".csv"),rows);Debug.Log("QUARTER7684_PROFILE "+mode+" iterations=12");
        }

        public static void InspectStaged() {AssignModels(true);Capture(true,true);}
        // Diagnostic screenshot only; deliberately no gate receipt. Never use as accepted outputs.
        public static void DiagnosticViews()=>Capture(false,true);
        public static void CaptureBaseline()=>Capture(false);
        public static void CaptureInstalled()=>Capture(true);
    }
}

#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Panos.City;
using U=UnityEngine.Object;

namespace Panos.CityEditor {
 public static class CityAuroraEastQA {
  [Serializable] public sealed class MatSpec {public string name, texture;public string color;}
  [Serializable] public sealed class Row {
   public string id,address,fbx,prefab,atlas;public MatSpec[] materials;
   public bool blenderModel=true;public float rotationY,px,pz,height;
  }
  [Serializable] public sealed class Manifest {public Row[] models;}
  static string Out=>Environment.GetEnvironmentVariable("AE_QA_OUT")??Path.Combine(Path.GetTempPath(),"AE_QA");
  static Manifest Read() {
   var f=Environment.GetEnvironmentVariable("AE_REGISTER");
   if(string.IsNullOrEmpty(f)) throw new InvalidDataException("AE_REGISTER not set");
   var m=JsonUtility.FromJson<Manifest>(File.ReadAllText(f));
   if(m?.models==null||m.models.Length==0||m.models.Select(x=>x.id).Distinct().Count()!=m.models.Length)throw new InvalidDataException("Bad model manifest");
   return m;
  }
  static void Require(bool v,string error){if(!v)throw new InvalidDataException(error);}
  static long Tri(Mesh x)=>x?Enumerable.Range(0,x.subMeshCount).Sum(k=>(long)x.GetIndexCount(k)/3):0;
  static long Tri(IEnumerable<Renderer> rs)=>rs.Where(r=>r).Sum(r=>Tri(r.GetComponent<MeshFilter>()?.sharedMesh));
  static bool NameHas(Transform t,string bit){return t.name.IndexOf(bit,StringComparison.OrdinalIgnoreCase)>=0;}
  static bool Coll(Transform t){
   var n=t.name.ToLowerInvariant();return n.StartsWith("col_")||n=="collision"||n.EndsWith("_collision")||n.StartsWith("collision_")||n.EndsWith("_collider")||n.StartsWith("collider_")||n=="col";
  }
  static string Clean(string s)=>new string(s.Select(c=>char.IsLetterOrDigit(c)||c=='_'?c:'_').ToArray());
  static void Folder(string f){if(AssetDatabase.IsValidFolder(f))return;Folder(Path.GetDirectoryName(f).Replace('\\','/'));AssetDatabase.CreateFolder(Path.GetDirectoryName(f).Replace('\\','/'),Path.GetFileName(f));}
  static Material Surface(Row row,Material old){
   var ms=row.materials?.FirstOrDefault(m=>m.name==old.name);
   string tex=ms?.texture??row.atlas;
   if(string.IsNullOrEmpty(tex)&&old&&old.shader&&old.shader.name.StartsWith("Universal Render Pipeline/"))return old;
   var dir=Path.GetDirectoryName(row.fbx).Replace('\\','/')+"/IntegrationMaterials";Folder(dir);
   string hash=Hash128.Compute((tex??"")+"|"+(ms?.color??"")+"|"+(string.IsNullOrEmpty(tex)?old.name:"atlas")).ToString().Substring(0,12);
   string asset=dir+"/"+Clean(old.name)+"_"+hash+".mat";
   var mat=AssetDatabase.LoadAssetAtPath<Material>(asset);
   if(mat)return mat;
   var shader=Shader.Find("Universal Render Pipeline/Lit");Require(shader,"URP Lit missing");
   mat=new Material(shader);
   Color c=Color.white;
   if(old&&old.HasProperty("_BaseColor"))c=old.GetColor("_BaseColor");else if(old&&old.HasProperty("_Color"))c=old.GetColor("_Color");
   Texture texture=null;
   if(!string.IsNullOrEmpty(tex)){
    texture=AssetDatabase.LoadAssetAtPath<Texture2D>(tex);Require(texture,"Missing texture "+tex);c=Color.white;
   } else if(old){
    if(old.HasProperty("_BaseMap"))texture=old.GetTexture("_BaseMap");else if(old.HasProperty("_MainTex"))texture=old.GetTexture("_MainTex");
   }
   if(ms!=null&&!string.IsNullOrEmpty(ms.color)&&ColorUtility.TryParseHtmlString(ms.color,out var chosen))c=chosen;
   mat.SetColor("_BaseColor",c);mat.SetFloat("_Smoothness",.23f);if(texture)mat.SetTexture("_BaseMap",texture);
   AssetDatabase.CreateAsset(mat,asset);return mat;
  }
  static GameObject Build(Row row) {
   var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(row.prefab);
   if(prefab && string.IsNullOrEmpty(row.fbx))return prefab;
   Require(!string.IsNullOrEmpty(row.fbx)&&!string.IsNullOrEmpty(row.prefab),"Missing assets "+row.id);
   var fbx=AssetDatabase.LoadAssetAtPath<GameObject>(row.fbx);Require(fbx,"Missing FBX "+row.fbx);
   var root=(GameObject)PrefabUtility.InstantiatePrefab(fbx);
   try {
    PrefabUtility.UnpackPrefabInstance(root,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
    root.name="AE_"+row.id; // never implicitly mirror from asset's name
    foreach(var c in root.GetComponentsInChildren<Collider>(true))U.DestroyImmediate(c);
    foreach(var lg in root.GetComponentsInChildren<LODGroup>(true))U.DestroyImmediate(lg);
    var rs=root.GetComponentsInChildren<MeshRenderer>(true);
    var near=rs.Where(r=>!Coll(r.transform)&&NameHas(r.transform,"LOD0")).ToArray();
    var far=rs.Where(r=>!Coll(r.transform)&&NameHas(r.transform,"LOD1")).ToArray();
    var coll=rs.Where(r=>Coll(r.transform)).ToArray();
    Require(near.Length>0&&far.Length>0&&coll.Length>0&&near.Length+far.Length+coll.Length==rs.Length,
      "Unclassified mesh "+row.id+": "+string.Join(",",rs.Select(r=>r.name)));
    foreach(var r in near.Concat(far)){
     Require(r.sharedMaterials.All(m=>m),"Missing material "+r.name);
     r.sharedMaterials=r.sharedMaterials.Select(m=>Surface(row,m)).ToArray();r.enabled=true;r.gameObject.SetActive(true);
    }
    foreach(var r in coll){
     var mf=r.GetComponent<MeshFilter>();Require(mf&&mf.sharedMesh,"Missing collision "+row.id);
     Require(Tri(mf.sharedMesh)>0,"Empty collision "+row.id);r.enabled=false;r.gameObject.SetActive(true);
     var c=r.gameObject.AddComponent<MeshCollider>();c.sharedMesh=mf.sharedMesh;c.convex=false;
    }
    long nt=Tri(near),ft=Tri(far),ct=Tri(coll);
    Require(nt>0&&ft>0&&ft<nt&&ct<3000,"Geometry inventory "+row.id+" "+nt+"/"+ft+"/"+ct);
    var g=root.AddComponent<LODGroup>();g.fadeMode=LODFadeMode.None;g.SetLODs(new[]{new LOD(.11f,near),new LOD(.0005f,far)});g.RecalculateBounds();
    prefab=PrefabUtility.SaveAsPrefabAsset(root,row.prefab);Require(prefab,"Save failed "+row.prefab);
    Debug.Log($"AE_PREFAB {row.id} near={nt} far={ft} collider={ct} size={g.size:F2}");
    return prefab;
   }finally{U.DestroyImmediate(root);}
  }
  public static void Register(){
   Require(Application.isBatchMode,"Batch only");var cfg=Read();
   var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");Require(edits,"ManualEdits missing");
   foreach(var row in cfg.models){
    var obj=Build(row);Require(obj,"No prefab "+row.id);
    var b=edits.buildings.SingleOrDefault(x=>x.id==row.id);
    if(b==null){b=new CityOverrides.Building{id=row.id,modelScale=Vector2.one};edits.buildings.Add(b);}
    Require(!b.deleted&&b.copy==null&&b.outline is not {Length:>0}&&(!b.model||b.model==obj),"Existing authored record "+row.id);
    Require(b.offset.sqrMagnitude<.0001f&&Mathf.Abs(b.rotationY-row.rotationY)<.01f,"Existing changed placement "+row.id);
    b.model=obj;b.blenderModel=row.blenderModel;b.modelScale=Vector2.one;b.modelHeight=0;b.rotationY=row.rotationY;
   }
   EditorUtility.SetDirty(edits);AssetDatabase.SaveAssets();AssetDatabase.Refresh();
   Debug.Log("AE_REGISTER_PASS "+cfg.models.Length);
  }
  static CityWorld Load(){
   Require(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
   var w=U.FindFirstObjectByType<CityWorld>();Require(w,"City world missing");w.ShowArea(new Vector3(1060,0,2420),1);Physics.SyncTransforms();return w;
  }
  static float Dist2(Vector3 p,Vector3 q)=>Vector2.Distance(new Vector2(p.x,p.z),new Vector2(q.x,q.z));
  public static void Verify(){
   var cfg=Read();var w=Load();
   try{
    var hs=w.LoadedChunks.SelectMany(c=>c.Houses).ToList();
    foreach(var row in cfg.models){
     var h=hs.SingleOrDefault(q=>q.Id==row.id);Require(h!=null&&h.Model,"Missing placement "+row.id);
     var pos=h.Model.position;Require(Dist2(pos,new Vector3(row.px,0,row.pz))<.25f,"Drift "+row.id+" "+pos);
     var lod=h.Model.GetComponentsInChildren<LODGroup>(true);var cols=h.Model.GetComponentsInChildren<Collider>(true);
     Require(lod.Length>0&&cols.Length>0,"No LOD/physics "+row.id);
     long near=0,far=0;foreach(var l in lod){var levels=l.GetLODs();Require(levels.Length>=2,"No farther LOD "+row.id);near+=Tri(levels[0].renderers);far+=Tri(levels[1].renderers);}
     Require(near>0 && far>0 && far<near,"Bad LOD "+row.id);
     var visible=h.Model.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled).ToArray();
     Require(visible.Length>1&&visible.SelectMany(r=>r.sharedMaterials).All(m=>m&&m.shader.name.StartsWith("Universal Render Pipeline/")),"Wrong surfaces "+row.id);
     var bounds=visible[0].bounds;foreach(var r in visible)bounds.Encapsulate(r.bounds);
     var ring=h.Rings.SelectMany(a=>a).ToArray();
     var xmin=ring.Min(v=>v.x)+pos.x;var xmax=ring.Max(v=>v.x)+pos.x;
     var zmin=ring.Min(v=>v.y)+pos.z;var zmax=ring.Max(v=>v.y)+pos.z;
     float drift=Mathf.Max(Mathf.Abs(bounds.min.x-xmin),Mathf.Abs(bounds.max.x-xmax),Mathf.Abs(bounds.min.z-zmin),Mathf.Abs(bounds.max.z-zmax));
     Require(drift<5f,"Footprint envelope "+row.id+" drift="+drift+" bounds="+bounds);
     if(row.height>0)Require(Mathf.Abs(bounds.size.y-row.height)<Mathf.Max(4f,.20f*row.height),"Height mismatch "+row.id+" "+bounds.size.y);
     int hits=0, probes=0;
     for(int i=0;i+2<h.Roof.Length;i+=3){
      var v=(h.Roof[i]+h.Roof[i+1]+h.Roof[i+2])/3;
      var ray=new Ray(new Vector3(pos.x+v.x,bounds.max.y+5,pos.z+v.y),Vector3.down);probes++;
      if(Physics.RaycastAll(ray,bounds.size.y+6).Any(hit=>hit.collider.transform.IsChildOf(h.Model)))hits++;
     }
     Require(hits>0,"No roof/structure collider probe "+row.id+" "+probes);
     Debug.Log($"AE_HOUSE_PASS {row.id} {row.address} near={near} far={far} cols={cols.Length} drift={drift:F2} height={bounds.size.y:F2} physical={hits}/{probes}");
    }
    Debug.Log("AE_ALL_HOUSES_PASS "+cfg.models.Length);
   }finally{w.Clear();}
   CityProject.Verify();
  }
  public static void Inventory(){
   var w=Load();try {
    var scopes=w.LoadedChunks.Where(c=>c.Cell==new Vector2Int(0,2)||c.Cell==new Vector2Int(1,2)).ToArray();
    Require(scopes.Length==2,"Missing target chunks");
    foreach(var c in scopes){
     var rs=c.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled).ToArray();
     var lgs=c.GetComponentsInChildren<LODGroup>(true);var allLod=new HashSet<Renderer>(lgs.SelectMany(l=>l.GetLODs()).SelectMany(l=>l.renderers));
     var single=rs.Where(r=>!allLod.Contains(r)).Cast<Renderer>();long baseTri=Tri(single),near=baseTri,far=baseTri;
     foreach(var l in lgs){var levels=l.GetLODs();if(levels.Length==0)continue;near+=Tri(levels[0].renderers);far+=Tri(levels[^1].renderers);}
     var textures=rs.SelectMany(r=>r.sharedMaterials).Where(m=>m).SelectMany(m=>m.GetTexturePropertyNames().Select(p=>m.GetTexture(p))).Where(t=>t).Distinct().ToArray();
     Debug.Log($"AE_INVENTORY cell={c.Cell} houses={c.Houses.Count} near={near} far={far} lod={lgs.Length} renderers={rs.Length} textures={textures.Length} colliders={c.GetComponentsInChildren<Collider>(true).Length}");
    }
   }finally{w.Clear();}
   CityProject.Verify();
  }
  [Serializable] public sealed class RoadProbe { public string id; public float x,z,y; public bool hit; }
  [Serializable] public sealed class RoadsReport { public RoadProbe[] probes; }
  public static void Roads(){
   var w=Load();try {
    var result=new List<RoadProbe>();
    foreach(var c in w.LoadedChunks.Where(c=>c.Cell==new Vector2Int(0,2)||c.Cell==new Vector2Int(1,2)))
     foreach(var road in c.Roads.Where(r=>r.Kind>=2&&r.LaneCount>0))
     for(int lane=0;lane<road.LaneCount;lane++){
      var ps=road.LaneRoute(lane);for(int i=1;i<ps.Length;i++){
       int n=Mathf.Clamp(Mathf.CeilToInt(Vector3.Distance(ps[i-1],ps[i])/4),1,100);
       for(int j=0;j<n;j++){
        var pt=c.transform.TransformPoint(Vector3.Lerp(ps[i-1],ps[i],(j+.5f)/n));
        float u=Vector3.Dot(pt-new Vector3(1060,0,2420),new Vector3(.503f,0,.8642864f));
        float v=Vector3.Dot(pt-new Vector3(1060,0,2420),new Vector3(-.8642864f,0,.503f));
        if(Mathf.Abs(u)>340||Mathf.Abs(v)>225)continue;
        var q=new RoadProbe{id=road.Id+"/"+lane+"/"+i+"/"+j,x=pt.x,z=pt.z};
        q.hit=Physics.Raycast(new Vector3(pt.x,pt.y+12,pt.z),Vector3.down,out var hit,24f);q.y=q.hit?hit.point.y:-999;result.Add(q);
       }
      }
     }
    var path=Path.Combine(Out,"roads.json");Directory.CreateDirectory(Out);
    var rp=new RoadsReport{probes=result.OrderBy(x=>x.id,StringComparer.Ordinal).ThenBy(x=>x.x).ThenBy(x=>x.z).ToArray()};
    File.WriteAllText(path,JsonUtility.ToJson(rp));Debug.Log($"AE_ROAD_WITNESSES {rp.probes.Length} hits={rp.probes.Count(x=>x.hit)}");
   }finally{w.Clear();}
  }
  public static void VerifySite(){
   var w=Load();try {
    var scopes=w.LoadedChunks.Where(c=>c.Cell==new Vector2Int(0,2)||c.Cell==new Vector2Int(1,2)).ToArray();
    Require(scopes.Length==2&&scopes.All(c=>c.AuroraEastSiteActive),"Site not active in both cells");
    int plants=0,trees=0,probes=0,passed=0,ground=0;var leafTextures=new HashSet<Texture>();var placements=new HashSet<string>();
    foreach(var c in scopes){
     var root=c.transform.Find("Аврора Восток · дворы и больничный сад");Require(root,"Site root missing "+c.Cell);
     foreach(Transform child in root){
      if(CityApprovedPool.Plant(child.name)){
       plants++;if(CityApprovedPool.Tree(child.name))trees++;
       var pos=child.position;Require(placements.Add($"{pos.x:F3}:{pos.z:F3}"),"Duplicate plant "+pos);
       var lod=child.GetComponentsInChildren<LODGroup>(true);Require(lod.Length==1&&lod[0].GetLODs().Length>=2,"Plant missing LOD "+child.name);
       foreach(var r in child.GetComponentsInChildren<Renderer>(true))foreach(var m in r.sharedMaterials)if(m)foreach(var prop in m.GetTexturePropertyNames()){
        var tex=m.GetTexture(prop);if(tex&&tex.width==4096&&tex.height==2048)leafTextures.Add(tex);
       }
       if(CityApprovedPool.Tree(child.name))Require(child.GetComponentsInChildren<CapsuleCollider>(true).Length==1,"Tree collision wrong "+child.name);
       continue;
      }
      var coll=child.GetComponent<MeshCollider>();if(!coll||!coll.sharedMesh)continue;ground++;
      var mesh=coll.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;var step=Mathf.Max(1,(t.Length/3)/48);
      for(int j=0;j<t.Length/3;j+=step){Vector3 a=v[t[3*j]],b=v[t[3*j+1]],d=v[t[3*j+2]];var n=Vector3.Cross(b-a,d-a).normalized;if(Mathf.Abs(n.y)<.8f)continue;var pt=child.TransformPoint((a+b+d)/3);probes++;if(Physics.RaycastAll(pt+Vector3.up*2,Vector3.down,4).Any(hit=>hit.collider==coll))passed++;}
     }
    }
    Require(plants==123&&trees==93,$"Plants {plants}/{trees}");Require(leafTextures.Count==1,"Expected one shared 4K leaf atlas, got "+leafTextures.Count);Require(ground>0&&probes==passed,$"Site collider witnesses {passed}/{probes}");
    Debug.Log($"AE_SITE_PASS plants={plants} trees={trees} 4kAtlases={leafTextures.Count} solidMeshes={ground} physical={passed}/{probes}");
   }finally{w.Clear();}
  }
  public static void Final(){Verify();VerifySite();Inventory();Roads();Capture();}
  public static void Benchmark(){
   Require(Application.isBatchMode,"Batch benchmark only");EditorSceneManager.OpenScene(CityProject.ScenePath);
   var w=U.FindFirstObjectByType<CityWorld>();Require(w&&w.Edits,"No city edits");var e=w.Edits;
   var original=e.buildings.ToList();var ids=Read().models.Select(r=>r.id).ToHashSet();
   var key=CityChunk.AuroraEastSitePreference;bool had=EditorPrefs.HasKey(key),value=EditorPrefs.GetBool(key,true);
   var timesA=new List<double>();var timesB=new List<double>();var bytesA=new List<long>();var bytesB=new List<long>();
   long s0=GC.GetAllocatedBytesForCurrentThread();var sentinel=new byte[32768];sentinel[0]=42;long sentinelBytes=GC.GetAllocatedBytesForCurrentThread()-s0;GC.KeepAlive(sentinel);bool alloc=sentinelBytes>=sentinel.Length;
   void Run(bool on,bool measure){
    w.Clear();e.buildings.Clear();e.buildings.AddRange(on?original:original.Where(x=>!ids.Contains(x.id)));
    EditorPrefs.SetBool(key,on);long start=GC.GetAllocatedBytesForCurrentThread();var watch=System.Diagnostics.Stopwatch.StartNew();w.ShowArea(new Vector3(1060,0,2420),1);Physics.SyncTransforms();watch.Stop();long used=alloc?GC.GetAllocatedBytesForCurrentThread()-start:-1;
    if(measure){(on?timesB:timesA).Add(watch.Elapsed.TotalMilliseconds);(on?bytesB:bytesA).Add(used);}
   }
   try{Run(false,false);Run(true,false);for(int i=0;i<5;i++){Run(false,true);Run(true,true);Run(true,true);Run(false,true);}
    double pct(List<double> v,double f){var a=v.OrderBy(x=>x).ToArray();return a[Mathf.Clamp(Mathf.CeilToInt((float)(a.Length*f))-1,0,a.Length-1)];}
    Debug.Log($"AE_BENCH A_n={timesA.Count} A_med_ms={pct(timesA,.5):F3} A_p95_ms={pct(timesA,.95):F3} B_n={timesB.Count} B_med_ms={pct(timesB,.5):F3} B_p95_ms={pct(timesB,.95):F3} alloc_supported={alloc} A_gc_med={(alloc?pct(bytesA.Select(x=>(double)x).ToList(),.5):-1):F0} B_gc_med={(alloc?pct(bytesB.Select(x=>(double)x).ToList(),.5):-1):F0}");
   }finally{w.Clear();e.buildings.Clear();e.buildings.AddRange(original);if(had)EditorPrefs.SetBool(key,value);else EditorPrefs.DeleteKey(key);}
  }
  public static void VerifyNewBrush(){
   var w=Load();try {
    var c=w.LoadedChunks.Single(x=>x.Cell==new Vector2Int(1,2));var root=c.transform.Find("Аврора Восток · дворы и больничный сад");Require(root,"Site missing");
    var target=root.Find("Тротуар · Аврора Восток · Walk");Require(target,"Site walk missing");var collider=target.GetComponent<MeshCollider>();Require(collider,"Site walk mesh missing");
    var mesh=collider.sharedMesh;var v=mesh.vertices;var t=mesh.triangles;var points=Enumerable.Range(0,t.Length/3).Select(i=>{var a=v[t[3*i]];var b=v[t[3*i+1]];var d=v[t[3*i+2]];return (q:target.TransformPoint((a+b+d)/3),area:Vector3.Cross(b-a,d-a).magnitude);}).OrderByDescending(x=>x.area).ToArray();
    bool Has(Vector3 p)=>Physics.RaycastAll(p+Vector3.up*2,Vector3.down,4).Any(h=>h.collider.name=="Тротуар · Аврора Восток · Walk");
    var q=points.First(x=>Has(x.q)).q;Require(Has(q),"No original site surface");
    var stamp=new CityGroundClearance.Stamp{center=new Vector2(q.x,q.z),radius=1.5f,layers=CityGroundClearance.Layer.Walks};
    w.ApplyGroundClearanceAppend(new[]{stamp});Physics.SyncTransforms();Require(!Has(q),"Site collider remains after brush");
    w.Rebuild(w.CellAt(q));Physics.SyncTransforms();Require(Has(q),"Site collider did not restore");
    Debug.Log("AE_GROUND_BRUSH_PASS actual site walk mask + collision + restore");
   }finally{w.Clear();}
  }
  public static void LiveFinal(){Verify();VerifySite();VerifyNewBrush();Roads();Capture();}
  public static void Baseline(){Inventory();Capture();}
  public static void Capture(){
   var w=Load();Directory.CreateDirectory(Out);
   var go=new GameObject("M12 camera");var cam=go.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.65f,.77f,.9f);cam.fieldOfView=55;cam.farClipPlane=1700;cam.nearClipPlane=.1f;cam.allowHDR=false;cam.allowMSAA=true;
   try{
    void Shot(string name,Vector3 eye,Vector3 aim,float ortho=0){
     w.ShowArea(aim,1);if(Environment.GetEnvironmentVariable("AE_FORCE_LOD")=="1")foreach(var c in w.LoadedChunks)foreach(var l in c.GetComponentsInChildren<LODGroup>(true))l.ForceLOD(0);cam.transform.position=eye;cam.transform.LookAt(aim,ortho>0?new Vector3(-.87f,0,.5f):Vector3.up);cam.orthographic=ortho>0;if(ortho>0)cam.orthographicSize=ortho;cam.aspect=1.5f;
     var rt=RenderTexture.GetTemporary(1440,960,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,2);var tex=new Texture2D(1440,960,TextureFormat.RGB24,false);
     try{var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,req);
      var prev=RenderTexture.active;RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,960),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(Out,name+".png"),tex.EncodeToPNG());RenderTexture.active=prev;Debug.Log("AE_CAPTURE "+name);
     }finally{RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}
    }
    Shot("overview",new Vector3(1370,340,2240),new Vector3(1060,0,2420));
    Shot("top",new Vector3(1060,740,2420),new Vector3(1060,0,2420),225);
    Shot("housing",new Vector3(1170,90,2220),new Vector3(1010,10,2335));
    Shot("north",new Vector3(1155,90,2360),new Vector3(985,8,2390));
    Shot("hospital",new Vector3(1340,110,2520),new Vector3(1140,10,2580));
    Shot("road",new Vector3(1050,5,2200),new Vector3(1080,6,2410));
    Shot("sign99",new Vector3(990,4.0f,2140),new Vector3(1001.4f,3.8f,2163.2f));
    Shot("market",new Vector3(1163,6,2382),new Vector3(1129,5,2411));
   }finally{U.DestroyImmediate(go);w.Clear();}
  }
 }
}
#endif

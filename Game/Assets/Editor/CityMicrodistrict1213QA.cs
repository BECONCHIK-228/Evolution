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
 public static class CityMicrodistrict1213QA {
  [Serializable] public sealed class MatSpec {public string name, texture;public string color;}
  [Serializable] public sealed class Row {
   public string id,address,fbx,prefab,atlas;public MatSpec[] materials;
   public bool blenderModel=true;public float rotationY,px,pz,height;
  }
  [Serializable] public sealed class Manifest {public Row[] models;}
  static string Out=>Environment.GetEnvironmentVariable("M12_QA_OUT")??Path.Combine(Path.GetTempPath(),"M12_QA");
  static Manifest Read() {
   var f=Environment.GetEnvironmentVariable("M12_REGISTER");
   if(string.IsNullOrEmpty(f)) throw new InvalidDataException("M12_REGISTER not set");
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
    root.name="M12_"+row.id; // never implicitly mirror from asset's name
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
    Debug.Log($"M12_PREFAB {row.id} near={nt} far={ft} collider={ct} size={g.size:F2}");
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
   Debug.Log("M12_REGISTER_PASS "+cfg.models.Length);
  }
  static CityWorld Load(){
   Require(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
   var w=U.FindFirstObjectByType<CityWorld>();Require(w,"City world missing");w.ShowArea(new Vector3(1310,0,2110),1);Physics.SyncTransforms();return w;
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
     Debug.Log($"M12_HOUSE_PASS {row.id} {row.address} near={near} far={far} cols={cols.Length} drift={drift:F2} height={bounds.size.y:F2} physical={hits}/{probes}");
    }
    Debug.Log("M12_ALL_HOUSES_PASS "+cfg.models.Length);
   }finally{w.Clear();}
   CityProject.Verify();
  }
  public static void Capture(){
   var w=Load();Directory.CreateDirectory(Out);
   var go=new GameObject("M12 camera");var cam=go.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.65f,.77f,.9f);cam.fieldOfView=55;cam.farClipPlane=1700;cam.nearClipPlane=.1f;cam.allowHDR=false;cam.allowMSAA=true;
   try{
    void Shot(string name,Vector3 eye,Vector3 aim,float ortho=0){
     w.ShowArea(aim,1);cam.transform.position=eye;cam.transform.LookAt(aim,ortho>0?new Vector3(.47f,0,.88f):Vector3.up);cam.orthographic=ortho>0;if(ortho>0)cam.orthographicSize=ortho;cam.aspect=1.5f;
     var rt=RenderTexture.GetTemporary(1440,960,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,2);var tex=new Texture2D(1440,960,TextureFormat.RGB24,false);
     try{var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,req);
      var prev=RenderTexture.active;RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,960),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(Out,name+".png"),tex.EncodeToPNG());RenderTexture.active=prev;Debug.Log("M12_CAPTURE "+name);
     }finally{RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}
    }
    Shot("overview",new Vector3(1640,450,1900),new Vector3(1310,0,2170));
    Shot("top",new Vector3(1310,850,2170),new Vector3(1310,0,2170),680);
    Shot("south",new Vector3(1250,95,1605),new Vector3(1130,10,1810));
    Shot("middle",new Vector3(1125,45,2100),new Vector3(1220,17,2185));
    Shot("north",new Vector3(1290,95,2400),new Vector3(1460,14,2520));
    Shot("silver",new Vector3(1645,80,2190),new Vector3(1490,12,2060));
    Shot("house72",new Vector3(1120,5,2200),new Vector3(1198,16,2183));
    Shot("alisa",new Vector3(1571.33f,4.98f,2001.49f),new Vector3(1574.75f,3.98f,2007.60f));
    Shot("school36",new Vector3(1446.60f,5.10f,1992.63f),new Vector3(1433.6f,4.10f,1992.44f));
    Shot("market76_sign",new Vector3(1270,5,2432),new Vector3(1291,6.1f,2428));
   }finally{U.DestroyImmediate(go);w.Clear();}
  }
 }
}
#endif

using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using U=UnityEngine.Object;

namespace Panos.CityEditor {
public static class FifthIndependentQA {
 [Serializable] public class Facade {
  public string id, nearHash, farHash, material; public int nearTris,farTris,nearVertices,farVertices,lods;
  public float nearThreshold,farThreshold,groupSize;public Vector3 min,max,farMin,farMax;
 }
 [Serializable] public class Entrance {public string id;public Vector3 position,size,center; public Quaternion rotation; public float topError;public bool ownHit;public string overhead;}
 [Serializable] public class Ground {public string name,hash;public int triangles,probeCount,blockedByBuilding;public Vector3 min,max;}
 [Serializable] public class Report {public string stage,graph;public List<Facade> facades=new();public List<Entrance> entrances=new();public List<Ground> grounds=new();public List<string> errors=new();}
 static string Out=>Environment.GetEnvironmentVariable("FIFTH_INDEPENDENT_QA_OUT")??Path.Combine(Path.GetTempPath(),"Evolution-FifthIndependentQA");
 static Vector3 Point(float u,float v,float h)=>new Vector3(683+.66f*u-.373f*v,h,1481-.317f*u-.636f*v);
 static string H(byte[] p){using var h=SHA256.Create();return Convert.ToBase64String(h.ComputeHash(p));}
 static void Vec(BinaryWriter w,Vector3 p){w.Write(p.x);w.Write(p.y);w.Write(p.z);}
 static string MeshHash(MeshFilter f) {
  Mesh m=f.sharedMesh;
  using var ms=new MemoryStream();using(var w=new BinaryWriter(ms)) {
   foreach(var v in m.vertices)Vec(w,f.transform.TransformPoint(v));
   foreach(var v in m.uv){w.Write(v.x);w.Write(v.y);}
   foreach(var v in m.normals)Vec(w,v);
   foreach(int t in m.triangles)w.Write(t);
   w.Flush();return H(ms.ToArray());
  }
 }
 static int Tris(Mesh m)=>m.triangles.Length/3;
 static string Name(Component c)=>c.name;
 public static void Run() {
  Directory.CreateDirectory(Out);
  string stage=Environment.GetEnvironmentVariable("FIFTH_QA_STAGE")??"baseline";
  var report=new Report {stage=stage,graph=H(File.ReadAllBytes("Assets/Resources/Kemerovo/TramNetwork.asset"))};
  EditorSceneManager.OpenScene(CityProject.ScenePath);
  var city=U.FindFirstObjectByType<CityWorld>(); if(!city)throw new InvalidDataException("Missing world");
  city.ShowArea(Point(212,733,1),1); Physics.SyncTransforms();
  var filters=Resources.FindObjectsOfTypeAll<MeshFilter>().Where(f=>f.gameObject.activeInHierarchy&&f.sharedMesh).ToArray();
  var groundNames=new HashSet<string>{"Дворовые дорожки","Парковочные карманы","Грунтовые дорожки","Спортивный газон","Песчаные площадки","Покрытие площадок","Линии площадок","Ограда школы №24","Прутья ограды","Стойки ограды"};
  foreach(var f in filters.Where(f=>f.name.StartsWith("5 мкр. ")).OrderBy(f=>f.name)){
   var r=f.GetComponent<MeshRenderer>();var group=f.GetComponent<LODGroup>();var lods=group.GetLODs();
   var row=new Facade{id=f.name,nearHash=MeshHash(f),nearTris=Tris(f.sharedMesh),nearVertices=f.sharedMesh.vertexCount,lods=lods.Length,nearThreshold=lods[0].screenRelativeTransitionHeight,groupSize=group.size,material=AssetDatabase.GetAssetPath(r.sharedMaterial),min=r.bounds.min,max=r.bounds.max};
   if(lods[0].renderers.Length!=1||lods[0].renderers[0]!=r)report.errors.Add("Invalid near group "+f.name);
   if(lods.Length>1){
    var far=lods[1].renderers.Single(); var fm=far.GetComponent<MeshFilter>();row.farHash=MeshHash(fm);row.farTris=Tris(fm.sharedMesh);row.farVertices=fm.sharedMesh.vertexCount;row.farThreshold=lods[1].screenRelativeTransitionHeight;row.farMin=far.bounds.min;row.farMax=far.bounds.max;
    if(far.GetComponent<Collider>()||far.GetComponent<LODGroup>()||row.farHash==row.nearHash||row.farTris>=row.nearTris||row.farThreshold>=row.nearThreshold)report.errors.Add("Invalid far group "+f.name);
    if(far.sharedMaterial!=r.sharedMaterial)report.errors.Add("Unexpected material "+f.name);
   }
   report.facades.Add(row);
  }
  foreach(var box in Resources.FindObjectsOfTypeAll<BoxCollider>().Where(b=>b.gameObject.activeInHierarchy&&b.name.StartsWith("Вход "))){
   var ray=new Ray(box.bounds.center+Vector3.up*5,Vector3.down);
   bool hit=box.Raycast(ray,out var own,6);
   var other=Physics.RaycastAll(ray,6).Where(p=>p.collider!=box&&p.point.y>box.bounds.max.y+.05).OrderByDescending(p=>p.point.y).FirstOrDefault();
   report.entrances.Add(new Entrance{id=box.name,position=box.transform.position,rotation=box.transform.rotation,size=box.size,center=box.center,topError=hit?Mathf.Abs(own.point.y-box.bounds.max.y):999,ownHit=hit,overhead=other.collider?other.collider.name:""});
   if(!hit||Mathf.Abs(own.point.y-box.bounds.max.y)>.002)report.errors.Add("Entrance collision "+box.name);
  }
  report.entrances=report.entrances.OrderBy(x=>x.id).ThenBy(x=>x.position.x).ThenBy(x=>x.position.y).ThenBy(x=>x.position.z).ToList();
  foreach(var f in filters.Where(f=>groundNames.Contains(f.name))){
   var m=f.sharedMesh; var vert=m.vertices; var idx=m.triangles;
   var b=f.GetComponent<MeshRenderer>().bounds;
   var g=new Ground{name=f.name,hash=MeshHash(f),triangles=idx.Length/3,min=b.min,max=b.max};
   if(!f.name.Contains("ограды")&&!f.name.Contains("Ограда"))for(int i=0;i<idx.Length;i+=3){
    Vector3 p=f.transform.TransformPoint((vert[idx[i]]+vert[idx[i+1]]+vert[idx[i+2]])/3);
    if(p.x<250||p.x>1000||p.z<450||p.z>1500)continue;
    g.probeCount++;
    if(Physics.Raycast(p+Vector3.up*50,Vector3.down,out var h,52)&&h.point.y>p.y+2f)g.blockedByBuilding++;
   }
   report.grounds.Add(g);
  }
  report.grounds=report.grounds.OrderBy(x=>x.name).ThenBy(x=>x.min.x).ThenBy(x=>x.min.z).ToList();
  if(report.facades.Count!=42||report.facades.Select(f=>f.id).Distinct().Count()!=42)report.errors.Add("Facade count "+report.facades.Count);
  if(report.entrances.Count!=227)report.errors.Add("Entrance count "+report.entrances.Count);
  File.WriteAllText(Path.Combine(Out,stage+".json"),JsonUtility.ToJson(report,true));
  Debug.Log($"FIFTH_INDEPENDENT {stage} facades={report.facades.Count} entries={report.entrances.Count} grounds={report.grounds.Count} errors={report.errors.Count}");
  if(report.errors.Count>0)throw new InvalidDataException(string.Join(", ",report.errors));
  if(SystemInfo.graphicsDeviceType!=GraphicsDeviceType.Null)Capture(city,stage);
  city.Clear();
 }
 static void Capture(CityWorld city,string stage) {
  using var tram=new TramVisual(Resources.Load<TramNetwork>(TramNetwork.Resource));
  var go=new GameObject("FifthQA camera");var c=go.AddComponent<Camera>();c.clearFlags=CameraClearFlags.SolidColor;c.backgroundColor=new Color(.65f,.77f,.9f);
  c.allowHDR=c.allowMSAA=false;c.nearClipPlane=.08f;c.farClipPlane=1800;c.useOcclusionCulling=false;c.aspect=16/10f;c.fieldOfView=58;
  void Shot(string name,Vector3 eye,Vector3 aim,float size=0){
   city.ShowArea(aim,1); Physics.SyncTransforms();c.transform.position=eye;c.transform.LookAt(aim,size>0?new Vector3(.373f,0,.636f):Vector3.up);
   c.orthographic=size>0;if(size>0)c.orthographicSize=size;
   var rt=RenderTexture.GetTemporary(1280,800,24,RenderTextureFormat.ARGB32);var tex=new Texture2D(1280,800,TextureFormat.RGB24,false);var old=RenderTexture.active;
   try {var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};for(int i=0;i<2;i++){tram.Draw(c);RenderPipeline.SubmitRenderRequest(c,req);}
    RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1280,800),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(Out,stage+"-"+name+".png"),tex.EncodeToPNG());
   } finally {RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}
  }
  try {
   Shot("sh48",Point(48,614,1.72f),Point(87,592,6));
   Shot("school",Point(373,851,1.72f),Point(354,851,3));
   Shot("court",Point(156,921,40),Point(210,792,0));
   Shot("far",Point(210,910,500),Point(210,910,0),520);
  } finally {U.DestroyImmediate(go);}
 }
}
}

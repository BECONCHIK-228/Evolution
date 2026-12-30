using System;
using System.IO;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using U=UnityEngine.Object;
namespace Panos.CityEditor {
 public static class AuroraBlockQA {
  static string Out=>Environment.GetEnvironmentVariable("AURORA_QA_OUT")??Path.Combine(Path.GetTempPath(),"AuroraBlockQA");
  static readonly string[] Ids={"194199482368","89918309376","89918219264","89918242816","89918227456","89918233600","194199488512","89918318592","369652520960","89918220288"};
  static CityWorld Load(){if(!Application.isBatchMode)throw new InvalidOperationException("Batch only"); EditorSceneManager.OpenScene(CityProject.ScenePath);var w=U.FindFirstObjectByType<CityWorld>(); if(!w)throw new InvalidOperationException("City world absent");w.ShowArea(new Vector3(800,0,1925),1);Physics.SyncTransforms();return w;}
  [Serializable] public sealed class Reg {public string id,path;public bool blenderModel;public float rotationY;}
  [Serializable] public sealed class Recs {public Reg[] models;}
  public static void Build91And93(){foreach(var m in new[]{("Panos.CityEditor.CityAurora91Editor","InstallPrefabs"),("Panos.CityEditor.CityAurora91Editor","VerifyPrefabs"),("Panos.CityEditor.Aurora93Installer","BuildPrefabs")}){var method=typeof(AuroraBlockQA).Assembly.GetType(m.Item1)?.GetMethod(m.Item2);if(method==null)throw new InvalidOperationException(m.ToString());method.Invoke(null,null);}Register();}
  public static void BuildFinalModels(){foreach(var m in new[]{("Panos.CityEditor.CityAurora6Editor","BuildPrefab"),("Panos.CityEditor.Aurora93Installer","BuildPrefabs"),("Panos.CityEditor.CityAurora4And14Editor","BuildPrefabs")}){var method=typeof(AuroraBlockQA).Assembly.GetType(m.Item1)?.GetMethod(m.Item2);if(method==null)throw new InvalidOperationException(m.ToString());method.Invoke(null,null);}Register();}
  public static void Register(){if(!Application.isBatchMode)throw new InvalidOperationException("Batch only");var spec=Environment.GetEnvironmentVariable("AURORA_REGISTER");var cfg=JsonUtility.FromJson<Recs>(File.ReadAllText(spec));var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>("Assets/City/ManualEdits.asset");if(!edits||cfg?.models==null)throw new InvalidDataException("Bad scoped registration");
   foreach(var row in cfg.models){var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(row.path);if(!prefab)throw new InvalidDataException("Missing "+row.path);var b=edits.buildings.SingleOrDefault(x=>x.id==row.id);if(b==null){b=new CityOverrides.Building{id=row.id,modelScale=Vector2.one};edits.buildings.Add(b);}if(b.deleted||b.copy!=null||b.outline is {Length:>0}||b.model&&b.model!=prefab)throw new InvalidDataException("Existing separate edits "+row.id);if(Mathf.Abs(b.rotationY-row.rotationY)>.01f&&Mathf.Abs(b.rotationY)>.01f)throw new InvalidDataException("Existing rotation "+row.id);b.model=prefab;b.blenderModel=row.blenderModel;b.modelHeight=0;b.rotationY=row.rotationY;Debug.Log("AURORA_REGISTER_PASS "+row.id+" offset="+b.offset);}
   EditorUtility.SetDirty(edits);AssetDatabase.SaveAssets();}
  public static void CheckCourts(){var w=Load();try{w.ShowArea(new Vector3(800,0,2040),1);Physics.SyncTransforms();AuroraCourtsValidation.Check(w);}finally{w.Clear();}}
  public static void Verify(){var w=Load();try{var hs=w.LoadedChunks.SelectMany(c=>c.Houses).ToList();int n=0;foreach(var id in Ids){var h=hs.SingleOrDefault(x=>x.Id==id);if(h==null||!h.Model)throw new InvalidDataException("Missing house "+id);var models=h.Model.GetComponentsInChildren<Renderer>(true);var lods=h.Model.GetComponentsInChildren<LODGroup>(true);var cols=h.Model.GetComponentsInChildren<Collider>(true);if(models.Length<2||lods.Length==0||cols.Length==0) throw new InvalidDataException("Missing render/LOD/physics "+id);long near=0,far=0; foreach(var g in lods){var levels=g.GetLODs();if(levels.Length<2)throw new InvalidDataException("Missing distant LOD "+id);long Tri(Renderer[] rs)=>rs.Where(r=>r&&r.TryGetComponent<MeshFilter>(out _)).Sum(r=>{var m=r.GetComponent<MeshFilter>().sharedMesh;return m?Enumerable.Range(0,m.subMeshCount).Sum(k=>(long)m.GetIndexCount(k)/3):0L;});near+=Tri(levels[0].renderers);far+=Tri(levels[1].renderers);if(near<=0||far<=0||far>=near)throw new InvalidDataException("LOD regression "+id);}
    if(models.Where(r=>r).SelectMany(r=>r.sharedMaterials).Any(m=>!m||!m.shader.name.StartsWith("Universal Render Pipeline/")))throw new InvalidDataException("URP material missing "+id);
    Debug.Log($"AURORA_HOUSE_PASS {id} placement={h.Model.position:F2} lods={lods.Length} nearTriangles={near} farTriangles={far} colliders={cols.Length}");n++;}
   CityProject.Verify();Debug.Log($"AURORA_BLOCK_PASS houses={n}");}finally{w.Clear();}}
  public static void Capture(){var w=Load();Directory.CreateDirectory(Out);var pipeline=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;if(!pipeline||pipeline.msaaSampleCount!=2)throw new InvalidDataException("Expected 2x URP MSAA");Debug.Log("AURORA_MSAA_2X configured, camera allowMSAA");using var tram=new TramVisual(Resources.Load<TramNetwork>(TramNetwork.Resource));var go=new GameObject("Aurora camera");var cam=go.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.65f,.77f,.9f);cam.fieldOfView=55;cam.farClipPlane=1700;cam.nearClipPlane=.1f;cam.allowHDR=false;cam.allowMSAA=true;
   try{void Shot(string name,Vector3 eye,Vector3 aim,float ortho=0){w.ShowArea(aim,1);cam.transform.position=eye;cam.transform.LookAt(aim,ortho>0?new Vector3(-.879f,0,.477f):Vector3.up);cam.orthographic=ortho>0;if(ortho>0)cam.orthographicSize=ortho;cam.aspect=1.5f;var rt=RenderTexture.GetTemporary(1440,960,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,2);var tex=new Texture2D(1440,960,TextureFormat.RGB24,false);try{var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};for(int i=0;i<2;i++){tram.Draw(cam);RenderPipeline.SubmitRenderRequest(cam,req);}var prev=RenderTexture.active;RenderTexture.active=rt;tex.ReadPixels(new Rect(0,0,1440,960),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(Out,name+".png"),tex.EncodeToPNG());RenderTexture.active=prev;Debug.Log("AURORA_CAPTURE "+name);}finally{RenderTexture.ReleaseTemporary(rt);U.DestroyImmediate(tex);}}
    Shot("block_top",new Vector3(795,390,1930),new Vector3(795,0,1930),180);
    Shot("block_overview",new Vector3(910,185,1730),new Vector3(795,12,1930));
    Shot("shakhterov_front",new Vector3(930,43,1860),new Vector3(804,17,1850));
    Shot("aurora_court",new Vector3(808.3f,23,1996.4f),new Vector3(765.8f,5,2027.2f));
    Shot("aurora_court_walk",new Vector3(820.2f,7,1991.6f),new Vector3(762.3f,4,2020.8f));
    Shot("central_court",new Vector3(852.3f,5,1881.8f),new Vector3(820.5f,4,1892.9f));
    Shot("kindergarten",new Vector3(720,11,1901),new Vector3(742,5,1933));
    Shot("aurora6_cdek",new Vector3(751.2f,2,2028.55f),new Vector3(744.634f,1.8f,2032.147f));
    Shot("aurora6_kb",new Vector3(779,2,2087),new Vector3(772.37f,2,2075.46f));
    Shot("aurora6_arch",new Vector3(713.8f,2.4f,2016.2f),new Vector3(731.55f,3.8f,2007.28f));
    Shot("house91_shops",new Vector3(850,2.1f,1751),new Vector3(835,2.8f,1761));
    Shot("house93_papa",new Vector3(904,2.1f,1912),new Vector3(894.69f,2.5f,1909.575f));
    Shot("house93a_maria",new Vector3(875,2.1f,1826),new Vector3(863.529f,2.5f,1833.207f));
    Shot("court_tree",new Vector3(774,2.4f,1835),new Vector3(769.6775f,3.8f,1847.9214f));
    Shot("court_paths",new Vector3(780,10,1930),new Vector3(810,1,1910));
   }finally{U.DestroyImmediate(go);w.Clear();}}
 }
}

#if UNITY_EDITOR
using System;using System.Linq;using System.IO;using UnityEditor;using UnityEditor.SceneManagement;using UnityEngine;using UnityEngine.Rendering;using UnityEngine.Rendering.Universal;using Panos.City;using Panos.CityEditor;
public static class House72RevisionCapture {
 static void Need(bool b,string m){if(!b)throw new Exception(m);}
 public static void Check(){
  Need(Application.isBatchMode,"disposable batch checkout only");
  EditorSceneManager.OpenScene(CityProject.ScenePath);var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
  var pivot=new Vector3(1198.1924f,0,2182.6234f);w.ShowArea(pivot,1);Physics.SyncTransforms();
  var h=w.LoadedChunks.SelectMany(c=>c.Houses).Single(q=>q.Id=="89918301184");var root=h.Model;Need(root,"house72 model missing");Need(Vector2.Distance(new(root.position.x,root.position.z),new(pivot.x,pivot.z))<.05f,"pivot drift");
  var lod=root.GetComponentInChildren<LODGroup>();Need(lod&&lod.GetLODs().Length==2,"LOD");var coll=root.GetComponentsInChildren<MeshCollider>();Need(coll.Length==1&&coll[0].sharedMesh,"dedicated collision");
  var vis=lod.GetLODs().SelectMany(a=>a.renderers).ToArray();Need(vis.All(a=>a&&a.sharedMaterial&&a.sharedMaterial.name=="S72_Facade"),"materials");
  var inward=new Vector3(.930073f,0,-.367375f);var across=new Vector3(-.367375f,0,-.930073f);var c1=new Vector3(1193.49725f,root.position.y,2230.64832f);var c2=new Vector3(1159.44163f,root.position.y,2144.43055f);
  bool Hit(Vector3 a,Vector3 d,float distance)=>Physics.RaycastAll(a,d,distance).Any(x=>x.collider==coll[0]);
  int rays=0;
  foreach(var t in new[]{(c1,16.3853f,4.50f),(c2,14.2970f,4.30f)}){
    foreach(var y in new[]{.60f,1.65f,2.4f,3.65f})foreach(var x in new[]{-t.Item3/2+.28f,-.8f,0f,.8f,t.Item3/2-.28f}){
      var start=t.Item1+across*x+Vector3.up*y-inward*3.5f;float d=t.Item2+4.5f;Need(!Hit(start,inward,d)&&!Hit(start+inward*d,-inward,d),$"passage obstr {t.Item1} {x} {y}");rays+=2;
    }
    foreach(var x in new[]{-1f,1f}){var side=t.Item1+across*x*(t.Item3/2+.9f)+Vector3.up*1.7f-inward*3.5f;Need(Hit(side,inward,t.Item2+4.5f),"missing side wall");rays++;}
    Need(Hit(t.Item1+inward*4+Vector3.up*3.7f,Vector3.up,2),"ceiling missing");rays++;
  }
  Debug.Log($"HOUSE72_NATIVE_PASS rays={rays} id={h.Id} pos={root.position} near={lod.GetLODs()[0].renderers.Length} far={lod.GetLODs()[1].renderers.Length}");
  var dir=Environment.GetEnvironmentVariable("HOUSE72_OUT")??Path.GetTempPath();Directory.CreateDirectory(dir);
  var go=new GameObject("House72 camera");var cam=go.AddComponent<Camera>();cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.65f,.77f,.9f);cam.fieldOfView=55;cam.farClipPlane=850;cam.allowHDR=false;cam.allowMSAA=true;cam.aspect=1.5f;
  try {
   void Shot(string n,Vector3 eye,Vector3 aim,float fov=55){cam.fieldOfView=fov;cam.transform.position=eye;cam.transform.LookAt(aim);var rt=RenderTexture.GetTemporary(1620,1080,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.Default,2);var tx=new Texture2D(1620,1080,TextureFormat.RGB24,false);try{var req=new UniversalRenderPipeline.SingleCameraRequest{destination=rt};for(int i=0;i<2;i++)RenderPipeline.SubmitRenderRequest(cam,req);var prev=RenderTexture.active;RenderTexture.active=rt;tx.ReadPixels(new Rect(0,0,1620,1080),0,0);tx.Apply();File.WriteAllBytes(Path.Combine(dir,n+".png"),tx.EncodeToPNG());RenderTexture.active=prev;}finally{RenderTexture.ReleaseTemporary(rt);UnityEngine.Object.DestroyImmediate(tx);}}
   Shot("house72-before-view",new Vector3(1120,5,2200),new Vector3(1198,16,2183));
   Shot("house72-arcade",c1-inward*15+Vector3.up*4,c1+Vector3.up*3);
   Shot("house72-arcade-above",c1-inward*12+Vector3.up*9,c1+Vector3.up*2.5f);
   Shot("house72-clinic-above",c2-inward*12+Vector3.up*9,c2+Vector3.up*2.5f);
   Shot("house72-clinic",c2-inward*23+across*6+Vector3.up*4,c2+Vector3.up*8);
   Shot("house72-overview",pivot+new Vector3(-175,84,38),pivot+Vector3.up*15,65);
   Shot("house72-courtyard",pivot+new Vector3(70,23,-25),pivot+Vector3.up*16,65);
   Shot("house72-north",pivot+new Vector3(-35,14,145),pivot+new Vector3(28,16,83),60);
  }finally{UnityEngine.Object.DestroyImmediate(go);w.Clear();}
 }
}
#endif

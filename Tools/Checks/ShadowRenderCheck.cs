// Disposable-copy GPU check: copy into Assets/StreetKit/Editor and run Unity with
// -batchmode -executeMethod Panos.Editor.ShadowRenderCheck.Run (without -quit).
using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
using System;
namespace Panos.Editor {
 public static class ShadowRenderCheck {
  static StreetPreview preview;
  static int ticks;
  public static void Run() {
   var data=JsonUtility.FromJson<DistrictData>(Resources.Load<TextAsset>("District").text);
   preview=new StreetPreview();preview.Load(data);
   EditorApplication.update+=RenderLater;
  }
  static void RenderLater() {
   if(++ticks<12)return;
   EditorApplication.update-=RenderLater;
   try{Capture();preview.Dispose();EditorApplication.Exit(0);}
   catch(Exception e){Debug.LogException(e);preview.Dispose();EditorApplication.Exit(1);}
  }
  static void Capture() {
   var field=typeof(StreetPreview).GetField("surface",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
   var material=(Material)field.GetValue(preview);
   var floor=GameObject.CreatePrimitive(PrimitiveType.Plane);
   floor.transform.position=new Vector3(0,1000,0);floor.transform.localScale=new Vector3(30,1,30);
   floor.GetComponent<Renderer>().sharedMaterial=material;
   var cube=GameObject.CreatePrimitive(PrimitiveType.Cube);
   cube.transform.position=new Vector3(0,1010,0);cube.transform.localScale=Vector3.one*20;
   cube.GetComponent<Renderer>().sharedMaterial=material;
   var camera=new GameObject("Shadow test camera").AddComponent<Camera>();
   camera.transform.position=new Vector3(120,1160,-200);camera.transform.LookAt(new Vector3(0,1000,0));
   camera.nearClipPlane=.5f;camera.farClipPlane=1000;camera.fieldOfView=45;
   camera.clearFlags=CameraClearFlags.SolidColor;camera.backgroundColor=Color.black;
   var target=new RenderTexture(768,768,24,RenderTextureFormat.ARGB32);target.Create();camera.targetTexture=target;
   Light sun=null;foreach(var light in Resources.FindObjectsOfTypeAll<Light>())if(light.name=="Летнее солнце · предпросмотр")sun=light;
   if(!sun)throw new Exception("Sun missing");
   Texture2D Image(string name) {
    camera.Render();var before=RenderTexture.active;RenderTexture.active=target;
    var image=new Texture2D(768,768,TextureFormat.RGB24,false);image.ReadPixels(new Rect(0,0,768,768),0,0);image.Apply();
    RenderTexture.active=before;System.IO.File.WriteAllBytes(System.IO.Path.Combine(System.IO.Path.GetTempPath(),name+".png"),image.EncodeToPNG());return image;
   }
   var on=Image("evolution-shadow-on");sun.shadows=LightShadows.None;var off=Image("evolution-shadow-off");
   var a=on.GetPixels();var b=off.GetPixels();int changed=0;
   for(int i=0;i<a.Length;i++) if(b[i].grayscale-a[i].grayscale>.03f)changed++;
   Debug.Log("SHADOW RENDER PIXELS "+changed);
   if(changed<80)throw new Exception("No rendered shadows beyond 110 metres");
   UnityEngine.Object.DestroyImmediate(on);UnityEngine.Object.DestroyImmediate(off);
   camera.targetTexture=null;target.Release();UnityEngine.Object.DestroyImmediate(target);
   UnityEngine.Object.DestroyImmediate(camera.gameObject);UnityEngine.Object.DestroyImmediate(cube);UnityEngine.Object.DestroyImmediate(floor);
   Debug.Log("SHADOW RENDER CHECK COMPLETE");
  }
 }
}

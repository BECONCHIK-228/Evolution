using UnityEngine;
using UnityEditor;
using UnityEngine.Rendering;
public static class Portrait {
 public static void Run(){
 ResidentQA.Run();
 var guy=Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Residents/Resources/KEM-0001-Ilya.prefab"));
 var camera=new GameObject("Photo").AddComponent<Camera>();
 camera.clearFlags=CameraClearFlags.SolidColor;
 camera.backgroundColor=new Color(.27f,.3f,.33f);
 camera.nearClipPlane=.01f;
 camera.orthographic=true;
 var rt=RenderTexture.GetTemporary(760,760,24);
 camera.targetTexture=rt;
 RenderSettings.ambientMode=AmbientMode.Flat;
 RenderSettings.ambientLight=new Color(.55f,.52f,.51f);
 foreach (var dir in new[]{new Vector3(.6f,-.5f,-1),new Vector3(-1,-.4f,.65f)}){
 var light=new GameObject("Lamp").AddComponent<Light>();
 light.type=LightType.Directional;
 light.intensity=dir.z<0?1.55f:1.05f;
 light.transform.rotation=Quaternion.LookRotation(dir);
 }
 for(int i=-2;i<3;i++){
 guy.GetComponent<LODGroup>().ForceLOD(i==2?1:0);
 var at=i==0?new Vector3(0,1.67f,.12f):new Vector3(0,.91f,0);
 camera.transform.position=at+new Vector3(-.25f,.04f,1);
 camera.transform.LookAt(at);
 camera.orthographicSize=i==0?.21f:1;
 camera.Render(); if(i<0)continue;
 RenderTexture.active=rt;
 var tex=new Texture2D(760,760,TextureFormat.RGB24,false);
 tex.ReadPixels(new Rect(0,0,760,760),0,0);tex.Apply();
 System.IO.File.WriteAllBytes(Application.dataPath+"/../../Unity"+i+".png",tex.EncodeToPNG());
 Object.DestroyImmediate(tex);
 }
 camera.targetTexture=null;RenderTexture.active=null;RenderTexture.ReleaseTemporary(rt);
 }
}

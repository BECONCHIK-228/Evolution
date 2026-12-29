using UnityEngine;using UnityEditor;using UnityEditor.SceneManagement;using Panos.City;using System;using System.IO;
namespace Expansion14Review{public static class FriendshipParkNativeViews{
 public static void Run(){var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-captureFolder");if(arg<0)throw new Exception("-captureFolder missing");var folder=args[arg+1];Directory.CreateDirectory(folder);
 EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();if(!w)throw new Exception("Missing active map");w.ShowArea(new Vector3(850,0,1560),1);w.Rebuild(new Vector2Int(0,1));Physics.SyncTransforms();var cam=Camera.main;if(!cam)cam=UnityEngine.Object.FindFirstObjectByType<Camera>();var prev=cam.targetTexture;var orig=RenderTexture.active;var rt=new RenderTexture(1600,900,24,RenderTextureFormat.ARGB32){antiAliasing=1};rt.Create();
 try{cam.enabled=false;cam.targetTexture=rt;cam.aspect=16f/9;cam.nearClipPlane=.1f;cam.farClipPlane=1700;
 void Shot(string name,Vector3 eye,Vector3 look,float fov=60){cam.transform.SetPositionAndRotation(eye,Quaternion.LookRotation(look-eye,Vector3.up));cam.orthographic=false;cam.fieldOfView=fov;cam.Render();RenderTexture.active=rt;var tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(folder,name+".png"),tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);Debug.Log("FRIENDSHIP_NATIVE_FRAME "+name);}
 Shot("01-park-overview",new Vector3(808,75,1470),new Vector3(844,0,1583),60);
 Shot("02-church-south",new Vector3(826,3,1509),new Vector3(850.99f,5,1523.91f),65);
 Shot("03-church-north",new Vector3(877,5,1541),new Vector3(850.99f,6,1523.91f),65);
 Shot("04-park-main-avenue",new Vector3(800,2,1571),new Vector3(884,3,1571),60);
 Shot("05-park-north",new Vector3(882,2.4f,1635),new Vector3(842,2.2f,1590),62);
 Shot("06-park-from-raduga",new Vector3(790,12,1534),new Vector3(865,3,1574),58);
 // Exact viewpoints proposed from the reconstructed park's reference camera set.
 float VF(float horizontal)=>2*Mathf.Atan(Mathf.Tan(horizontal*.5f*Mathf.Deg2Rad)*9f/16f)*Mathf.Rad2Deg;
 Shot("07-reference-overview",new Vector3(724.692f,144,1608.982f),new Vector3(863.372f,3,1590.821f),VF(55.8f));
 Shot("08-reference-avenue",new Vector3(795.92f,2.2f,1613.052f),new Vector3(817.805f,1.55f,1611.621f),VF(60.3f));
 Shot("09-reference-church",new Vector3(813.902f,4,1525.379f),new Vector3(847.487f,7.8f,1526.792f),VF(57.2f));
 Shot("10-reference-memorial",new Vector3(814.817f,2,1575.504f),new Vector3(820.755f,1.02f,1574.106f),VF(46.4f));
 Shot("11-reference-playground",new Vector3(866.953f,4.7f,1627.416f),new Vector3(895.239f,1.3f,1631.644f),VF(60.3f));
 Shot("12-reference-construction",new Vector3(863.328f,11.8f,1647.457f),new Vector3(889.204f,7.4f,1586.162f),VF(46.4f));
 Shot("13-church-complete",new Vector3(806,5,1527),new Vector3(851,9,1524),50);
 Shot("14-church-gate-lattice",new Vector3(821.6158f,1.62f,1537.1339f),new Vector3(827.8514f,1.1f,1535.6569f),40);
 var chunk=w.LoadedChunk(new Vector2Int(0,1));var grove=chunk.transform.Find(CityChunk.FriendshipParkRootName).GetComponentsInChildren<LODGroup>(true);try{foreach(var g in grove)g.ForceLOD(0);Shot("15-mid-near-detail-control",new Vector3(799,3,1558),new Vector3(820,4,1585),59);foreach(var g in grove)g.ForceLOD(1);Shot("16-mid-far-detail-control",new Vector3(799,3,1558),new Vector3(820,4,1585),59);}finally{foreach(var g in grove)g.ForceLOD(-1);}
 Debug.Log("FRIENDSHIP_NATIVE_VIEWS_PASS");}finally{cam.targetTexture=prev;RenderTexture.active=orig;rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
 }
}}

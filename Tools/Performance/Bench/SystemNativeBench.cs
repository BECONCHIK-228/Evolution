using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Diagnostics;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Profiling;
using UnityEditor;
using UnityEditor.SceneManagement;
using Panos.City;
using U=UnityEngine.Object;using D=UnityEngine.Debug;using SW=System.Diagnostics.Stopwatch;

public static class SystemNativeBench {
 static CityWorld w;static Camera c;static RenderTexture rt;
 static StreamWriter rows,inv;static string dst;static FrameTiming[] timing=new FrameTiming[1];
 static readonly double tick=1000.0/SW.Frequency;static long T()=>SW.GetTimestamp();
 static long Alloc()=>GC.GetAllocatedBytesForCurrentThread();
 static string Arg(string k,string d=""){var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,k);return i>=0?a[i+1]:d;}
 static void CameraAt(Vector3 pos,Vector3 target){c.transform.SetPositionAndRotation(pos,Quaternion.LookRotation(target-pos,Vector3.up));}
 static void Sync(){var q=AsyncGPUReadback.Request(rt,0,0,1,0,1,0,1);q.WaitForCompletion();if(q.hasError)throw new Exception("1px GPU completion error");}
 static void Capture(string name){var t=RenderTexture.active;RenderTexture.active=rt;var tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(dst,name+".png"),tex.EncodeToPNG());U.DestroyImmediate(tex);RenderTexture.active=t;}
 static void Inventory(string name){var rr=w.LoadedChunks.SelectMany(x=>x.GetComponentsInChildren<MeshRenderer>()).Where(x=>x.enabled&&x.gameObject.activeInHierarchy).ToArray();long tri=0,vert=0,slots=0;foreach(var r in rr){var f=r.GetComponent<MeshFilter>();if(!f||!f.sharedMesh)continue;var m=f.sharedMesh;vert+=m.vertexCount;slots+=m.subMeshCount;for(int i=0;i<m.subMeshCount;i++)if(m.GetTopology(i)==MeshTopology.Triangles)tri+=(long)m.GetIndexCount(i)/3;}inv.WriteLine($"{name},{w.LoadedCount},{rr.Length},{tri},{vert},{slots},{w.LoadedChunks.Sum(x=>x.GetComponentsInChildren<Collider>().Length)},{Profiler.GetTotalAllocatedMemoryLong()},{Profiler.GetTotalReservedMemoryLong()},{System.Diagnostics.Process.GetCurrentProcess().WorkingSet64}");inv.Flush();}
 static void Frame(string stage,int i,Vector3 pos,Vector3 aim,int budget,bool save=false){
 CameraAt(pos,aim);int g0=GC.CollectionCount(0);long a=Alloc(),t0=T();w.ShowArea(pos,2,budget);long t1=T();c.Render();long t2=T();Sync();long t3=T();long al=Alloc()-a;uint n=FrameTimingManager.GetLatestTimings(1,timing);double gpu=n>0?timing[0].gpuFrameTime:0;
 var cell=w.CellAt(pos);rows.WriteLine($"{stage},{i},{(t3-t0)*tick:F4},{(t1-t0)*tick:F4},{(t2-t1)*tick:F4},{(t3-t2)*tick:F4},{al},{GC.CollectionCount(0)-g0},{w.LoadedCount},{cell.x},{cell.y},{(w.LoadingArea?1:0)},{UnityStats.drawCalls},{UnityStats.batches},{UnityStats.triangles},{gpu:F4}");if(save)Capture(stage+"-"+i);
 }
 public static void Run(){
 System.Threading.Thread.CurrentThread.CurrentCulture=System.Globalization.CultureInfo.InvariantCulture;dst=Arg("-sysOut");Directory.CreateDirectory(dst);
 EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");w=U.FindFirstObjectByType<CityWorld>();c=Camera.main;c.enabled=false;rt=new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32);rt.antiAliasing=1;rt.Create();c.targetTexture=rt;c.aspect=16f/9f;
 File.WriteAllText(Path.Combine(dst,"env.txt"),$"Unity={Application.unityVersion}\nMode=Editor EditMode manual Camera.Render; 1px synced GPU readback; whole sample not player FPS\nDevice={SystemInfo.deviceModel} CPU={SystemInfo.processorType} GPU={SystemInfo.graphicsDeviceName} {SystemInfo.graphicsDeviceType}\nframeTiming={FrameTimingManager.IsFeatureEnabled()}\nQuality={QualitySettings.names[QualitySettings.GetQualityLevel()]} VSYNC={QualitySettings.vSyncCount} fpsTarget={Application.targetFrameRate} pipeline={GraphicsSettings.currentRenderPipeline} CameraFOV={c.fieldOfView} clip={c.farClipPlane} target={rt.width}x{rt.height} viewportRTSamples={rt.antiAliasing}\n");
 rows=new StreamWriter(Path.Combine(dst,"frames.csv")); rows.WriteLine("stage,i,total_ms,stream_ms,render_submit_ms,readback_wait_ms,main_alloc_bytes,gc0,loaded,cx,cz,pending,editor_draw_calls,editor_batches,editor_triangles,gpu_ms_if_supported");inv=new StreamWriter(Path.Combine(dst,"inventory.csv"));inv.WriteLine("stage,tiles,enabled_renderers,loaded_mesh_triangles,loaded_mesh_vertices,submeshes,colliders,unity_allocated,unity_reserved,process_rss");
 Vector3 ra=new(680,28,1380),pk=new(840,24,1570);try{int len=int.Parse(Arg("-sysSamples","100"));for(int repeat=0;repeat<2;repeat++){
 w.Clear();long t=T();w.ShowArea(ra,2);File.AppendAllText(Path.Combine(dst,"loads.txt"),$"Raduga {repeat} 25-cell synchronous fill: {(T()-t)*tick:F3} ms tiles={w.LoadedCount}\n");
 foreach(string region in new[]{"raduga","park"}){var orig=region=="raduga"?ra:pk;var focus=region=="raduga"?new Vector3(639,6,1416):new Vector3(842,5,1591);for(int i=-18;i<len;i++){float u=Mathf.Max(0,i)/(float)(len-1),v=u*2*Mathf.PI;var pos=orig+new Vector3(Mathf.Cos(v)*14,Mathf.Sin(v)*3,Mathf.Sin(v)*22);Frame((i<0?"warm_":"")+region+"_"+repeat,i,pos,focus,2,i==len/2);}Inventory(region+"_"+repeat);}
 var way=new[]{new Vector3(840,32,1570),new Vector3(1110,35,1620),new Vector3(1140,38,2150),new Vector3(2110,38,2135),new Vector3(2015,38,2130),new Vector3(2100,38,2140),new Vector3(1100,32,2025),new Vector3(835,28,1570)};
 for(int j=0;j<way.Length-1;j++)for(int k=0;k<12;k++){float u=(k+1)/12f;var pos=Vector3.Lerp(way[j],way[j+1],u);Frame("stream_"+repeat,j*12+k,pos,pos+new Vector3(-7,-12,28),2,false);}rows.Flush();Inventory("stream_"+repeat);}
 D.Log("SYSTEM_NATIVE_BASE_PASS "+dst);}finally{rows.Close();inv.Close();c.targetTexture=null;rt.Release();U.DestroyImmediate(rt);}
 }
}

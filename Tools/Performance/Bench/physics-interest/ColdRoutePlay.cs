using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using Unity.Profiling;
using UnityEngine.Profiling;
using Panos.City;
using U=UnityEngine.Object;
using D=UnityEngine.Debug;
[InitializeOnLoad]public static class ColdRoutePlay
{
    const string Key="Evolution.ColdRoutePlay.Active";
    static CityWorld w; static Camera c; static TramJourney j; static RenderTexture rt;
    static StreamWriter csv; static bool active; static string dst;
    static int idx,previous=-1,phaseIdx,rendered,lastRender,nearMissingMax,groundMissing;
    static Vector2Int? prevCell; static long lastTick; static float distance;
    static ProfilerRecorder main,gpu,gc,tri,draw,batch;
    static FrameTiming[] timing=new FrameTiming[1];
    static readonly HashSet<Vector2Int> cells=new();
    static int startEdge;
    static Vector3[] horizonPositions={
        new(-1873.131f,25,-1953.758f), // Kuznetsky deck, both sides
        new(-1873.131f,25,-1953.758f),
        new(-1900,75,-2100),new(-1900,75,-2100),
        new(840,32,1570),new(680,28,1380),
        new(-3200,48,-2400),new(-3200,48,-2400),
        new(1550f,20,-2557f),new(1550f,20,-2557f), // Kuzbass bridge from exact route QA probes
        new(1550f,105,-2557f),new(1550f,105,-2557f)
    };
    static Vector3[] horizonAims={
        new(-2500,12,-2200),new(-1130,15,-1740),new(-1550,0,-1600),new(-2500,0,-2400),
        new(842,5,1591),new(639,6,1416),new(-2600,10,-2100),new(-3900,10,-2700),
        new(2100,10,-2450),new(800,10,-2670),new(2100,0,-2200),new(850,0,-2800)
    };
    static ColdRoutePlay()
    {
        EditorApplication.playModeStateChanged+=s=>{if(s==PlayModeStateChange.EnteredPlayMode&&SessionState.GetBool(Key,false)){EditorApplication.update-=Step;EditorApplication.update+=Step;}};
        if(SessionState.GetBool(Key,false))EditorApplication.update+=Step;
    }
    static string Arg(string k){var a=Environment.GetCommandLineArgs();return a[Array.IndexOf(a,k)+1];}
    static void Check(bool v,string m){if(!v)throw new InvalidOperationException(m);}
    static TramJourney Journey()
    {
        var n=Resources.Load<TramNetwork>(TramNetwork.Resource);Check(!!n,"route network");
        var target=new Vector3(-1303,0,-1064);
        startEdge=Enumerable.Range(3,1240).Where(i=>i<n.edges.Count&&n.edges[i].route==10).OrderBy(i=>(n.nodes[n.edges[i].a].point-target).sqrMagnitude).First();
        return new TramJourney(n,startEdge);
    }
    static Vector3 Point(TramJourney a)
    {var n=a.Behind(0);var q=a.Behind(7);var f=(n-q).normalized;return n+Vector3.up*12f-f*12f;}
    static void Aim(Vector3 p,Vector3 look){c.transform.SetPositionAndRotation(p,Quaternion.LookRotation(look-p,Vector3.up));}
    public static void Run()
    {
        Check(Application.isBatchMode,"Scratch batch only");EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");
        // Preposition the real scene camera before initial World.Start without saving scene.
        c=Camera.main;j=Journey();Aim(Point(j),j.Behind(0)+Vector3.up*2);
        SessionState.SetString(Key+".start",System.Diagnostics.Stopwatch.GetTimestamp().ToString(CultureInfo.InvariantCulture));SessionState.SetBool(Key,true);EditorApplication.update-=Step;EditorApplication.update+=Step;EditorApplication.EnterPlaymode();
    }
    static long Read(ProfilerRecorder r)=>r.Valid&&r.Count>0?r.LastValue:-1;
    static ProfilerRecorder Rec(ProfilerCategory c,string n){try{return ProfilerRecorder.StartNew(c,n,2);}catch{return new ProfilerRecorder();}}
    static void EndCam(ScriptableRenderContext ctx,Camera cam){if(cam==c)rendered++;}
    static void Start()
    {
        System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;
        w=U.FindFirstObjectByType<CityWorld>();c=Camera.main;Check(w&&c,"missing world/camera");Check(w.AvailableCount==924,"map binary tile count");
        // Synthetic camera poses, but retain the real free-flight controller so the runtime collision-interest policy sees its legitimate local source. No keyboard input in batch.
        Cursor.lockState=CursorLockMode.None;var f=c.GetComponent<CityFlight>();if(f)f.enabled=true;var walker=U.FindFirstObjectByType<CityThirdPerson>();if(walker)walker.enabled=false;
        var tram=U.FindFirstObjectByType<TramDriver>();if(tram)tram.enabled=false;
        j=Journey();Aim(Point(j),j.Behind(0)+Vector3.up*2);rt=new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32);rt.antiAliasing=1;rt.Create();c.targetTexture=rt;c.aspect=16/9f;RenderPipelineManager.endCameraRendering+=EndCam;
        dst=Arg("-sysOut");Directory.CreateDirectory(dst);
        csv=new StreamWriter(Path.Combine(dst,"cold-play.csv"));csv.WriteLine("phase,idx,distance,x,y,z,cx,cz,wall_ms,delta_ms,main_ns,gpu_ns,gcBytes,triangles,draw,batches,loaded,pending,warm,warm_estimated,missing,near_missing,ground,actual_render_count,unity_allocated,unity_reserved,rss");
        main=Rec(ProfilerCategory.Internal,"Main Thread");gpu=Rec(ProfilerCategory.Internal,"GPU Frame Time");gc=Rec(ProfilerCategory.Memory,"GC Allocated In Frame");tri=Rec(ProfilerCategory.Render,"Triangles Count");draw=Rec(ProfilerCategory.Render,"Draw Calls Count");batch=Rec(ProfilerCategory.Render,"Batches Count");
        File.WriteAllText(Path.Combine(dst,"env.txt"),$"native PlayMode at fixed camera poses; actual Camera and CityWorld.LateUpdate run each frame; route synthetic step 22.222m/s*0.1s, not wall-clock actual travel speed. Unity {Application.unityVersion}, {SystemInfo.deviceModel}, {SystemInfo.graphicsDeviceType}, {rt.width}x{rt.height}, quality {QualitySettings.names[QualitySettings.GetQualityLevel()]}, vSync={QualitySettings.vSyncCount}, target={Application.targetFrameRate}, far={c.farClipPlane}, startEdge={startEdge}\nProbe attaches at frameCount={Time.frameCount}; startup domain reload not a per-frame duration.");
        active=true;lastTick=System.Diagnostics.Stopwatch.GetTimestamp();
    }
    static (int missing,int near) Coverage(Vector3 p)
    {
        cells.Clear();foreach(var cc in w.LoadedChunks){if(cc&&cc.gameObject.activeInHierarchy)cells.Add(cc.Cell);}
        var cell=w.CellAt(p);int miss=0,near=0;
        for(int z=-2;z<=2;z++)for(int x=-2;x<=2;x++)
        {var v=cell+new Vector2Int(x,z);if(!w.HasCell(v)||cells.Contains(v))continue;miss++;float minX=v.x*1024,minZ=v.y*1024;float dx=Mathf.Max(0,Mathf.Max(minX-p.x,p.x-minX-1024)),dz=Mathf.Max(0,Mathf.Max(minZ-p.z,p.z-minZ-1024));if(dx*dx+dz*dz<=24*24)near++;}
        return(miss,near);
    }
    static void Capture(string name)
    {
        var prev=RenderTexture.active;RenderTexture.active=rt;var tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(dst,name+".png"),tex.EncodeToPNG());U.DestroyImmediate(tex);RenderTexture.active=prev;
    }
    static readonly HashSet<int> CaptureFrames=new(){0,23,24,25,27,31,39,47,55,439,440,441,443,447,455,463,471,739,740,741,743,747,755,763,771,927,928,929,931,935,943,951,959,1370,1371,1372,1374,1378,1386,1394,1402};
    static bool CaptureIndex(int i)=>CaptureFrames.Contains(i);
    static int mode,settled,viewIdx;
    static void Step()
    {
        if(!SessionState.GetBool(Key,false)||!EditorApplication.isPlaying)return;
        try{
            if(!active){Start();return;}
            if(Time.frameCount==previous)return;previous=Time.frameCount;
            long time=System.Diagnostics.Stopwatch.GetTimestamp();double ms=(time-lastTick)*1000.0/System.Diagnostics.Stopwatch.Frequency;lastTick=time;
            var p=c.transform.position;var cell=w.CellAt(p);var q=Coverage(p);bool boundary=cell!=prevCell;int hit=-1;var phase=mode==0?"startup":mode==1?"route80":mode==2?"settle":"horizon";
            if(mode==1&&(boundary||idx%64==0))
            {
                Physics.SyncTransforms();hit=Physics.Raycast(new Vector3(p.x,500,p.z),Vector3.down,out var h,1200)&&h.collider.GetComponentInParent<CityChunk>()?1:0;
                if(hit==0&&w.HasCell(cell))groundMissing++;
            }
            if(mode==1)nearMissingMax=Math.Max(q.near,nearMissingMax);
            if(mode==1&&Environment.GetCommandLineArgs().Contains("-coldVisual")&&CaptureIndex(idx))Capture("route-transient-"+idx.ToString("D4"));
            uint n=FrameTimingManager.GetLatestTimings(1,timing);
            var sampleMemory=idx%16==0||boundary||mode!=1;
            var wa=sampleMemory?Profiler.GetTotalAllocatedMemoryLong():-1;var wr=sampleMemory?Profiler.GetTotalReservedMemoryLong():-1;long rss=-1;if(sampleMemory){using var proc=System.Diagnostics.Process.GetCurrentProcess();rss=proc.WorkingSet64;}
            csv.WriteLine($"{phase},{idx},{distance:F3},{p.x:F3},{p.y:F3},{p.z:F3},{cell.x},{cell.y},{ms:F4},{Time.unscaledDeltaTime*1000:F4},{Read(main)},{Read(gpu)},{Read(gc)},{Read(tri)},{Read(draw)},{Read(batch)},{w.LoadedCount},{(w.LoadingArea?1:0)},{w.WarmCount},{w.WarmEstimatedBytes},{q.missing},{q.near},{hit},{rendered-lastRender},{wa},{wr},{rss}");lastRender=rendered;prevCell=cell;FrameTimingManager.CaptureFrameTimings();if(idx%64==0)csv.Flush();idx++;
            if(mode==0)
            {
                if(!w.LoadingArea&&q.missing==0)settled++;else settled=0;
                if(settled>=16){mode=1;settled=0;distance=0;idx=0;prevCell=null;}
                else Check(idx<1200,"initial map never settled");
            }else if(mode==1)
            {
                var move=Mathf.Min(80f/3.6f*.1f,3600f-distance);if(move<=.0001f){mode=2;settled=0;return;}
                j.Advance(move);Check(j.LastMove>.00001f,"route stop");distance+=j.LastMove;Aim(Point(j),j.Behind(0)+Vector3.up*2);if(distance>=3599.999f){mode=2;settled=0;}
            }else if(mode==2)
            {
                if(!w.LoadingArea&&q.missing==0)settled++;else settled=0;
                if(settled>=18){Capture("route-settled");mode=3;viewIdx=0;settled=0;Aim(horizonPositions[viewIdx],horizonAims[viewIdx]);}
            }else{
                if(!w.LoadingArea&&q.missing==0)settled++;else settled=0;
                if(settled>=20)
                {
                    Capture("horizon-"+viewIdx);viewIdx++;settled=0;
                    if(viewIdx==horizonPositions.Length)
                    {
                        csv.Close();csv=null;FrameTimingManager.CaptureFrameTimings();
                        File.AppendAllText(Path.Combine(dst,"env.txt"),$"\nrouteLength={distance:F3}; renders={rendered}; maxNearMissing={nearMissingMax}; groundMisses={groundMissing}\n");
                        Check(distance>=3599&&groundMissing==0&&nearMissingMax==0&&rendered>=1500,"route or near collision failed");
                        SessionState.EraseBool(Key);EditorApplication.update-=Step;D.Log("COLD_ROUTE_PLAY_PASS");EditorApplication.Exit(0);return;
                    }
                    Aim(horizonPositions[viewIdx],horizonAims[viewIdx]);
                }
            }
        }catch(Exception e){D.LogException(e);csv?.Close();SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(8);}
    }
}

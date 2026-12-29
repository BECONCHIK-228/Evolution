using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine.Rendering;
using Unity.Profiling;
using Panos.City;
using U=UnityEngine.Object;using D=UnityEngine.Debug;using SW=System.Diagnostics.Stopwatch;

[InitializeOnLoad]public static class PhysicsInterestRideQA
{
    const string Key="Evolution.InterestRide.Active";
    static CityWorld w;static TramDriver driver;static Camera c;static RenderTexture rt;
    static StreamWriter csv;static int previous=-1,modeIndex,phaseStep,renderCount,lastRender,rayMisses;static bool active;static string dst;static long tick;
    static ProfilerRecorder main,gc;
    static readonly TramDriver.SpeedMode[] modes={TramDriver.SpeedMode.Normal80,TramDriver.SpeedMode.Test300,TramDriver.SpeedMode.Test1000};
    static readonly Vector3 rideStart=new(-1303,0,-1064);
    static Vector3 bodyPrev;static float dist;
    static PhysicsInterestRideQA()
    {
        EditorApplication.playModeStateChanged+=s=>{if(s==PlayModeStateChange.EnteredPlayMode&&SessionState.GetBool(Key,false)){EditorApplication.update-=Step;EditorApplication.update+=Step;}};
        if(SessionState.GetBool(Key,false))EditorApplication.update+=Step;
    }
    static void Check(bool x,string m){if(!x)throw new Exception(m);}
    static string Arg(string k){var a=Environment.GetCommandLineArgs();return a[Array.IndexOf(a,k)+1];}
    public static void Run(){Check(Application.isBatchMode,"Scratch batch only");EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");Camera.main.transform.position=rideStart+new Vector3(0,20,-7);SessionState.SetBool(Key,true);EditorApplication.update-=Step;EditorApplication.update+=Step;EditorApplication.EnterPlaymode();}
    static long Read(ProfilerRecorder r)=>r.Valid&&r.Count>0?r.LastValue:-1;
    static ProfilerRecorder Rec(ProfilerCategory c,string n){try{return ProfilerRecorder.StartNew(c,n,2);}catch{return new ProfilerRecorder();}}
    static void EndCam(ScriptableRenderContext ctx,Camera cc){if(cc==c)renderCount++;}
    static void Start()
    {
        System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;w=U.FindFirstObjectByType<CityWorld>();driver=U.FindFirstObjectByType<TramDriver>();c=Camera.main;if(!w||!driver||!c)return;
        var flight=c.GetComponent<CityFlight>();if(flight)flight.enabled=false;var walker=U.FindFirstObjectByType<CityThirdPerson>();if(walker)walker.enabled=false;driver.enabled=false;
        rt=new RenderTexture(1280,720,24,RenderTextureFormat.ARGB32);rt.antiAliasing=1;rt.Create();c.targetTexture=rt;c.aspect=16/9f;RenderPipelineManager.endCameraRendering+=EndCam;
        dst=Arg("-sysOut");Directory.CreateDirectory(dst);csv=new StreamWriter(Path.Combine(dst,"ride.csv"));csv.WriteLine("mode,phase,frame,bodyx,bodyy,bodyz,camx,camy,camz,dist,speed,main_ns,wall_ms,gcBytes,loaded,missingGround,nearColliderEnabled,nearColliderDisabled,nearTerrainAlways,nearTriggerDisabled,raySignature");
        main=Rec(ProfilerCategory.Internal,"Main Thread");gc=Rec(ProfilerCategory.Memory,"GC Allocated In Frame");
        modeIndex=-1;driver.Leave();c.transform.position=rideStart+new Vector3(0,20,-7);phaseStep=0;tick=SW.GetTimestamp();active=true;
    }
    static void BeginMode()
    {
        if(driver.Journey!=null)driver.Leave();
        Check(driver.BoardNearest(rideStart,0),"actual Route10 BoardNearest failed");driver.SetSpeedMode(modes[modeIndex]);driver.Journey.speed=driver.CurrentMaxSpeed;driver.SetCabin(true);
        dist=0;bodyPrev=driver.Journey.Behind(TramJourney.Length*.5f);phaseStep=0;
    }
    // Read only: nearby enabled bits and actual physics hits are verified after actual frame streaming.
    static string Audit(Vector3 p,out int miss,out int en,out int off,out int terrain,out int trig)
    {
        miss=en=off=terrain=trig=0;
        var cell=w.CellAt(p);if(!w.HasCell(cell))return "no-cell";
        foreach(var col in w.LoadedChunks.SelectMany(cc=>cc.GetComponentsInChildren<Collider>(true)))
        {
            if(!col||!col.gameObject.activeInHierarchy)continue;
            // Do not infer bounds of disabled colliders here. Their own transform position is only
            // an observable review statistic, not the membership predicate used by the policy.
            var flat=col.transform.position-p;flat.y=0;if(flat.sqrMagnitude>80*80)continue;
            if(col.enabled)en++;else off++;
            if(col.name=="Рельеф"&&col.enabled)terrain++;
            if(col.isTrigger&&!col.enabled)trig++;
        }
        Physics.SyncTransforms();var result=new List<string>();
        for(int i=0;i<5;i++)
        {
            var q=p+(i==0?Vector3.zero:i==1?Vector3.right*3:i==2?Vector3.left*3:i==3?Vector3.forward*3:Vector3.back*3);
            var hits=Physics.RaycastAll(new Vector3(q.x,500,q.z),Vector3.down,1200,~0,QueryTriggerInteraction.Ignore);
            var h=hits.Where(x=>x.collider.GetComponentInParent<CityChunk>()).OrderBy(x=>x.distance).ThenBy(x=>x.collider.name,StringComparer.Ordinal).FirstOrDefault();
            if(!h.collider){miss++;result.Add("miss");continue;}var cc=h.collider.GetComponentInParent<CityChunk>();result.Add($"{cc.Cell.x}:{cc.Cell.y}:{h.collider.name}:{h.point.y:F4}");
        }
        return string.Join("|",result).Replace(",",";");
    }
    static void Capture(string name)
    {var prev=RenderTexture.active;RenderTexture.active=rt;var tex=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);tex.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);tex.Apply();File.WriteAllBytes(Path.Combine(dst,name+".png"),tex.EncodeToPNG());U.DestroyImmediate(tex);RenderTexture.active=prev;}
    static void Step()
    {
        if(!SessionState.GetBool(Key,false)||!EditorApplication.isPlaying)return;
        try{
            if(!active){Start();return;}
            if(Time.frameCount==previous)return;previous=Time.frameCount;
            long time=SW.GetTimestamp();double ms=(time-tick)*1000.0/SW.Frequency;tick=time;
            if(modeIndex<0){if(!w.LoadingArea&&w.LoadedCount==25&&renderCount>=24){modeIndex=0;BeginMode();}return;}
            var j=driver.Journey;Check(j!=null,"tram lost");var p=j.Behind(TramJourney.Length*.5f);
            string phase=phaseStep<20?"settle":"ride";
            int miss=0,en=-1,off=-1,terrain=-1,trig=-1;string sig="unsampled";
            // Mark probe frames; this test targets physical correctness, not ordinary frame times.
            bool probe=phase=="ride"&&(phaseStep%8==0||phaseStep==255);
            if(probe){sig=Audit(p,out miss,out en,out off,out terrain,out trig);rayMisses+=miss;Check(trig==0,"near disabled trigger");}
            var cp=c.transform.position;
            csv.WriteLine($"{modes[modeIndex]},{phase},{phaseStep},{p.x:F3},{p.y:F3},{p.z:F3},{cp.x:F3},{cp.y:F3},{cp.z:F3},{dist:F3},{j.speed:F3},{Read(main)},{ms:F4},{Read(gc)},{w.LoadedCount},{miss},{en},{off},{terrain},{trig},{sig}");
            if(phaseStep%16==0)csv.Flush();
            if(phaseStep==255)
            {
                Capture("ride-"+modes[modeIndex]);Check(dist>100,"insufficient actual motion");D.Log($"INTEREST_RIDE_MODE {modes[modeIndex]} dist={dist:F2} speed={j.speed:F3}");
                driver.SetSpeedMode(TramDriver.SpeedMode.Normal80);Check(j.speed<=TramDriver.NormalMaxSpeed+.001f,"normal cap");
                modeIndex++;if(modeIndex==modes.Length){csv.Close();csv=null;driver.Leave();File.WriteAllText(Path.Combine(dst,"env.txt"),$"native Unity {Application.unityVersion} Mac Metal 1280x720; actual TramDriver.StepControls with fixed .1/.5s step; 3 modes, captions are nominal limits not measured wall-clock speed; ray misses={rayMisses}; camera renders={renderCount}");
                    SessionState.EraseBool(Key);EditorApplication.update-=Step;D.Log("PHYSICS_INTEREST_RIDE_PASS");EditorApplication.Exit(0);return;}
                BeginMode();return;
            }
            if(phaseStep>=20)
            {
                // In debug modes intentionally exercise the largest permitted actual StepControls interval.
                float dt=modeIndex==0?.1f:.5f;driver.StepControls(dt,true,false,false);
                var q=j.Behind(TramJourney.Length*.5f);dist+=Vector3.Distance(q,bodyPrev);bodyPrev=q;
                if((phaseStep%32)<16)driver.SetCabin(true);else{driver.SetCabin(false);driver.SetThirdPersonOrbit(phaseStep%64<32?-90:90,18,44);}
            }
            phaseStep++;
        }catch(Exception e){D.LogException(e);csv?.Close();SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(8);}
    }
}

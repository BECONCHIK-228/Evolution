using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;
using UnityEditor.SceneManagement;
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Globalization;
using Panos.City;
using U=UnityEngine.Object;using D=UnityEngine.Debug;
[InitializeOnLoad] public static class PhysicsInterestNativeQA {
    const string Key="Evolution.PhysicsInterestNativeQA";
    static CityWorld w; static Camera c; static RenderTexture rt;
    static StreamWriter probes,scenarios;
    static string dst;
    static bool running;
    static readonly MethodInfo register=typeof(CityWorld).GetMethod("RegisterPhysicsInterest",new[]{typeof(Vector3),typeof(float),typeof(float),typeof(float),typeof(bool)});
    static readonly MethodInfo prep=typeof(CityWorld).GetMethod("PreparePhysicsInterest",new[]{typeof(int),typeof(Vector3),typeof(float)});
    static readonly MethodInfo unregister=typeof(CityWorld).GetMethod("UnregisterPhysicsInterest",new[]{typeof(int)});
    static readonly MethodInfo refresh=typeof(CityWorld).GetMethod("RefreshPhysicsInterest",Type.EmptyTypes);
    static readonly PropertyInfo registered=typeof(CityChunk).GetProperty("RegisteredStaticColliderCount",BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);
    static readonly PropertyInfo disabled=typeof(CityChunk).GetProperty("PolicyDisabledStaticColliderCount",BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic);
    static bool Candidate=>register!=null&&prep!=null&&unregister!=null&&refresh!=null;
    static int baseHandle;
    static readonly Vector3 park=new(826,2,1592), raduga=new(658,2,1365), northeast=new(1576,2,1937);
    static readonly Vector3 kn=new(-1732.8f,2,-1677.8f),km=new(-1873.131f,2,-1953.758f),ks=new(-2022.8f,2,-2253.1f);
    static readonly Vector3 bn=new(1440.1f,2,-2259.6f),bm=new(1550.5f,2,-2555.2f),bs=new(1662.4f,2,-2855.3f);
    static readonly (float u,float v,float h)[] ParkSamples={(-10,119.25f,.094f),(-.8f,135,.094f),(-14,159.8f,.094f),(-17,198.2f,.094f),(15,223.4f,.094f),(50,202.71f,.094f),(94,206,.094f),(17.2f,111,.075f),(21.5f,89.0f,.075f),(25f,89.43f,.085f),(29.7f,89.43f,.085f),(30.475f,89.43f,.245f),(31.405f,89.43f,.725f),(32.85f,89.43f,1.045f),(33.655f,89.43f,1.205f),(34.585f,89.43f,1.685f),(35.69f,89.43f,2.165f)};
    static PhysicsInterestNativeQA(){EditorApplication.playModeStateChanged+=s=>{if(s==PlayModeStateChange.EnteredPlayMode&&SessionState.GetBool(Key,false)){EditorApplication.update-=Step;EditorApplication.update+=Step;}};if(SessionState.GetBool(Key,false))EditorApplication.update+=Step;}
    static void Check(bool v,string m){if(!v)throw new InvalidOperationException(m);}
    static string Arg(string label){var args=Environment.GetCommandLineArgs();return args[Array.IndexOf(args,label)+1];}
    public static void Run(){Check(Application.isBatchMode,"scratch batch only");EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");var cam=Camera.main;cam.transform.position=park;SessionState.SetBool(Key,true);EditorApplication.update-=Step;EditorApplication.update+=Step;EditorApplication.EnterPlaymode();}
    static int Add(Vector3 p,bool primary=false,float maxSpeed=30f){int h=Candidate?(int)register.Invoke(w,new object[]{p,128f,maxSpeed,0f,primary}):++baseHandle;Check(h!=0,"invalid interest handle");return h;}
    static bool Prepare(int h,Vector3 p,float speed=-1f){if(Candidate)return (bool)prep.Invoke(w,new object[]{h,p,speed});return w.LoadedChunk(w.CellAt(p))!=null;}
    static void Drop(int h){if(Candidate)unregister.Invoke(w,new object[]{h});}
    static void Refresh(){if(Candidate)refresh.Invoke(w,null);Physics.SyncTransforms();}
    static void Area(Vector3 p){w.Clear();c.transform.position=p;w.ShowArea(p,2);Refresh();Check(w.LoadedCount==25,"loaded map square missing");}
    static int Disabled()=>w.LoadedChunks.Sum(x=>disabled!=null?(int)disabled.GetValue(x):0);
    static int Registered()=>w.LoadedChunks.Sum(x=>registered!=null?(int)registered.GetValue(x):0);
    static int ActiveColliders()=>w.LoadedChunks.Sum(x=>x.GetComponentsInChildren<Collider>(true).Count(q=>q.enabled&&q.gameObject.activeInHierarchy));
    static string F(float x)=>x.ToString("F4",CultureInfo.InvariantCulture);
    static string ColliderPath(Collider q){if(!q)return "null";var path=q.name;for(var t=q.transform.parent;t;t=t.parent){path=t.name+"/"+path;if(t.GetComponent<CityChunk>())break;}return path.Replace(',', ';');}
    static string Hit(RaycastHit h)=>$"{ColliderPath(h.collider)}|{h.collider.GetType().Name}|{(h.collider.sharedMaterial?h.collider.sharedMaterial.name:"")}|{F(h.distance)}|{F(h.point.x)}:{F(h.point.y)}:{F(h.point.z)}|{F(h.normal.x)}:{F(h.normal.y)}:{F(h.normal.z)}";
    static void Record(string label,RaycastHit[] hits){probes.WriteLine($"{label},{hits.Length},{string.Join("~",hits.Select(Hit).OrderBy(x=>x,StringComparer.Ordinal))}");}
    static void Stage(string label){scenarios.WriteLine($"{label},{w.LoadedCount},{Registered()},{Disabled()},{ActiveColliders()}");scenarios.Flush();}
    static void VerifyUnion(string label,params Vector3[] source){
      if(!Candidate)return;
      var field=typeof(CityChunk).GetField("staticCollisionCohorts",BindingFlags.Instance|BindingFlags.NonPublic);Check(field!=null,"registry cohorts unavailable");
      var ids=new HashSet<int>();int near=0,all=0,off=0;
      foreach(var chunk in w.LoadedChunks){var cohorts=field.GetValue(chunk) as System.Collections.IDictionary;Check(cohorts!=null,"registry type mismatch");foreach(var g in cohorts.Values){var entries=g.GetType().GetField("entries",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).GetValue(g) as System.Collections.IEnumerable;foreach(var e in entries){
         var ty=e.GetType();var collider=(Collider)ty.GetField("collider",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).GetValue(e);var bounds=(Bounds)ty.GetField("bounds",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).GetValue(e);Check(collider&&ids.Add(collider.GetInstanceID()),"missing/duplicate registry collider");all++;if(!collider.enabled)off++;
         var mn=bounds.min;var mx=bounds.max;bool need=false;
         foreach(var q in source){double dx=Math.Max(0,Math.Max(mn.x-q.x,q.x-mx.x)),dz=Math.Max(0,Math.Max(mn.z-q.z,q.z-mx.z));if(dx*dx+dz*dz<=128*128){need=true;break;}}
         if(need){near++;Check(collider.enabled&&collider.gameObject.activeInHierarchy,"needed collider disabled across union "+label+" "+ColliderPath(collider));}
      }}}
      Check(all==Registered()&&off==Disabled(),"registry count mismatch "+label);D.Log($"INTEREST_UNION_REFERENCE_PASS {label} registered={all} requiredMin128={near} disabled={off}");
    }
    static void ProbeGrid(string label,Vector3 p){for(int z=-2;z<=2;z++)for(int x=-2;x<=2;x++){
       var a=new Vector3(p.x+x*12,60,p.z+z*12);var hits=Physics.RaycastAll(a,Vector3.down,120,~0,QueryTriggerInteraction.Ignore);Check(hits.Length>0,"ground grid hole "+label+" "+a);Record(label+"-grid-"+x+":"+z,hits);
      }
      for(int yaw=0;yaw<360;yaw+=45){var direction=Quaternion.Euler(0,yaw,0)*Vector3.forward;var a=p+Vector3.up*.35f;var b=a+Vector3.up*.85f;Record(label+"-sweep-"+yaw,Physics.CapsuleCastAll(a,b,.25f,direction,18,~0,QueryTriggerInteraction.Ignore));}
    }
    static void Ground(string label,Vector3 p,float expected){var a=new Vector3(p.x,500,p.z);var hit=Physics.Raycast(a,Vector3.down,out var h,1200,~0,QueryTriggerInteraction.Ignore);Check(hit&&h.collider.GetComponentInParent<CityChunk>()&&Mathf.Abs(h.point.y-expected)<.09f,"deck mismatch "+label+" "+h.point.y);Record(label,Physics.RaycastAll(a,Vector3.down,1200,~0,QueryTriggerInteraction.Ignore));}
    static Vector3 ParkPos(float u,float v,float y){const float cc=.8832025363f,ss=.4689917696f;return new Vector3(765.5341f+cc*u+ss*v,y,1468.4088f-ss*u+cc*v);}
    static void ParkSteps(string label){int i=0;foreach(var s in ParkSamples){var p=ParkPos(s.u,s.v,s.h+.82f);Check(Physics.Raycast(p,Vector3.down,out var h,1.3f)&&Mathf.Abs(h.point.y-s.h)<.09f,"park step "+i+" mismatch");Record(label+"-step-"+i++,Physics.RaycastAll(p,Vector3.down,1.3f));}}
    static void Snap(string file,Vector3 p,int yaw){c.transform.SetPositionAndRotation(p,Quaternion.Euler(p.y>100?8f:0f,yaw,0));c.Render();var q=AsyncGPUReadback.Request(rt,0,0,1,0,1,0,1);q.WaitForCompletion();Check(!q.hasError,"GPU readback");var prev=RenderTexture.active;RenderTexture.active=rt;var t=new Texture2D(rt.width,rt.height,TextureFormat.RGB24,false);t.ReadPixels(new Rect(0,0,rt.width,rt.height),0,0);t.Apply();File.WriteAllBytes(Path.Combine(dst,file+".png"),t.EncodeToPNG());U.DestroyImmediate(t);RenderTexture.active=prev;}
    static void Panorama(string label,Vector3 p){foreach(float height in new[]{2f,160f})for(int yaw=0;yaw<360;yaw+=45){var a=p;a.y=height;Snap(label+"-h"+height.ToString("000")+"-yaw"+yaw.ToString("000"),a,yaw);}}
    static void ParkTest(){Area(park);Stage("park-full");int before=ActiveColliders();var a=Add(park,true);var b=Add(raduga);var d=Add(northeast);Refresh();Check(Prepare(a,park)&&Prepare(b,raduga)&&Prepare(d,northeast),"three near sources not ready");Refresh();Stage("park-three");VerifyUnion("park-three",park,raduga,northeast);if(Candidate)Check(Registered()>0&&Disabled()>0,"candidate policy not applied");ProbeGrid("park-three",park);ProbeGrid("raduga-three",raduga);ProbeGrid("northeast-three",northeast);ParkSteps("park-three");Panorama("park-three",park);Drop(b);Refresh();Check(Prepare(a,park)&&Prepare(d,northeast),"release one damaged union");Stage("park-two");VerifyUnion("park-two",park,northeast);ProbeGrid("park-two",park);ProbeGrid("northeast-two",northeast);ParkSteps("park-two");Drop(a);Drop(d);Refresh();Stage("park-release");if(Candidate){Check(Disabled()==0,"release all no-source fallback left disabled");Check(ActiveColliders()==before,"release all altered initial flags");}}
    static void BridgeTest(){Area(new Vector3(0,2,-1200));Stage("bridges-full");var a=Add(km,true,277.7778f);var b=Add(bm);var d=Add(new Vector3(512,2,-1023));Refresh();Check(Prepare(a,km,277.7778f)&&Prepare(b,bm)&&Prepare(d,new Vector3(512,2,-1023)),"bridge sources not ready");Refresh();Stage("bridges-three");VerifyUnion("bridges-three",km,bm,new Vector3(512,2,-1023));Ground("kn",kn,.092f);Ground("km",km,.092f);Ground("ks",ks,.092f);Ground("bn",bn,.035f);Ground("bm",bm,.035f);Ground("bs",bs,.035f);ProbeGrid("kuznetsky",km);ProbeGrid("kuzbassky",bm);Panorama("kuznetsky-three",km);Panorama("kuzbassky-three",bm);
      // Near controlled rail sample at 1000km/h: explicit readiness at each ≤4m graph step. No actor is spawned/moved.
      var track=Resources.Load<TramNetwork>(TramNetwork.Resource);int first=Enumerable.Range(0,track.edges.Count).Where(i=>track.edges[i].route==10).OrderBy(i=>(track.nodes[track.edges[i].a].point-km).sqrMagnitude).First();var j=new TramJourney(track,first);for(int i=0;i<36;i++){var p=j.Behind(0);Check(Prepare(a,p,277.7778f),"1000 max readiness failed step "+i+" "+p);j.Advance(Mathf.Min(4,277.7778f*.0144f));Check(j.LastMove>0,"native route exhausted");}Stage("bridge-tram-36-substeps");VerifyUnion("bridge-tram-36-substeps",j.Behind(0),bm,new Vector3(512,2,-1023));
      // Nonprimary far source must fail closed instead of reporting geometry ready; other participant stays protected.
      Check(!Prepare(d,new Vector3(12000,2,15000)),"remote outside visual box returned ready");Refresh();Check(Prepare(b,bm),"far source modified second participant");Ground("bm-after-remote",bm,.035f);Stage("bridge-remote-unready");Drop(d);Drop(a);Drop(b);Refresh();Stage("bridges-release");}
    static void TeleportTest(){Area(park);var a=Add(park,true);Check(Prepare(a,park),"start not ready");ParkSteps("teleport-origin");var target=km;if(!Candidate){w.ShowArea(target,2);c.transform.position=target;}Check(Prepare(a,target,277.7778f),"primary teleport not ready");Refresh();Check(w.LoadedChunk(w.CellAt(target))!=null,"teleport target cell absent");Ground("teleport-target",target,.092f);Stage("primary-teleport");VerifyUnion("primary-teleport",target);Drop(a);Refresh();Stage("teleport-release");w.Clear();Check(w.LoadedCount==0&&w.WarmCount==0,"clear orphan");Stage("clear-empty");}
    static void GateTest(){if(!Candidate)return;
      Area(park);var track=Resources.Load<TramNetwork>(TramNetwork.Resource);var driver=U.FindFirstObjectByType<TramDriver>();if(!driver){driver=w.gameObject.AddComponent<TramDriver>();driver.Setup(c,track);}driver.enabled=false;driver.Leave();
      Check(driver.BoardNearest(new Vector3(-1303,0,-1064),0),"actual tram BoardNearest fixture failed");driver.SetSpeedMode(TramDriver.SpeedMode.Test1000);driver.Journey.speed=driver.CurrentMaxSpeed;
      var field=typeof(TramDriver).GetField("car",BindingFlags.Instance|BindingFlags.NonPublic);var car=(TramCar)field.GetValue(driver);Check(car!=null&&car.body,"missing tram car");var initial=car.body.position;var invalid=new Vector3(1e6f,2,1e6f);car.body.position=invalid;
      var j=driver.Journey;int edge=j.Current;float nose=j.nose,speed=j.speed;driver.StepControls(.5f,true,false,false);Check(j.Current==edge&&j.nose==nose&&j.speed==speed&&car.body.position==invalid,"1000 missing cell must hold before native Journey advance");
      car.body.position=initial;driver.StepControls(.5f,true,false,false);Check(j.Current!=edge||Mathf.Abs(j.nose-nose)>.001f,"1000 valid cell failed to advance");driver.Leave();
      // Existing player controller, no NPC. Test gravity/camera behavior under an artificial unavailable cell.
      Area(park);var go=new GameObject("QA existing player controller");go.transform.position=park;var walker=go.AddComponent<CityThirdPerson>();walker.Initialize(c,0);go.transform.position=invalid;var cam=c.transform.position;
      var update=typeof(CityThirdPerson).GetMethod("Update",BindingFlags.Instance|BindingFlags.NonPublic);var late=typeof(CityThirdPerson).GetMethod("LateUpdate",BindingFlags.Instance|BindingFlags.NonPublic);update.Invoke(walker,null);late.Invoke(walker,null);Check(go.transform.position==invalid&&c.transform.position==cam,"walker unavailable cell must hold body and camera");go.SetActive(false);U.DestroyImmediate(go);Refresh();w.Clear();File.WriteAllText(Path.Combine(dst,"gates.txt"),"PASS existing 1000km/h tram .5s missing tile holds Journey/pose; ready tile resumes. PASS walker missing tile holds body/camera under Update/LateUpdate. No spawned NPC or live edits.");D.Log("PHYSICS_ACTUAL_HOLD_GATES_PASS");
    }
    static void Step(){if(running||!SessionState.GetBool(Key,false)||!EditorApplication.isPlaying)return;running=true;try{
      System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;dst=Arg("-interestOut");Directory.CreateDirectory(dst);w=U.FindFirstObjectByType<CityWorld>();c=Camera.main;Check(w&&c&&w.AvailableCount==924,"world data missing");var flight=c.GetComponent<CityFlight>();if(flight)flight.enabled=false;var walker=U.FindFirstObjectByType<CityThirdPerson>();if(walker)walker.enabled=false;var tram=U.FindFirstObjectByType<TramDriver>();if(tram)tram.enabled=false;
      if(Environment.GetCommandLineArgs().Contains("-expectPolicy"))Check(Candidate&&registered!=null&&disabled!=null,"candidate public API missing");
      rt=new RenderTexture(960,540,24,RenderTextureFormat.ARGB32);rt.antiAliasing=1;rt.Create();c.targetTexture=rt;c.aspect=16/9f;
      probes=new StreamWriter(Path.Combine(dst,"probes.csv"));probes.WriteLine("probe,hits,signature");scenarios=new StreamWriter(Path.Combine(dst,"scenarios.csv"));scenarios.WriteLine("stage,loaded,registered,disabled,activeColliders");
      ParkTest();BridgeTest();TeleportTest();if(Environment.GetCommandLineArgs().Contains("-verifyMovementGate"))GateTest();probes.Close();scenarios.Close();D.Log($"PHYSICS_INTEREST_QA_PASS candidate={Candidate}");SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(0);
    }catch(Exception e){D.LogException(e);probes?.Close();scenarios?.Close();SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(8);}finally{if(c)c.targetTexture=null;if(rt){rt.Release();U.DestroyImmediate(rt);}}}
}

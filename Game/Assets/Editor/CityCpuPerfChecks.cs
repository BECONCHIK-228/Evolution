using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Reflection;
using System.IO;
using Unity.Profiling;
using UnityEngine.Profiling;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Debug=UnityEngine.Debug;
using Object=UnityEngine.Object;

namespace Panos.CityEditor
{
    // Batch-only, disposable scene. Does not save, change city assets, or bypass VerifyTools.
    public static class CityCpuPerfChecks
    {
        [Serializable] public sealed class Sample
        {
            public string test, mode;
            public double medianMicroseconds,p95Microseconds,bytesPerCall;
        }
        [Serializable] public sealed class Alloc
        {
            public string test, mode, unit; public int calls; public long events;
            public bool valid;
        }
        [Serializable] public sealed class Result
        {
            public string unity, platform, cpu; public int physicsCases, hudCases;
            public bool gcThreadCounterVerified, gcMarkerVerified; public List<Sample> samples=new List<Sample>();
            public List<Alloc> gcAllocEvents=new List<Alloc>();
        }
        static readonly float BaseY=2000;
        static Vector3 P(float x,float z,float y=0)=>new Vector3(30000+x,BaseY+y,30000+z);
        static void Need(bool b,string msg){if(!b)throw new Exception("CPU_PERF_FAIL "+msg);}
        static float sink; static string sinkText; static byte[] keep;
        static Alloc CaptureAlloc(Result result,string test,string mode,Action<int> work)
        {
            const int ops=512;
            for(int i=0;i<64;i++)work(i);
            using var recorder=ProfilerRecorder.StartNew(ProfilerCategory.Memory,"GC.Alloc",65536,
                ProfilerRecorderOptions.StartImmediately|ProfilerRecorderOptions.CollectOnlyOnCurrentThread);
            for(int i=0;i<ops;i++)work(i);
            recorder.Stop();
            long count=0;foreach(var sample in recorder.ToArray())count+=sample.Count;
            var a=new Alloc{test=test,mode=mode,calls=ops,events=count,unit=recorder.UnitType.ToString(),
                valid=recorder.Valid&&recorder.Count<recorder.Capacity};
            result.gcAllocEvents.Add(a);
            Debug.Log($"CPU_PERF_ALLOC_MARKER {test} {mode} valid={a.valid} events={a.events}/{a.calls} unit={a.unit} (event count, not bytes)");
            return a;
        }
        static void AllocABBA(Result r,string name,Action<int> old,Action<int> next)
        {
            if(!r.gcMarkerVerified)return;
            bool previous=Profiler.enabled;
            try
            {
                Profiler.enabled=true;
                CaptureAlloc(r,name,"A1",old);CaptureAlloc(r,name,"B1",next);
                CaptureAlloc(r,name,"B2",next);CaptureAlloc(r,name,"A2",old);
            }
            finally{Profiler.enabled=previous;}
        }
        static void CalibrateAlloc(Result r)
        {
            bool previous=Profiler.enabled;
            try
            {
                Profiler.enabled=true;
                var positive=CaptureAlloc(r,"known allocation","control",i=>{keep=new byte[32768];keep[0]=42;});
                var negative=CaptureAlloc(r,"no allocation","control",i=>sink+=1);
                r.gcMarkerVerified=positive.valid&&negative.valid&&positive.events==positive.calls&&negative.events==0;
            }
            finally{Profiler.enabled=previous;}
            Debug.Log("CPU_PERF_GC_MARKER "+(r.gcMarkerVerified?"VERIFIED":"UNSUPPORTED"));
        }
        static void Bench(Result result,string test,string mode,Action<int> work)
        {
            const int batches=103, ops=64;
            for(int i=0;i<ops*3;i++)work(i);
            var elapsed=new double[batches];
            GC.Collect();GC.WaitForPendingFinalizers();GC.Collect();
            long before=GC.GetAllocatedBytesForCurrentThread();
            int j=0;
            for(int k=0;k<batches;k++)
            {
                long t=Stopwatch.GetTimestamp();
                for(int l=0;l<ops;l++)work(j++);
                elapsed[k]=(Stopwatch.GetTimestamp()-t)*1e6/Stopwatch.Frequency/ops;
            }
            long bytes=GC.GetAllocatedBytesForCurrentThread()-before;
            Array.Sort(elapsed);
            var s=new Sample{test=test,mode=mode,medianMicroseconds=elapsed[batches/2],
                p95Microseconds=elapsed[(int)Math.Ceiling(batches*.95)-1],bytesPerCall=result.gcThreadCounterVerified?(double)bytes/(batches*ops):-1};
            result.samples.Add(s);
            Debug.Log($"CPU_PERF_SAMPLE {test} {mode} median={s.medianMicroseconds:F3}us p95={s.p95Microseconds:F3}us gc={s.bytesPerCall:F2}B/call");
        }
        static void ABBA(Result r,string name,Action<int> old,Action<int> next)
        {Bench(r,name,"A1",old);Bench(r,name,"B1",next);Bench(r,name,"B2",next);Bench(r,name,"A2",old);}
        static Collider Col(Transform root,string name,Vector3 position,Vector3 size,bool trigger=false)
        {
            var obj=new GameObject(name); if(root)obj.transform.SetParent(root,false);
            obj.transform.position=position;var b=obj.AddComponent<BoxCollider>();b.size=size;b.isTrigger=trigger; return b;
        }
        static float LegacyCamera(Vector3 p,float distance,float min,float pad,Transform ignored,bool rigidbodyRoot)
        {
            foreach(var hit in Physics.SphereCastAll(p,.18f,Vector3.forward,distance,~0,QueryTriggerInteraction.Ignore))
                if(!(rigidbodyRoot?hit.transform:hit.collider.transform).IsChildOf(ignored))
                    distance=Mathf.Min(distance,Mathf.Max(min,hit.distance-pad));
            return distance;
        }
        static Vector3 LegacyPlacement(Vector3 p,string kind)
        {
            p.y=CityChunk.GroundHeight;
            foreach(var hit in Physics.RaycastAll(p+Vector3.up,Vector3.down,2))
                if((hit.collider.name=="Поверхность"&&!CityRoadKit.IsDeck(kind))||
                   hit.collider.name is "Дорожное полотно" or "Тротуары и дорожки" or "Ручное покрытие" or "Бордюры")
                    p.y=Mathf.Max(p.y,hit.point.y);
            return p;
        }
        static (string,string,string) LegacyHud(TramJourney journey,TramDriver.SpeedMode mode,bool notice,string message)
        {
            int node=journey.SwitchAhead(out float d);
            string route=node<0?"Нет стрелки в пределах 250 м":$"Стрелка через {d:F0} м   →   путь {journey.map.Next(node)+1}";
            var edge=journey.map.edges[journey.Current];
            var title="ТРАМВАЙ   /   "+(journey.reverse?"РЕВЕРС":"ВПЕРЁД")+(mode!=TramDriver.SpeedMode.Normal80?$"   •   ТЕСТ {(int)mode}":"   •   80 КМ/Ч");
            var label=$"{journey.speed*3.6f:F1} км/ч     Рекомендация {edge.limit:F0}     Путь {journey.Current+1}\n"+
                (notice?message:route)+"\nW тяга   S тормоз   Пробел экстренно   R реверс\nA / D стрелка   C камера   T выйти   F 80 / 300 / 1000\nПКМ вращение камеры   Колесо масштаб   Home сброс";
            var button=$"Режим {((int)mode==80?300:(int)mode==300?1000:80)} (F)";
            return (title,label,button);
        }
        public static void Run()
        {
            var args=Environment.GetCommandLineArgs(); int arg=Array.IndexOf(args,"-panosCpuPerfOutput");
            if(arg<0)throw new ArgumentException("-panosCpuPerfOutput <json>");
            var r=new Result{unity=Application.unityVersion,platform=Application.platform.ToString(),cpu=SystemInfo.processorType};
            // Some Unity/Mono versions expose the API but return zero even for
            // an observable managed allocation; never misreport those as zero GC.
            long beforeGc=GC.GetAllocatedBytesForCurrentThread();
            var sentinel=new byte[32768]; sentinel[0]=42;
            r.gcThreadCounterVerified=GC.GetAllocatedBytesForCurrentThread()-beforeGc>=sentinel.Length;
            GC.KeepAlive(sentinel);
            Debug.Log("CPU_PERF_GC_COUNTER "+(r.gcThreadCounterVerified?"VERIFIED":"UNSUPPORTED; -1 denotes not measured"));
            CalibrateAlloc(r);
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            try
            {
                var player=new GameObject("ignored parent").transform;
                player.position=P(0,0);
                Col(player,"own compound child",P(0,.35f),new Vector3(.3f,.3f,.12f));
                Col(null,"ignore trigger",P(0,.75f),new Vector3(.25f,.25f,.08f),true);
                Col(null,"wall",P(0,2.1f),new Vector3(.3f,.3f,.1f));
                // Distinct synthetic rows isolate misses, near-overlap, and crowded overflow.
                Col(null,"near overlap",P(1,0),new Vector3(.2f,.2f,.2f));
                for(int i=0;i<52;i++)Col(i%3==0?player:null,"dense",P(2,.25f+i*.065f),new Vector3(.13f,.13f,.035f));
                // Force the proven allocating overflow path; no hit may be lost.
                for(int i=0;i<1032;i++)Col(i%3==0?player:null,"extreme",P(3,.25f+i*.003f),new Vector3(.13f,.13f,.002f));
                // Ground placement meshes in a separate coordinate layer, with protected
                // house-like blockers, bridge/deck surfaces and default-layer exclusion.
                var basePoint=new Vector3(20000,0,20000);
                for(int i=0;i<25;i++)
                {
                    float y=i*.025f;
                    var col=Col(null,i==24?"Дом":i==23?"Поверхность":i%2==0?"Тротуары и дорожки":"Дорожное полотно",
                        basePoint+Vector3.up*y,new Vector3(.25f,.008f,.25f),i==22);
                    if(i==21)col.gameObject.layer=2;
                }
                Physics.SyncTransforms();
                RaycastHit[] buffer=new RaycastHit[4];
                for(int row=0;row<5;row++)
                foreach(bool rigidbodyRoot in new[]{true,false})
                foreach(float dist in new[]{4f,18f})
                {
                    float m=dist==4?.35f:2.5f,pad=dist==4?.12f:.22f;
                    var pos=P(row,0);
                    var expect=LegacyCamera(pos,dist,m,pad,player,rigidbodyRoot);
                    var got=CityCameraCollision.Distance(pos,.18f,Vector3.forward,dist,m,pad,player,ref buffer,rigidbodyRoot);
                    Need(Mathf.Abs(expect-got)<=.00001f,$"camera row={row} baseline={expect} candidate={got}");
                    r.physicsCases++;
                }
                Need(buffer.Length==1024,"saturated buffer fallback not exercised");
                RaycastHit[] small=new RaycastHit[16];
                ABBA(r,"footcamera",i=>sink=LegacyCamera(P(i%3,0),4,.35f,.12f,player,true),
                    i=>sink=CityCameraCollision.Distance(P(i%3,0),.18f,Vector3.forward,4,.35f,.12f,player,ref small,true));
                AllocABBA(r,"footcamera",i=>sink=LegacyCamera(P(0,0),4,.35f,.12f,player,true),
                    i=>sink=CityCameraCollision.Distance(P(0,0),.18f,Vector3.forward,4,.35f,.12f,player,ref small,true));
                var place=(Func<Vector3,string,Vector3>)Delegate.CreateDelegate(typeof(Func<Vector3,string,Vector3>),
                    typeof(CityEditorWindow).GetMethod("OnSurface",BindingFlags.Static|BindingFlags.NonPublic));
                bool oldTriggers=Physics.queriesHitTriggers;
                try
                {
                    foreach(bool trigger in new[]{false,true})
                    {
                        Physics.queriesHitTriggers=trigger;
                        foreach(var kind in new[]{null,"RoadKit/Deck","RoadKit/ContactWire"})
                        foreach(float offset in new[]{0f, .4f})
                        {
                            var at=basePoint+Vector3.right*offset;
                            Need((place(at,kind)-LegacyPlacement(at,kind)).sqrMagnitude<1e-10f,
                                "placement changed layer/trigger/deck preference");
                            r.physicsCases++;
                        }
                    }
                    ABBA(r,"propPlacement",i=>sink=LegacyPlacement(basePoint,null).y,i=>sink=place(basePoint,null).y);
                    AllocABBA(r,"propPlacement",i=>sink=LegacyPlacement(basePoint,null).y,i=>sink=place(basePoint,null).y);
                }
                finally{Physics.queriesHitTriggers=oldTriggers;}
                var asset=Resources.Load<TramNetwork>(TramNetwork.Resource);Need(asset,"tram resource");
                var map=Object.Instantiate(asset);
                try
                {
                    var jour=new TramJourney(map,map.start);var hud=new CityTramHudText();
                    var modes=new[]{TramDriver.SpeedMode.Normal80,TramDriver.SpeedMode.Test300,TramDriver.SpeedMode.Test1000};
                    // Full message/mode/reverse matrix during actual graph progression.
                    for(int i=0;i<145;i++)
                    {
                        jour.Advance(3.9f);jour.speed=(i%57)*.315f;jour.reverse=(i%2)==1;
                        int sw=jour.SwitchAhead(out _);if(sw>=0&&i%7==0)map.nodes[sw].second=!map.nodes[sw].second;
                        foreach(var mode in modes)
                        foreach(bool notice in new[]{false,true})
                        {
                            string message=i%19==0?null:i%2==0?"Тест":"Путь открыт";
                            var old=LegacyHud(jour,mode,notice,message);
                            hud.Update(jour,mode,notice,message);
                            Need(old==(hud.Title,hud.Label,hud.Button),"HUD formatting differs");
                            r.hudCases++;
                        }
                    }
                    jour.reverse=false;jour.speed=0;
                    ABBA(r,"idleHud",i=>sinkText=LegacyHud(jour,TramDriver.SpeedMode.Normal80,false,null).Item2,
                        i=>{hud.Update(jour,TramDriver.SpeedMode.Normal80,false,null);sinkText=hud.Label;});
                    AllocABBA(r,"idleHud",i=>sinkText=LegacyHud(jour,TramDriver.SpeedMode.Normal80,false,null).Item2,
                        i=>{hud.Update(jour,TramDriver.SpeedMode.Normal80,false,null);sinkText=hud.Label;});
                    // Four IMGUI events per state: moving values must never become stale.
                    ABBA(r,"movingHud4events",i=>{jour.speed=(i/4%127)*.1f;sinkText=LegacyHud(jour,TramDriver.SpeedMode.Test300,false,null).Item2;},
                        i=>{jour.speed=(i/4%127)*.1f;hud.Update(jour,TramDriver.SpeedMode.Test300,false,null);sinkText=hud.Label;});
                    AllocABBA(r,"movingHud4events",i=>{jour.speed=(i/4%127)*.1f;sinkText=LegacyHud(jour,TramDriver.SpeedMode.Test300,false,null).Item2;},
                        i=>{jour.speed=(i/4%127)*.1f;hud.Update(jour,TramDriver.SpeedMode.Test300,false,null);sinkText=hud.Label;});
                }
                finally{Object.DestroyImmediate(map);}
                File.WriteAllText(args[arg+1],JsonUtility.ToJson(r,true));
                Debug.Log($"CPU_PERF_PASS physics={r.physicsCases} hud={r.hudCases}; sink={sink:F3} {sinkText?.Length}");
            }
            finally{EditorSceneManager.CloseScene(scene,true);}
        }
    }
}

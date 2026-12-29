using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Stamp=Panos.City.CityGroundClearance.Stamp;
using Layer=Panos.City.CityGroundClearance.Layer;
using Debug=UnityEngine.Debug;

namespace Panos.CityEditor
{
    // Actual saved-mask performance benchmark; this only runs in an isolated project.
    public static class CityGroundClearancePerfQA
    {
        [Serializable] sealed class Points{public Vector2[] positions;}
        [Serializable] sealed class Report
        {
            public string mode;
            public int savedMasks,clicks,cleared,warmPreviewPieces;
            public double[] clickMs,applyMs,totalMs,hoverMs;
            public double fullRebuildMs;
        }
        static void Need(bool b,string m){if(!b)throw new InvalidOperationException(m);}
        static bool Surface(RaycastHit h)
        {string s=h.collider.name;return s=="Дорожное полотно"||s.StartsWith("Тротуар")||s.StartsWith("Бордюр")||s.StartsWith("Асфальт")||s=="Ручное покрытие"||s=="Декаль";}
        static RaycastHit[] Hits(Vector2 q)=>Physics.RaycastAll(new Vector3(q.x,1.8f,q.y),Vector3.down,2.4f);
        static Stamp Make(Vector2 q)=>new Stamp{center=q,radius=.5f,square=true,layers=Layer.All};
        static double Run(Action a){var t=Stopwatch.StartNew();a();return t.Elapsed.TotalMilliseconds;}
        static double Median(double[] a){var b=a.OrderBy(x=>x).ToArray();return b.Length%2==0?(b[b.Length/2-1]+b[b.Length/2])*.5:b[b.Length/2];}
        static double P95(double[] a){var b=a.OrderBy(x=>x).ToArray();return b[Math.Max(0,Mathf.CeilToInt(.95f*b.Length)-1)];}
        public static void Check()
        {
            Need(Application.isBatchMode,"Batch only");string output=Environment.GetEnvironmentVariable("GROUND_CLEAR_QA_OUTPUT");
            Need(!string.IsNullOrEmpty(output),"Output folder required");
            string mode=Environment.GetEnvironmentVariable("GROUND_CLEAR_MODE")??"baseline";
            bool fast=mode=="optimized";EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"Missing world");
            var a=AssetDatabase.LoadAssetAtPath<CityGroundClearance>(CityGroundClearWindow.AssetPath);
            Need(a&&a.stamps.Count>=100,"Use a snapshot of the real many-mask asset");
            var original=a.stamps.ToList();var anchor=original[^1].center;
            w.ShowArea(new Vector3(anchor.x,0,anchor.y),1);Physics.SyncTransforms();
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            Vector2[] points;
            string pointPath=Path.Combine(output,"points.json");
            if(fast)points=JsonUtility.FromJson<Points>(File.ReadAllText(pointPath)).positions;
            else
            {
                var picks=new List<Vector2>();
                for(int r=1;r<=16&&picks.Count<12;r++)
                for(int x=-r;x<=r&&picks.Count<12;x++)
                for(int z=-r;z<=r&&picks.Count<12;z++)
                {
                    if(Math.Abs(x)!=r&&Math.Abs(z)!=r)continue;
                    var q=anchor+new Vector2(x*1.25f,z*1.25f);var stamp=Make(q);
                    if(picks.Any(v=>Vector2.Distance(v,q)<1.2f)||CityGroundClearance.RailsProtected(stamp,net)||!Hits(q).Any(Surface))continue;
                    picks.Add(q);
                }
                points=picks.ToArray();Need(points.Length>=8,"Not enough actual nearby surfaces");
                File.WriteAllText(pointPath,JsonUtility.ToJson(new Points{positions=points},true));
            }
            var report=new Report{mode=mode,savedMasks=original.Count,clicks=points.Length,
                clickMs=new double[points.Length],applyMs=new double[points.Length],totalMs=new double[points.Length],hoverMs=new double[points.Length]};
            var type=typeof(CityGroundClearanceEditor);
            var defer=type.GetMethod("AppendDeferred",BindingFlags.Static|BindingFlags.NonPublic);
            var flush=type.GetMethod("FlushAwaiting",BindingFlags.Static|BindingFlags.NonPublic);
            try
            {
                report.fullRebuildMs=Run(()=>{w.Rebuild(w.CellAt(new Vector3(anchor.x,0,anchor.y)));Physics.SyncTransforms();});
                if(fast)
                {
                    Need(defer!=null&&flush!=null,"Optimized append API missing");
                    var pType=type.Assembly.GetType("Panos.CityEditor.CityGroundClearPreview");
                    var instance=Activator.CreateInstance(pType,true);
                    var measure=pType.GetMethod("Measure",BindingFlags.Instance|BindingFlags.NonPublic);
                    // Warm the actual nearby source triangle bins once; subsequent hovers are cheap.
                    foreach(var q in points)measure.Invoke(instance,new object[]{w,Make(q)});
                    for(int i=0;i<points.Length;i++)report.hoverMs[i]=Run(()=>report.warmPreviewPieces+=(int)measure.Invoke(instance,new object[]{w,Make(points[i])}));
                }
                for(int i=0;i<points.Length;i++)
                {
                    var q=points[i];var hitBefore=Hits(q).Count(Surface);
                    var stamps=new[]{Make(q)};
                    if(fast)
                    {
                        report.clickMs[i]=Run(()=>defer.Invoke(null,new object[]{stamps}));
                        report.applyMs[i]=Run(()=>flush.Invoke(null,null));
                    }
                    else report.clickMs[i]=Run(()=>CityGroundClearanceEditor.Append(stamps));
                    report.totalMs[i]=report.clickMs[i]+report.applyMs[i];
                    Physics.SyncTransforms();
                    if(hitBefore>0&&!Hits(q).Any(Surface))report.cleared++;
                }
                Need(report.cleared>=6,"Less than six real nearby surface cuts");
                File.WriteAllText(Path.Combine(output,mode+".json"),JsonUtility.ToJson(report,true));
                Debug.Log($"GROUND_CLEAR_PERF {mode} historical={report.savedMasks} clicks={points.Length} cleared={report.cleared} " +
                    $"click median/p95={Median(report.clickMs):F2}/{P95(report.clickMs):F2}ms total={Median(report.totalMs):F2}/{P95(report.totalMs):F2}ms " +
                    $"apply={Median(report.applyMs):F2}/{P95(report.applyMs):F2}ms hover={Median(report.hoverMs):F2}/{P95(report.hoverMs):F2}ms previewFaces={report.warmPreviewPieces} fullRebuild={report.fullRebuildMs:F2}ms");
            }
            finally
            {
                a.stamps.Clear();a.stamps.AddRange(original);EditorUtility.SetDirty(a);AssetDatabase.SaveAssetIfDirty(a);Undo.ClearAll();
            }
        }
    }
}


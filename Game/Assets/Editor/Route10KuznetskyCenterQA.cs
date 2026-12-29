using System;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using Panos.City;
using UnityEditor.SceneManagement;

namespace Panos.CityEditor
{
    // Actual road collider sections, not a comparison of source coordinates.
    public static class Route10KuznetskyCenterQA
    {
        static void Need(bool b,string m){if(!b)throw new InvalidOperationException(m);}
        static bool Road(RaycastHit h)=>h.collider.name=="Дорожное полотно"||h.collider.name=="Road"||h.collider.name.StartsWith("Асфальт",StringComparison.Ordinal);
        static bool Asphalt(Vector3 p)=>Physics.RaycastAll(p+Vector3.up*3,Vector3.down,6).Any(h=>Road(h)&&Mathf.Abs(h.point.y-.075f)<.12f);
        static float Dist(Vector2 p,Vector2 a,Vector2 b)
        {
            var d=b-a;return Vector2.Distance(p,a+d*Mathf.Clamp01(Vector2.Dot(p-a,d)/Mathf.Max(.000001f,d.sqrMagnitude)));
        }
        static readonly (Vector3 p,Vector2 f,float leftBed,float rightBed)[] Sections={
            (new Vector3(-2316.723633f,0,-3009.524658f),new Vector2(0.4372000f,0.8994000f),-1.772443f,4.431106f),
            (new Vector3(-2311.422119f,0,-2999.249268f),new Vector2(0.4777000f,0.8785000f),-1.610610f,4.688118f),
            (new Vector3(-2306.072266f,0,-2989.120605f),new Vector2(0.4532000f,0.8914000f),-1.908364f,4.411987f),
        };
        public static void Check()
        {
            Need(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"Missing Kemerovo world");
            w.ShowArea(Sections[0].p,1);Physics.SyncTransforms();
            var chunk=w.LoadedChunk(new Vector2Int(-3,-3));Need(chunk,"Kuznetsky tile missing");
            var ids=new[]{"34903496704","78769107968"};float maxImbalance=0;
            foreach(string id in ids)
            {
                var road=chunk.Roads.SingleOrDefault(r=>r.Id==id);
                Need(road!=null&&road.LaneCount==3&&Mathf.Abs(road.Width-9.75f)<.01f,"Changed actual three-lane width "+id);
                for(int lane=0;lane<road.LaneCount;lane++)
                    foreach(var q in road.LaneRoute(lane).Select(chunk.transform.TransformPoint))
                    {
                        if(Vector3.Distance(q,Sections[0].p)>60)continue;
                        Need(Asphalt(q),"Lane trajectory off actual road "+id+" "+q);
                    }
            }
            foreach(var s in Sections)
            {
                var side=new Vector3(s.f.y,0,-s.f.x).normalized;
                var runs=new List<(float lo,float hi)>();bool open=false;float start=0;
                for(int i=-300;i<=300;i++)
                {
                    float d=i*.1f;bool hit=Asphalt(s.p+side*d);
                    if(hit&&!open){start=d-.05f;open=true;}
                    if(open&&(!hit||i==300)){runs.Add((start,d-.05f));open=false;}
                }
                var left=runs.Where(z=>z.hi<s.leftBed&&z.hi-z.lo>8.5f).OrderByDescending(z=>z.hi).FirstOrDefault();
                var right=runs.Where(z=>z.lo>s.rightBed&&z.hi-z.lo>8.5f).OrderBy(z=>z.lo).FirstOrDefault();
                Need(left.hi-left.lo>9.45f&&left.hi-left.lo<10.25f&&right.hi-right.lo>9.45f&&right.hi-right.lo<10.25f,"Actual asphalt width invalid at "+s.p);
                float l=s.leftBed-left.hi,r=right.lo-s.rightBed;maxImbalance=Mathf.Max(maxImbalance,Mathf.Abs(l-r));
                Need(l>4.65f&&r>4.65f&&Mathf.Abs(l-r)<.55f,$"Kuznetsky actual median not centered {s.p}: L={l:F2} R={r:F2}");
                Debug.Log($"KUZNETSKY_SECTION {s.p} L={l:F2} R={r:F2} road widths={left.hi-left.lo:F2}/{right.hi-right.lo:F2}");
            }
            // Existing west service driveway still joins the shifted carriageway.
            var driveway=chunk.Roads.SingleOrDefault(x=>x.Id=="1163940109312");Need(driveway!=null,"Missing original west driveway");
            // Verify the exact seam found against source/projected geometry, plus both sides of it.
            var join=new Vector3(-2330.9319f,0,-3013.4916f);
            var dir=new Vector3(-.84f,0,.54f).normalized;
            foreach(float d in new[]{-1f,0f,1f,2f,3f})Need(Asphalt(join+dir*d),"Driveway seam missing asphalt at "+(join+dir*d));
            foreach(var p in new[]{
                new Vector3(-2321.5043945f,0,-3029.6416016f),new Vector3(-2339.2639160f,0,-3022.2368164f),
                new Vector3(-2303.8264160f,0,-2997.9538574f),new Vector3(-2313.7500000f,0,-2992.6589355f)})
                Need(!Asphalt(p),"Existing contact pole now on carriageway "+p);
            Debug.Log($"KUZNETSKY_CENTER_PASS measured sections=3 maxMedianImbalance={maxImbalance:F3}m; lane trajectories, driveway and poles preserved");
            w.Clear();
        }
    }
}

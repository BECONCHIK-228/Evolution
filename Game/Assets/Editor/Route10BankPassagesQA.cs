// Independent Unity mesh/raycast audit for both original layer=0 passages under Kuznetsky Bridge.
using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using Panos.City;
using UnityEditor.SceneManagement;

namespace Panos.CityEditor
{
    public static class Route10BankPassagesQA
    {
        static void Need(bool condition,string message){if(!condition)throw new InvalidOperationException(message);}
        static readonly Vector2[] Bridge={
            new(-2022.74010f,-2253.12235f),new(-1941.46335f,-2090.36140f),
            new(-1832.94575f,-1873.42655f),new(-1787.23140f,-1784.34830f),
            new(-1753.87585f,-1719.0090f),new(-1732.7718f,-1677.78725f)};
        static Vector2 Tan= (Bridge[^1]-Bridge[0]).normalized,Right=new(Tan.y,-Tan.x);
        static Vector3 CrossSection(float z,float lateral,float y)
        {
            float cz=z-lateral*Right.y, cx=Bridge[^1].x;
            for(int i=1;i<Bridge.Length;i++)if(cz<=Bridge[i].y)
            {cx=Mathf.LerpUnclamped(Bridge[i-1].x,Bridge[i].x,(cz-Bridge[i-1].y)/(Bridge[i].y-Bridge[i-1].y));break;}
            return new Vector3(cx+lateral*Right.x,y,z);
        }
        static bool Road(RaycastHit h)=>h.collider.name=="Дорожное полотно"||h.collider.name=="Road"||h.collider.name.StartsWith("Асфальт",StringComparison.Ordinal);
        static bool Deck(RaycastHit h)=>h.collider.name.Contains("мостовые настилы");
        static bool Walk(RaycastHit h)=>h.collider.name=="Тротуары и дорожки"||h.collider.name=="Бордюры";
        static bool Ground(RaycastHit h)=>h.collider.name=="Рельеф";
        static RaycastHit[] Rays(Vector3 p,float y,float end)=>Physics.RaycastAll(new Vector3(p.x,y,p.z),Vector3.down,y-end);
        static float Dist(Vector2 p,Vector2 a,Vector2 b)
        {
            var d=b-a;return Vector2.Distance(p,a+d*Mathf.Clamp01(Vector2.Dot(p-a,d)/Mathf.Max(.000001f,d.sqrMagnitude)));
        }
        static Vector2 Xz(Vector3 p)=>new(p.x,p.z);
        static IEnumerable<(Vector3 p,Vector3 direction)> Samples(Vector3[] path,float step=0.6f)
        {
            for(int i=1;i<path.Length;i++)
            {
                var a=path[i-1];var b=path[i];var d=b-a;
                int n=Mathf.Max(1,Mathf.CeilToInt(new Vector2(d.x,d.z).magnitude/step));
                for(int j=0;j<n;j++)
                {
                    float t=(j+.37f)/n;yield return (Vector3.Lerp(a,b,t),new Vector3(d.x,0,d.z).normalized);
                }
            }
        }
        public static void Check()
        {
            Need(Application.isBatchMode,"Batch only");EditorSceneManager.OpenScene(CityProject.ScenePath);
            var w=UnityEngine.Object.FindFirstObjectByType<CityWorld>();Need(w,"Missing Kemerovo world");
            var n=Resources.Load<TramNetwork>(TramNetwork.Resource);Need(n&&n.HasRoute(10),"Route 10 missing");
            var baked=n.Bake();
            foreach(var info in new[]{
              (name:"южный",x:-2008.92f,z:-2226.02f,id:"1614031948800"),
              (name:"северный",x:-1784.45f,z:-1780.19f,id:"1614029268992")})
            {
                var center=new Vector3(info.x,0,info.z);w.ShowArea(center,1);Physics.SyncTransforms();
                var entries=w.LoadedChunks.SelectMany(c=>c.Roads.Where(r=>r.Id==info.id).Select(r=>(c,r))).ToArray();
                Need(entries.Length==1,$"{info.name}: mapped local passage missing/duplicated {entries.Length}");
                var (chunk,access)=entries[0];var path=access.Points.Select(chunk.transform.TransformPoint).ToArray();
                int actualUnder=0,underGround=0,topHits=0,walkHits=0,wireRails=0,beam=0;float clearance=float.PositiveInfinity;
                foreach(var sample in Samples(path))
                {
                    // Verify the exact runtime road points and actual collider mesh, not merely the new curve.
                    var p=sample.p;float d=Vector2.Distance(Xz(p),Xz(center));
                    if(d>22)continue;
                    var side=Vector3.Cross(Vector3.up,sample.direction);
                    foreach(float fraction in new[]{-.33f,0f,.33f})
                    {
                        var q=p+side*(access.Width*fraction);
                        if(Mathf.Abs(Vector2.Dot(Xz(q)-Xz(center),Right))>19.2f)continue;
                        var under=Rays(q,-1f,-12f);var hit=under.Where(Road).OrderByDescending(h=>h.point.y).FirstOrDefault();
                        Need(hit.collider&&Mathf.Abs(hit.point.y-(p.y+.075f))<.16f,$"{info.name}: missing actual lowered road at {q}, path y {p.y:F2}");
                        Need(p.y<-4.09f,$"{info.name}: passage is not lowered under deck {p.y:F3}");
                        var ground=under.Where(Ground).OrderByDescending(h=>h.point.y).FirstOrDefault();
                        Need(ground.collider,$"{info.name}: terrain beneath passage missing at {q}");
                        Need(ground.point.y<hit.point.y-.015f,$"{info.name}: terrain cuts roadway at {q}");
                        var deck=Rays(q,5f,-1f);
                        Need(deck.Any(Deck),$"{info.name}: structural deck interrupted above access {q}");
                        // Query the actual underside mesh from within the passage, not a nominal thickness.
                        var ceiling=Physics.RaycastAll(hit.point+Vector3.up*.03f,Vector3.up,6f).Where(Deck)
                            .OrderBy(v=>v.distance).FirstOrDefault();
                        Need(ceiling.collider,$"{info.name}: structural underside is missing {q}");
                        float gap=ceiling.point.y-hit.point.y;
                        Need(gap>3.1f,$"{info.name}: insufficient actual headroom {gap:F3}m");
                        clearance=Mathf.Min(clearance,gap);actualUnder++;underGround++;
                    }
                }
                Need(actualUnder>95&&clearance<3.6f,$"{info.name}: insufficient actual probes or unexpected geometry");
                // Probe actual native lane centres and edges. A fixed lateral 6.5 m
                // can hit the concrete tram reservation rather than asphalt (e.g. south
                // probe at -2004.44,-2231.02 is 4.86m from a 9m road's axis).
                var crossRoads=w.LoadedChunks.SelectMany(c=>c.Roads.Select(r=>(c,r)))
                    .Where(e=>long.TryParse(e.r.Id,out long id)&&(id/1024==76922941||id/1024==85041829))
                    .ToArray();
                var seen=new HashSet<long>();
                foreach(var e in crossRoads)for(int lane=0;lane<e.r.LaneCount;lane++)
                {
                    var route=e.r.LaneRoute(lane).Select(e.c.transform.TransformPoint).ToArray();
                    float laneWidth=e.r.Width/e.r.LaneCount;
                    foreach(var sample in Samples(route,.5f))
                    {
                        var q0=sample.p;var d=Xz(q0)-Xz(center);
                        if(Mathf.Abs(Vector2.Dot(d,Tan))>6f||Mathf.Abs(Vector2.Dot(d,Right))>19f)continue;
                        seen.Add(long.Parse(e.r.Id)/1024);
                        foreach(float ofs in new[]{-.28f,0f,.28f})
                        {
                            var q=q0+Vector3.Cross(Vector3.up,sample.direction)*(laneWidth*ofs);
                            var hits=Rays(q,4f,-.5f);
                            Need(hits.Any(h=>Road(h)&&Mathf.Abs(h.point.y-.075f)<.09f),
                              $"{info.name}: upper asphalt continuity failed **actual lane** {q}, road={e.r.Id}, lane={lane}, width={e.r.Width}, hits="+string.Join(",",hits.Select(h=>h.collider.name+"@"+h.point.y.ToString("F3"))));
                            topHits++;
                        }
                    }
                }
                Need(seen.Count==2&&topHits>100,$"{info.name}: upper lane rays lack coverage");
                var crossWalks=w.LoadedChunks.SelectMany(c=>c.Roads.Select(r=>(c,r)))
                    .Where(e=>long.TryParse(e.r.Id,out long id)&&(id/1024==1280534812||id/1024==1280746683))
                    .ToArray();
                seen.Clear();
                foreach(var e in crossWalks)
                    foreach(var sample in Samples(e.r.Route.Select(e.c.transform.TransformPoint).ToArray(),.6f))
                    {
                        var q=sample.p;var d=Xz(q)-Xz(center);
                        if(Mathf.Abs(Vector2.Dot(d,Tan))>5f||Mathf.Abs(Vector2.Dot(d,Right))>25f)continue;
                        var hits=Rays(q,4f,-.5f);
                        Need(hits.Any(h=>Deck(h)||Walk(h)),$"{info.name}: upper walkway missing {q}");
                        walkHits++;seen.Add(long.Parse(e.r.Id)/1024);
                    }
                Need(seen.Count==2&&walkHits>=20,$"{info.name}: walkway probe coverage missing");
                // Native graph must remain on the flat deck, and actual structural support below it.
                var railSamples=new List<Vector3>();
                for(int i=0;i<baked.Length;i++)if(n.edges[i].route==10||n.edges[i].route==1010)
                    foreach(var q in baked[i].points)if(Vector2.Distance(Xz(q),Xz(center))<8&&Mathf.Abs(q.y-.092f)<.12f)railSamples.Add(q);
                foreach(var p in railSamples)
                {
                    Need(Rays(p,3f,-.4f).Any(Deck),$"{info.name}: lost rail deck support {p}");wireRails++;
                }
                Need(wireRails>=4,$"{info.name}: missing native track samples over passage");
                // Handrails are intentionally non-solid render mesh. Inspect actual mesh edges near
                // both continuous outer railing beams, including the transverse access line.
                var seg=new List<(Vector2 a,Vector2 b)>();
                foreach(var m in w.LoadedChunks.SelectMany(c=>c.GetComponentsInChildren<MeshFilter>(true))
                    .Where(m=>m.name.Contains("ограждения путепровода")&&m.sharedMesh))
                {
                    var v=m.sharedMesh.vertices;var inds=m.sharedMesh.triangles;
                    for(int i=0;i<inds.Length;i+=3)
                    {
                        var a=m.transform.TransformPoint(v[inds[i]]);
                        if(Vector2.Distance(Xz(a),Xz(center))>33f)continue;
                        var b=m.transform.TransformPoint(v[inds[i+1]]);var c=m.transform.TransformPoint(v[inds[i+2]]);
                        foreach(var p in new[]{(a,b),(b,c),(c,a)})
                            if(p.Item1.y>.93f&&p.Item1.y<1.13f&&p.Item2.y>.93f&&p.Item2.y<1.13f)
                                seg.Add((Xz(p.Item1),Xz(p.Item2)));
                    }
                }
                foreach(float lateral in new[]{-20f,20f})
                    for(float ds=-5;ds<=5;ds+=.5f)
                    {
                        var q=CrossSection(center.z+ds,lateral,1.03f);
                        Need(seg.Any(v=>Dist(Xz(q),v.a,v.b)<.24f),$"{info.name}: outside bridge handrail interrupted at {q}");beam++;
                    }
                Debug.Log($"BANK_PASSAGE_PASS {info.name} under={actualUnder} terrain={underGround} clearance={clearance:F3} asphalt={topHits} sidewalk={walkHits} railDeck={wireRails} handrail={beam}");
            }
            w.Clear();Debug.Log("ROUTE10_BANK_PASSAGES_PASS");
        }
    }
}

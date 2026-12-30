using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace Panos.City
{
    // South from Raduga to Kuznetsky bridge. Source axes are the original KMC1
    // OSM data. Lane tags from OSM 2026-12-28, with 216909312 corrected
    // by four independently viewed panoramas (two lanes in 2025). Site observations from Yandex
    // panoramas 2025, no imagery copied. The current editable city is flat.
    public sealed partial class CityChunk
    {
        private CityOverrides logovoeSourceEdits;
        private const float LogovoeDash = 3f, LogovoePeriod = 9f;

        // Replace only a longitudinal author wire when a current route-10 native
        // conductor of the same original renderer mode actually occupies its corridor.
        // Exact presence, tangent and 4m horizontal bounds retain unrelated wires and fallbacks.
        private bool Route10NativeConductorReplaces(int mode,Transform root,Vector3 a,Vector3 b)
        {
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net||!net.HasRoute(TramNetwork.KemerovoRoute))return false;
            var world=root.TransformPoint((a+b)*.5f);var tangent=root.TransformDirection(b-a);
            Vector2 p=new(world.x,world.z),dir=new(tangent.x,tangent.z);dir=dir.normalized;
            if(dir.sqrMagnitude<.5f)return false;
            var cell=new Vector2Int(Mathf.FloorToInt(world.x/CityData.CellSize),Mathf.FloorToInt(world.z/CityData.CellSize));
            // The authored old segment can straddle the tile seam while its native replacement belongs
            // to a neighbouring tile. Never choose another mode or a crossed branch.
            for(int x=cell.x-1;x<=cell.x+1;x++)for(int z=cell.y-1;z<=cell.y+1;z++)
            {
                if(!TryRoute10ContactTile(new Vector2Int(x,z),out var t)||t.lines==null)continue;
                foreach(var row in t.lines)
                {
                    if(row.legacy!=mode)continue;
                    Vector2 u=new(row.a.x,row.a.z),v=new(row.b.x-row.a.x,row.b.z-row.a.z);
                    if(v.sqrMagnitude<.0001f||Mathf.Abs(Vector2.Dot(dir,v.normalized))<.90f)continue;
                    float q=Mathf.Clamp01(Vector2.Dot(p-u,v)/v.sqrMagnitude);
                    if((p-u-v*q).sqrMagnitude<=16f&&Mathf.Abs(world.y-Mathf.Lerp(row.a.y,row.b.y,q))<1.0f)return true;
                }
            }
            return false;
        }

        // Explicit source way IDs, never a spatial wildcard or a replacement of
        // ManualEdits. Only the two shared Raduga ways are partially selected.
        private static readonly Dictionary<long, int> LogovoeLanes = new()
        {
            {252258539,2}, {1331173811,2}, {252258540,2}, {216909312,2},
            {917561765,2}, {75552104,2}, {216909311,2},
            {1287255802,2}, {1287255803,2}, {1314423500,2}, {1314423501,2},
            {105161343,2}, {85041826,2}, {1314429777,3}, {1587072405,3},
            {1314423502,2}, {1314423504,2}, {1314423505,3}, {1314423506,3},
            {1363200840,3}, {76922941,3}, {85041829,3}
        };

        private static long LogovoeWay(string id) =>
            long.TryParse(id, out var value) && value > 0 ? value / 1024 : -1;
        private static bool LogovoeBridge(long way) => way == 76922941 || way == 85041829;
        private static bool LogovoeShared(long way) => way == 105161343 || way == 85041826 ||
            way == 1314423502 || way == 1314423504;
        private static bool ShakhterovSouth(long way) => way == 252258539 || way == 1331173811 ||
            way == 252258540 || way == 216909312 || way == 917561765 || way == 75552104 ||
            way == 216909311 || way == 1287255802 || way == 1287255803 || way == 1314423500;
        private bool LogovoeEdited(string id)
        {
            bool Has(CityOverrides e) => e && e.roads.Exists(r => r.cell == Cell && r.id == id);
            return Has(logovoeSourceEdits) || Has(overrides);
        }
        private bool LogovoeSelected(Road road)
        {
            long way = LogovoeWay(road.Id);
            if (road.Kind < 2 || road.Points.Length < 2 || !LogovoeLanes.ContainsKey(way)
                || LogovoeEdited(road.Id)) return false;
            if (way == 252258539 || way == 1331173811)
            {
                if (Cell != ReferenceCell) return false;
                // Raduga's previous detailed layer owns every positive station.
                // RenderRoad sees its already sliced southern remainder.
                float start = logovoeSourceEdits && logovoeSourceEdits.raduga != null
                    ? Mathf.Min(0, logovoeSourceEdits.raduga.start) : 0;
                if (road.Points.Any(p => Station(p) > start + .02f)) return false;
            }
            return true;
        }

        private static float[] LogovoeDistances(Vector3[] path)
        {
            var dist = new float[path.Length];
            for (int i = 1; i < path.Length; i++) dist[i] = dist[i-1] + Vector3.Distance(path[i-1], path[i]);
            return dist;
        }
        private static Vector3[] LogovoeSlice(Vector3[] path, float[] dist, float from, float to)
        {
            if (path.Length < 2 || to - from < .001f) return Array.Empty<Vector3>();
            var result = new List<Vector3>();
            int index = Array.BinarySearch(dist,from);
            int i = Math.Max(1,index >= 0 ? index : ~index);
            for (; i < path.Length && dist[i-1] < to; i++)
            {
                float a = Mathf.Max(from,dist[i-1]), b = Mathf.Min(to,dist[i]);
                float segment = dist[i]-dist[i-1];
                if (b-a < .001f || segment < .001f) continue;
                if (result.Count == 0) result.Add(Vector3.Lerp(path[i-1],path[i],(a-dist[i-1])/segment));
                result.Add(Vector3.Lerp(path[i-1],path[i],(b-dist[i-1])/segment));
            }
            return result.ToArray();
        }
        private static Vector3 LogovoeAt(Vector3[] path, float[] dist, float d)
        {
            d = Mathf.Clamp(d, 0, dist[^1]);
            int i = Array.BinarySearch(dist,d);
            if (i >= 0) return path[i];
            i = Mathf.Clamp(~i,1,path.Length-1);
            return Vector3.Lerp(path[i-1],path[i],Mathf.InverseLerp(dist[i-1],dist[i],d));
        }
        private static IEnumerable<(float start,float end)> LogovoeOpen(float length,List<(float start,float end)> gaps)
        {
            float at=0;
            foreach (var gap in gaps.OrderBy(g=>g.start))
            {
                float cut=Mathf.Clamp(gap.start,0,length);
                if(cut>at+.01f)yield return (at,cut);
                at=Mathf.Clamp(Mathf.Max(at,gap.end),0,length);
            }
            if(length>at+.01f)yield return (at,length);
        }

        // Fit a measured inner asphalt edge to the centreline of an unchanged,
        // precisely paired tram alignment. The offset is measured in the existing
        // road normal (so no discontinuity in the road/paint/curb renderer).
        private static float CenteredMedianDelta(Vector3 edge,Vector3 outward,Vector2 origin,Vector2 forward,
            float lo,float hi,float fade,float half,float taper=0f)
        {
            var rel=new Vector2(edge.x,edge.z)-origin;
            var normal=new Vector2(forward.y,-forward.x);
            float s=Vector2.Dot(rel,forward),x=Vector2.Dot(rel,normal);
            if(s<lo-fade||s>hi+fade||Mathf.Abs(x)<2.6f||Mathf.Abs(x)>8f)return 0;
            float outDot=Mathf.Sign(x)*Vector2.Dot(new Vector2(outward.x,outward.z),normal);
            if(outDot<.90f)return 0;
            float w=Mathf.SmoothStep(0,1,(s-lo+fade)/fade)*Mathf.SmoothStep(0,1,(hi+fade-s)/fade);
            return w*(half+taper*Mathf.Clamp(s,lo,hi)-Mathf.Abs(x))/outDot;
        }

        // Fit only the protected divided carriageways south of Raduga. Source roads
        // and native rail control points are untouched; editing a road still wins.
        // Parameterize the pavement, both painted edges, lanes, and the outer curb
        // with the same offsets so their collision and visual geometry stay together.
        private sealed partial class TramMedianSection
        {
            readonly float[] stations;
            readonly Vector3[] axis, normal;
            readonly float[] inner, outer;
            readonly float half;
            TramMedianSection(float[] stations,Vector3[] axis,Vector3[] normal,float[] inner,float half)
            {
                this.stations=stations;this.axis=axis;this.normal=normal;this.inner=inner;this.half=half;
                outer=new float[inner.Length];
                for(int i=0;i<inner.Length;i++)outer[i]=Mathf.Max(0,inner[i]-(half*2-7f));
            }

            public static TramMedianSection Create(Road road,Vector2Int cell,Vector3[] path,float[] pathDistances)
            {
                if(road.Width<8.95f||road.Width>9.05f||road.Profile!=null||path.Length<2)return null;
                // Two paired, at-grade traffic corridors, including both sides of their tile seams.
                // Exclude the joined highway, outer branches, bridges, and the authored stage meshes.
                if(road.Id!="77365354496"&&road.Id!="222115134464"&&road.Id!="939583247360"&&
                   road.Id!="222115135488"&&road.Id!="258312744960")return null;
                var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
                if(!net||net.edges==null||net.nodes==null)return null;
                var origin=CityData.Origin(cell);
                var indices=new List<float>{0};
                for(int i=1;i<path.Length;i++)
                {
                    float d=pathDistances[i]-pathDistances[i-1];if(d<.001f)continue;
                    int n=Mathf.Max(1,Mathf.CeilToInt(d/2f));
                    for(int j=1;j<=n;j++)indices.Add(Mathf.Lerp(pathDistances[i-1],pathDistances[i],(float)j/n));
                }
                if(indices.Count<2)return null;
                var stations=indices.ToArray();int count=stations.Length;float half=road.Width*.5f;
                var points=new Vector3[count];var rights=new Vector3[count];var need=new float[count];
                var nearest=new float[count];for(int i=0;i<count;i++)nearest[i]=float.PositiveInfinity;
                var bins=new Dictionary<Vector2Int,List<int>>();
                Vector2Int Key(Vector3 v)=>new(Mathf.FloorToInt(v.x/12f),Mathf.FloorToInt(v.z/12f));
                var bounds=new Bounds(path[0]+origin,Vector3.zero);
                for(int i=0;i<count;i++)
                {
                    points[i]=LogovoeAt(path,pathDistances,stations[i]);var p=points[i]+origin;
                    bounds.Encapsulate(p);var k=Key(p);
                    if(!bins.TryGetValue(k,out var list))bins.Add(k,list=new List<int>());list.Add(i);
                }
                bounds.Expand(new Vector3(30,4,30));
                for(int i=0;i<count;i++)
                {
                    Vector3 HereSide(Vector3 v)=>new(-v.z,0,v.x);
                    var a=HereSide(points[i]-points[Mathf.Max(0,i-1)]).normalized;
                    var b=HereSide(points[Mathf.Min(count-1,i+1)]-points[i]).normalized;
                    var v=(a+b).normalized;
                    rights[i]=v/Mathf.Max(.45f,Mathf.Max(Vector3.Dot(v,a),Vector3.Dot(v,b)));
                }
                foreach(var e in net.edges)
                {
                    if((e.route!=TramNetwork.KemerovoRoute&&e.route!=TramNetwork.SouthernCounterLoop)||e.authoredStage!=0)continue;
                    if ((uint)e.a >= (uint)net.nodes.Count || (uint)e.b >= (uint)net.nodes.Count)continue;
                    var a=net.nodes[e.a].point;var b=net.nodes[e.b].point;var c=a+e.from;var d=b+e.to;
                    var bb=new Bounds(a,Vector3.zero);bb.Encapsulate(b);bb.Encapsulate(c);bb.Encapsulate(d);
                    if(!bounds.Intersects(bb))continue;
                    int steps=Mathf.Clamp(Mathf.CeilToInt((e.from.magnitude+(d-c).magnitude+e.to.magnitude)/1.25f),3,512);
                    var prev=a;
                    for(int j=1;j<=steps;j++)
                    {
                        var next=net.Point(e,(float)j/steps);
                        var mid=(prev+next)*.5f;var chord=next-prev;
                        if(bounds.Contains(mid)&&chord.sqrMagnitude>.000001f)
                        {
                            var k=Key(mid);
                            for(int x=k.x-1;x<=k.x+1;x++)
                            for(int y=k.y-1;y<=k.y+1;y++)
                            {
                                if(!bins.TryGetValue(new Vector2Int(x,y),out var candidates))continue;
                                foreach(int i in candidates)
                                {
                                    var n=rights[i].normalized;
                                    var f=new Vector3(n.z,0,-n.x);
                                    float along=Vector3.Dot(chord,f);
                                    if(Mathf.Abs(along)<.90f*chord.magnitude)continue;
                                    var q=points[i]+origin;float t=Vector3.Dot(q-prev,f)/along;
                                    if(t<-.01f||t>1.01f)continue;
                                    var hit=prev+t*chord;
                                    if(Mathf.Abs(hit.y-q.y)>.65f)continue;
                                    float signed=Vector3.Dot(hit-q,n);
                                    // No transverse crossings, offset-route junctions or outer-side tracks.
                                    if(signed<.9f||signed>half+4.4f)continue;
                                    nearest[i]=Mathf.Min(nearest[i],signed);
                                    if(signed>half+1.80f)continue;
                                    need[i]=Mathf.Max(need[i],Mathf.Clamp(half+1.80f-signed,0,4.40f));
                                }
                            }
                        }
                        prev=next;
                    }
                }
                bool any=false;for(int i=0;i<count;i++)if(need[i]>.014f){any=true;break;}
                // Both sides of the measured straight lead participate, even where
                // the old road edge did not need a clearance-only recess.
                bool gon=cell.y==0&&(cell.x==-1||cell.x==0)&&(road.Id=="77365354496"||road.Id=="222115134464");
                bool turr=cell==Vector2Int.zero&&(road.Id=="222115135488"||road.Id=="258312744960");
                if(!any&&!gon&&!turr)return null;
                // Upper (never undershooting) envelope with long tangent tapers. Tiny
                // wiggles in a hand-edited rail must not produce wiggles in a road.
                var smooth=new float[count];
                for(int i=0;i<count;i++)
                {
                    float total=0,max=0;
                    for(int j=i;j>=0&&stations[i]-stations[j]<48f;j--)
                        max=Mathf.Max(max,need[j]-.084f*(stations[i]-stations[j]));
                    for(int j=i+1;j<count&&stations[j]-stations[i]<48f;j++)
                        max=Mathf.Max(max,need[j]-.084f*(stations[j]-stations[i]));
                    // Reserve the fixed socket of the authored 675 m stage;
                    // both cut source ways and raw editor views meet it without a step.
                    float st=StageT(points[i]+origin-CityData.Origin(MinersNorthCell));
                    float socket=Mathf.SmoothStep(0f,1f,Mathf.Clamp01((st-MinersEnd)/18f));
                    total=max*socket;smooth[i]=total;
                }
                // The verified merge onto this divided roadway is itself an embedded
                // tram crossing (native edges 663–666), not a parallel rail overlap.
                // Preserve both the original junction socket and the first 12 m of
                // its full-width asphalt; ease into the median only after the rails
                // have left the asphalt. Guard the exact unchanged source endpoint.
                var startWorld=points[0]+origin;
                bool mergeCrossing=road.Id=="77365354496"&&cell==new Vector2Int(-1,-1)&&
                    new Vector2(startWorld.x+1008.91f,startWorld.z+143.814f).sqrMagnitude<.015f;
                // Mild positive smoothing cannot reduce a required clearance. Skip extrema
                // if the raw envelope already satisfies more than its neighbourhood.
                for(int i=0;i<count;i++)
                {
                    float sum=0,w=0;
                    for(int j=Mathf.Max(0,i-6);j<=Mathf.Min(count-1,i+6);j++)
                    {float v=Mathf.Max(0,1-Mathf.Abs(stations[j]-stations[i])/9f);sum+=v*smooth[j];w+=v;}
                    need[i]=Mathf.Max(smooth[i],sum/Mathf.Max(w,.001f));
                    // Apply this socket mask AFTER smoothing so the envelope cannot
                    // bleed back into the real crossing or shift the joining road.
                    if(mergeCrossing)need[i]*=Mathf.SmoothStep(0f,1f,Mathf.Clamp01((stations[i]-12f)/20f));
                }
                for(int i=0;i<count;i++)
                {
                    var world=points[i]+origin;
                    if(gon)
                    {
                        // Same centre and tangent as both native rails, over the complete
                        // 110 m straight school lead. Only the inner asphalt edge moves.
                        var edge=world+rights[i]*(half-need[i]);
                        float inset=CenteredMedianDelta(edge,-rights[i],new Vector2(17.1960803f,198.2870435f),
                            new Vector2(.476531571f,.879157359f),-47f,55f,20f,3.80f);
                        need[i]+=Mathf.Clamp(inset,-1.65f,.85f);
                    }
                    else if(turr&&!float.IsPositiveInfinity(nearest[i]))
                    {
                        // Opposing boarding sites are not symmetric; protect their
                        // signs/pavement/outer curbs. Between them both rail shoulders
                        // receive the same clearance without another artificial S-bend.
                        float w=Mathf.SmoothStep(0,1,(world.z-545f)/22f)*Mathf.SmoothStep(0,1,(642f-world.z)/22f);
                        float desired=half-(nearest[i]-2.30f)/Mathf.Max(.9f,rights[i].magnitude);
                        float change=Mathf.Clamp(desired-need[i],-2.0f,.65f)*w;
                        need[i]+=change;
                    }
                }
                return new TramMedianSection(stations,points,rights,need,half);
            }

            Vector3 Vertex(int i,float x,float y)
            {
                float offset=Mathf.Lerp(outer[i],inner[i],Mathf.InverseLerp(-half,half,x));
                return axis[i]+normal[i]*(x-offset)+Vector3.up*y;
            }
            Vector3 At(int segment,float s,float x,float y)=>Vector3.Lerp(Vertex(segment,x,y),Vertex(segment+1,x,y),
                Mathf.InverseLerp(stations[segment],stations[segment+1],s));
            public void Ribbon(MeshBuffer mesh,float lo,float hi,float x0,float x1,float y0,float y1,bool up=true)
            {
                lo=Mathf.Max(0,lo);hi=Mathf.Min(stations[^1],hi);if(hi-lo<.001f)return;
                int index=Array.BinarySearch(stations,lo);
                int i=Mathf.Clamp(index>=0?index:~index-1,0,stations.Length-2);
                for(;i+1<stations.Length&&stations[i]<hi;i++)
                {
                    float a=Mathf.Max(lo,stations[i]),b=Mathf.Min(hi,stations[i+1]);
                    if(b-a>.0001f)mesh.Quad(At(i,a,x0,y0),At(i,a,x1,y1),At(i,b,x1,y1),At(i,b,x0,y0),up);
                }
            }
        }

        private bool TryRenderLogovoeRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!LogovoeSelected(road))return false;
            long way=LogovoeWay(road.Id);
            int count=LogovoeLanes[way];
            var path=road.Points;
            float half=road.Width*.5f;
            var distances=LogovoeDistances(path);
            float length=distances[^1];
            if(length<.01f)return false;
            var fitted=ShakhterovSouth(way)?TramMedianSection.Create(road,Cell,path,distances):
                TramMedianSection.CreateBor(road,Cell,path,distances,sidewalks,curbs);
            void BandAt(MeshBuffer mesh,Vector3[] piece,float lo,float hi,float width,float height,float offset=0)
            {
                if(fitted==null) Strip(mesh,piece,width,height,offset);
                else fitted.Ribbon(mesh,lo,hi,offset-width,offset+width,height,height);
            }
            BandAt(streets,path,0,length,half,.075f);
            var original=Roads.Find(r=>r.Id==road.Id)??road;
            var gaps=Junctions(original,path);
            Route10LegacyGaugeGap(road,path,gaps);
            DkJunctionGap(road,path,length,gaps);
            bool shared=LogovoeShared(way);
            bool bridge=LogovoeBridge(way);
            bool shakhterov=ShakhterovSouth(way);
            // Verified paved sidewalk outside Shakhterov and along the west side
            // of the middle highway. No invented sidewalk in the tram median.
            bool outerWalk=shakhterov || (shared && (way==105161343 || way==1314423502));
            if(bridge || (!shared && !shakhterov))
                Strip(sidewalks,path,half+1.4f,.035f); // preserve unverified approach/deck
            var walkGaps=Route10WithApproach(gaps,Route10PairApproach(road,path,-1));
            foreach(var span in LogovoeOpen(length,walkGaps))
            {
                var piece=LogovoeSlice(path,distances,span.start,span.end);
                if(piece.Length<2)continue;
                if(outerWalk)
                {
                    BandAt(sidewalks,piece,span.start,span.end,.85f,.14f,-half-.85f);
                    BandAt(curbs,piece,span.start,span.end,.085f,.18f,-half-.08f);
                    if(fitted!=null)
                    {
                        fitted.Ribbon(curbs,span.start,span.end,-half,-half,.075f,.18f,false);
                        fitted.Ribbon(curbs,span.start,span.end,-half,-half,.18f,.075f,false);
                        continue;
                    }
                    for(int j=1;j<piece.Length;j++)
                    {
                        var right=Vector3.Cross(Vector3.up,piece[j]-piece[j-1]).normalized;
                        var a=piece[j-1]+right*half;var b=piece[j]+right*half;
                        curbs.Quad(a+Vector3.up*.075f,b+Vector3.up*.075f,b+Vector3.up*.18f,a+Vector3.up*.18f);
                        curbs.Quad(b+Vector3.up*.075f,a+Vector3.up*.075f,a+Vector3.up*.18f,b+Vector3.up*.18f);
                    }
                }
            }
            var paintGaps=Route10WithApproach(gaps,Route10PairApproach(road,path,0));
            foreach(var span in LogovoeOpen(length,paintGaps))
            {
                var piece=LogovoeSlice(path,distances,span.start,span.end);
                if(piece.Length<2)continue;
                // Visible edge paint; on the joined highway the inner edges are
                // represented by the single double centre line below instead.
                BandAt(lines,piece,span.start,span.end,.055f,.092f,-half+.22f);
                if(!shared)BandAt(lines,piece,span.start,span.end,.055f,.092f,half-.22f);
                for(float s=Mathf.Floor(span.start/LogovoePeriod)*LogovoePeriod;s<span.end;s+=LogovoePeriod)
                {
                    var dash=LogovoeSlice(path,distances,Mathf.Max(span.start,s),Mathf.Min(span.end,s+LogovoeDash));
                    if(dash.Length<2)continue;
                    for(int i=1;i<count;i++)BandAt(lines,dash,Mathf.Max(span.start,s),Mathf.Min(span.end,s+LogovoeDash),.065f,.096f,road.Width*i/count-half);
                }
            }
            return true;
        }

        // Make one clean double centre line on the joined main roadway, sampled
        // from the midpoint of the two OSM axes. Gaps at junctions are retained.
        private void LogovoeCenterLines(MeshBuffer lines)
        {
            foreach(var forward in Roads.Where(r=>LogovoeWay(r.Id)==105161343 || LogovoeWay(r.Id)==1314423502))
            {
                if(!LogovoeSelected(forward)||forward.Profile!=null)continue;
                var others=Roads.Where(r=>(LogovoeWay(r.Id)==85041826 || LogovoeWay(r.Id)==1314423504)&&
                    LogovoeSelected(r)&&r.Profile==null).ToArray();
                var dist=LogovoeDistances(forward.Points);
                var gaps=Junctions(forward,forward.Points);
                foreach(var span in LogovoeOpen(dist[^1],gaps))
                {
                    var mid=new List<Vector3>();
                    void Emit()
                    {
                        if(mid.Count>=2)
                        {
                            Strip(lines,mid.ToArray(),.055f,.101f,-.13f);
                            Strip(lines,mid.ToArray(),.055f,.101f,.13f);
                        }
                        mid.Clear();
                    }
                    int n=Mathf.Max(1,Mathf.CeilToInt((span.end-span.start)/3f));
                    for(int i=0;i<=n;i++)
                    {
                        var p=LogovoeAt(forward.Points,dist,Mathf.Lerp(span.start,span.end,(float)i/n));
                        float best=169f;Vector3 q=default;
                        foreach(var r in others)
                        for(int j=1;j<r.Points.Length;j++)
                        {
                            var a=r.Points[j-1];var v=r.Points[j]-a;
                            if(v.sqrMagnitude<.001f)continue;
                            var k=a+v*Mathf.Clamp01(Vector3.Dot(p-a,v)/v.sqrMagnitude);
                            float dd=(k-p).sqrMagnitude;
                            if(dd<best){best=dd;q=k;}
                        }
                        if(best>=169f || best<4f ||
                            (best>=81f && !Route10JoinedCenterAllowed((p+q)*.5f))) {Emit();continue;}
                        var centre=(p+q)*.5f;
                        if(mid.Count>0 && (mid[^1]-centre).sqrMagnitude>36f)Emit();
                        mid.Add(centre);
                    }
                    Emit();
                }
            }
        }

        // OSM tram tracks: exact editable axes from 309267478, 1193029063,
        // 311427342, 321885849. The raised approach and intersection track
        // connectors are deliberately not reconstructed until heights are known.
        private static readonly Vector2[][] LogovoeTram = {
            new Vector2[] {
                new(691.847f,1449.153f),
                new(535.534f,1158.518f),
                new(518.101f,1123.898f),
                new(392.779f,892.965f),
                new(323.868f,765.948f),
                new(268.937f,661.296f),
                new(246.748f,620.487f),
                new(212.432f,556.800f),
                new(54.134f,272.211f),
                new(48.335f,260.789f),
                new(43.334f,251.127f),
                new(38.237f,241.253f),
                new(30.472f,226.225f),
                new(-8.353f,150.048f),
                new(-14.778f,141.944f),
                new(-20.083f,137.881f),
                new(-27.133f,133.729f),
                new(-35.784f,129.788f),
                new(-180.328f,77.868f),
                new(-194.360f,72.826f),
                new(-200.715f,70.510f),
                new(-238.446f,56.807f),
                new(-478.549f,-30.157f),
                new(-501.142f,-38.305f),
                new(-515.635f,-41.756f),
                new(-538.949f,-46.554f),
                new(-828.626f,-98.195f),
                new(-960.859f,-122.107f),
                new(-990.655f,-128.619f),
            },
            new Vector2[] {
                new(-989.858f,-132.014f),
                new(-959.886f,-125.146f),
                new(-828.203f,-101.635f),
                new(-538.019f,-50.005f),
                new(-513.137f,-44.929f),
                new(-500.301f,-41.712f),
                new(-477.309f,-33.652f),
                new(-227.734f,57.107f),
                new(-199.431f,67.304f),
                new(-193.133f,69.564f),
                new(-178.962f,74.673f),
                new(-34.007f,126.894f),
                new(-25.350f,131.068f),
                new(-18.192f,135.465f),
                new(-12.501f,139.874f),
                new(-5.312f,148.679f),
                new(35.752f,228.418f),
                new(41.222f,239.683f),
                new(46.078f,249.691f),
                new(51.054f,259.376f),
                new(56.979f,270.719f),
                new(202.782f,531.308f),
                new(215.733f,554.986f),
                new(250.555f,618.494f),
                new(327.598f,764.512f),
                new(396.023f,891.105f),
                new(520.017f,1120.447f),
                new(538.677f,1158.696f),
                new(691.695f,1440.058f),
            },
            new Vector2[] {
                new(-1057.081f,-213.300f),
                new(-1059.693f,-221.215f),
                new(-1091.309f,-313.199f),
                new(-1138.886f,-461.978f),
                new(-1147.429f,-499.638f),
                new(-1151.071f,-519.909f),
                new(-1154.081f,-545.379f),
                new(-1156.313f,-589.295f),
                new(-1158.653f,-777.492f),
                new(-1161.214f,-821.486f),
                new(-1162.244f,-849.260f),
                new(-1165.476f,-866.671f),
                new(-1181.353f,-894.189f),
                new(-1223.739f,-948.669f),
                new(-1302.894f,-1056.282f),
                new(-1307.516f,-1062.594f),
                new(-1347.524f,-1120.692f),
                new(-1363.067f,-1136.388f),
                new(-1372.501f,-1144.915f),
                new(-1381.840f,-1151.661f),
                new(-1405.831f,-1162.248f),
                new(-1421.020f,-1167.725f),
                new(-1443.847f,-1182.864f),
                new(-1475.495f,-1221.058f),
                new(-1485.758f,-1235.908f),
                new(-1500.706f,-1258.985f),
                new(-1508.098f,-1273.924f),
                new(-1536.585f,-1341.373f),
                new(-1568.606f,-1413.230f),
            },
            new Vector2[] {
                new(-1564.629f,-1414.243f),
                new(-1534.384f,-1341.684f),
                new(-1507.023f,-1276.362f),
                new(-1498.815f,-1260.877f),
                new(-1483.576f,-1236.387f),
                new(-1474.414f,-1222.383f),
                new(-1442.228f,-1183.710f),
                new(-1420.444f,-1169.862f),
                new(-1403.093f,-1163.339f),
                new(-1380.816f,-1153.387f),
                new(-1364.407f,-1140.896f),
                new(-1344.160f,-1122.785f),
                new(-1303.153f,-1064.420f),
                new(-1298.929f,-1059.054f),
                new(-1276.127f,-1029.944f),
                new(-1219.780f,-952.164f),
                new(-1178.603f,-895.358f),
                new(-1162.763f,-867.706f),
                new(-1160.670f,-858.611f),
                new(-1159.089f,-850.106f),
                new(-1156.636f,-821.141f),
                new(-1154.239f,-787.433f),
                new(-1150.540f,-545.412f),
                new(-1147.650f,-525.787f),
                new(-1143.622f,-499.816f),
                new(-1134.226f,-462.212f),
                new(-1086.491f,-311.752f),
                new(-1052.996f,-219.434f),
                new(-1051.220f,-215.137f),
            },
        };

        private static bool LogovoeClip(Vector3 a,Vector3 b,float loX,float hiX,float loZ,float hiZ,
            out Vector3 start,out Vector3 end)
        {
            var d=b-a;float lo=0,hi=1;
            bool Edge(float p,float q)
            {
                if(Mathf.Abs(p)<.00001f)return q>=0;
                float r=q/p;
                if(p<0)lo=Mathf.Max(lo,r);else hi=Mathf.Min(hi,r);
                return lo<=hi;
            }
            bool valid=Edge(-d.x,a.x-loX)&&Edge(d.x,hiX-a.x)&&Edge(-d.z,a.z-loZ)&&Edge(d.z,hiZ-a.z)&&hi-lo>.00001f;
            start=a+d*lo;end=a+d*hi;return valid;
        }

        private IEnumerable<Vector3[]> LogovoeTrackPieces(Vector2[] track,int trackIndex)
        {
            var origin=CityData.Origin(Cell);
            var points=track.Select(p=>new Vector3(p.x,0,p.y)).ToArray();
            if(trackIndex<2)
            {
                // In reference-cell coordinates, do not overlap existing Raduga.
                var refOrigin=CityData.Origin(ReferenceCell);
                var local=points.Select(p=>p-refOrigin).ToArray();
                local=TrimLegacySouthStageTrack(Slice(local,-10000,0));
                local=ShiftLegacyMinersTrack(local,trackIndex);
                if(Cell==ReferenceCell && local.Length>=2)
                {
                    var north=Roads.Find(r=>r.Id==RadugaNorth);
                    var south=Roads.Find(r=>r.Id==RadugaSouth);
                    if(north!=null && south!=null)
                    {
                        var innerNorth=At(north,0,-north.Width*.5f,0);
                        var innerSouth=At(south,0,south.Width*.5f,0);
                        var axis=(innerNorth-innerSouth).normalized;
                        var target=(innerNorth+innerSouth)*.5f+axis*(trackIndex==0?-1.24f:1.24f);
                        var seam=local.OrderBy(p=>Mathf.Abs(Station(p))).First();
                        var delta=target-seam;
                        var joined=new List<Vector3>{local[0]};
                        for(int i=1;i<local.Length;i++)
                        {
                            int n=Mathf.Max(Station(local[i-1])>-20||Station(local[i])>-20?
                                Mathf.CeilToInt(Vector3.Distance(local[i-1],local[i])/4f):1,1);
                            for(int j=1;j<=n;j++)
                                joined.Add(Vector3.Lerp(local[i-1],local[i],(float)j/n));
                        }
                        local=joined.Select(p=>p+delta*Mathf.Clamp01(1+Station(p)/20f)).ToArray();
                    }
                }
                points=local.Select(p=>p+refOrigin).ToArray();
            }
            var run=new List<Vector3>();
            for(int i=1;i<points.Length;i++)
            {
                if(!LogovoeClip(points[i-1],points[i],origin.x,origin.x+CityData.CellSize,
                    origin.z,origin.z+CityData.CellSize,out var a,out var b))
                {
                    if(run.Count>=2)yield return run.ToArray();
                    run.Clear();continue;
                }
                a-=origin;b-=origin;
                if(run.Count>0 && (run[^1]-a).sqrMagnitude>.0001f)
                { if(run.Count>=2)yield return run.ToArray();run.Clear(); }
                if(run.Count==0)run.Add(a);
                run.Add(b);
            }
            if(run.Count>=2)yield return run.ToArray();
        }

        private void BuildLogovoeDetails(CityOverrides edits,Material[] materials,PhysicsMaterial[] physics,bool collision)
        {
            // Only chunks with route roads; no unrelated scenery or manual objects touched.
            if(!Roads.Any(r=>LogovoeLanes.ContainsKey(LogovoeWay(r.Id))))return;
            var centreLines=new MeshBuffer();
            LogovoeCenterLines(centreLines);
            AddMesh("Логовое · двойная осевая",centreLines,materials[4],false);
            if(!edits || edits.raduga==null || !edits.raduga.enabled || !edits.raduga.tramTracks)return;
            if(Roads.Any(r=>LogovoeLanes.ContainsKey(LogovoeWay(r.Id))&&LogovoeEdited(r.Id)&&!RadugaSouthMayContinueLegacyTrack(r)))return;
            var bed=new MeshBuffer();var gravel=new MeshBuffer();var ties=new MeshBuffer();
            var rails=new MeshBuffer();var wires=new MeshBuffer();
            var origin=CityData.Origin(Cell);
            float pavedUntil=(float)((86.1065-86.106)*111320*Math.Cos(55.387*Math.PI/180));
            float greenAfter=(float)((86.097-86.106)*111320*Math.Cos(55.387*Math.PI/180));
            for(int track=0;track<LogovoeTram.Length;track++)
            foreach(var piece in LogovoeTrackPieces(LogovoeTram[track],track))
            {
                var dist=LogovoeDistances(piece);
                if(dist[^1]<.02f)continue;
                // Leave any non-route branch intact; where №10 exists, avoid a second steel mesh.
                var uncovered=new List<Vector3>();
                void DrawLegacy()
                {
                    if(uncovered.Count>1)
                    {
                        var pts=uncovered.ToArray(); Strip(rails,pts,.033f,.105f,-.762f); Strip(rails,pts,.033f,.105f,.762f);
                    }
                    uncovered.Clear();
                }
                for(int j=1;j<piece.Length;j++)
                {
                    var p0=piece[j-1];var p1=piece[j];int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(p0,p1)/4f));
                    for(int k=0;k<n;k++)
                    {
                        var a=Vector3.Lerp(p0,p1,(float)k/n);var b=Vector3.Lerp(p0,p1,(float)(k+1)/n);
                        if(TramNetwork.CoversLegacy((a+b)*.5f+origin,b-a,1.35f)||TramNetwork.Covers((a+b)*.5f+origin,b-a,1.35f)){DrawLegacy();continue;}
                        if(uncovered.Count==0)uncovered.Add(a);
                        uncovered.Add(b);
                    }
                }
                DrawLegacy();
                if(edits.raduga.contactWires)
                    for(int j=1;j<piece.Length;j++)
                    {
                        var p0=piece[j-1];var p1=piece[j];int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(p0,p1)/4f));
                        for(int k=0;k<n;k++)
                        {
                            var a=Vector3.Lerp(p0,p1,(float)k/n);var b=Vector3.Lerp(p0,p1,(float)(k+1)/n);
                            if(!TramNetwork.CoversLegacy((a+b)*.5f+origin,b-a,1.35f))Tube(wires,a+Vector3.up*5.8f,b+Vector3.up*5.8f,.012f,5);
                        }
                    }
                // Different confirmed surfaces; the unknown transition stays neutral.
                int samples=Mathf.Max(1,Mathf.CeilToInt(dist[^1]/3f));
                for(int i=0;i<samples;i++)
                {
                    float a=dist[^1]*i/samples,b=dist[^1]*(i+1)/samples;
                    var span=LogovoeSlice(piece,dist,a,b);
                    var mid=LogovoeAt(piece,dist,(a+b)*.5f);
                    var tangent=(LogovoeAt(piece,dist,b)-LogovoeAt(piece,dist,a)).normalized;
                    // The corrected native stage-0 paired paths own their bedding. Don't leave
                    // old offset white strips under them; never mask true authored/deck stages.
                    if(TramNetwork.CoversLegacy(mid+origin,tangent,1.35f))continue;
                    float x=mid.x+origin.x;
                    if(track<2 && x>=pavedUntil)Strip(bed,span,1.42f,.069f);
                    else if(track>=2 || x<=greenAfter)Strip(gravel,span,1.15f,.035f);
                }
                for(float t=.35f;t<dist[^1]-.15f;t+=.72f)
                {
                    var p=LogovoeAt(piece,dist,t);float x=p.x+origin.x;
                    if(track<2&&x>greenAfter)continue;
                    var tangent=(LogovoeAt(piece,dist,t+.15f)-LogovoeAt(piece,dist,t-.15f)).normalized;
                    if(TramNetwork.CoversLegacy(p+origin,tangent,1.35f)||TramNetwork.Covers(p+origin,tangent,1.35f))continue;
                    var side=Vector3.Cross(tangent,Vector3.up)*1.03f;
                    Box(ties,p-side+Vector3.up*.037f,p+side+Vector3.up*.037f,.19f,.032f);
                }
            }
            AddMesh("Шахтёров южнее Радуги · основание трамвая",bed,materials[2],collision,physics[2],CityRoadKit.Tint(CityRoadKit.Style.Concrete),transform);
            AddMesh("Логовое · открытые рельсовые основания",gravel,materials[2],collision,physics[2],CityRoadKit.Tint(CityRoadKit.Style.Gravel),transform);
            AddMesh("Шахтёров — Логовое · шпалы",ties,materials[2],false,null,CityRoadKit.Tint(CityRoadKit.Style.Dark),transform);
            AddMesh("Шахтёров — Логовое · рельсы OSM",rails,materials[4],false,null,CityRoadKit.Tint(CityRoadKit.Style.Steel),transform);
            AddMesh("Шахтёров — Логовое · контактный провод",wires,materials[4],false,null,CityRoadKit.Tint(CityRoadKit.Style.Dark),transform);
        }
    }
}

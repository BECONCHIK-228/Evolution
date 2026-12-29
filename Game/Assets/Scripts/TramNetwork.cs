using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // One directed track per edge. A crossing without a common node is not a switch.
    public sealed class TramNetwork : ScriptableObject
    {
        public const string Resource = "Kemerovo/TramNetwork";
        public const float Gauge = 1.524f;
        public enum Bed { Asphalt, Concrete, Ballast, Grass, Depot, Separate }
        [Serializable]
        public sealed class Node
        {
            public Vector3 point;
            public bool second;
            // Keep an explicitly chosen route default after the boarding picker has
            // temporarily selected the native branch to position the first bogies.
            public bool configuredSwitchDefault;
        }
        [Serializable]
        public sealed class RoadCrossing
        {
            // Centre line and perpendicular road normal in world X/Z. Width is the
            // actual carriageway envelope. The finite extent prevents an unrelated
            // nearby turnout or parallel track from inheriting this grade crossing.
            public Vector2 point,normal;
            public float halfWidth,sine,top;
            public float Weight(Vector3 p)
            {
                var d=new Vector2(p.x,p.z)-point;
                float sn=Mathf.Max(.35f,sine);
                float fromRoad=(Mathf.Abs(Vector2.Dot(d,normal))-halfWidth)/sn;
                float fromLocal=d.magnitude-halfWidth/sn-.75f;
                return 1f-Mathf.SmoothStep(0f,1f,Mathf.Clamp01(Mathf.Max(fromRoad,fromLocal)/6f));
            }
        }

        [Serializable]
        public sealed class Edge
        {
            public int a, b;
            public int route, authoredStage;
            public RoadCrossing[] crossings;
            public Vector3 from, to; // control vectors relative to the endpoints
            public Bed bed;
            public float limit = 40, width = .07f, groove = .035f, spacing = .65f, rust = .55f;
            // Original chainage retains surveyed crossing/clearance details on the adopted ring.
            // These are not positioning handles: the native nodes and Beziers own the track.
            public float counterStart,counterEnd;
            public int counterBed;
            internal bool HasCounterProfile=>route==SouthernCounterLoop&&counterEnd>counterStart;
            public float surfaceTransition=3f;
            public float SurfaceTransition=>float.IsFinite(surfaceTransition)&&surfaceTransition>0?Mathf.Clamp(surfaceTransition,.5f,8f):3f;
            public bool Raised => bed is Bed.Ballast or Bed.Separate;
            public float RailHeight => Raised ? .23f : .034f;
            public Edge Copy() => (Edge)MemberwiseClone();
        }

        public List<Node> nodes = new();
        public List<Edge> edges = new();
        public int start;
        // Belongs to the native editable network, not an overlay. Original edges keep their IDs.
        // Generated route edges carry an explicit tag; ordinary tracks and later user work stay independent.
        public const int KemerovoRoute = 10;
        public const int SouthernCounterLoop = 1010;
        public bool HasRoute(int route) => edges.Exists(e => e.route == route);
        // Chunk-detail layers can be toggled by the author. Limit masking to the actual new route,
        // never the parallel road, junction branches or unrelated rail lines.
        Dictionary<Vector2Int,List<(Vector2 a,Vector2 b)>> routeCells;
        int indexedCount = -1;
        [NonSerialized] RailIndex bakedIndex;
        public void InvalidateCaches() { routeCells = null; indexedCount = -1; bakedIndex = null; }
        void OnValidate() => InvalidateCaches();

        // Build once per Bake (not per edge probe). Subsequent journey steps and the switch
        // overlay use direct adjacency. Keep the public editing API and arbitrary small fixtures.
        internal sealed class RailIndex
        {
            public readonly int[] first, second, before10, after10;
            public readonly bool[] raised;
            public readonly int count;
            public RailIndex(TramNetwork net)
            {
                int n=net.nodes.Count; count=net.edges.Count;
                first=new int[n]; second=new int[n]; before10=new int[n]; after10=new int[n]; raised=new bool[n];
                Array.Fill(first,-1);Array.Fill(second,-1);Array.Fill(before10,-1);Array.Fill(after10,-1);
                for(int i=0;i<count;i++)
                {
                    var e=net.edges[i];
                    if(first[e.a]<0)first[e.a]=i;else if(second[e.a]<0)second[e.a]=i;
                    if(e.Raised){raised[e.a]=true;raised[e.b]=true;}
                    if(e.route==KemerovoRoute||e.route==SouthernCounterLoop){if(before10[e.b]<0)before10[e.b]=i;if(after10[e.a]<0)after10[e.a]=i;}
                }
            }
        }
        static Vector2 Flat(Vector3 v) => new Vector2(v.x,v.z);
        static Vector2Int Key(Vector2 p) => new Vector2Int(Mathf.FloorToInt(p.x/32),Mathf.FloorToInt(p.y/32));
        public bool RouteNearby(Vector3 p, float tolerance=1.25f, Vector3 tangent=default)
        {
            if (routeCells == null || indexedCount != edges.Count)
            {
                routeCells = new Dictionary<Vector2Int,List<(Vector2,Vector2)>>(); indexedCount = edges.Count;
                foreach(var e in edges)
                {
                    if(e.route != KemerovoRoute) continue;
                    var a = Flat(nodes[e.a].point); var b = Flat(nodes[e.b].point);
                    var lo = Key(Vector2.Min(a,b) - Vector2.one*12); var hi = Key(Vector2.Max(a,b) + Vector2.one*12);
                    for(int i=lo.x;i<=hi.x;i++) for(int j=lo.y;j<=hi.y;j++)
                    {
                        var k = new Vector2Int(i,j);
                        if(!routeCells.TryGetValue(k,out var bins)) routeCells.Add(k,bins = new List<(Vector2,Vector2)>());
                        bins.Add((a,b));
                    }
                }
            }
            var pt=Flat(p); if (!routeCells.TryGetValue(Key(pt),out var candidates)) return false;
            Vector2 heading=Flat(tangent).normalized;
            foreach(var pair in candidates)
            {
                var d=pair.b-pair.a;
                if(heading.sqrMagnitude>.5f && Mathf.Abs(Vector2.Dot(d.normalized,heading))<.96f)continue;
                float t=Mathf.Clamp01(Vector2.Dot(pt-pair.a,d)/Mathf.Max(.000001f,d.sqrMagnitude));
                if((pair.a+t*d-pt).sqrMagnitude <= tolerance*tolerance)return true;
            }
            return false;
        }
        static TramNetwork sharedForCoverage;
        public static bool Covers(Vector3 position,Vector3 direction,float tolerance)
        {
            if(!sharedForCoverage) sharedForCoverage = Resources.Load<TramNetwork>(Resource);
            return sharedForCoverage && sharedForCoverage.RouteNearby(position,tolerance,direction);
        }

        public int AddPoint(Vector3 p)
        {
            nodes.Add(new Node { point = p });
            return nodes.Count - 1;
        }

        public int Connect(int a, int b, Edge settings)
        {
            if (a == b || Out(a, true) >= 0 || Vector3.Distance(nodes[a].point, nodes[b].point) < .1f)
                throw new ArgumentException("Нужны разные точки и свободный выход.");
            var edge = settings.Copy();
            edge.a = a;
            edge.b = b;
            edge.from = (nodes[b].point - nodes[a].point) / 3;
            edge.to = -edge.from;
            edges.Add(edge);
            return edges.Count - 1;
        }

        public int Out(int node, bool second = false)
        {
            if(bakedIndex!=null && bakedIndex.count==edges.Count && bakedIndex.first.Length==nodes.Count
                && (uint)node<(uint)nodes.Count) return second?bakedIndex.second[node]:bakedIndex.first[node];
            for (int i = 0; i < edges.Count; i++)
                if (edges[i].a == node)
                {
                    if (!second) return i;
                    second = false;
                }
            return -1;
        }

        public int Next(int node)
        {
            int branch = nodes[node].second ? Out(node, true) : -1;
            return branch >= 0 ? branch : Out(node);
        }

        public Vector3 Point(Edge e, float t)
        {
            var a = nodes[e.a].point;
            var b = nodes[e.b].point;
            float u = 1 - t;
            return u * u * u * a + 3 * u * u * t * (a + e.from) + 3 * u * t * t * (b + e.to) + t * t * t * b;
        }

        // De Casteljau split preserves the original curve and the original edge's index.
        public bool CanSmoothJoint(int node)
        {
            if(node<0||node>=nodes.Count)return false;
            int incoming=0,outgoing=0;
            foreach(var e in edges){if(e.b==node)incoming++;if(e.a==node)outgoing++;}
            return incoming==1&&outgoing==1;
        }

        // Match both cubic derivatives at an ordinary junction without moving its
        // surveyed coordinate or modifying a switch. Controls remain editable.
        public bool SmoothJoint(int node,float armFraction=.33f)
        {
            if(!CanSmoothJoint(node))return false;
            var incoming=edges.Find(e=>e.b==node);var outgoing=edges.Find(e=>e.a==node);
            var u=nodes[node].point-nodes[incoming.a].point;var v=nodes[outgoing.b].point-nodes[node].point;
            var direction=(u.normalized+v.normalized).normalized;
            if(direction.sqrMagnitude<.5f||u.magnitude<.11f||v.magnitude<.11f)return false;
            float f=Mathf.Clamp(armFraction,.15f,.45f);
            incoming.to=-direction*u.magnitude*f;outgoing.from=direction*v.magnitude*f;
            InvalidateCaches();return true;
        }

        // The two original native route axes are a stable ownership mask for the
        // pre-existing procedural road detail. Moving a Route 10 curve must not
        // resurrect the old steel, wire or ballast beneath the new editable line.
        // Stage 1/2/3 are intentionally excluded: their authored geometry remains.
        [Serializable] sealed class LegacyAxisSegment { public Vector2 a,b; }
        [Serializable] sealed class LegacyAxisData { public LegacyAxisSegment[] segments; }
        static Dictionary<Vector2Int,List<LegacyAxisSegment>> legacyRouteCells;
        static void BuildLegacyRouteIndex()
        {
            legacyRouteCells=new Dictionary<Vector2Int,List<LegacyAxisSegment>>();
            var asset=Resources.Load<TextAsset>("Kemerovo/Route10LegacyAxis");
            if(!asset)return;
            var data=JsonUtility.FromJson<LegacyAxisData>(asset.text);
            if(data?.segments==null)return;
            foreach(var pair in data.segments)
            {
                var lo=Key(Vector2.Min(pair.a,pair.b)-Vector2.one*12);
                var hi=Key(Vector2.Max(pair.a,pair.b)+Vector2.one*12);
                for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++)
                {
                    var key=new Vector2Int(x,z);
                    if(!legacyRouteCells.TryGetValue(key,out var list))legacyRouteCells.Add(key,list=new List<LegacyAxisSegment>());
                    list.Add(pair);
                }
            }
        }
        public static bool CoversLegacy(Vector3 position,Vector3 tangent,float tolerance)
        {
            if(!sharedForCoverage)sharedForCoverage=Resources.Load<TramNetwork>(Resource);
            if(!sharedForCoverage||!sharedForCoverage.HasRoute(KemerovoRoute))return false;
            if(legacyRouteCells==null)BuildLegacyRouteIndex();
            var p=Flat(position);var dir=Flat(tangent).normalized;
            if(!legacyRouteCells.TryGetValue(Key(p),out var list))return false;
            float limit=tolerance*tolerance;
            foreach(var item in list)
            {
                var v=item.b-item.a;
                if(dir.sqrMagnitude>.5f&&Mathf.Abs(Vector2.Dot(dir,v.normalized))<.96f)continue;
                float t=Mathf.Clamp01(Vector2.Dot(p-item.a,v)/Mathf.Max(.000001f,v.sqrMagnitude));
                if((p-item.a-t*v).sqrMagnitude<=limit)return true;
            }
            return false;
        }

        static Vector3 Horizontal(Vector3 p)=>new Vector3(p.x,0,p.z);
        bool PairFrame(int ia,int ib,out int[] ids,out Vector3[] dirs)
        {
            ids=null;dirs=null;
            if(ia==ib||ia<0||ib<0||ia>=edges.Count||ib>=edges.Count)return false;
            var a=edges[ia];var b=edges[ib];
            if(a.authoredStage!=0||b.authoredStage!=0)return false;
            var ca=Horizontal(nodes[a.b].point-nodes[a.a].point);
            var cb=Horizontal(nodes[b.b].point-nodes[b.a].point);
            if(ca.magnitude<1f||cb.magnitude<1f||Mathf.Abs(Vector3.Dot(ca.normalized,cb.normalized))<.90f)return false;
            bool reverse=Vector3.Dot(ca,cb)<0;
            ids=new[]{a.a,a.b,reverse?b.b:b.a,reverse?b.a:b.b};
            if(new HashSet<int>(ids).Count!=4)return false;
            var p0=nodes[ids[0]].point;var p1=nodes[ids[1]].point;
            var q0=nodes[ids[2]].point;var q1=nodes[ids[3]].point;
            if(Mathf.Abs(p0.y-q0.y)>.35f||Mathf.Abs(p1.y-q1.y)>.35f)return false;
            var common=Horizontal((p1+q1)-(p0+q0)).normalized;
            var n=Vector3.Cross(Vector3.up,common);
            float maxLong=Mathf.Clamp(Mathf.Min(ca.magnitude,cb.magnitude)*.35f,1f,3f);
            float s0=Vector3.Dot(q0-p0,n),s1=Vector3.Dot(q1-p1,n);
            if(s0*s1<=0||Mathf.Min(Mathf.Abs(s0),Mathf.Abs(s1))<1.6f||Mathf.Max(Mathf.Abs(s0),Mathf.Abs(s1))>9f||
                Mathf.Abs(Vector3.Dot(q0-p0,common))>maxLong||Mathf.Abs(Vector3.Dot(q1-p1,common))>maxLong)return false;
            // No switch or grade-crossing may silently inherit stale geometry.
            foreach(int id in ids)
            {
                int incoming=0,outgoing=0;
                foreach(var e in edges)
                {
                    if(e.a!=id&&e.b!=id)continue;
                    if(e.authoredStage!=0||e.crossings is {Length:>0})return false;
                    if(e.a==id)outgoing++;if(e.b==id)incoming++;
                }
                if(incoming>1||outgoing>1)return false;
            }
            var d0=Horizontal(a.from).normalized;var d1=Horizontal(-a.to).normalized;
            var e0=Horizontal(reverse?b.to:b.from).normalized;var e1=Horizontal(reverse?-b.from:-b.to).normalized;
            // For a reversed edge its endpoint control points backwards along
            // our chosen reference direction; use the corresponding signs.
            if(reverse){e0=Horizontal(b.to).normalized;e1=Horizontal(-b.from).normalized;}
            if(Vector3.Dot(d0,common)<0)d0=-d0;if(Vector3.Dot(d1,common)<0)d1=-d1;
            if(Vector3.Dot(e0,common)<0)e0=-e0;if(Vector3.Dot(e1,common)<0)e1=-e1;
            dirs=new[]{(d0+e0).normalized,(d1+e1).normalized};
            return dirs[0].sqrMagnitude>.5f&&dirs[1].sqrMagnitude>.5f&&Vector3.Dot(dirs[0],common)>.7f&&Vector3.Dot(dirs[1],common)>.7f;
        }
        public bool CanAlignPair(int edgeA,int edgeB)=>PairFrame(edgeA,edgeB,out _,out _);
        static Vector3 PairHandle(Vector3 original,Vector3 direction,float limit)
        {
            var old=Horizontal(original);if(old.sqrMagnitude<.000001f)return original;
            if(Vector3.Dot(old,direction)<0)direction=-direction;
            return direction*Mathf.Min(old.magnitude,limit)+Vector3.up*original.y;
        }
        static float PairCurveRadius(Vector3 a,Vector3 b,Vector3 u,Vector3 v)
        {
            a=Horizontal(a);b=Horizontal(b);var c=a+Horizontal(u);var d=b+Horizontal(v);
            float worst=0;
            for(int j=0;j<=32;j++)
            {
                float t=j/32f,q=1-t;
                var first=3*(q*q*(c-a)+2*q*t*(d-c)+t*t*(b-d));
                var second=6*(q*(d-2*c+a)+t*(b-2*d+c));
                float m=first.magnitude;if(m<.01f)return 0;
                worst=Mathf.Max(worst,Vector3.Cross(first,second).magnitude/(m*m*m));
            }
            return 1f/Mathf.Max(.000001f,worst);
        }
        // Undo is owned by the editor's BeginTrackEdit. Reject instead of editing
        // uncertain pairs, authored geometry, switches, or an adjacent sharp curve.
        // All four nodes keep their original Y; adjacent ordinary tangents track
        // the new shared pair direction without altering their other endpoints.
        public bool AlignPair(int edgeA,int edgeB,float spacing)
        {
            if(!PairFrame(edgeA,edgeB,out int[] ids,out Vector3[] dir))return false;
            spacing=Mathf.Clamp(spacing,2.9f,8f);
            var positions=new Dictionary<int,Vector3>();var tangents=new Dictionary<int,Vector3>();
            for(int j=0;j<2;j++)
            {
                int ia=ids[j],ib=ids[j+2];var a=nodes[ia].point;var b=nodes[ib].point;
                var n=Vector3.Cross(Vector3.up,dir[j]).normalized;
                if(Vector3.Dot(b-a,n)<0)n=-n;
                var mid=(a+b)*.5f;var pa=mid-n*spacing*.5f;var pb=mid+n*spacing*.5f;
                pa.y=a.y;pb.y=b.y;
                if(Vector3.Distance(pa,a)>2.8f||Vector3.Distance(pb,b)>2.8f)return false;
                positions[ia]=pa;positions[ib]=pb;tangents[ia]=dir[j];tangents[ib]=dir[j];
            }
            var edits=new Dictionary<int,(Vector3 from,Vector3 to)>();
            for(int i=0;i<edges.Count;i++)
            {
                var e=edges[i];bool start=positions.TryGetValue(e.a,out var a),end=positions.TryGetValue(e.b,out var b);
                if(!start&&!end)continue;
                if(!start)a=nodes[e.a].point;if(!end)b=nodes[e.b].point;
                float len=Horizontal(b-a).magnitude;if(len<.35f)return false;
                var u=start?PairHandle(e.from,tangents[e.a],len*.48f):e.from;
                var v=end?PairHandle(e.to,tangents[e.b],len*.48f):e.to;
                float before=PairCurveRadius(nodes[e.a].point,nodes[e.b].point,e.from,e.to);
                float after=PairCurveRadius(a,b,u,v);
                if(after<Mathf.Min(12f,before*.9f))return false;
                edits.Add(i,(u,v));
            }
            foreach(var p in positions)nodes[p.Key].point=p.Value;
            foreach(var p in edits){edges[p.Key].from=p.Value.from;edges[p.Key].to=p.Value.to;}
            InvalidateCaches();return true;
        }

        public int Split(int index, float t)
        {
            var e = edges[index];
            var a = nodes[e.a].point;
            var b = nodes[e.b].point;
            var p = Point(e, t);
            if (t <= 0 || t >= 1 || Vector3.Distance(p, a) < .1f || Vector3.Distance(p, b) < .1f)
                throw new ArgumentException("Слишком близко к концу участка.");
            var middle = Vector3.Lerp(a + e.from, b + e.to, t);
            var tail = e.Copy();
            if(e.HasCounterProfile){float middleS=Mathf.Lerp(e.counterStart,e.counterEnd,t);tail.counterStart=middleS;e.counterEnd=middleS;}
            tail.a = e.b = AddPoint(p);
            tail.from = Vector3.Lerp(middle, b + e.to * (1 - t), t) - p;
            tail.to *= 1 - t;
            e.from *= t;
            e.to = Vector3.Lerp(a + e.from, middle, t) - p;
            edges.Add(tail);
            return e.b;
        }

        public int Branch(int node, float radius, float degrees, Edge settings)
        {
            int main = Out(node);
            if (main < 0 || Out(node, true) >= 0) throw new ArgumentException("Стрелке нужен один выход.");
            var forward = Vector3.ProjectOnPlane(edges[main].from, Vector3.up).normalized;
            var right = Vector3.Cross(Vector3.up, forward);
            float angle = degrees * Mathf.Deg2Rad;
            var end = nodes[node].point + radius * (forward * Mathf.Abs(Mathf.Sin(angle)) +
                right * Mathf.Sign(angle) * (1 - Mathf.Cos(angle)));
            int index = Connect(node, AddPoint(end), settings);
            // A newly drawn turnout copies the physical profile, not the survey identity of the
            // main line. Otherwise a manual branch inside an authored stage would be invisible.
            edges[index].route=0; edges[index].authoredStage=0; edges[index].crossings=null;
            float arm = 4f / 3 * radius * Mathf.Tan(Mathf.Abs(angle) * .25f);
            edges[index].from = forward * arm;
            edges[index].to = -(Quaternion.Euler(0, degrees, 0) * forward) * arm;
            return index;
        }

        public int Lay(IList<Vector3> points, float offset, Edge settings, int source = -1, int target = -1)
        {
            var ids = new List<int>();
            for (int i = 0; i < points.Count; i++)
            {
                var tangent = points[Mathf.Min(i + 1, points.Count - 1)] - points[Mathf.Max(i - 1, 0)];
                var point = points[i] + Vector3.Cross(Vector3.up, tangent).normalized * offset;
                int id = i == 0 ? source : i == points.Count - 1 ? target : -1;
                if (id >= 0) point = nodes[id].point;
                if (ids.Count > 0 && Vector3.Distance(nodes[ids[^1]].point, point) < .15f) continue;
                ids.Add(id >= 0 ? id : AddPoint(point));
            }
            int first = edges.Count;
            for (int i = 1; i < ids.Count; i++)
            {
                int a = ids[i - 1], b = ids[i];
                var edge = edges[Connect(a, b, settings)];
                float arm = edge.from.magnitude;
                if (i > 1) edge.from = (nodes[b].point - nodes[ids[i - 2]].point).normalized * arm;
                else if (source >= 0)
                {
                    var previous = edges.Find(e => e.b == a);
                    if (previous != null) edge.from = -previous.to.normalized * arm;
                }
                if (i + 1 < ids.Count) edge.to = (nodes[a].point - nodes[ids[i + 1]].point).normalized * arm;
                else if (target >= 0 && Out(target) >= 0) edge.to = -edges[Out(target)].from.normalized * arm;
            }
            return first < edges.Count ? first : -1;
        }

        public sealed class Curve
        {
            public readonly Vector3[] points;
            public readonly float[] distances;
            readonly float[] crossing;
            readonly TramCounterProfile.Sample[] counter;
            internal TramCounterProfile.Sample CounterAtPoint(int i)=>counter==null?default:counter[i];
            internal TramCounterProfile.Sample CounterAt(float metres)
            {
                if(counter==null)return default;
                int i=Array.BinarySearch(distances,metres);if(i>=0)return counter[i];
                i=Mathf.Clamp(~i,1,points.Length-1);
                return TramCounterProfile.Sample.Between(counter[i-1],counter[i],Mathf.InverseLerp(distances[i-1],distances[i],metres));
            }
            public float CrossingAtPoint(int i)=>crossing==null?0:crossing[i];
            public float CrossingAt(float metres)
            {
                if(crossing==null)return 0;
                int i=Array.BinarySearch(distances,metres);
                if(i>=0)return crossing[i];
                i=Mathf.Clamp(~i,1,points.Length-1);
                return Mathf.Lerp(crossing[i-1],crossing[i],Mathf.InverseLerp(distances[i-1],distances[i],metres));
            }
            public float Length => distances[^1];
            public float radius = float.PositiveInfinity, grade;
            public Curve(TramNetwork map, Edge e) : this(map,e,new RailIndex(map)) { }
            internal Curve(TramNetwork map, Edge e, RailIndex graph)
            {
                float span = e.from.magnitude + e.to.magnitude +
                    Vector3.Distance(map.nodes[e.a].point + e.from, map.nodes[e.b].point + e.to);
                bool cross=e.crossings is {Length:>0};
                int n = Mathf.Clamp(Mathf.CeilToInt(span / (cross||e.HasCounterProfile ? .30f : .8f)), 8, 8192);
                if(e.HasCounterProfile)counter=new TramCounterProfile.Sample[n+1];
                if(cross||counter!=null)crossing=new float[n+1];
                points = new Vector3[n + 1];
                distances = new float[n + 1];
                // Both the mesh and the bogies use the same six-metre transition.
                bool RaisedAt(int node) => graph.raised[node];
                float Approach(int node, bool incoming)
                {
                    if(e.Raised) return 6f;
                    if(RaisedAt(node)) return 0f;
                    if(e.route!=KemerovoRoute&&e.route!=SouthernCounterLoop) return 6f;
                    float dist=0;
                    for(int j=0;j<20 && dist<6;j++)
                    {
                        int id=incoming?graph.before10[node]:graph.after10[node];
                        if(id<0)break;
                        var next=map.edges[id];
                        if(next.Raised)return dist;
                        dist+=Vector3.Distance(map.nodes[next.a].point,map.nodes[next.b].point);
                        node=incoming?next.a:next.b;
                    }
                    return 6f;
                }
                float startGap = Approach(e.a,true), endGap = Approach(e.b,false);
                for (int i = 0; i <= n; i++)
                {
                    points[i] = map.Point(e, (float)i / n);
                    if (i > 0) distances[i] = distances[i - 1] + Vector3.Distance(points[i - 1], points[i]);
                }
                float linearLength=distances[n];
                for (int i = 0; i <= n; i++)
                {
                    float approach = Mathf.Min(6f,Mathf.Min(startGap + distances[i], endGap + linearLength - distances[i]));
                    float nativeBase=points[i].y;
                    points[i].y += Mathf.SmoothStep(.23f - e.RailHeight, 0, approach / 6f);
                    if(cross)
                    {
                        float weight=0,top=0;
                        foreach(var road in e.crossings)
                        {
                            float w=road.Weight(points[i]);
                            if(w>weight){weight=w;top=road.top;}
                        }
                        crossing[i]=weight;
                        // Keep the native survey and Bezier handles intact. Both the
                        // vehicle and mesh share this continuous railhead elevation.
                        // Interpolate over 6 m OUTSIDE the paved road envelope.
                        if(weight>0)points[i].y=Mathf.Lerp(points[i].y,top-e.RailHeight,weight);
                    }
                    if(counter!=null)
                    {
                        var section=TramCounterProfile.Read(e,(float)i/n,points[i]);counter[i]=section;
                        crossing[i]=Mathf.Lerp(crossing[i],section.crossing,section.weight);
                        points[i].y=Mathf.Lerp(points[i].y,nativeBase+(section.top-.1f)-e.RailHeight,section.weight);
                    }
                    if (i == 0) continue;
                    var segment = points[i] - points[i - 1];
                    distances[i] = distances[i - 1] + segment.magnitude;
                    grade = Mathf.Max(grade, Mathf.Abs(segment.y) / Mathf.Max(.001f, Vector3.ProjectOnPlane(segment, Vector3.up).magnitude));
                    if (i < 2) continue;
                    float angle = Vector3.Angle(points[i - 1] - points[i - 2], segment) * Mathf.Deg2Rad;
                    if (angle > .001f) radius = Mathf.Min(radius, segment.magnitude / angle);
                }
            }

            public Vector3 At(float metres)
            {
                int i = Array.BinarySearch(distances, metres);
                if (i >= 0) return points[i];
                i = Mathf.Clamp(~i, 1, points.Length - 1);
                return Vector3.Lerp(points[i - 1], points[i], Mathf.InverseLerp(distances[i - 1], distances[i], metres));
            }
            internal float ParameterAt(float metres)
            {
                int i=Array.BinarySearch(distances,metres);
                if(i>=0)return (float)i/(points.Length-1);
                i=Mathf.Clamp(~i,1,points.Length-1);
                return (i-1+Mathf.InverseLerp(distances[i-1],distances[i],metres))/(points.Length-1);
            }
            public Vector3 Direction(float s) => (At(s + .25f) - At(s - .25f)).normalized;
        }

        public Curve[] Bake()
        {
            bakedIndex=new RailIndex(this);
            var result=new Curve[edges.Count]; for(int i=0;i<edges.Count;i++)result[i]=new Curve(this,edges[i],bakedIndex);
            return result;
        }
    }

    // The front chooses the next edge once. The rear follows that exact route, including in reverse.
    public sealed class TramJourney
    {
        public const float Length = 13;
        public readonly TramNetwork map;
        public readonly TramNetwork.Curve[] curves;
        readonly List<int> trail = new();
        public float nose, speed;
        public int Current => trail[^1];
        public int Ahead => map.edges[Current].b;
        public float Remaining => curves[Current].Length - nose;
        public bool reverse;
        public float LastMove { get; private set; }

        public TramJourney(TramNetwork network, int start)
        {
            map = network;
            curves = map.Bake();
            trail.Add(start);
            Advance(Length);
            if (Available() < Length - .001f) throw new ArgumentException("От старта нужно не менее 13 м непрерывного пути.");
        }

        float Available()
        {
            float sum = nose;
            for (int i = trail.Count - 2; i >= 0 && sum < Length + 1; i--) sum += curves[trail[i]].Length;
            return sum;
        }

        int Locate(float back,out float s)
        {
            s=nose-back; int i=trail.Count-1;
            while(s<0 && i>0)s+=curves[trail[--i]].Length;
            return trail[i];
        }

        public Vector3 Behind(float back)
        {
            int index=Locate(back,out float s);
            return curves[index].At(s) + Vector3.up * map.edges[index].RailHeight;
        }

        // Visual target of the collector head; independent of the driving physics.
        // Match Route10ContactWires' surveyed base + 5.70 m (legacy flat wire is 5.80 m).
        // Other editable tracks use the same nominal height; they may not have a contact line.
        public Vector3 ContactBehind(float back)
        {
            int i=Locate(back,out float s);
            return map.Point(map.edges[i],curves[i].ParameterAt(s))+Vector3.up*5.70f;
        }

        public bool Locked(int node)
        {
            float d = nose;
            for (int i = trail.Count - 1; i >= 0 && d <= Length + .5f; i--)
            {
                if (map.edges[trail[i]].a == node) return true;
                if (i > 0) d += curves[trail[i - 1]].Length;
            }
            return false;
        }

        public int SwitchAhead(out float distance)
        {
            int node = Ahead;
            distance = Remaining;
            for (int i = 0; i < map.edges.Count && distance <= 250; i++)
            {
                if (map.Out(node, true) >= 0) return node;
                int next = map.Out(node);
                if (next < 0) break;
                distance += curves[next].Length;
                node = map.edges[next].b;
            }
            return -1;
        }

        public bool Choose(int node, bool right)
        {
            if (node < 0 || Locked(node)) return false;
            int first = map.Out(node), second = map.Out(node, true);
            if (second < 0) return false;
            var dir = curves[first].Direction(0);
            float side = Vector3.Dot(Vector3.Cross(Vector3.up, dir), curves[second].At(6) - curves[first].At(6));
            map.nodes[node].second = right == (side >= 0);
            return true;
        }

        public void Advance(float delta)
        {
            LastMove = 0;
            if (delta < 0)
            {
                float left = -delta;
                while (left > 0)
                {
                    float step = Mathf.Min(Mathf.Min(left, nose), Mathf.Max(0, Available() - Length));
                    nose -= step;
                    LastMove -= step;
                    left -= step;
                    if (nose <= .00001f && trail.Count > 1)
                    {
                        trail.RemoveAt(trail.Count - 1);
                        nose = curves[Current].Length;
                    }
                    else if (step < .00001f) break;
                }
            }
            else
            {
                int guard = 0;
                while (delta > 0 && guard++ <= map.edges.Count + 1)
                {
                    float step = Mathf.Min(delta, Remaining);
                    nose += step;
                    LastMove += step;
                    delta -= step;
                    if (delta <= 0) break;
                    int next = map.Next(Ahead);
                    if (next < 0) break;
                    trail.Add(next);
                    nose = 0;
                }
            }
        }

        public void Tick(float dt, bool throttle, bool brake, bool emergency)
        {
            float slope = (Behind(0).y - Behind(Length).y) / Length;
            float sign = reverse ? -1 : 1;
            float accel = emergency ? -3.2f : brake ? -1.5f : (throttle ? 1.12f : -.07f) - speed * .008f - 9.81f * slope * sign;
            speed = Mathf.Clamp(speed + accel * dt, 0, TramDriver.NormalMaxSpeed);
            float delta = sign * speed * dt;
            Advance(delta);
            if (Mathf.Abs(LastMove - delta) > .0001f) speed = 0;
        }
    }
}

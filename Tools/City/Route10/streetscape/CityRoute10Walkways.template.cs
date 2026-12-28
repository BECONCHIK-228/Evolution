// Route 10 local sidewalk links. Imported OSM/KMC junction geometry; short inferred joining paths only.
// Native actual road/sidewalk mesh buffers decide whether a proposed gap exists and is safe.
using System;
using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        private sealed class R10WalkJoin
        {
            public readonly Vector2Int cell;
            public readonly float width;
            public readonly int type; // 0 ordinary corner, 1 crossing approach, 2 road fillet
            public readonly Vector2 proof;
            public readonly Vector2[] path;
            public R10WalkJoin(int x,int z,float w,int t,float px,float pz,params Vector2[] v)
            { cell=new(x,z);width=w;type=t;proof=new(px,pz);path=v; }
        }
        private static readonly R10WalkJoin[] route10WalkJoins = {
__ROWS__
        };
        // Map flat horizontal triangle coverage once per chunk, using the actual
        // edited/styled roads renderer output, not a second approximate road mesh.
        private sealed class R10WalkSurface
        {
            struct Tri { public Vector3 a,b,c; public Tri(Vector3 a,Vector3 b,Vector3 c){this.a=a;this.b=b;this.c=c;} }
            readonly Dictionary<Vector2Int,List<Tri>> grid=new();
            static Vector2Int K(float x,float z) => new(Mathf.FloorToInt(x/8f),Mathf.FloorToInt(z/8f));
            public R10WalkSurface(MeshBuffer mesh){Add(mesh);}
            public void Add(MeshBuffer mesh)
            {
                for(int i=0;i+2<mesh.Triangles.Count;i+=3)
                {
                    var a=mesh.Vertices[mesh.Triangles[i]]; var b=mesh.Vertices[mesh.Triangles[i+1]]; var c=mesh.Vertices[mesh.Triangles[i+2]];
                    var n=Vector3.Cross(b-a,c-a);
                    if(Mathf.Abs(n.y)<.001f || Mathf.Abs(n.y)<Mathf.Max(Mathf.Abs(n.x),Mathf.Abs(n.z)))continue;
                    if(Mathf.Min(a.y,b.y,c.y)>.45f || Mathf.Max(a.y,b.y,c.y)<-.05f)continue;
                    var lo=K(Mathf.Min(a.x,b.x,c.x),Mathf.Min(a.z,b.z,c.z));var hi=K(Mathf.Max(a.x,b.x,c.x),Mathf.Max(a.z,b.z,c.z));
                    var tr=new Tri(a,b,c);
                    for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++)
                    {
                        var k=new Vector2Int(x,z);
                        if(!grid.TryGetValue(k,out var l))grid[k]=l=new();
                        l.Add(tr);
                    }
                }
            }
            public bool Height(Vector2 p,out float h)
            {
                h=float.NegativeInfinity;
                if(!grid.TryGetValue(K(p.x,p.y),out var l))return false;
                foreach(var t in l)
                {
                    var a=t.a;var b=t.b;var c=t.c;
                    float xx=p.x-a.x,zz=p.y-a.z;
                    float dx1=b.x-a.x,dz1=b.z-a.z,dx2=c.x-a.x,dz2=c.z-a.z;
                    float det=dx1*dz2-dz1*dx2;
                    if(Mathf.Abs(det)<.00001f)continue;
                    float u=(xx*dz2-zz*dx2)/det,v=(dx1*zz-dz1*xx)/det;
                    if(u<-.0002f||v<-.0002f||u+v>1.0002f)continue;
                    float y=a.y+(b.y-a.y)*u+(c.y-a.y)*v;
                    if(y<.025f||y>.40f)continue;
                    h=Mathf.Max(h,y);
                }
                return h>float.NegativeInfinity;
            }
        }
        private static Vector2 R10W2(Vector3 p)=>new(p.x,p.z);
        // Native Strip uses mitered offset sections; tight curves can otherwise fold
        // the inside boundary over itself. The emitted quad must be convex, with
        // both edges progressing along each centreline segment. Validate the same
        // miter math as Strip before constructing render/collision triangles.
        private static bool R10WalkStripValid(IReadOnlyList<Vector2> p,float half)
        {
            float Cross(Vector2 a,Vector2 b)=>a.x*b.y-a.y*b.x;
            Vector2 Side(Vector2 a,Vector2 b){var v=(b-a).normalized;return new(-v.y,v.x);}
            var left=new Vector2[p.Count];var right=new Vector2[p.Count];
            for(int i=0;i<p.Count;i++)
            {
                var previous=Side(p[Mathf.Max(0,i-1)],p[i]);var next=Side(p[i],p[Mathf.Min(p.Count-1,i+1)]);
                var side=(previous+next).normalized;
                if(side.sqrMagnitude<.5f)return false;
                var edge=side*(half/Mathf.Max(.45f,Mathf.Max(Vector2.Dot(side,previous),Vector2.Dot(side,next))));
                left[i]=p[i]-edge;right[i]=p[i]+edge;
            }
            for(int i=1;i<p.Count;i++)
            {
                var dir=(p[i]-p[i-1]).normalized;
                if(Vector2.Dot(left[i]-left[i-1],dir)<.012f||Vector2.Dot(right[i]-right[i-1],dir)<.012f)return false;
                var a=left[i-1];var b=right[i-1];var c=right[i];var d=left[i];
                if(Cross(b-a,c-a)>=-.00002f||Cross(c-a,d-a)>=-.00002f||
                   Cross(c-b,d-b)>=-.00002f||Cross(d-c,a-c)>=-.00002f)return false;
            }
            // No non-neighbouring boundary edges may cross, either within the
            // turn or a narrow S-shaped return. A folded strip is never emitted.
            var ring=new List<Vector2>(left);for(int i=right.Length-1;i>=0;i--)ring.Add(right[i]);
            for(int i=0;i<ring.Count;i++)for(int j=i+2;j<ring.Count;j++)
            {
                int next=(i+1)%ring.Count,other=(j+1)%ring.Count;if(other==i)continue;
                var a=ring[i];var b=ring[next];var c=ring[j];var d=ring[other];
                if(Cross(b-a,c-a)*Cross(b-a,d-a)<0&&Cross(d-c,a-c)*Cross(d-c,b-c)<0)return false;
            }
            return true;
        }
        private void BuildRoute10WalkwayConnections(MeshBuffer walks,MeshBuffer streets,Material[] materials,PhysicsMaterial[] physics,bool collision)
        {
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net||!net.HasRoute(10))return;
            bool any=false;foreach(var w in route10WalkJoins)if(w.cell==Cell){any=true;break;}
            if(!any)return;
            var pavement=new R10WalkSurface(streets);
            var sidewalk=new R10WalkSurface(walks);
            // Custom finishes are included in actual occupancy, but never changed.
            foreach(var pair in styled)
            {
                if(pair.Key.index==2)sidewalk.Add(pair.Value);
                else if(pair.Key.index==3)pavement.Add(pair.Value);
            }
            var result=new MeshBuffer();var origin=CityData.Origin(Cell);var origin2=R10W2(origin);
            foreach(var w in route10WalkJoins)
            {
                if(w.cell!=Cell || w.path.Length<2)continue;
                if(w.type==2&&!pavement.Height(w.proof-origin2,out _))continue;
                var ps=new List<Vector2>();foreach(var v in w.path)ps.Add(v-origin2);
                // Round a sharp corner modestly; authored fillets already follow their exact arc.
                if(w.type==0&&ps.Count==3)
                {
                    var a=ps[0];var b=ps[1];var c=ps[2];float extent=Mathf.Min(.4f,Mathf.Min(Vector2.Distance(a,b),Vector2.Distance(b,c))*.24f);
                    if(extent>.06f)
                    {
                        var m=b+(a-b).normalized*extent;var n=b+(c-b).normalized*extent;
                        var rounded=new List<Vector2>{a,m};
                        for(int k=1;k<5;k++){float t=k/5f;rounded.Add(Vector2.Lerp(Vector2.Lerp(m,b,t),Vector2.Lerp(b,n,t),t));}
                        rounded.Add(n);rounded.Add(c);
                        // A short 90-degree pedestrian corner needs an ordinary
                        // miter, not an impossible inside curve below half-width.
                        if(R10WalkStripValid(rounded,w.width/2))ps=rounded;
                    }
                }
                var head=ps[0];var tail=ps[^1];
                if(pavement.Height(head,out _)||pavement.Height(tail,out _))continue;
                if(!sidewalk.Height(tail,out float endY))continue;
                bool firstWalk=sidewalk.Height(head,out float startY);
                if(!firstWalk&&w.type!=1)continue;
                if(!firstWalk)
                {
                    // A zebra feeder is only allowed if its head really touches the asphalt edge.
                    var back=(head-ps[1]).normalized;bool roadNear=false;
                    for(float t=.10f;t<=.66f;t+=.10f)
                        if(pavement.Height(head+back*t,out float y)){startY=y;roadNear=true;break;}
                    if(!roadNear)continue;
                }
                // Independent check that this proposal actually repairs a gap.
                // Already joined sidewalks and fully paved crossing approaches remain untouched.
                bool missing=false;int missingCount=0;float length=0;
                for(int i=1;i<ps.Count;i++)
                {
                    float d=Vector2.Distance(ps[i-1],ps[i]);if(d<.001f)continue;
                    length+=d;
                    int count=Mathf.Max(1,Mathf.CeilToInt(d/.30f));var s=(ps[i]-ps[i-1]).normalized;var r=new Vector2(s.y,-s.x);
                    for(int j=0;j<=count;j++)
                    {
                        var p=Vector2.Lerp(ps[i-1],ps[i],(float)j/count);
                        foreach(float lat in new[]{-.30f,0f,.30f})
                        {
                            var q=p+r*(w.width*lat);
                            if(!sidewalk.Height(q,out _)&&!pavement.Height(q,out _)){missing=true;missingCount++;}
                        }
                    }
                }
                if(!missing||missingCount<2||length<.30f)continue;
                if(Mathf.Abs(startY-endY)>.20f||Mathf.Abs(startY-endY)>length*.16f)continue;
                var path=new Vector3[ps.Count];float at=0;
                for(int i=0;i<ps.Count;i++)
                {
                    if(i>0)at+=Vector2.Distance(ps[i-1],ps[i]);
                    path[i]=new Vector3(ps[i].x,Mathf.Lerp(startY,endY,at/length)+.003f,ps[i].y);
                }
                // Check the *rendered* strip (including its miter corners), not only the centreline.
                // If a neighbouring curb/road is tighter than expected, try a narrower walk and
                // otherwise skip rather than covering the asphalt or altering a protected path.
                MeshBuffer trial=null;
                for(float width=w.width;width>=.84f;width-=.12f)
                {
                    if(!R10WalkStripValid(ps,width/2))continue;
                    var b=new MeshBuffer();Strip(b,path,width/2,0);
                    bool clear=true;
                    for(int i=0;i+2<b.Triangles.Count&&clear;i+=3)
                    {
                        var a=b.Vertices[b.Triangles[i]];var bb=b.Vertices[b.Triangles[i+1]];var c=b.Vertices[b.Triangles[i+2]];
                        int N=Mathf.Max(2,Mathf.CeilToInt(Mathf.Max(Vector3.Distance(a,bb),Vector3.Distance(bb,c),Vector3.Distance(c,a))/.22f));
                        for(int u=0;u<=N&&clear;u++)for(int v=0;v<=N-u;v++)
                        {
                            var p=R10W2(a+(bb-a)*((float)u/N)+(c-a)*((float)v/N));
                            // Tiny tolerance only at a direct zebra ramp's road seam.
                            if(pavement.Height(p,out _) && (w.type!=1||Vector2.Distance(p,head)>.20f))
                            {clear=false;break;}
                        }
                    }
                    if(clear){trial=b;break;}
                }
                if(trial==null)continue;
                for(int i=0;i+2<trial.Triangles.Count;i+=3)
                    result.Triangle(trial.Vertices[trial.Triangles[i]],trial.Vertices[trial.Triangles[i+1]],trial.Vertices[trial.Triangles[i+2]],true);
                sidewalk.Add(trial); // no duplicate overlapping strips from neighbouring candidates.
            }
            AddMesh("Трамвай №10 · примыкания тротуаров",result,materials[2],collision,physics[2]);
        }
    }
}

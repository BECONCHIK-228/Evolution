using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // Independent versioned overlay. Source roads, manual edits and history remain intact.
    public sealed class CityGroundClearance : ScriptableObject
    {
        public const string Resource="Kemerovo/GroundClearance";
        [Flags] public enum Layer { Roads=1, Walks=2, Curbs=4, Markings=8, Paint=16, All=31 }
        [Serializable] public sealed class Stamp
        {
            public Vector2 center;
            public float radius=5;
            public bool square;
            // Width and length are full metres for new rectangles. Old saves have
            // zero in both fields and retain their original 2*radius square.
            public float width,length,rotation;
            public float Width=>square&&width>0?width:radius*2;
            public float Length=>square&&length>0?length:radius*2;
            public float ShortRadius=>Mathf.Min(Width,Length)*.5f;
            public Layer layers=Layer.All;
            public bool Valid=>float.IsFinite(center.x)&&float.IsFinite(center.y)&&float.IsFinite(radius)&&radius>=.25f&&radius<=80f&&
                float.IsFinite(width)&&float.IsFinite(length)&&float.IsFinite(rotation)&&(!square||Width>=.5f&&Width<=160f&&Length>=.5f&&Length<=160f)&&layers!=0;
            public Rect Footprint
            {
                get
                {
                    if(!square)return Rect.MinMaxRect(center.x-radius,center.y-radius,center.x+radius,center.y+radius);
                    float a=rotation*Mathf.Deg2Rad,c=Mathf.Abs(Mathf.Cos(a)),s=Mathf.Abs(Mathf.Sin(a));
                    float x=(Width*c+Length*s)*.5f,z=(Width*s+Length*c)*.5f;
                    return Rect.MinMaxRect(center.x-x,center.y-z,center.x+x,center.y+z);
                }
            }
            public bool Same(Stamp other)=>other!=null&&square==other.square&&layers==other.layers&&
                center==other.center&&Mathf.Abs(Width-other.Width)<.00001f&&Mathf.Abs(Length-other.Length)<.00001f&&
                (!square||Mathf.Abs(Mathf.DeltaAngle(rotation,other.rotation))<.00001f);
            public Vector2[] Polygon()
            {
                if(square)
                {
                    float a=rotation*Mathf.Deg2Rad;var u=new Vector2(Mathf.Cos(a),Mathf.Sin(a))*Width*.5f;
                    var v=new Vector2(-Mathf.Sin(a),Mathf.Cos(a))*Length*.5f;
                    return new[]{center-u-v,center+u-v,center+u+v,center-u+v};
                }
                // 32 sides at the requested radius; preview and clipping use this identical polygon.
                const int N=32;var result=new Vector2[N];
                for(int i=0;i<N;i++){float a=i*2*Mathf.PI/N;result[i]=center+new Vector2(Mathf.Cos(a),Mathf.Sin(a))*radius;}
                return result;
            }
        }
        public List<Stamp> stamps=new();

        internal sealed class Prepared
        {
            internal Stamp stamp;internal Vector2[] polygon;internal Rect box;internal int order,visit;
        }
        // Per-operation spatial buckets. A tiny brush need not be compared with
        // every stamp ever saved. Large masks have a bounded overflow bucket.
        internal sealed class StampIndex
        {
            const float CellSize=8f;
            readonly Dictionary<long,List<Prepared>> bins=new();
            readonly List<Prepared> all=new(),wide=new();
            int visit;
            static long Key(int x,int z)=>((long)x<<32)^(uint)z;
            static int Cell(float f)=>Mathf.FloorToInt(f/CellSize);
            static bool Hits(Rect a,Rect b)=>a.xMin<=b.xMax&&a.xMax>=b.xMin&&a.yMin<=b.yMax&&a.yMax>=b.yMin;
            internal StampIndex(IEnumerable<Stamp> stamps,Layer layer)
            {
                foreach(var s in stamps)
                {
                    if(s==null||!s.Valid||(s.layers&layer)==0)continue;
                    var p=new Prepared{stamp=s,polygon=s.Polygon(),box=s.Footprint,order=all.Count};all.Add(p);
                    int x0=Cell(p.box.xMin),x1=Cell(p.box.xMax),z0=Cell(p.box.yMin),z1=Cell(p.box.yMax);
                    if((long)(x1-x0+1)*(z1-z0+1)>64){wide.Add(p);continue;}
                    for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++)
                    {long key=Key(x,z);if(!bins.TryGetValue(key,out var v))bins[key]=v=new();v.Add(p);}
                }
            }
            internal void Query(Rect b,List<Prepared> result)
            {
                result.Clear();
                int mark=++visit;
                void Add(Prepared p){if(p.visit!=mark&&Hits(b,p.box)){p.visit=mark;result.Add(p);}}
                int x0=Cell(b.xMin),x1=Cell(b.xMax),z0=Cell(b.yMin),z1=Cell(b.yMax);
                if((long)(x1-x0+1)*(z1-z0+1)>64){foreach(var p in all)Add(p);return;}
                foreach(var p in wide)Add(p);
                for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++)
                    if(bins.TryGetValue(Key(x,z),out var candidates))foreach(var p in candidates)Add(p);
                if(result.Count>1)result.Sort((a,c)=>a.order.CompareTo(c.order));
            }
        }

        // Conservative bound of every actual native cubic, not only its control nodes.
        // Never allow a surface mask to remove pavement supporting an active rail.
        public static bool RailsProtected(Stamp s,TramNetwork n)
        {
            if(!n)return false;
            Rect r=s.Footprint;
            r.xMin-=3.5f;r.yMin-=3.5f;r.xMax+=3.5f;r.yMax+=3.5f;
            foreach(var e in n.edges)
            {
                if(e.a<0||e.a>=n.nodes.Count||e.b<0||e.b>=n.nodes.Count)continue;
                var a=n.nodes[e.a].point;var b=n.nodes[e.b].point;var p=a+e.from;var q=b+e.to;
                float loX=Mathf.Min(Mathf.Min(a.x,b.x),Mathf.Min(p.x,q.x)),hiX=Mathf.Max(Mathf.Max(a.x,b.x),Mathf.Max(p.x,q.x));
                float loZ=Mathf.Min(Mathf.Min(a.z,b.z),Mathf.Min(p.z,q.z)),hiZ=Mathf.Max(Mathf.Max(a.z,b.z),Mathf.Max(p.z,q.z));
                if(hiX>=r.xMin&&loX<=r.xMax&&hiZ>=r.yMin&&loZ<=r.yMax)return true;
            }
            return false;
        }
    }
}

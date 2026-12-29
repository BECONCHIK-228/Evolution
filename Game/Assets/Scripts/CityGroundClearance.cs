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
            public Layer layers=Layer.All;
            public bool Valid=>float.IsFinite(center.x)&&float.IsFinite(center.y)&&float.IsFinite(radius)&&radius>=.5f&&radius<=80f&&layers!=0;
            public Rect Footprint=>Rect.MinMaxRect(center.x-radius,center.y-radius,center.x+radius,center.y+radius);
            public Vector2[] Polygon()
            {
                if(square)return new[]{center+new Vector2(-radius,-radius),center+new Vector2(radius,-radius),
                    center+new Vector2(radius,radius),center+new Vector2(-radius,radius)};
                // Circumscribed polygon stays at the requested radius at the handles.
                const int N=32;var result=new Vector2[N];
                for(int i=0;i<N;i++){float a=i*2*Mathf.PI/N;result[i]=center+new Vector2(Mathf.Cos(a),Mathf.Sin(a))*radius;}
                return result;
            }
        }
        public List<Stamp> stamps=new();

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

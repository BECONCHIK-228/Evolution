using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed class CityYardPlan : ScriptableObject
    {
        public const string Resource="Kemerovo/YardPlan";
        public enum Tool { Walk, Tile, Road, Fence, Mark, Curb }
        public enum Finish { Mineral, Paving, Rose, Tan, Square, Concrete, Asphalt, Worn, Gravel, Dirt, Sand, Rubber, Grass }
        public enum Line { Solid, Broken, Double, Crossing, Parking }
        public enum Barrier { Rail, Picket, Cross }
        [Serializable]
        public sealed class Item
        {
            public string id;
            public Tool tool;
            public Finish finish;
            public Line line;
            public Barrier fence;
            public List<Vector3> points=new();
            public float width=2,length=4,angle,level=.12f,repeat=4;
            public float stroke=.12f,dash=3,gap=1.5f,height=.9f,spacing=2.4f,barStep=.16f;
            public Color color=Color.white;
            public int smoothing;
            public CityOverrides.CurbSpec left,right;
            public Vector3 Along=>Quaternion.Euler(0,angle,0)*Vector3.right;
            public Vector3 Across=>Vector3.Cross(Along,Vector3.up);
            public bool Tile=>tool==Tool.Tile;
            public bool Strip=>tool==Tool.Walk||tool==Tool.Road||Tile;
            public Vector3[] Route()
            {
                if(Tile&&points.Count>0)return new[]{points[0]-Along*(length/2),points[0]+Along*(length/2)};
                var path=points.ToArray();
                bool closed=Closed(path);
                for(int pass=0;pass<Mathf.Clamp(smoothing,0,3)&&path.Length>2;pass++)
                {
                    if(closed)
                    {
                        // Smooth the closing corner exactly like every other one.
                        var ring=new Vector3[(path.Length-1)*2+1];
                        for(int i=1;i<path.Length;i++)
                        {
                            ring[(i-1)*2]=Vector3.Lerp(path[i-1],path[i],.25f);
                            ring[(i-1)*2+1]=Vector3.Lerp(path[i-1],path[i],.75f);
                        }
                        ring[^1]=ring[0];path=ring;
                    }
                    else
                    {
                        var q=new Vector3[path.Length*2];
                        q[0]=path[0];q[^1]=path[^1];
                        for(int i=1;i<path.Length;i++)
                        {
                            q[i*2-1]=Vector3.Lerp(path[i-1],path[i],.25f);
                            q[i*2]=Vector3.Lerp(path[i-1],path[i],.75f);
                        }
                        path=q;
                    }
                }
                return path;
            }
            static Vector3 Flat(Vector3 v)=>new Vector3(v.x,0,v.z);
            public static bool Closed(Vector3[] path)=>path.Length>=4&&(Flat(path[0]-path[^1])).sqrMagnitude<1e-8f;
            public static Vector3 OffsetAt(Vector3[] path,int i)
            {
                bool closed=Closed(path);
                var a=i==0?(closed?path[^2]:path[0]):path[i-1];
                var b=i==path.Length-1?(closed?path[1]:path[^1]):path[i+1];
                var last=Vector3.Cross(Flat(path[i]-a).normalized,Vector3.up);
                var next=Vector3.Cross(Flat(b-path[i]).normalized,Vector3.up);
                var m=(last+next).normalized;
                return m/Mathf.Max(.35f,Mathf.Max(Vector3.Dot(m,last),Vector3.Dot(m,next)));
            }
            public bool Valid()
            {
                if(points==null||points.Count<(Tile?1:2)||points.Count>512||Tile&&points.Count!=1)return false;
                bool In(float v,float a,float b)=>v>=a&&v<=b;
                if(!In(width,.1f,40)||!In(length,.1f,80)||!In(level,.005f,.45f)||!In(repeat,.1f,40)||
                    !In(height,.2f,3)||!In(spacing,.4f,8)||!In(barStep,.08f,1)||!In(stroke,.03f,1)||
                    !In(dash,.1f,20)||!In(gap,.05f,20)||!float.IsFinite(angle))return false;
                float total=0;
                for(int i=0;i<points.Count;i++)
                {
                    if(!float.IsFinite(points[i].sqrMagnitude))return false;
                    if(i==0)continue;
                    float distance=Flat(points[i]-points[i-1]).magnitude;
                    if(distance<.08f)return false;
                    total+=distance;
                    if(i>1&&Vector3.Dot(Flat(points[i]-points[i-1]).normalized,Flat(points[i-1]-points[i-2]).normalized)<-.96f)return false;
                }
                return total<=2048;
            }
            readonly struct LaneQuad
            {
                public readonly int index;
                readonly Vector2 a,b,c,d,lo,hi;
                internal LaneQuad(int idx,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
                {
                    index=idx;this.a=new(a.x,a.z);this.b=new(b.x,b.z);
                    this.c=new(c.x,c.z);this.d=new(d.x,d.z);
                    lo=Vector2.Min(Vector2.Min(this.a,this.b),Vector2.Min(this.c,this.d));
                    hi=Vector2.Max(Vector2.Max(this.a,this.b),Vector2.Max(this.c,this.d));
                }
                Vector2 P(int i)=>i switch {0=>a,1=>b,2=>c,_=>d};
                public float Min(int axis)=>lo[axis];
                public float Max(int axis)=>hi[axis];
                public bool Folds()
                {
                    for(int i=0;i<4;i++)
                    {
                        var e=P((i+1)%4)-P(i);var f=P((i+2)%4)-P((i+1)%4);
                        if(e.y*f.x-e.x*f.y<=1e-7f)return true;
                    }
                    return false;
                }
                bool SeparatedByOwnEdges(LaneQuad other)
                {
                    for(int i=0;i<4;i++)
                    {
                        var p=P(i);var edge=P((i+1)%4)-p;
                        // All four other vertices outside or exactly on a clockwise edge.
                        float limit=-.0001f*edge.magnitude;bool apart=true;
                        for(int j=0;j<4;j++)
                        {
                            var v=other.P(j)-p;
                            if(edge.x*v.y-edge.y*v.x<limit){apart=false;break;}
                        }
                        if(apart)return true;
                    }
                    return false;
                }
                public bool Overlaps(LaneQuad other)=>lo.x<other.hi.x&&hi.x>other.lo.x&&lo.y<other.hi.y&&hi.y>other.lo.y
                    &&!SeparatedByOwnEdges(other)&&!other.SeparatedByOwnEdges(this);
            }

            // The broad-phase and accurate footprint test run on Apply, not on every
            // Scene repaint or streaming rebuild. Separate records may intentionally meet.
            public bool CanPlace(out string reason)
            {
                reason=null;
                if(!Valid()){reason="Проверь размеры и точки: шаг от 8 см, до 512 точек и 2048 м, без разворота на месте.";return false;}
                if(Tile||points.Count==2)return true;
                var path=Route();
                bool closed=Closed(path);
                if(closed&&Vector3.Dot(Flat(path[1]-path[0]).normalized,Flat(path[^1]-path[^2]).normalized)<-.96f)
                {reason="У замыкающей точки получился разворот. Отодвинь соседние точки.";return false;}
                float lo,hi;
                if(Strip){lo=-width*.5f-right.Safe().width;hi=width*.5f+left.Safe().width;}
                else if(tool==Tool.Curb){hi=left.Safe().width*.5f;lo=-hi;}
                else if(tool==Tool.Fence){hi=.036f;lo=-hi;}
                else {hi=line==Line.Double?stroke*1.5f:line==Line.Crossing||line==Line.Parking?width*.5f:stroke*.5f;lo=-hi;}
                if(hi-lo<.001f){reason="Выбери профиль бордюра.";return false;}
                var quads=new LaneQuad[path.Length-1];
                var off=OffsetAt(path,0);
                float minX=path[0].x,maxX=minX,minZ=path[0].z,maxZ=minZ;
                for(int i=1;i<path.Length;i++)
                {
                    var endOff=OffsetAt(path,i);
                    quads[i-1]=new LaneQuad(i-1,path[i-1]+off*lo,path[i-1]+off*hi,path[i]+endOff*hi,path[i]+endOff*lo);
                    if(quads[i-1].Folds())
                    {reason="На повороте края перекрываются. Увеличь радиус или уменьши ширину.";return false;}
                    minX=Mathf.Min(minX,path[i].x);maxX=Mathf.Max(maxX,path[i].x);
                    minZ=Mathf.Min(minZ,path[i].z);maxZ=Mathf.Max(maxZ,path[i].z);
                    off=endOff;
                }
                int axis=maxX-minX>=maxZ-minZ?0:1;
                Array.Sort(quads,(a,b)=>a.Min(axis).CompareTo(b.Min(axis)));
                for(int i=0;i<quads.Length;i++)
                    for(int j=i+1;j<quads.Length&&quads[j].Min(axis)<quads[i].Max(axis);j++)
                    {
                        int diff=Math.Abs(quads[i].index-quads[j].index);
                        if(diff==1||closed&&diff==quads.Length-1)continue;
                        if(quads[i].Overlaps(quads[j]))
                        {reason="Линия пересекает сама себя. Разведи точки или оформи пересечение отдельными участками.";return false;}
                    }
                return true;
            }
            public Bounds Area()
            {
                var bounds=new Bounds(points[0],Vector3.zero);
                foreach(var p in points)bounds.Encapsulate(p);
                bounds.Expand(2*(Tile?length*.5f+width*.5f+1:2*width+6));
                return bounds;
            }
        }
        public List<Item> items=new();

        // Signed rectangle test on all four separating axes. Edge contact is
        // permitted; overlapping interiors at the same elevation would z-fight.
        public bool OverlapsTile(Item next,Vector3 centre)=>OverlapsTile(next,centre,next.Along,next.Across,next.level);
        bool OverlapsTile(Item next,Vector3 centre,Vector3 axis,Vector3 cross,float level)
        {
            if(!next.Tile)return false;
            foreach(var o in items)
            {
                if(o==null||!o.Tile||o.points==null||o.points.Count!=1||(!string.IsNullOrEmpty(next.id)&&o.id==next.id)||Mathf.Abs(level-o.level)>.001f)continue;
                var delta=o.points[0]-centre;delta.y=0;
                float reach=(next.length+next.width+o.length+o.width)*.5f;
                if(Mathf.Abs(delta.x)>reach||Mathf.Abs(delta.z)>reach)continue;
                var oa=o.Along;var ob=o.Across;
                bool Outside(Vector3 a)=>Mathf.Abs(Vector3.Dot(delta,a))>=
                    .5f*(next.length*Mathf.Abs(Vector3.Dot(axis,a))+next.width*Mathf.Abs(Vector3.Dot(cross,a))+
                         o.length*Mathf.Abs(Vector3.Dot(oa,a))+o.width*Mathf.Abs(Vector3.Dot(ob,a)))-.002f;
                if(!Outside(axis)&&!Outside(cross)&&!Outside(oa)&&!Outside(ob))return true;
            }
            return false;
        }

        // For a tile the target is its centre, not the mouse point at the seam.
        public bool Snap(Item next,ref Vector3 target,float distance)
        {
            var targetCopy=target;
            float best=distance*distance;
            Vector3 result=target;
            Item matched=null;
            foreach(var other in items)
            {
                if(other==null||!string.IsNullOrEmpty(next.id)&&other.id==next.id||other.points==null||other.points.Count==0)continue;
                void Try(Vector3 point, Vector3? seam=null)
                {
                    float Sq(Vector3 diff)=>diff.x*diff.x+diff.z*diff.z;
                    float d=Sq(targetCopy-point);
                    if(seam.HasValue)d=Mathf.Min(d,Sq(targetCopy-seam.Value));
                    if(d>best)return;
                    if(next.Tile&&OverlapsTile(next,point,other.Along,other.Across,other.level))return;
                    best=d;result=point;matched=other;
                }
                if(other.Tile)
                {
                    if(next.Tile)
                    {
                        for(int sign=-1;sign<=1;sign+=2)
                        {
                            void Edge(Vector3 normal,Vector3 tangent,float span,float nextSpan,float edgeLength,float nextEdge)
                            {
                                // Slide on a long edge, but align centres and ends inside
                                // the magnet radius. The shorter side remains fully supported.
                                float extent=Mathf.Abs(edgeLength-nextEdge)*.5f;
                                float t=Mathf.Clamp(Vector3.Dot(targetCopy-other.points[0],tangent),-extent,extent);
                                if(Mathf.Abs(t)<=distance)t=0;
                                else if(extent-Mathf.Abs(t)<=distance)t=Mathf.Sign(t)*extent;
                                var seam=other.points[0]+normal*(sign*span*.5f)+tangent*t;
                                Try(seam+normal*(sign*nextSpan*.5f),seam);
                            }
                            Edge(other.Along,other.Across,other.length,next.length,other.width,next.width);
                            Edge(other.Across,other.Along,other.width,next.width,other.length,next.length);
                        }
                    }
                    else
                    {
                        foreach(var p in other.Route())Try(p);
                        Try(other.points[0]+other.Across*(other.width*.5f));
                        Try(other.points[0]-other.Across*(other.width*.5f));
                    }
                }
                else if(!next.Tile)foreach(var p in other.points)Try(p);
            }
            if(matched==null)return false;
            target=result;
            if(next.Tile){next.angle=matched.angle;next.level=matched.level;}
            return true;
        }
    }
}

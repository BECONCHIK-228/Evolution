using System;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;
using Stamp=Panos.City.CityGroundClearance.Stamp;
using Layer=Panos.City.CityGroundClearance.Layer;

namespace Panos.CityEditor
{
    // Scene-only cache. Vertices are indexed once per actual displayed mesh;
    // hover never changes meshes, collision, asset history or city tiles.
    internal sealed class CityGroundClearPreview
    {
        const float CellSize=8f;
        readonly Dictionary<int,Triangles> cache=new();
        readonly List<CityChunk.GroundPreviewSource> sources=new();
        readonly List<Vector3[]> stroke=new(),hover=new(),queued=new();
        int strokeCount,queueCount=-1,lastRevision=-1,lastScene=-1;
        Stamp lastHover;
        struct Triangle{public Layer layer;public Vector3 a,b,c;public Rect bounds;public int visit;}
        sealed class Triangles
        {
            public MeshFilter filter;public Mesh mesh;public Matrix4x4 matrix;
            readonly List<Triangle> triangles=new();
            readonly Dictionary<long,List<int>> bins=new();
            readonly List<int> wide=new();
            int visit;
            public Triangles(MeshFilter f,Mesh m,Layer[] faces)
            {
                filter=f;mesh=m;matrix=f.transform.localToWorldMatrix;
                var vertices=m.vertices.Select(v=>matrix.MultiplyPoint3x4(v)).ToArray();
                int face=0;
                for(int sm=0;sm<m.subMeshCount;sm++)
                {
                    if(m.GetTopology(sm)!=MeshTopology.Triangles)continue;
                    var ts=m.GetTriangles(sm);
                    for(int i=0;i<ts.Length;i+=3,face++)
                    {
                        Layer layer=faces==null?Layer.All:faces[face];
                        if(layer==0)continue;
                        var a=vertices[ts[i]];var b=vertices[ts[i+1]];var c=vertices[ts[i+2]];
                        if(Mathf.Min(a.y,Mathf.Min(b.y,c.y))<-.30f||Mathf.Max(a.y,Mathf.Max(b.y,c.y))>.50f)continue;
                        var r=Rect.MinMaxRect(Mathf.Min(a.x,Mathf.Min(b.x,c.x)),Mathf.Min(a.z,Mathf.Min(b.z,c.z)),Mathf.Max(a.x,Mathf.Max(b.x,c.x)),Mathf.Max(a.z,Mathf.Max(b.z,c.z)));
                        int n=triangles.Count;triangles.Add(new Triangle{layer=layer,a=a,b=b,c=c,bounds=r});
                        int x0=Cell(r.xMin),x1=Cell(r.xMax),z0=Cell(r.yMin),z1=Cell(r.yMax);
                        if((long)(x1-x0+1)*(z1-z0+1)>64){wide.Add(n);continue;}
                        for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++)
                        {
                            long k=Key(x,z);if(!bins.TryGetValue(k,out var v))bins[k]=v=new();v.Add(n);
                        }
                    }
                }
            }
            public void Intersections(Stamp stamp,List<Vector3[]> result)
            {
                int mark=++visit;Rect r=stamp.Footprint;var polygon=stamp.Polygon();
                void Try(int i)
                {
                    var t=triangles[i];if((t.layer&stamp.layers)==0||t.visit==mark||!Hits(t.bounds,r))return;t.visit=mark;triangles[i]=t;
                    var p=new List<Vector3>{t.a,t.b,t.c};
                    for(int e=0;e<polygon.Length&&p.Count>=3;e++)p=Clip(p,polygon[e],polygon[(e+1)%polygon.Length]);
                    if(p.Count>=3&&Area(p)&&!BoundarySliver(p,polygon))
                    {
                        // Draw just over the real removed face, no opaque fill over
                        // unselected roads/buildings or a protected tram corridor.
                        for(int j=0;j<p.Count;j++)p[j]+=Vector3.up*.016f;
                        result.Add(p.ToArray());
                    }
                }
                int x0=Cell(r.xMin),x1=Cell(r.xMax),z0=Cell(r.yMin),z1=Cell(r.yMax);
                if((long)(x1-x0+1)*(z1-z0+1)>1024){for(int i=0;i<triangles.Count;i++)Try(i);return;}
                foreach(int i in wide)Try(i);
                for(int z=z0;z<=z1;z++)for(int x=x0;x<=x1;x++)if(bins.TryGetValue(Key(x,z),out var v))foreach(int i in v)Try(i);
            }
        }
        static int Cell(float f)=>Mathf.FloorToInt(f/CellSize);
        static long Key(int x,int z)=>((long)x<<32)^(uint)z;
        static bool Hits(Rect a,Rect b)=>a.xMin<=b.xMax&&a.xMax>=b.xMin&&a.yMin<=b.yMax&&a.yMax>=b.yMin;
        static float Plane(Vector2 a,Vector2 b,Vector3 p)=>(b.x-a.x)*(p.z-a.y)-(b.y-a.y)*(p.x-a.x);
        static List<Vector3> Clip(List<Vector3> input,Vector2 a,Vector2 b)
        {
            var result=new List<Vector3>(input.Count+1);var prev=input[^1];float old=Plane(a,b,prev);bool keep=old>=0;
            foreach(var p in input)
            {
                float d=Plane(a,b,p);bool now=d>=0;
                if(now!=keep&&Mathf.Abs(old-d)>1e-12f)result.Add(Vector3.LerpUnclamped(prev,p,Mathf.Clamp01(old/(old-d))));
                if(now)result.Add(p);prev=p;old=d;keep=now;
            }
            return result;
        }
        // A shared cut edge rounded twice (chunk/world) can reappear as
        // a hairline when intersected with exactly the same stamp. Ignore only
        // faces entirely on a stamp edge within the float precision at this site.
        static bool BoundarySliver(List<Vector3> p,Vector2[] polygon)
        {
            float tolerance=Mathf.Max(1,Mathf.Max(Mathf.Abs(p[0].x),Mathf.Abs(p[0].z)))*2.4e-7f;
            for(int i=0;i<polygon.Length;i++)
            {
                var a=polygon[i];var b=polygon[(i+1)%polygon.Length];
                float limit=(b-a).magnitude*tolerance;
                bool edge=true;
                foreach(var v in p)if(Mathf.Abs(Plane(a,b,v))>limit){edge=false;break;}
                if(edge)return true;
            }
            return false;
        }
        static bool Area(List<Vector3> p)
        {for(int i=1;i+1<p.Count;i++)if(Vector3.Cross(p[i]-p[0],p[i+1]-p[0]).sqrMagnitude>1e-12f)return true;return false;}

        public void ClearStroke(){stroke.Clear();strokeCount=0;lastHover=null;hover.Clear();}
        Material fill;
        public void Reset(){if(fill)UnityEngine.Object.DestroyImmediate(fill);fill=null;cache.Clear();ClearStroke();queued.Clear();queueCount=-1;lastRevision=-1;lastScene=-1;}
        void Add(CityWorld w,Stamp stamp,List<Vector3[]> output)
        {
            if(!w||stamp==null||!stamp.Valid)return;
            sources.Clear();foreach(var ch in w.LoadedChunks)if(ch)ch.GroundClearPreviewSources(stamp.Footprint,stamp.layers,sources);
            foreach(var source in sources)
            {
                int id=source.filter.GetInstanceID();
                if(!cache.TryGetValue(id,out var t)||t.filter!=source.filter||t.mesh!=source.mesh||t.matrix!=source.filter.transform.localToWorldMatrix)
                    cache[id]=t=new Triangles(source.filter,source.mesh,source.faces);
                t.Intersections(stamp,output);
            }
            // Drop destroyed/stale meshes when streaming, without holding them alive.
            if(cache.Count>48)foreach(int id in cache.Where(p=>!p.Value.filter||!p.Value.mesh||p.Value.mesh!=p.Value.filter.sharedMesh).Select(p=>p.Key).ToArray())cache.Remove(id);
        }
        internal int Measure(CityWorld w,Stamp stamp)
        {var o=new List<Vector3[]>();Add(w,stamp,o);return o.Count;}
        public void Draw(CityWorld w,Stamp current,bool safe,IReadOnlyList<Stamp> pending,IReadOnlyList<Stamp> applyQueue,int revision)
        {
            if(!w)return;
            // At a stationary cursor, a tile can arrive after streaming/reload.
            // Recompute the intersection once if the actual displayed tile set changes.
            int sceneHash=w.GetInstanceID();
            unchecked{foreach(var ch in w.LoadedChunks)if(ch)sceneHash=sceneHash*31+ch.GetInstanceID();}
            if(sceneHash!=lastScene){lastScene=sceneHash;lastRevision=-1;}
            if(revision!=lastRevision){stroke.Clear();strokeCount=0;hover.Clear();lastHover=null;queued.Clear();queueCount=-1;lastRevision=revision;}
            if(strokeCount>pending.Count)ClearStroke();
            for(int i=strokeCount;i<pending.Count;i++)Add(w,pending[i],stroke);
            strokeCount=pending.Count;
            if(queueCount!=applyQueue.Count)
            {queued.Clear();foreach(var s in applyQueue)Add(w,s,queued);queueCount=applyQueue.Count;}
            if(safe&&current!=null)
            {
                if(lastHover==null||!lastHover.Same(current))
                {hover.Clear();Add(w,current,hover);lastHover=current;}
            }
            else{lastHover=null;hover.Clear();}
            if(queued.Count+stroke.Count+hover.Count==0)return;
            // Each intersection is convex. Fill it directly so narrow fragments
            // do not lose their interiors to per-polygon antialiasing.
            if(!fill)
            {
                var shader=Shader.Find("Hidden/Internal-Colored");
                if(!shader)return;
                fill=new Material(shader){hideFlags=HideFlags.HideAndDontSave};
                fill.SetInt("_SrcBlend",(int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                fill.SetInt("_DstBlend",(int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                fill.SetInt("_Cull",(int)UnityEngine.Rendering.CullMode.Off);
                fill.SetInt("_ZWrite",0);
                fill.SetInt("_ZTest",(int)UnityEngine.Rendering.CompareFunction.LessEqual);
            }
            if(!fill.SetPass(0))return;
            GL.Begin(GL.TRIANGLES);
            try
            {
                GL.Color(new Color(.35f,.78f,.24f,.84f));
                DrawFaces(queued);DrawFaces(stroke);DrawFaces(hover);
            }
            finally{GL.End();}
        }
        static void DrawFaces(List<Vector3[]> polygons)
        {
            foreach(var p in polygons)
                for(int i=1;i+1<p.Length;i++)
                {
                    GL.Vertex(p[0]);GL.Vertex(p[i]);GL.Vertex(p[i+1]);
                }
        }
    }
}

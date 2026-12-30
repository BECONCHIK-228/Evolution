using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Layer=Panos.City.CityGroundClearance.Layer;
using Tool=Panos.City.CityYardPlan.Tool;
using Finish=Panos.City.CityYardPlan.Finish;
using Line=Panos.City.CityYardPlan.Line;
using Style=Panos.City.CityOverrides.CurbStyle;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // Clip at the same planes as streaming. UVs are projected before localising
        // to the chunk so that the texture phase is shared across separate tiles.
        sealed class YardBatch
        {
            readonly List<Vector3> pos=new();
            readonly List<Vector2> uv=new();
            readonly List<int> indices=new();
            readonly Vector3 origin;
            readonly Vector3[] one=new Vector3[12],two=new Vector3[12];
            public YardBatch(Vector3 origin){this.origin=origin;}

            static int Clip(Vector3[] src,Vector3[] dst,int n,int axis,float sign,float border)
            {
                if(n==0)return 0;
                int count=0;
                var prev=src[n-1];
                float d=(prev[axis]-border)*sign;
                for(int i=0;i<n;i++)
                {
                    var p=src[i];float h=(p[axis]-border)*sign;
                    if((d<0)!=(h<0))
                    {
                        var cross=Vector3.LerpUnclamped(prev,p,d/(d-h));cross[axis]=border;
                        dst[count++]=cross;
                    }
                    if(h>=0)dst[count++]=p;
                    prev=p;d=h;
                }
                return count;
            }
            public void Quad(Vector3 a,Vector3 b,Vector3 c,Vector3 d,float repeat=1)
            {
                one[0]=a-origin;one[1]=b-origin;one[2]=c-origin;one[3]=d-origin;
                const int size=CityData.CellSize;
                // A vertical face exactly on a streaming boundary belongs to its
                // solid's side, rather than both chunks (coplanar colliders/flicker).
                for(int axis=0;axis<=2;axis+=2)
                {
                    float x=one[0][axis];
                    if((x==0||x==size)&&one[1][axis]==x&&one[2][axis]==x&&one[3][axis]==x)
                    {
                        float dir=Vector3.Cross(b-a,c-a)[axis];
                        if(x==0&&dir>0||x==size&&dir<0)return;
                    }
                }
                int n=Clip(one,two,4,0,1,0);
                n=Clip(two,one,n,0,-1,size);
                n=Clip(one,two,n,2,1,0);
                n=Clip(two,one,n,2,-1,size);
                if(n<3)return;
                var normal=Vector3.Cross(b-a,c-a).normalized;
                bool side=Mathf.Abs(normal.y)<.5f;
                int first=pos.Count;
                for(int i=0;i<n;i++)
                {
                    var p=one[i]+origin;
                    pos.Add(one[i]);
                    uv.Add((side?new Vector2(Mathf.Abs(normal.x)>.7f?p.z:p.x,p.y):new Vector2(p.x,p.z))/repeat);
                }
                for(int i=1;i<n-1;i++)
                {
                    if(Vector3.Cross(one[i]-one[0],one[i+1]-one[0]).sqrMagnitude<1e-14f)continue;
                    indices.Add(first);indices.Add(first+i);indices.Add(first+i+1);
                }
            }

            public void Beam(Vector3 a,Vector3 b,float size)
            {
                var t=(b-a).normalized;
                var u=Vector3.Cross(t,Mathf.Abs(t.y)>.999f?Vector3.right:Vector3.up).normalized*size*.5f;
                var v=Vector3.Cross(t,u);
                Quad(a-u-v,a-u+v,a+u+v,a+u-v);
                Quad(b-u-v,b+u-v,b+u+v,b-u+v);
                for(int k=0;k<4;k++)
                {
                    Quad(a-u-v,a+u-v,b+u-v,b-u-v);
                    (u,v)=(v,-u);
                }
            }

            public Mesh Make(bool normalMapped)
            {
                if(indices.Count==0)return null;
                var m=new Mesh{name="Двор",indexFormat=pos.Count>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                m.SetVertices(pos);m.SetUVs(0,uv);m.SetTriangles(indices,0);m.RecalculateNormals();
                if(normalMapped)m.RecalculateTangents();
                return m;
            }
        }

        // A finish changes visual response, not the existing surface/physics category.
        static (int mat,string map,Color tint) YardLook(Finish finish)=>
            (finish switch {Finish.Asphalt=>3,Finish.Worn=>9,Finish.Gravel=>10,
                Finish.Dirt=>8,Finish.Grass=>0,_=>2},CityYardFinishes.Name(finish),Color.white);

        void BuildYardPlan(Material[] palette,PhysicsMaterial[] physics,bool collision)=>
            BuildYardSurfaces(Resources.Load<CityYardPlan>(CityYardPlan.Resource),palette,physics,collision);

        void BuildYardSurfaces(CityYardPlan plan,Material[] palette,PhysicsMaterial[] physics,bool collision)
        {
            if(!plan||plan.items.Count==0)return;
            var origin=CityData.Origin(Cell);
            var batches=new Dictionary<(Layer layer,int material,string map,Color tint,bool trim),YardBatch>();
            YardBatch Get(Layer layer,int material,Color tint,string map=null,bool trim=false)
            {
                var key=(layer,material,map,tint,trim);
                if(!batches.TryGetValue(key,out var batch))batches[key]=batch=new YardBatch(origin);
                return batch;
            }
            foreach(var item in plan.items)
            {
                if(item==null||!item.Valid())continue;
                var bounds=item.Area();
                if(bounds.max.x<origin.x||bounds.max.z<origin.z||bounds.min.x>origin.x+CityData.CellSize||bounds.min.z>origin.z+CityData.CellSize)continue;
                var path=item.Route();
                var up=Vector3.up;
                float height=item.level;
                for(int i=0;i<path.Length;i++)path[i].y=height;
                var offsets=new Vector3[path.Length];
                bool closed=CityYardPlan.Item.Closed(path);
                float pathLength=0;
                for(int i=0;i<path.Length;i++)
                {
                    offsets[i]=CityYardPlan.Item.OffsetAt(path,i);
                    if(i>0)pathLength+=Vector3.Distance(path[i-1],path[i]);
                }
                float travelled=0;
                for(int i=1;i<path.Length;i++)
                {
                    var a=path[i-1];var b=path[i];var u=offsets[i-1];var v=offsets[i];
                    float len=Vector3.Distance(a,b);
                    if(len<.0001f)continue;
                    float half=item.width*.5f;
                    Vector3 At(float t,float shift)=>Vector3.LerpUnclamped(a+u*shift,b+v*shift,t);
                    void Strip(YardBatch batch,float lo,float hi,float repeat,float start=0,float end=1)
                    {
                        batch.Quad(At(start,lo),At(start,hi),At(end,hi),At(end,lo),repeat);
                    }
                    void Edge(CityOverrides.CurbSpec spec,int side,float shift)
                    {
                        spec=spec.Safe();
                        if(spec.style is Style.Default or Style.None)return;
                        var batch=Get(Layer.Curbs,2,CurbColor(spec.style));
                        float left=side>0?shift:-shift-spec.width,right=left+spec.width;
                        float slope=spec.style==Style.Beveled?.27f:spec.style==Style.Low?.56f:0;
                        Vector3 Point(float t,float s,float h)=>At(t,s)+up*h;
                        void Face(float x,float y,float x2,float y2)=>batch.Quad(Point(0,x,y),Point(0,x2,y2),Point(1,x2,y2),Point(1,x,y));
                        float h=Mathf.Min(spec.height,.49f-height);
                        float low=h*(1-slope);
                        float hL=side>0?low:h,hR=side>0?h:low;
                        float inset=slope>0?spec.width*.22f:0;
                        float topL=left+(side>0?inset:0),topR=right-(side<0?inset:0);
                        Face(left,-height,left,hL);
                        if(topL>left)Face(left,hL,topL,h);
                        Face(topL,h,topR,h);
                        if(topR<right)Face(topR,h,right,hR);
                        Face(right,hR,right,-height);
                        // Caps use the exact same cross-section as the sides: one
                        // quad per band, including the bevel, without an open wedge.
                        void CapBand(float x,float y,float x2,float y2)
                        {
                            if(!closed&&i==1)batch.Quad(Point(0,x,-height),Point(0,x2,-height),Point(0,x2,y2),Point(0,x,y));
                            if(!closed&&i==path.Length-1)batch.Quad(Point(1,x,-height),Point(1,x,y),Point(1,x2,y2),Point(1,x2,-height));
                        }
                        if(topL>left)CapBand(left,hL,topL,h);
                        CapBand(topL,h,topR,h);
                        if(topR<right)CapBand(topR,h,right,hR);
                    }
                    if(item.Strip)
                    {
                        var look=YardLook(item.finish);
                        var layer=item.tool==Tool.Road?Layer.Roads:item.Tile?Layer.Paint:Layer.Walks;
                        Strip(Get(layer,look.mat,look.tint*item.color,look.map),-half,half,item.repeat);
                        // Vertical faces are visual only so shared tile seams never catch feet.
                        var sides=Get(layer,look.mat,look.tint*item.color,look.map,true);
                        void Side(Vector3 from,Vector3 to)=>sides.Quad(from,from-up*height,to-up*height,to,item.repeat);
                        Side(At(0,half),At(1,half));
                        Side(At(1,-half),At(0,-half));
                        if(!closed&&i==1)Side(At(0,-half),At(0,half));
                        if(!closed&&i==path.Length-1)Side(At(1,half),At(1,-half));
                        Edge(item.left,1,half);Edge(item.right,-1,half);
                    }
                    else if(item.tool==Tool.Curb)Edge(item.left,1,-item.left.Safe().width*.5f);
                    else if(item.tool==Tool.Mark)
                    {
                        var batch=Get(Layer.Markings,4,item.color);
                        CityYardLayout.EmitMarkBands(item,travelled,len,(lo,hi,start,end)=>Strip(batch,lo,hi,1,start,end));
                    }
                    else
                    {
                        var rails=Get(0,4,item.color);var details=Get(0,4,item.color*.91f);
                        // Chaikin subdivisions control the curve, not the spacing
                        // of its posts. Keep rails on the subsegments but distribute the
                        // supports, pickets and diagonal pattern by physical arc length.
                        bool curve=item.smoothing>0;
                        float run=curve?pathLength:len,d0=curve?travelled:0,d1=d0+len;
                        int bays=Mathf.Max(1,Mathf.CeilToInt(run/item.spacing));
                        float span=run/bays;
                        int first=Mathf.Clamp(Mathf.FloorToInt(d0/span),0,bays-1);
                        int last=Mathf.Clamp(Mathf.CeilToInt(d1/span)-1,first,bays-1);
                        Vector3 Post(float d,float h)=>At(Mathf.Clamp01((d-d0)/len),0)+up*h;
                        void Upright(float d)=>rails.Beam(Post(d,-height),Post(d,item.height),.071f);
                        for(int j=first;j<=last;j++)
                        {
                            float from=j*span,to=j==bays-1?run:(j+1)*span;
                            float x=Mathf.Max(from,d0),y=Mathf.Min(to,d1);
                            if(y<=x)continue;
                            if(from>=d0&&from<d1)Upright(from);
                            float bottom=item.height*.21f,top=item.height*.88f;
                            rails.Beam(Post(x,bottom),Post(y,bottom),.044f);
                            rails.Beam(Post(x,top),Post(y,top),.05f);
                            if(item.fence==CityYardPlan.Barrier.Cross)
                            {
                                float t0=(x-from)/(to-from),t1=(y-from)/(to-from);
                                details.Beam(Post(x,Mathf.Lerp(bottom,top,t0)),Post(y,Mathf.Lerp(bottom,top,t1)),.032f);
                                details.Beam(Post(x,Mathf.Lerp(top,bottom,t0)),Post(y,Mathf.Lerp(top,bottom,t1)),.032f);
                            }
                            else if(item.fence==CityYardPlan.Barrier.Picket)
                            {
                                int bars=Mathf.CeilToInt(span/item.barStep);
                                for(int k=1;k<bars;k++)
                                {
                                    float d=Mathf.Lerp(from,to,(float)k/bars);
                                    if(d>=d0&&d<d1)details.Beam(Post(d,bottom),Post(d,top),.024f);
                                }
                            }
                        }
                        if(i==path.Length-1&&!closed)Upright(d1);
                    }
                    travelled+=len;
                }
            }
            foreach(var pair in batches)
            {
                var key=pair.Key;
                var finish=key.map==null?null:CityYardFinishes.Load(key.map);
                var mesh=pair.Value.Make(finish&&finish.IsKeywordEnabled("_NORMALMAP"));if(!mesh)continue;
                ownedMeshes.Add(mesh);
                var go=new GameObject("Двор · "+(key.layer==0?"Ограда":key.layer.ToString())){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                go.transform.SetParent(transform,false);
                var f=go.AddComponent<MeshFilter>();f.sharedMesh=mesh;
                RegisterGround(f,key.layer);
                var renderer=go.AddComponent<MeshRenderer>();
                renderer.sharedMaterial=finish?finish:palette[key.material];
                // Most ground batches have no override and remain SRP-batcher compatible.
                // Preserve genuine user tints without replacing the material's maps.
                if(!finish||key.tint!=Color.white)
                {
                    var props=finish?new MaterialPropertyBlock():MaterialProperties(renderer.sharedMaterial);
                    props.SetColor("_BaseColor",key.tint);
                    props.SetVector("_BaseMap_ST",new Vector4(1,1,0,0));
                    renderer.SetPropertyBlock(props);
                }
                if(key.layer==Layer.Markings)renderer.shadowCastingMode=ShadowCastingMode.Off;
                else if(collision&&!key.trim)
                {
                    var col=go.AddComponent<MeshCollider>();col.sharedMesh=mesh;
                    col.sharedMaterial=physics[key.material==0?0:key.material==8?1:key.material==10?3:2];
                    if(key.material==0)Soil.Add(col);
                }
            }
        }
    }
}

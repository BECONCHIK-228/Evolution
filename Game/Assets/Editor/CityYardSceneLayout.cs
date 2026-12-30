using System;
using UnityEditor;
using UnityEngine;
using Panos.City;
using Item=Panos.City.CityYardPlan.Item;
using Tool=Panos.City.CityYardPlan.Tool;
using Style=Panos.City.CityOverrides.CurbStyle;

namespace Panos.CityEditor
{
    internal sealed partial class CityEditorWindow
    {
        // The contour/picker use the same bend normals and stripe phases as streamed geometry.
        static void YardFaces(Item item,Vector3[] path,float level,Action<Vector3,Vector3,Vector3,Vector3> face)
        {
            if(path.Length<2)return;
            float travelled=0,half=item.width*.5f;
            Vector3 from=path[0];from.y=level;
            var u=Item.OffsetAt(path,0);
            for(int i=1;i<path.Length;i++)
            {
                var to=path[i];to.y=level;
                float length=Vector3.Distance(from,to);
                var v=Item.OffsetAt(path,i);
                if(length>.0001f)
                {
                    void Quad(float left,float right,float at,float end,float rise=0f)
                    {
                        Vector3 L(float t,float shift)=>Vector3.LerpUnclamped(from+u*shift,to+v*shift,t)+Vector3.up*rise;
                        face(L(at,left),L(at,right),L(end,right),L(end,left));
                    }
                    void Curb(CityOverrides.CurbSpec spec,int side,float shift)
                    {
                        spec=spec.Safe();
                        if(spec.style is Style.Default or Style.None)return;
                        float left=side>0?shift:-shift-spec.width;
                        Quad(left,left+spec.width,0,1,Mathf.Min(spec.height,.49f-level));
                    }
                    if(item.Strip){Quad(-half,half,0,1);Curb(item.left,1,half);Curb(item.right,-1,half);}
                    else if(item.tool==Tool.Mark)CityYardLayout.EmitMarkBands(item,travelled,length,(l,r,a,b)=>Quad(l,r,a,b));
                    else if(item.tool==Tool.Curb)Curb(item.left,1,-item.left.Safe().width*.5f);
                    else if(item.tool==Tool.Fence)Quad(-.0355f,.0355f,0,1,item.height);
                }
                travelled+=length;from=to;u=v;
            }
        }

        static readonly Vector3[] yardOutline=new Vector3[4];
        static void DrawYardPreview(Item item,Vector3[] path,float level,Color outline)
        {
            Color fill=new(outline.r,outline.g,outline.b,.22f);
            YardFaces(item,path,level,(a,b,c,d)=>
            {
                var rise=Vector3.up*.009f;
                yardOutline[0]=a+rise;yardOutline[1]=b+rise;yardOutline[2]=c+rise;yardOutline[3]=d+rise;
                Handles.DrawSolidRectangleWithOutline(yardOutline,fill,outline);
            });
        }

        static float GroundFaceDistance(Vector3 point,Vector3 a,Vector3 b,Vector3 c,Vector3 d)
        {
            Vector2 XZ(Vector3 v)=>new(v.x,v.z);
            var p=XZ(point);float nearest=float.PositiveInfinity;
            bool plus=false,minus=false;
            void Edge(Vector2 s,Vector2 e)
            {
                var delta=e-s;float sq=delta.sqrMagnitude;
                if(sq<1e-12f)return;
                float det=delta.x*(p.y-s.y)-delta.y*(p.x-s.x);
                plus|=det>1e-7f;minus|=det< -1e-7f;
                nearest=Mathf.Min(nearest,(p-(s+delta*Mathf.Clamp01(Vector2.Dot(p-s,delta)/sq))).sqrMagnitude);
            }
            Edge(XZ(a),XZ(b));Edge(XZ(b),XZ(c));Edge(XZ(c),XZ(d));Edge(XZ(d),XZ(a));
            return plus&&minus?nearest:0;
        }

        static Item PickYardFace(CityYardPlan plan,Vector3 point,float tolerance)
        {
            float best=tolerance*tolerance,top=float.NegativeInfinity;
            Item picked=null;
            foreach(var item in plan.items)
            {
                if(item?.points==null||item.points.Count==0)continue;
                var area=item.Area();area.Expand(tolerance*2);
                if(point.x<area.min.x||point.z<area.min.z||point.x>area.max.x||point.z>area.max.z)continue;
                YardFaces(item,item.Route(),item.level,(a,b,c,d)=>
                {
                    float d2=GroundFaceDistance(point,a,b,c,d);
                    if(d2>best+1e-8f||Mathf.Abs(d2-best)<=1e-8f&&a.y<top)return;
                    picked=item;best=d2;top=a.y;
                });
            }
            return picked;
        }
    }
}

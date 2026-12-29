// Local bus boarding shoulder at Bor. The rail spline stays authoritative.
// The 9 m northbound carriageway gives up at most 1.90 m at the outside
// edge; the opposite edge does not move and both motor lanes stay >= 3.55 m.
using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        private sealed partial class TramMedianSection
        {
            static float BorStation(Vector3 world) =>
                (world.x+1294.69076f)*.60180342f+(world.z+1037.50757f)*.79864425f;

            public static TramMedianSection CreateBor(Road road,Vector2Int cell,Vector3[] path,float[] dist,
                                                       MeshBuffer walks,MeshBuffer rims)
            {
                if(road.Id!="87082829824"||cell.x!=-2||(cell.y!=-2&&cell.y!=-1)||
                   road.Profile!=null||Mathf.Abs(road.Width-9f)>.035f||path.Length<2)return null;
                var origin=CityData.Origin(cell);
                // Guard the precise corridor, preserving subsequently hand-redrawn roads.
                bool intersects=false;
                foreach(var local in path)
                {
                    var q=local+origin;
                    float s=BorStation(q);
                    float across=(q.x+1294.69076f)*.79864425f-(q.z+1037.50757f)*.60180342f;
                    if(s>-50f&&s<32f&&Mathf.Abs(across)<3f){intersects=true;break;}
                }
                if(!intersects)return null;
                var ds=new List<float>{0};var ps=new List<Vector3>{path[0]};var normals=new List<Vector3>();
                var localSide=new Vector3[path.Length];
                for(int i=0;i<path.Length;i++)
                {
                    Vector3 L(Vector3 v)=>new Vector3(-v.z,0,v.x).normalized;
                    var a=L(path[i]-path[Mathf.Max(0,i-1)]);var b=L(path[Mathf.Min(path.Length-1,i+1)]-path[i]);
                    var n=(a+b).normalized;localSide[i]=n/Mathf.Max(.45f,Mathf.Max(Vector3.Dot(n,a),Vector3.Dot(n,b)));
                }
                normals.Add(localSide[0]);
                for(int i=1;i<path.Length;i++)
                {
                    float d=dist[i]-dist[i-1];if(d<.001f)continue;
                    float sa=BorStation(path[i-1]+origin),sb=BorStation(path[i]+origin);
                    var cuts=new List<float>();
                    bool touched=Mathf.Min(sa,sb)<=34f&&Mathf.Max(sa,sb)>=-51f;
                    if(touched)
                    {
                        int n=Mathf.CeilToInt(d/1.35f);
                        for(int j=1;j<n;j++)cuts.Add((float)j/n);
                        // Explicit ramp/landing limits, including the actual mapped crossing.
                        if(Mathf.Abs(sb-sa)>.001f)
                            foreach(float s in new[]{-50f,-23f,-22f,-18f,-15.5f,4f,6.5f,7f,33f})
                            {float t=(s-sa)/(sb-sa);if(t>.0001f&&t<.9999f)cuts.Add(t);}
                    }
                    cuts.Add(1);cuts.Sort();float last=0;
                    foreach(float t in cuts){if(t-last<.00005f)continue;last=t;
                        ds.Add(Mathf.Lerp(dist[i-1],dist[i],t));ps.Add(Vector3.Lerp(path[i-1],path[i],t));
                        normals.Add(Vector3.Lerp(localSide[i-1],localSide[i],t));}
                }
                float half=road.Width*.5f;
                var stations=ds.ToArray();var points=ps.ToArray();var left=normals.ToArray();
                var fit=new TramMedianSection(stations,points,left,new float[stations.Length],half);
                float H(float s)=>Mathf.Lerp(.043f,.18f,Mathf.Min(Mathf.Clamp01((s+18f)/2.5f),Mathf.Clamp01((6.5f-s)/2.5f)));
                for(int i=0;i<stations.Length;i++)
                {
                    float s=BorStation(points[i]+origin);
                    float w=Mathf.SmoothStep(0f,1f,Mathf.Min(Mathf.InverseLerp(-50f,-23f,s),Mathf.InverseLerp(33f,7f,s)));
                    fit.outer[i]=-1.9f*w; // native Strip uses the left normal
                    if(i==0)continue;
                    float prev=BorStation(points[i-1]+origin),mid=(s+prev)*.5f;
                    if(mid< -22f||mid>6.5f)continue;
                    Vector3 Top(int k,float x,float h)=>points[k]+left[k]*x+Vector3.up*h;
                    float edge=-half+1.9f;
                    var a=Top(i-1,edge,H(prev));var b=Top(i,edge,H(s));
                    var c=Top(i-1,-half+.16f,H(prev));var e=Top(i,-half+.16f,H(s));
                    walks.Quad(a,b,e,c,true);
                    // Continuous curb faces; flat opening where the public footway meets the crossing.
                    if(Mathf.Max(H(prev),H(s))>.0751f)
                        rims.Quad(a,b,Top(i,edge,.075f),Top(i-1,edge,.075f));
                    rims.Quad(c,e,Top(i,-half+.16f,.035f),Top(i-1,-half+.16f,.035f));
                }
                return fit;
            }
        }
    }
}

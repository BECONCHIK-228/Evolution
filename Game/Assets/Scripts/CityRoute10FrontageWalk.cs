// Local walk merge on Kuznetsky avenue. Source OpenStreetMap contributors (ODbL).
// The source pedestrian route and all motor lanes remain editable; only its first visible bend is rounded.
using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        public bool Route10FrontageWalkRounded {get;private set;}
        bool TryRoute10RoundedFrontageWalk(Road road,MeshBuffer sidewalks)
        {
            if(Cell!=new Vector2Int(-3,-3)||road.Id!="1311267649536"||road.Kind!=0||road.Profile!=null||
                Mathf.Abs(road.Width-1.8f)>.04f||road.Points.Length<3||!R10Active())return false;
            var frontage=Roads.Find(r=>r.Id=="88256734208");
            if(frontage==null||frontage.Profile!=null||Mathf.Abs(frontage.Width-5.5f)>.04f)return false;
            var origin=CityData.Origin(Cell);
            var expected=new Vector3(-2118.8165f,0,-2575.5774f)-origin;
            var entry=new Vector3(-2114.8581f,0,-2577.1582f)-origin;
            bool shared=false;
            foreach(var p in frontage.Points)if((p-entry).sqrMagnitude<.045f){shared=true;break;}
            if(!shared || (road.Points[0]-entry).sqrMagnitude>.045f)return false;
            int bend=-1;
            var path=road.Points;
            for(int i=1;i+1<path.Length;i++)if((path[i]-expected).sqrMagnitude<.045f){bend=i;break;}
            if(bend<1)return false;
            Vector2 XZ(Vector3 p)=>new Vector2(p.x,p.z);
            var incoming=(XZ(path[bend])-XZ(path[bend-1])).normalized;
            var outgoing=(XZ(path[bend+1])-XZ(path[bend])).normalized;
            if(Vector2.Dot(incoming,new Vector2(-.929f,.371f))<.995f || Vector2.Dot(outgoing,new Vector2(.368f,.930f))<.995f)return false;
            var turn=Mathf.Atan2(incoming.x*outgoing.y-incoming.y*outgoing.x,Vector2.Dot(incoming,outgoing));
            if(Mathf.Abs(turn)<1.2f||Mathf.Abs(turn)>1.95f)return false;
            const float trim=2.2f;
            // Cut back along as many actual collinear KMC samples as necessary. This works even
            // when the elevation module densifies the original 4 m entrance segment.
            bool Cut(int step,Vector2 travel,out int keep,out Vector3 p)
            {
                float remaining=trim;int end=bend;
                keep=bend;p=path[bend];
                while(0<=end+step && end+step<path.Length)
                {
                    int next=end+step;
                    var v=XZ(path[next])-XZ(path[end]);float l=v.magnitude;
                    if(l<.0001f || Vector2.Dot(v/l,travel)<.995f)return false;
                    if(Mathf.Abs(path[end].y)>.045f||Mathf.Abs(path[next].y)>.045f)return false;
                    if(l>=remaining)
                    {
                        keep=next;p=Vector3.Lerp(path[end],path[next],remaining/l);
                        return true;
                    }
                    remaining-=l;end=next;
                }
                return false;
            }
            if(!Cut(-1,-incoming,out int first,out var a)||!Cut(1,outgoing,out int last,out var b))return false;
            float radius=trim/Mathf.Tan(Mathf.Abs(turn)*.5f);
            if(radius<1.6f||radius>3.1f)return false;
            var side=turn>0?new Vector2(-incoming.y,incoming.x):new Vector2(incoming.y,-incoming.x);
            var center=XZ(a)+side*radius;
            float start=Mathf.Atan2(a.z-center.y,a.x-center.x);
            var rounded=new List<Vector3>(path.Length+20);
            void Append(Vector3 p){if(rounded.Count==0||(rounded[^1]-p).sqrMagnitude>.000001f)rounded.Add(p);}
            for(int j=0;j<=first;j++)Append(path[j]);
            Append(a);
            int steps=Mathf.Max(8,Mathf.CeilToInt(Mathf.Abs(turn)*radius/.25f));
            for(int i=1;i<steps;i++)
            {
                float t=(float)i/steps,angle=start+turn*t;
                var p=center+new Vector2(Mathf.Cos(angle),Mathf.Sin(angle))*radius;
                Append(new Vector3(p.x,Mathf.Lerp(a.y,b.y,t),p.y));
            }
            Append(b);for(int j=last;j<path.Length;j++)Append(path[j]);
            Strip(sidewalks,rounded.ToArray(),road.Width*.5f,.04f);
            Route10FrontageWalkRounded=true;
            return true;
        }
    }
}

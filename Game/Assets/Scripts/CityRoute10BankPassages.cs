using System;
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // OSM layer=0 access roads under the Kuznetsky Bridge (layer=1).
    // Both bridge carriageways and both rail axes remain at the common deck datum.
    public sealed partial class CityChunk
    {
        private sealed class BankPassage
        {
            public readonly HashSet<long> ways;
            public readonly Vector3[] axis; // x / longitudinal station / z
            public readonly Rect bounds;
            public BankPassage(long[] ids,Vector3[] points)
            {
                ways=new HashSet<long>(ids);axis=points;
                float minX=points[0].x,maxX=minX,minZ=points[0].z,maxZ=minZ;
                foreach(var p in points){minX=Mathf.Min(minX,p.x);maxX=Mathf.Max(maxX,p.x);minZ=Mathf.Min(minZ,p.z);maxZ=Mathf.Max(maxZ,p.z);}
                bounds=Rect.MinMaxRect(minX-9,minZ-9,maxX+9,maxZ+9);
            }
            public float Distance(float x,float z,out float station)
            {
                float best=float.PositiveInfinity;station=0;
                for(int i=1;i<axis.Length;i++)
                {
                    var a=axis[i-1];var b=axis[i];
                    float dx=b.x-a.x,dz=b.z-a.z;
                    float t=Mathf.Clamp01(((x-a.x)*dx+(z-a.z)*dz)/Mathf.Max(.000001f,dx*dx+dz*dz));
                    float rx=x-a.x-dx*t,rz=z-a.z-dz*t,d=rx*rx+rz*rz;
                    if(d<best){best=d;station=Mathf.Lerp(a.y,b.y,t);}
                }
                return Mathf.Sqrt(best);
            }
        }
        private static readonly BankPassage[] BankPassages={
            new BankPassage(new long[]{1576203074,1576203075,808439418},new Vector3[]{
                new(-1983.3939f,-88.00000f,-2292.9172f),
                new(-1977.1553f,-76.75608f,-2283.5628f),
                new(-1973.2222f,-68.20577f,-2275.9708f),
                new(-1971.1292f,-58.82978f,-2266.8314f),
                new(-1971.9575f,-48.66587f,-2256.7013f),
                new(-1985.9257f,-26.94704f,-2240.0701f),
                new(-2024.2261f,17.93566f,-2216.6706f),
                new(-2029.9234f,24.52836f,-2213.3533f),
                new(-2041.6278f,36.33171f,-2211.8282f),
                new(-2052.3142f,47.15124f,-2213.5203f),
                new(-2088.3495f,88.00000f,-2194.2829f),
            }),
            new BankPassage(new long[]{374798815,1576200458,1576200459},new Vector3[]{
                new(-1832.3017f,-88.00000f,-1711.0300f),
                new(-1829.8979f,-75.44172f,-1723.3561f),
                new(-1817.7951f,-48.06420f,-1747.9132f),
                new(-1812.2685f,-34.82210f,-1759.9469f),
                new(-1802.3156f,-20.34016f,-1770.4667f),
                new(-1759.8672f,27.98608f,-1793.5656f),
                new(-1750.3253f,38.04159f,-1796.7382f),
                new(-1727.2389f,62.61789f,-1788.3113f),
                new(-1716.8687f,73.01178f,-1787.6100f),
                new(-1703.3178f,87.14599f,-1791.6286f),
                new(-1702.5692f,88.00000f,-1792.0395f),
            }),
        };
        private static float BankPassageLevel(float station)
        {
            // 4.25m below deck, 3.39m min. soffit clearance including the asphalt.
            // 64m smooth approach either side: maximum grade below 10%.
            return -4.25f*(1-Mathf.SmoothStep(0,1,Mathf.Clamp01((Mathf.Abs(station)-24f)/64f)));
        }
        private BankPassage[] activeBankPassages;
        private BankPassage[] ActiveBankPassages()
        {
            if(activeBankPassages!=null)return activeBankPassages;
            if(Cell.y< -3 || Cell.y> -2 || Cell.x< -3 || Cell.x> -2 || !R10Active())
                return activeBankPassages=Array.Empty<BankPassage>();
            bool Changed(CityOverrides source,BankPassage passage)
            {
                if(!source)return false;
                return source.roads.Exists(r=>long.TryParse(r.id,out long id) &&
                    (passage.ways.Contains(id/1024) || (passage==BankPassages[0]&&(id/1024==1576203076||id/1024==1196302910))) &&
                    (r.points!=null&&r.points.Length>=2 || r.width>4f || r.profile!=null));
            }
            var result=new List<BankPassage>();
            foreach(var passage in BankPassages)
                if(!Changed(logovoeSourceEdits,passage)&&!Changed(overrides,passage))
                    result.Add(passage);
            return activeBankPassages=result.ToArray();
        }
        private void GradeBankPassage(Road road)
        {
            if(!long.TryParse(road.Id,out long id) || road.Points.Length<2)return;
            long way=id/1024;
            var org=CityData.Origin(Cell);
            foreach(var passage in ActiveBankPassages())
            {
                bool stairs=(way==1576203076||way==1196302910)&&passage==BankPassages[0];
                if(!passage.ways.Contains(way)&&!stairs)continue;
                bool nearby=false;
                foreach(var p in road.Points)
                    if(passage.bounds.Contains(new Vector2(p.x+org.x,p.z+org.z))){nearby=true;break;}
                if(!nearby)return;
                // The mapped short steps run from the riverside road up to the bridge footway.
                var start=road.Points[0]+org;var end=road.Points[^1]+org;
                var bottom=way==1196302910?new Vector2(-2024.2261f,-2216.6706f):new Vector2(-1985.9257f,-2240.0701f);
                bool bottomFirst=(new Vector2(start.x,start.z)-bottom).sqrMagnitude<(new Vector2(end.x,end.z)-bottom).sqrMagnitude;
                passage.Distance(bottom.x,bottom.y,out float bottomStation);
                float low=BankPassageLevel(bottomStation);
                Vector3 Elevate(Vector3 p)
                {
                    var w=p+org;
                    passage.Distance(w.x,w.z,out float s);
                    if(stairs)
                    {
                        var lowPoint=bottomFirst?start:end;var highPoint=bottomFirst?end:start;
                        var d=highPoint-lowPoint;float t=Mathf.Clamp01(Vector3.Dot(w-lowPoint,d)/Mathf.Max(.0001f,d.sqrMagnitude));
                        p.y=Mathf.Lerp(low,0,t);
                    }
                    else p.y=BankPassageLevel(s);
                    return p;
                }
                var result=new List<Vector3>();
                for(int i=1;i<road.Points.Length;i++)
                {
                    var a=road.Points[i-1];var b=road.Points[i];
                    if(!passage.bounds.Overlaps(Rect.MinMaxRect(Mathf.Min(a.x,b.x)+org.x-.01f,Mathf.Min(a.z,b.z)+org.z-.01f,Mathf.Max(a.x,b.x)+org.x+.01f,Mathf.Max(a.z,b.z)+org.z+.01f)))
                    {result.Add(Elevate(a));continue;}
                    int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/1.0f));
                    for(int j=0;j<n;j++)result.Add(Elevate(Vector3.Lerp(a,b,(float)j/n)));
                }
                result.Add(Elevate(road.Points[^1]));road.Points=result.ToArray();return;
            }
        }
        private bool BankPassageNear(int x,int z,int step,BankPassage[] passages)
        {
            var r=new Rect(Cell.x*CityData.CellSize+x,Cell.y*CityData.CellSize+z,step,step);
            foreach(var p in passages)
            {
                if(!p.bounds.Overlaps(r))continue;
                // The distance from square centre is a conservative lower bound
                // for any point inside this leaf. Never miss trenches between corners.
                if(p.Distance(r.center.x,r.center.y,out _)<9f+step*.707107f)return true;
            }
            return false;
        }
        private float BankPassageGround(int x,int z,float original,BankPassage[] passages)
        {
            float wx=Cell.x*CityData.CellSize+x,wz=Cell.y*CityData.CellSize+z;
            foreach(var p in passages)
            {
                if(!p.bounds.Contains(new Vector2(wx,wz)))continue;
                float d=p.Distance(wx,wz,out float s);
                float grade=BankPassageLevel(s);if(grade>=-.00001f || d>=8.5f)continue;
                // Keep terrain just under the whole service road width, not only
                // the centreline. Blend up at the sides into the unchanged bank.
                float trench=(grade-.16f*Mathf.Clamp01(-grade/.4f))*Mathf.SmoothStep(1,0,Mathf.Clamp01((d-3.4f)/5.1f));
                original=Mathf.Min(original,trench);
            }
            return original;
        }
    }
}

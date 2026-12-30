using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    // One finite paired-road transition north of Kuzbassenergo. Both three-lane
    // carriageways shift together toward the existing railway center; lane widths
    // and both endpoints stay fixed. No graph change, no station or building move.
    public sealed partial class CityChunk
    {
        private static readonly Vector2 KuzCenterOrigin=new(-2329.37f,-3042.765f);
        private static readonly Vector2 KuzCenterForward=new Vector2(.463f,.886f).normalized;
        private static readonly Vector2 KuzCenterRight=new(KuzCenterForward.y,-KuzCenterForward.x);
        private static readonly Vector3[] KuzCenterKnots={
            // Feather before the stop as well, so the two sides no longer
            // turn back on themselves while catching the hand-authored tracks.
            new(-22,0,0), new(0,-.240f,0), new(14,-1.060f,-.113f),
            new(24,-2.180f,-.094f), new(31,-2.527f,-.011f),
            new(35,-2.491f,.029f), new(47,-1.604f,.088f),
            new(58,-.674f,.073f), new(78,-.007f,.0055f), new(90,0,0)
        };
        // Local inward shoulder changes on the empty reservation only. The
        // western mast at s198 limits the first reach to .72m; all station
        // landings and intersection throats remain at their native coordinates.
        static float KuzMedianNarrow(float s)
        {
            static float Ramp(float a,float b,float x)=>Mathf.SmoothStep(0,1,(x-a)/(b-a));
            return (.72f*Ramp(68,112,s)+1.62f*Ramp(200,254,s))*Ramp(350,286,s);
        }
        private static float KuzCenterShift(float s)
        {
            for(int i=1;i<KuzCenterKnots.Length;i++)
            {
                var a=KuzCenterKnots[i-1];var b=KuzCenterKnots[i];
                if(s<a.x||s>b.x)continue;
                float span=b.x-a.x,u=(s-a.x)/span,u2=u*u,u3=u2*u;
                return (2*u3-3*u2+1)*a.y+(u3-2*u2+u)*span*a.z+
                       (-2*u3+3*u2)*b.y+(u3-u2)*span*b.z;
            }
            return 0;
        }
        private void CenterKuznetskyApproach(CityOverrides source)
        {
            if(Cell!=new Vector2Int(-3,-3))return;
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net||!net.HasRoute(10))return;
            var ids=new[]{"34903496704","78769107968"};
            var starts=new[]{new Vector2(-2048f,-2290.727f),new Vector2(-2324.276f,-3072f)};
            var ends=new[]{new Vector2(-2351.726f,-3072f),new Vector2(-2048f,-2349.795f)};
            var counts=new[]{93,85};
            var origin=CityData.Origin(Cell);Vector2 Flat(Vector3 q)=>new(q.x+origin.x,q.z+origin.z);
            bool Edited(CityOverrides edits)
            {
                if(!edits)return false;
                return edits.roads.Exists(r=>r.cell==Cell&&
                    (r.id==ids[0]||r.id==ids[1])&&r.points!=null&&r.points.Length>=2);
            }
            if(Edited(source)||Edited(overrides))return;
            var pair=new Road[2];
            for(int i=0;i<2;i++)
            {
                var r=Roads.Find(x=>x.Id==ids[i]);
                if(r==null||r.Kind!=2||r.Points.Length!=counts[i]||Mathf.Abs(r.Width-9.75f)>.03f||
                   r.Profile==null||r.Profile.smooth||r.Profile.avenue||!r.Profile.oneWay||r.Profile.lanes!=3||
                   (Flat(r.Points[0])-starts[i]).sqrMagnitude>.01f||
                   (Flat(r.Points[^1])-ends[i]).sqrMagnitude>.01f)
                    return;
                pair[i]=r;
            }
            float Station(Vector3 p)=>Vector2.Dot(Flat(p)-KuzCenterOrigin,KuzCenterForward);
            Vector3 Warp(Vector3 p,float sign)
            {
                float st=Station(p),offset=KuzCenterShift(st)+sign*KuzMedianNarrow(st);
                p.x+=KuzCenterRight.x*offset;p.z+=KuzCenterRight.y*offset;return p;
            }
            foreach(var r in pair)
            {
                // Stored order is west (against station) then east (along station).
                // Inner symmetric movement preserves three real 3.25m lanes.
                float sign=r==pair[0]?1f:-1f;
                var result=new List<Vector3>(r.Points.Length+160);
                for(int i=1;i<r.Points.Length;i++)
                {
                    var a=r.Points[i-1];var b=r.Points[i];
                    float s=Station(a),t=Station(b);
                    if(Mathf.Max(s,t)<=-22||Mathf.Min(s,t)>=350){result.Add(a);continue;}
                    int n=Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/(Mathf.Min(s,t)<84?1.20f:2.5f)));
                    for(int j=0;j<n;j++)result.Add(Warp(Vector3.Lerp(a,b,(float)j/n),sign));
                }
                result.Add(r.Points[^1]);r.Points=result.ToArray();
            }
        }
    }
}

using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        const string VolkovaEast="77365354496",VolkovaWest="222115134464",VolkovaSide="95732284416";
        bool volkovaApproachReady;
        // Preserve the original survey endpoints and every intermediate source waypoint.
        // The two native carriageways and the branch use one C1 centreline each; the
        // existing clearance fitter, walks, curb, paint and lane algorithms follow it.
        // Only this unedited cell/IDs participate; the native tram graph is not altered.
        void PrepareVolkovaApproach(CityOverrides source)
        {
            volkovaApproachReady=false;
            if(Cell!=new Vector2Int(-1,0)||!R10Active())return;
            bool Edited(CityOverrides e)=>e&&e.roads.Exists(r=>r.cell==Cell&&
                (r.id==VolkovaEast||r.id==VolkovaWest||r.id==VolkovaSide));
            if(Edited(source)||Edited(overrides))return;
            var org=CityData.Origin(Cell);
            Vector2 W(Vector3 p)=>new(p.x+org.x,p.z+org.z);
            Road Get(string id,int count,float width,Vector2 first,Vector2 last)
            {
                var r=Roads.Find(x=>x.Id==id);
                return r!=null&&r.Kind==2&&Mathf.Abs(r.Width-width)<.005f&&r.Profile==null&&r.Points.Length==count&&
                    (W(r.Points[0])-first).sqrMagnitude<.0004f&&(W(r.Points[^1])-last).sqrMagnitude<.0004f?r:null;
            }
            var east=Get(VolkovaEast,48,9,new(-365.42102f,0),new(0,151.47150f));
            var west=Get(VolkovaWest,53,9,new(0,185.28339f),new(-408.37793f,0));
            var branch=Get(VolkovaSide,6,5.5f,new(0,97.43128f),new(-15.09375f,132.92722f));
            if(east==null||west==null||branch==null)return;
            // Fixed source vertices at the two ends of each smoothing region. These
            // include a complete approach tangent; neither of the x=0 tile sockets changes.
            int Index(Road r,Vector2 p)=>System.Array.FindIndex(r.Points,q=>(W(q)-p).sqrMagnitude<.0004f);
            int a=Index(east,new(-75.25946f,106.76701f)),b=Index(east,new(-2.10565f,147.53239f));
            int c=Index(west,new(-7.53741f,171.90034f)),d=Index(west,new(-78.21466f,121.60596f));
            int e0=Index(branch,new(-2.74011f,106.25761f)),e1=branch.Points.Length-1;
            if(a<0||b<=a||c<0||d<=c||e0<0||e1<=e0||Index(east,new(-15.09375f,132.92722f))<0)return;
            void Ease(Road r,int lo,int hi)
            {
                var p=r.Points;var dense=new List<Vector3>(p.Length+100);
                Vector3 Dir(int i,int j)=>(p[j]-p[i]).normalized;
                Vector3 Tangent(int i)
                {
                    var before=Dir(Mathf.Max(0,i-1),i);var after=Dir(i,Mathf.Min(p.Length-1,i+1));
                    if(i==lo&&i>0)return before;if(i==hi&&i<p.Length-1)return after;
                    if(i==0)return after;if(i==p.Length-1)return before;
                    return(before+after).normalized;
                }
                for(int i=1;i<p.Length;i++)
                {
                    var q=p[i-1];var t=p[i];dense.Add(q);
                    if(i<=lo||i>hi)continue;
                    float length=(q-t).magnitude,third=length/3;
                    var h=q+Tangent(i-1)*third;var k=t-Tangent(i)*third;
                    int n=Mathf.Max(1,Mathf.CeilToInt(length/.70f));
                    for(int j=1;j<n;j++){float f=(float)j/n,u=1-f;dense.Add(u*u*u*q+3*u*u*f*h+3*u*f*f*k+f*f*f*t);}
                }
                dense.Add(p[^1]);r.Points=dense.ToArray();
            }
            Ease(east,a,b);Ease(west,c,d);Ease(branch,e0,e1);
            volkovaApproachReady=true;
        }
        // Very small tangent return at the mouth, generated against the actual
        // smooth path. The shared fillet builder subtracts occupied asphalt and
        // rejects any blocked corner (raised curb, lamp, etc.); no broad stamp.
        IEnumerable<R10FilletSpec> VolkovaNoses()
        {
            if(!volkovaApproachReady||Cell!=new Vector2Int(-1,0))yield break;
            var east=Roads.Find(r=>r.Id==VolkovaEast);var branch=Roads.Find(r=>r.Id==VolkovaSide);
            if(east==null||branch==null)yield break;
            var org=CityData.Origin(Cell);Vector2 W(Vector3 p)=>new(p.x+org.x,p.z+org.z);
            var socket=W(branch.Points[^1]);int index=System.Array.FindIndex(east.Points,p=>(W(p)-socket).sqrMagnitude<.0001f);
            if(index<1||index>=east.Points.Length-1)yield break;
            var outBranch=(W(branch.Points[^2])-socket).normalized;
            Vector2 Normal(Vector2 d,Vector2 toward){var n=new Vector2(d.y,-d.x);return Vector2.Dot(n,toward)>0?n:-n;}
            float Cross(Vector2 a,Vector2 b)=>a.x*b.y-a.y*b.x;
            foreach(int sign in new[]{-1,1})
            {
                var outMain=(W(east.Points[index+sign])-socket).normalized;
                float cross=Cross(outMain,outBranch);
                if(Mathf.Abs(cross)<.5f)continue;
                var nMain=Normal(outMain,outBranch);var nBranch=Normal(outBranch,outMain);
                var m=socket+nMain*(east.Width*.5f);var b=socket+nBranch*(branch.Width*.5f);
                float alongMain=Cross(b-m,outBranch)/cross;
                var corner=m+outMain*alongMain;
                float length=1.65f/Mathf.Tan(Vector2.Angle(outMain,outBranch)*Mathf.Deg2Rad*.5f);
                var a=corner+outMain*length;var z=corner+outBranch*length;
                // The tangent fit can deviate a few cm from the sampled curved
                // edge, so include a small inward overlap for the shared union.
                var poly=new List<Vector2>{corner-(nMain+nBranch)*.10f,a-nMain*.10f};
                for(int j=0;j<=12;j++){float t=(float)j/12,u=1-t;poly.Add(u*u*a+2*u*t*corner+t*t*z);}
                poly.Add(z-nBranch*.10f);
                yield return new R10FilletSpec("Volkova · approach return "+sign,-1,0,new[]{new R10FilletGuard(VolkovaEast,9,false,socket.x,socket.y),new R10FilletGuard(VolkovaSide,5.5f,false,socket.x,socket.y)},poly.ToArray());
            }
        }
    }
}

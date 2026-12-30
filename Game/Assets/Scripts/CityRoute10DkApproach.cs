// Dvorets kultury Shakhtyorov: treat the EAST approach as a turning junction,
// not as two straight carriageways to be centred through a transverse rail crossing.
// Source road IDs: © OpenStreetMap contributors (ODbL), derived local geometry in metres.
using System.Collections.Generic;
using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        const string DkWest = "222115134464", DkEast = "77365354496", DkPath = "1335620720640";
        static float DkHermite(float x,float a,float b,float z0,float z1,float dz0,float dz1)
        {
            float t=Mathf.Clamp01((x-a)/(b-a)), t2=t*t, t3=t2*t;
            // Relative coordinates avoid cancellation on two different chunk origins.
            return z0+(z1-z0)*(3*t2-2*t3)+(b-a)*(dz0*(t3-2*t2+t)+dz1*(t3-t2));
        }
        static float DkWestZ(float x)=>DkHermite(x,-1044.12482f,-981.77692f,-143.04620f,-119.99854f,.69f,.17027f);
        static float DkEastZ(float x)=>DkHermite(x,-1008.91028f,-967.66610f,-143.81433f,-134.05896f,.255f,.18137f);

        void PrepareDkApproach(CityOverrides source)
        {
            dkApproachReady=false;
            if(Cell.y!=-1 || (Cell.x!=-2 && Cell.x!=-1) || !R10Active())return;
            bool IsEdited(CityOverrides e)=>e && e.roads.Exists(r=>r.cell.y==-1&&(r.cell.x==-2||r.cell.x==-1)&&
                (r.id==DkWest||r.id==DkEast||r.id==DkPath));
            if(IsEdited(source)||IsEdited(overrides))return;
            var org=CityData.Origin(Cell);bool left=Cell.x==-2;
            Vector2 W(Vector3 p)=>new(p.x+org.x,p.z+org.z);
            Road Source(string id,float width,int kind,Vector2 first,Vector2 last)
            {
                var r=Roads.Find(x=>x.Id==id);
                if(r==null||r.Points==null||r.Points.Length<2||Mathf.Abs(r.Width-width)>.02f||r.Kind!=kind||
                    r.Profile!=null||(W(r.Points[0])-first).sqrMagnitude>.012f||
                    (W(r.Points[^1])-last).sqrMagnitude>.012f)return null;
                return r;
            }
            var west=left?Source(DkWest,9,2,new(-1024,-129.14551f),new(-1044.12482f,-143.04620f)):
                Source(DkWest,9,2,new(-408.37793f,0),new(-1024,-129.14551f));
            var east=left?null:Source(DkEast,9,2,new(-1008.91028f,-143.81433f),new(-365.42102f,0));
            if(west==null||(!left&&east==null))return;

            // Both fragments use the same local-degree profile on the seam. The genuine
            // street junction endpoints remain unchanged. The road builder then lays its
            // *existing* asphalt, both lanes, markings, curb and walk on this same path.
            void Ease(Road r,float lo,float hi,bool westbound)
            {
                var p=r.Points;var v=new List<Vector3>(p.Length+48);
                Vector3 Fit(Vector3 q)
                {
                    float x=q.x+org.x;
                    if(x>=lo-.0002f&&x<=hi+.0002f)
                        q.z=(westbound?DkWestZ(x):DkEastZ(x))-org.z;
                    return q;
                }
                for(int i=1;i<p.Length;i++)
                {
                    var a=p[i-1];var b=p[i];float x=a.x+org.x,y=b.x+org.x;
                    int n=Mathf.Min(x,y)<hi+.001f&&Mathf.Max(x,y)>lo-.001f?
                        Mathf.Max(1,Mathf.CeilToInt(Mathf.Abs(y-x)/1.25f)):1;
                    for(int j=0;j<n;j++)v.Add(Fit(Vector3.Lerp(a,b,(float)j/n)));
                }
                v.Add(Fit(p[^1]));r.Points=v.ToArray();
            }
            dkApproachReady=true;
            Ease(west,-1044.12482f,-981.77692f,true);
            if(left)return;
            Ease(east,-1008.91028f,-967.66610f,false);

            // The mapped footpath formerly petered out in grass alongside the
            // westbound sidewalk. Preserve its start/seam; ease the last 21 m onto
            // the footway's outer half, never into a lane or transit platform.
            var path=Source(DkPath,1.8f,0,new(-1024,-121.58075f),new(-1010.90212f,-116.27374f));
            if(path==null)return;
            const float aX=-1024,bX=-1003;const int nPts=20;
            var dst=new Vector3[nPts+1];var sy=path.Points[0].y;
            float terminal=DkWestZ(bX)+6.15f;
            for(int j=0;j<=nPts;j++)
            {
                float t=(float)j/nPts,x=Mathf.Lerp(aX,bX,t);
                float z=DkHermite(x,aX,bX,-121.58075f,terminal,.4052f,.272f);
                dst[j]=new(x-org.x,sy+.1015f*Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(.25f,.91f,t)),z-org.z);
            }
            path.Points=dst;
        }

        // Along an oblique junction the far corner of an OUTSIDE footway exits the
        // crossing later than the midpoint of the road. Native centreline intersection
        // gaps alone leave a floating raised curb and two paint strokes in the junction.
        // Cut only the walk/paint, not the underlying asphalt. The measured clearance
        // across the 6.2 m outer section is reached 12.75 m along the world X axis.
        void DkJunctionGap(Road r,Vector3[] path,float length,List<(float start,float end)> gaps)
        {
            if(!dkApproachReady||Cell.x!=-2||Cell.y!=-1||r.Id!=DkWest||path.Length<2)return;
            var org=CityData.Origin(Cell);float from=0f;
            for(int i=1;i<path.Length;i++)
            {
                var a=path[i-1];var b=path[i];var dist=Vector3.Distance(a,b);
                const float endX=-1031.22f;
                if(a.x+org.x>=endX && b.x+org.x<=endX)
                {
                    gaps.Add((from+dist*Mathf.InverseLerp(a.x+org.x,b.x+org.x,endX),length+.01f));
                    gaps.Sort((x,y)=>x.start.CompareTo(y.start));return;
                }
                from+=dist;
            }
        }

        // BEGIN DK NOSES. Tangent arcs at measured curb-line intersections, not a blanket
        // asphalt stamp. The common fillet builder subtracts actual road triangles, tests
        // raised walks, curbs and fixtures, retains the rest of each landscaped island.
        static readonly R10FilletSpec[] DkNoses={
                new("DK · east median nose",-2,-1,new R10FilletGuard[]{new R10FilletGuard("222115134464",9.0000f,false,-1044.1248f,-143.0462f),new R10FilletGuard("1318149941248",9.0000f,false,-1044.1248f,-143.0462f)}, new Vector2(-1033.6783f,-141.7480f),new Vector2(-1027.1147f,-143.5254f),new Vector2(-1027.6067f,-143.3376f),new Vector2(-1028.0516f,-143.0558f),new Vector2(-1028.4315f,-142.6911f),new Vector2(-1028.7313f,-142.2582f),new Vector2(-1028.9391f,-141.7743f),new Vector2(-1029.0464f,-141.2587f),new Vector2(-1029.0492f,-140.7321f),new Vector2(-1028.9471f,-140.2154f),new Vector2(-1028.7443f,-139.7294f),new Vector2(-1028.4490f,-139.2934f),new Vector2(-1028.0728f,-138.9249f),new Vector2(-1027.6309f,-138.6384f)),
                new("DK · east outside corner",-2,-1,new R10FilletGuard[]{new R10FilletGuard("222115134464",9.0000f,false,-1044.1248f,-143.0462f),new R10FilletGuard("1102299804672",9.7500f,true,-1044.1248f,-143.0462f)}, new Vector2(-1035.2021f,-132.2774f),new Vector2(-1030.4474f,-129.9357f),new Vector2(-1030.8383f,-130.0820f),new Vector2(-1031.2505f,-130.1483f),new Vector2(-1031.6676f,-130.1318f),new Vector2(-1032.0732f,-130.0332f),new Vector2(-1032.4514f,-129.8565f),new Vector2(-1032.7872f,-129.6085f),new Vector2(-1033.0674f,-129.2991f),new Vector2(-1033.2809f,-128.9405f),new Vector2(-1033.4194f,-128.5467f),new Vector2(-1033.4774f,-128.1333f),new Vector2(-1033.4525f,-127.7166f),new Vector2(-1033.3459f,-127.3130f)),
                new("DK · Rutgers north inner nose",-2,-1,new R10FilletGuard[]{new R10FilletGuard("34903766016",8.0000f,false,-1044.1248f,-143.0462f),new R10FilletGuard("470508005376",9.0000f,true,-1044.6433f,-145.2726f)}, new Vector2(-1052.2533f,-150.8723f),new Vector2(-1059.3795f,-154.5077f),new Vector2(-1058.8520f,-154.3042f),new Vector2(-1058.2940f,-154.2133f),new Vector2(-1057.7292f,-154.2389f),new Vector2(-1057.1817f,-154.3800f),new Vector2(-1056.6748f,-154.6305f),new Vector2(-1056.2302f,-154.9797f),new Vector2(-1055.8668f,-155.4128f),new Vector2(-1055.6001f,-155.9114f),new Vector2(-1055.4414f,-156.4540f),new Vector2(-1055.3976f,-157.0177f),new Vector2(-1055.4704f,-157.5784f),new Vector2(-1055.6569f,-158.1121f)),
                new("DK · Rutgers southwest inner",-2,-1,new R10FilletGuard[]{new R10FilletGuard("34903923712",8.0000f,false,-1059.2818f,-176.3976f),new R10FilletGuard("470508005376",9.0000f,true,-1059.2818f,-176.3976f)}, new Vector2(-1062.8848f,-173.4868f),new Vector2(-1060.5448f,-168.5094f),new Vector2(-1060.9404f,-169.2854f),new Vector2(-1061.3848f,-170.0344f),new Vector2(-1061.8763f,-170.7534f),new Vector2(-1062.4128f,-171.4395f),new Vector2(-1062.9921f,-172.0899f),new Vector2(-1063.6118f,-172.7018f),new Vector2(-1064.2694f,-173.2729f),new Vector2(-1064.9622f,-173.8007f),new Vector2(-1065.6874f,-174.2830f),new Vector2(-1066.4420f,-174.7180f),new Vector2(-1067.2228f,-175.1037f),new Vector2(-1068.0268f,-175.4387f)),
                new("DK · Logovoe southwest flare",-2,-1,new R10FilletGuard[]{new R10FilletGuard("34903923712",8.0000f,false,-1059.2818f,-176.3976f),new R10FilletGuard("107685215232",9.0000f,false,-1059.2818f,-176.3976f)}, new Vector2(-1066.4833f,-183.4104f),new Vector2(-1072.5603f,-185.7170f),new Vector2(-1072.0043f,-185.5640f),new Vector2(-1071.4294f,-185.5178f),new Vector2(-1070.8561f,-185.5799f),new Vector2(-1070.3046f,-185.7484f),new Vector2(-1069.7944f,-186.0171f),new Vector2(-1069.3434f,-186.3766f),new Vector2(-1068.9678f,-186.8141f),new Vector2(-1068.6807f,-187.3142f),new Vector2(-1068.4923f,-187.8593f),new Vector2(-1068.4093f,-188.4300f),new Vector2(-1068.4346f,-189.0061f),new Vector2(-1068.5674f,-189.5673f)),
                new("DK · turn island south",-2,-1,new R10FilletGuard[]{new R10FilletGuard("1345969665024",9.0000f,false,-1050.9667f,-172.2900f),new R10FilletGuard("1318149942272",9.0000f,false,-1050.9667f,-172.2900f)}, new Vector2(-1044.1992f,-163.1783f),new Vector2(-1039.9483f,-160.5458f),new Vector2(-1040.3134f,-160.7251f),new Vector2(-1040.7064f,-160.8297f),new Vector2(-1041.1123f,-160.8557f),new Vector2(-1041.5155f,-160.8021f),new Vector2(-1041.9005f,-160.6709f),new Vector2(-1042.2525f,-160.4672f),new Vector2(-1042.5580f,-160.1987f),new Vector2(-1042.8054f,-159.8759f),new Vector2(-1042.9850f,-159.5110f),new Vector2(-1043.0901f,-159.1181f),new Vector2(-1043.1166f,-158.7122f),new Vector2(-1043.0635f,-158.3090f)),
                new("DK · turn island northwest",-2,-1,new R10FilletGuard[]{new R10FilletGuard("1345969665024",9.0000f,false,-1044.6433f,-145.2726f),new R10FilletGuard("1318149941248",9.0000f,false,-1044.1248f,-143.0462f)}, new Vector2(-1040.9188f,-149.1143f),new Vector2(-1041.9183f,-153.3992f),new Vector2(-1041.7525f,-152.8558f),new Vector2(-1041.5157f,-152.3394f),new Vector2(-1041.2122f,-151.8592f),new Vector2(-1040.8473f,-151.4237f),new Vector2(-1040.4275f,-151.0409f),new Vector2(-1039.9605f,-150.7174f),new Vector2(-1039.4544f,-150.4592f),new Vector2(-1038.9185f,-150.2708f),new Vector2(-1038.3622f,-150.1555f),new Vector2(-1037.7954f,-150.1156f),new Vector2(-1037.2285f,-150.1515f),new Vector2(-1036.6714f,-150.2628f)),
                new("DK · turn island east",-2,-1,new R10FilletGuard[]{new R10FilletGuard("1318149941248",9.0000f,false,-1044.1248f,-143.0462f),new R10FilletGuard("1318149942272",9.0000f,false,-1050.9667f,-172.2900f)}, new Vector2(-1027.2988f,-151.4105f),new Vector2(-1031.9982f,-151.3338f),new Vector2(-1031.6508f,-151.3750f),new Vector2(-1031.3189f,-151.4854f),new Vector2(-1031.0161f,-151.6605f),new Vector2(-1030.7548f,-151.8931f),new Vector2(-1030.5459f,-152.1736f),new Vector2(-1030.3979f,-152.4906f),new Vector2(-1030.3168f,-152.8309f),new Vector2(-1030.3061f,-153.1805f),new Vector2(-1030.3662f,-153.5251f),new Vector2(-1030.4946f,-153.8505f),new Vector2(-1030.6860f,-154.1433f),new Vector2(-1030.9325f,-154.3914f))
        };
        bool dkApproachReady;
        IEnumerable<R10FilletSpec> JunctionsIncludingDk()
        {
            if (Cell.x!=-2 || Cell.y!=-1 || !dkApproachReady) return route10FilletSpecs;
            return System.Linq.Enumerable.Concat(route10FilletSpecs,DkNoses);
        }
    }
}

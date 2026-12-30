using UnityEngine;

namespace Panos.City
{
    public sealed partial class CityChunk
    {
        // One design axis shared with both native Route 10 rail centrelines, from the
        // end of the school approaches through Shakhterov 68/97 to the northern fork.
        // The rail pair is exactly +/-1.725 m about this globally measured centreline.
        private static readonly Vector2 UpperAvenueOrigin=new(1133.58117975f,2260.42114539f);
        private static readonly Vector2 UpperAvenueForward=new(.47727639f,.87875323f);
        private static readonly Vector2 UpperAvenueNormal=new(.87875323f,-.47727639f);
        private static readonly Vector2 UpperRoadStationOrigin=new(675.1151f,1394.116f);
        private static readonly Vector2 UpperRoadStationDirection=new(.452590f,.891719f);
        static float UpperAvenueBlend(float s)=>Mathf.SmoothStep(0,1,(s-440f)/30f)*Mathf.SmoothStep(0,1,(1478f-s)/18f);

        // A single, deliberately gradual linear change in the width of the whole reservation.
        // No independently smoothed shoulders or per-midblock offsets: both edges are straight
        // lines, mirror images in the rail frame. At the school platforms the available shoulder
        // also accommodates the actual .95m boarding lip without putting anything on the rail.
        static float UpperAvenueHalf(float along)
        {
            float sourceStation=Vector2.Dot(UpperAvenueOrigin+along*UpperAvenueForward-UpperRoadStationOrigin,UpperRoadStationDirection);
            return 3.85f+.00082f*(sourceStation-500f);
        }
        static float UpperAvenueInset(Road r,float s,float side,float width,float original,bool enabled)
        {
            float blend=UpperAvenueBlend(s);
            if(!enabled||blend<=0||Mathf.Abs(r.Width-9f)>.05f||width<10.8f)return original;
            var edge=At(r,s,-side*r.Width*.5f,0)+CityData.Origin(ReferenceCell);
            Vector2 rel=new Vector2(edge.x,edge.z)-UpperAvenueOrigin;
            Vector2 outward=side*new Vector2(Across(r,s).x,Across(r,s).z);
            float longitudinal=Vector2.Dot(rel,UpperAvenueForward),lateral=side*Vector2.Dot(rel,UpperAvenueNormal);
            float projected=side*Vector2.Dot(outward,UpperAvenueNormal);
            float slope=.00082f*Vector2.Dot(UpperAvenueForward,UpperRoadStationDirection);
            float denominator=projected-slope*Vector2.Dot(outward,UpperAvenueForward);
            if(denominator<.94f)return original;
            // Solve the target straight line in the original road-normal coordinates, not
            // approximately by its source station. No movement of the existing outer curb.
            float desired=(UpperAvenueHalf(longitudinal)-lateral)/denominator;
            return Mathf.Lerp(original,Mathf.Clamp(desired,-2.0f,width-9.75f),blend);
        }

        // Guide the ordinary lane dividers along broad, smooth width transitions, preserving
        // a minimum 3.25m for each of the three lanes and the actual external curb line. The
        // width change at s640–830 is a real outward carriageway expansion, not a rail wiggle.
        static float UpperAvenuePitch(float side,float s)
        {
            float S(float a,float b)=>Mathf.SmoothStep(0,1,(s-a)/(b-a));
            if(side>0)return 3.28f+.67f*S(650,820)-.07f*S(830,890)+.14f*S(900,1160)-.20f*S(1180,1360)-.42f*S(1360,1460);
            return 3.78f-.16f*S(560,810)+.40f*S(1020,1175);
        }
        static float UpperAvenueLaneCoordinate(Road r,float s,float side,float width,float inset,float d,bool enabled)
        {
            float blend=UpperAvenueBlend(s);
            if(!enabled||blend<=0||Mathf.Abs(r.Width-9f)>.05f||width<10.8f||d<=inset||d>=width)return d;
            float normalLength=Mathf.Max(.98f,Mathf.Abs(Vector3.Dot(Across(r,s),new Vector3(UpperAvenueNormal.x,0,UpperAvenueNormal.y))));
            float total=(width-inset)*normalLength;
            if(total<9.75f)return d;
            float pitch=Mathf.Clamp(UpperAvenuePitch(side,s),3.25f,(total-3.25f)*.5f);
            float fraction=(d-inset)/(width-inset);
            float distance=fraction<=2f/3f?3*pitch*fraction:2*pitch+(total-2*pitch)*(3*fraction-2);
            return Mathf.Lerp(d,inset+distance/normalLength,blend);
        }
    }
}

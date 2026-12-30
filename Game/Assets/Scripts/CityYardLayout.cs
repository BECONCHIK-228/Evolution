using System;
using UnityEngine;

namespace Panos.City
{
    /// Shared longitudinal marking spans; positions are normalized along the current segment.
    public static class CityYardLayout
    {
        public static void EmitMarkBands(CityYardPlan.Item item,float travelled,float len,Action<float,float,float,float> band)
        {
            if(len<.0001f)return;
            var line=item.line;
            float radius=item.stroke*.5f,half=item.width*.5f;
            if(line==CityYardPlan.Line.Solid){band(-radius,radius,0,1);return;}
            if(line==CityYardPlan.Line.Double){band(-3*radius,-radius,0,1);band(radius,3*radius,0,1);return;}
            bool parking=line==CityYardPlan.Line.Parking;
            float lo=line==CityYardPlan.Line.Broken?-radius:-half;
            float hi=line==CityYardPlan.Line.Broken?radius:half;
            if(parking)
            {
                float edge=Mathf.Min(hi,lo+item.stroke);
                if(edge>lo)band(lo,edge,0,1);
                lo=edge;
            }
            if(hi<=lo)return;
            float period=parking?item.spacing:item.dash+item.gap;
            if(!(period>0))return;
            float extent=parking?Mathf.Min(item.stroke,period):item.dash;
            for(float x=-(travelled%period);x<len;x+=period)
            {
                float start=Mathf.Max(0,x),end=Mathf.Min(len,x+extent);
                if(end>start)band(lo,hi,start/len,end/len);
            }
        }
    }
}

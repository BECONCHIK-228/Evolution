using System;
using UnityEngine;

namespace Panos.City
{
    // Surveyed *cross-section* used on the adopted southern ring. XZ placement and
    // traversal always come from editable native Beziers. There is no overlay mesh.
    internal static class TramCounterProfile
    {
        [Serializable] sealed class Point
        {
            public Vector3 p;
            public float s, top, blend, width, open, tieWidth;
            public int mask;
        }
        [Serializable] sealed class Section { public Point[] points; }
        [Serializable] sealed class Survey { public int version; public Section[] sections; }
        static Point[] samples;
        public struct Sample
        {
            public float weight, top, crossing, width, open, ties;
            public int mask;
            public static Sample Between(Sample a,Sample b,float t)=>new Sample {
                weight=Mathf.Lerp(a.weight,b.weight,t),top=Mathf.Lerp(a.top,b.top,t),
                crossing=Mathf.Lerp(a.crossing,b.crossing,t),width=Mathf.Lerp(a.width,b.width,t),
                open=Mathf.Lerp(a.open,b.open,t),ties=Mathf.Lerp(a.ties,b.ties,t),
                mask=t<=0?a.mask:t>=1?b.mask:a.mask&b.mask
            };
        }
        public static Sample Read(TramNetwork.Edge e,float t,Vector3 position)
        {
            if(samples==null)
            {
                var asset=Resources.Load<TextAsset>("Kemerovo/Route10DecorativeRails");
                var doc=asset?JsonUtility.FromJson<Survey>(asset.text):null;
                samples=doc?.version==1&&doc.sections is {Length:1} ? doc.sections[0].points : null;
                samples??=Array.Empty<Point>();
            }
            if(samples.Length<2||e.counterBed!=(int)e.bed)return default;
            float s=Mathf.Lerp(e.counterStart,e.counterEnd,t);
            int i=0,j=samples.Length-1;
            if(s<samples[i].s-.001f||s>samples[j].s+.001f)return default;
            while(j-i>1){int m=(i+j)/2;if(samples[m].s<=s)i=m;else j=m;}
            var a=samples[i];var b=samples[j];float f=Mathf.InverseLerp(a.s,b.s,s);
            // Once dragged away from its surveyed carriageway, use the standard
            // native bed, rather than bringing a crossing or narrow shoulder along.
            var expected=Vector3.Lerp(a.p,b.p,f);
            float displacement=new Vector2(position.x-expected.x,position.z-expected.z).magnitude;
            float weight=1-Mathf.SmoothStep(0,1,Mathf.InverseLerp(.08f,.85f,displacement));
            return new Sample {weight=weight,top=Mathf.Lerp(a.top,b.top,f),
                crossing=Mathf.Lerp(a.blend,b.blend,f),width=Mathf.Lerp(a.width,b.width,f),
                open=Mathf.Lerp(a.open,b.open,f),ties=Mathf.Lerp(a.tieWidth,b.tieWidth,f),
                mask=f<=0?a.mask:f>=1?b.mask:a.mask&b.mask};
        }
    }
}

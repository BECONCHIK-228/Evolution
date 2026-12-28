#!/usr/bin/env python3
'''Fit both native Lineynaya boarding slabs to the current rail centres.
Keep two lanes, all outer road geometry, author stops, guardrails and connection points.'''
from pathlib import Path
import argparse

def patch(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a;s=s.replace(a,b)
 rep('''            float Inset(float s)=>widen?1.5f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(1570,1600,s))*
                Mathf.SmoothStep(1,0,Mathf.InverseLerp(2068,2088,s)):0;
            float Width(Road r, float s) => Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s))-Inset(s);''','''            float StopStart(Road r)=>r==north?1725f:1768f;
            float StopEnd(Road r)=>r==north?1756f:1800f;
            // A short additional inner-side recess only for the two actual platform sites.
            // Source carriageway is still two lanes: 3.575m north and 3.25m south minimum.
            // No outer edge, driveway, crossing or existing external sidewalk moves.
            float BoardingInset(Road r,float s)
            {
                if(!widen||!p.stopDetails)return 0;
                float lo=StopStart(r),hi=StopEnd(r);
                return (r==north?.35f:1f)*Mathf.SmoothStep(0,1,Mathf.InverseLerp(lo-16,lo,s))*
                    Mathf.SmoothStep(1,0,Mathf.InverseLerp(hi,hi+16,s));
            }
            float Inset(Road r,float s)=>(widen?1.5f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(1570,1600,s))*
                Mathf.SmoothStep(1,0,Mathf.InverseLerp(2068,2088,s)):0)+BoardingInset(r,s);
            float Width(Road r, float s) => Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s))-Inset(r,s);''')
 rep('''            Vector3 P(Road r,float s,float d,float h) => At(r,s,Side(r)*(d+Inset(s)-r.Width*.5f),h);''','''            Vector3 P(Road r,float s,float d,float h) => At(r,s,Side(r)*(d+Inset(r,s)-r.Width*.5f),h);''')
 rep('''            bool LineCross(float s) => Mathf.Abs(s-Lineynaya)<5;''','''            bool LineCross(float s) => Mathf.Abs(s-Lineynaya)<5;
            // Sample only the native route curves beside these exact stops, in world coordinates.
            // The authored rail-facing platform lip follows the actual nearest centreline even
            // if a user later tweaks the curve; it is not guessed from station projection alone.
            var boardingRails=new List<(Vector2 a,Vector2 b)>();
            if(p.stopDetails&&route&&route.HasRoute(TramNetwork.KemerovoRoute))
            {
                Vector2 Flat(Vector3 q)=>new(q.x,q.z);
                var q0=Flat(root.TransformPoint(P(north,StopStart(north),0,0)));
                var q1=Flat(root.TransformPoint(P(south,StopEnd(south),0,0)));
                var lo=Vector2.Min(q0,q1)-Vector2.one*22;var hi=Vector2.Max(q0,q1)+Vector2.one*22;
                foreach(var e in route.edges)
                {
                    if(e.route!=TramNetwork.KemerovoRoute)continue;
                    var A=route.nodes[e.a].point;var B=route.nodes[e.b].point;var U=A+e.from;var V=B+e.to;
                    var min=Vector2.Min(Vector2.Min(Flat(A),Flat(B)),Vector2.Min(Flat(U),Flat(V)));
                    var max=Vector2.Max(Vector2.Max(Flat(A),Flat(B)),Vector2.Max(Flat(U),Flat(V)));
                    if(max.x<lo.x||max.y<lo.y||min.x>hi.x||min.y>hi.y||Mathf.ExtraNoOp())continue;
                    float length=e.from.magnitude+Vector3.Distance(U,V)+e.to.magnitude;
                    int n=Mathf.Clamp(Mathf.CeilToInt(length/.20f),4,2048);var prev=A;
                    for(int i=1;i<=n;i++)
                    {
                        var next=route.Point(e,(float)i/n);
                        if(Mathf.Abs(prev.y-.10f)<.5f&&Mathf.Abs(next.y-.10f)<.5f)boardingRails.Add((Flat(prev),Flat(next)));
                        prev=next;
                    }
                }
            }
            const float BoardingRoadLip=.08f,BoardingRailClearance=1.56f;
            float BoardingDepth(Road r,float s)
            {
                // The rail distance minus clearance is a conservative lower bound at every
                // point along the transverse lip (triangle inequality), not a direct offset guess.
                var q=root.TransformPoint(P(r,s,0,0));var flat=new Vector2(q.x,q.z);
                float best=float.PositiveInfinity;
                foreach(var rail in boardingRails)
                {
                    var d=rail.b-rail.a;float t=Mathf.Clamp01(Vector2.Dot(flat-rail.a,d)/Mathf.Max(.000001f,d.sqrMagnitude));
                    best=Mathf.Min(best,(flat-rail.a-d*t).sqrMagnitude);
                }
                float original=1.45f+Inset(r,s);
                return float.IsPositiveInfinity(best)?original:Mathf.Clamp(Mathf.Sqrt(best)-BoardingRailClearance,0,original);
            }
            float BoardingHeight(Road r,float s)=>Mathf.Lerp(.075f,.23f,Mathf.SmoothStep(0,1,
                Mathf.Clamp01(Mathf.Min(s-StopStart(r),StopEnd(r)-s)/1.8f)));
            bool OnBoarding(Road r,float s)=>p.stopDetails&&s>=StopStart(r)&&s<=StopEnd(r)&&BoardingDepth(r,s)>=BoardingRoadLip+.3f;'''.replace('||Mathf.ExtraNoOp()',''))
 rep('''                float D1(float s)=>Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width/2,Mix(s))-Inset(s)*.5f;
                float D2(float s)=>Mathf.Lerp(2*Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width,Mix(s))-Inset(s);''','''                float D1(float s)=>Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width/2,Mix(s))-Inset(r,s)*.5f;
                float D2(float s)=>Mathf.Lerp(2*Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width,Mix(s))-Inset(r,s);''')
 rep('''                    DetailEnd(r,s,W(s),low,low==outbound,Side(r)*(Inset(s)+(W(s)-r.Width)*.5f),0,profile);''','''                    DetailEnd(r,s,W(s),low,low==outbound,Side(r)*(Inset(r,s)+(W(s)-r.Width)*.5f),0,profile);''')
 rep('''                        var guard=Item(furniture,CityRoadKit.Kind.Guardrail,"Барьер у остановки",P(r,s,-.2f,.02f),Heading(r,s));
                        guard.localScale=new Vector3(1,1,Vector3.Distance(P(r,s,-.2f,0),P(r,s+2,-.2f,0))/2);''','''                        bool boarding=OnBoarding(r,s)&&OnBoarding(r,s+2);
                        float offset=boarding?-BoardingRoadLip-.03f:-.2f;
                        var guard=Item(furniture,CityRoadKit.Kind.Guardrail,"Барьер у остановки",P(r,s,offset,boarding?BoardingHeight(r,s):.02f),Heading(r,s));
                        guard.localScale=new Vector3(1,1,Vector3.Distance(P(r,s,offset,0),P(r,s+2,offset,0))/2);''')
 rep('''            TramEnd(T(a,0,0), T(a,1,0), true, Width(north,a), Mix(a) < .5f ? 6 : 4, p);
            TramEnd(T(b,0,0), T(b,1,0), false, Width(north,b), Mix(b) < .5f ? 6 : 4, p);''','''            TramEnd(T(a,0,0), T(a,1,0), true, (Width(north,a)+Width(south,a))*.5f, Mix(a) < .5f ? 6 : 4, p);
            TramEnd(T(b,0,0), T(b,1,0), false, (Width(north,b)+Width(south,b))*.5f, Mix(b) < .5f ? 6 : 4, p);''')
 rep('''                    // Preserve the original boarding edge. Extend platform away from track to the new asphalt edge.
                    Ribbon(platform,stop.r,stop.lo,stop.hi,s=>-1.45f-Inset(s),_=>-.18f,.23f,.23f);
                    Ribbon(platform,stop.r,stop.lo,stop.hi,_=>-.18f,_=>-.18f,.23f,.075f);
                    AddMesh("Посадочная площадка · Линейная",platform,m[2],collision,physics[2],concrete,median);
                    if(Own(stop.lo+3))Item(median,CityRoadKit.Kind.TramSign,"Трамвайная остановка Линейная",P(stop.r,stop.lo+3,-.55f,.23f),Heading(stop.r,stop.lo+3));''','''                    // Dense, station-consistent ribbon across the tile split. Both ends are gently
                    // ramped down. Keep a real width and a safe rail-facing lip all along the slab.
                    float lo=Mathf.Max(a,stop.lo),hi=Mathf.Min(b,stop.hi);
                    if(hi>lo)
                    {
                        int n=Mathf.Max(1,Mathf.CeilToInt((hi-lo)/.32f));
                        for(int i=0;i<n;i++)
                        {
                            float s=Mathf.Lerp(lo,hi,(float)i/n),t=Mathf.Lerp(lo,hi,(float)(i+1)/n);
                            float x=BoardingDepth(stop.r,s),y=BoardingDepth(stop.r,t);
                            if(Mathf.Min(x,y)<BoardingRoadLip+.3f)continue; // never a paper-thin or overlapping slab
                            float h=BoardingHeight(stop.r,s),k=BoardingHeight(stop.r,t);
                            var left=P(stop.r,s,-x,h);var right=P(stop.r,s,-BoardingRoadLip,h);
                            var right2=P(stop.r,t,-BoardingRoadLip,k);var left2=P(stop.r,t,-y,k);
                            platform.Quad(left,right,right2,left2,true);
                            platform.Quad(left,left2,P(stop.r,t,-y,.075f),P(stop.r,s,-x,.075f),true);
                            platform.Quad(right,P(stop.r,s,-BoardingRoadLip,.075f),P(stop.r,t,-BoardingRoadLip,.075f),right2,true);
                        }
                    }
                    AddMesh("Посадочная площадка · Линейная",platform,m[2],collision,physics[2],concrete,median);
                    float signStation=stop.lo+3;
                    if(Own(signStation)&&OnBoarding(stop.r,signStation))
                    {
                        float signDepth=(BoardingDepth(stop.r,signStation)+BoardingRoadLip)*.5f;
                        Item(median,CityRoadKit.Kind.TramSign,"Трамвайная остановка Линейная",P(stop.r,signStation,-signDepth,BoardingHeight(stop.r,signStation)),Heading(stop.r,signStation));
                    }''')
 s=s.replace('r==north?.35f:1f','r==north ? .35f : 1f');assert 'Inset(s)' not in s
 return s

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('dest',type=Path);a=p.parse_args();a.dest.write_text(patch(a.source.read_text()))

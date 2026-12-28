#!/usr/bin/env python3
'''Scoped paired corridor widening by reclaiming the inner 1.5m of each nine-metre two-lane road.
Outer edge and all outer sidewalk/objects remain absolute, platform rail-face unchanged.
Do not apply to a later edited source Rakit carriageway.'''
from pathlib import Path
import argparse

def patch(s):
 def rep(a,b):
  nonlocal s
  assert s.count(a)==1,a[:110];s=s.replace(a,b)
 rep('''            float Width(Road r, float s) => Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s));''','''            // The mapped Rakitiyanskogo corridor has 9m two-lane carriageways; its tram
            // median is only 3.71m wide at its narrowest. Reallocate up to 1.5m of each
            // inner lane's excessive width, never touching the existing outer edge.
            // Full correction preserves two 3.75m lanes, protected platform faces, and transitions.
            var route=Resources.Load<TramNetwork>(TramNetwork.Resource);
            bool widen=p.tramTracks&&route&&route.HasRoute(TramNetwork.KemerovoRoute)&&
                Mathf.Abs(north.Width-9)<.05f&&Mathf.Abs(south.Width-9)<.05f&&
                !edits.roads.Any(e=>e.id==RakitNorth||e.id==RakitSouth);
            float Inset(float s)=>widen?1.5f*Mathf.SmoothStep(0,1,Mathf.InverseLerp(1570,1600,s))*
                Mathf.SmoothStep(1,0,Mathf.InverseLerp(2068,2088,s)):0;
            float Width(Road r, float s) => Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth),r.Width,Mix(s))-Inset(s);''')
 rep('''            Vector3 P(Road r,float s,float d,float h) => At(r,s,Side(r)*(d-r.Width*.5f),h);''','''            Vector3 P(Road r,float s,float d,float h) => At(r,s,Side(r)*(d+Inset(s)-r.Width*.5f),h);''')
 rep('''                float D1(float s)=>Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width/2,Mix(s));
                float D2(float s)=>Mathf.Lerp(2*Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width,Mix(s));''','''                float D1(float s)=>Mathf.Lerp(Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width/2,Mix(s))-Inset(s)*.5f;
                float D2(float s)=>Mathf.Lerp(2*Mathf.Max(r.Width,3*p.threeLaneWidth)/3,r.Width,Mix(s))-Inset(s);''')
 rep('''                AvenueEnd(r, a, W(a), outbound, true, Mix(a) < .5f ? 3 : 2, p);
                AvenueEnd(r, b, W(b), outbound, false, Mix(b) < .5f ? 3 : 2, p);''','''                void RakitAvenueEnd(float s,bool low)
                {
                    var profile=new CityOverrides.RoadProfile
                    {
                        carriageway=true,oneWay=true,lanes=Mix(s)<.5f?3:2,left=0,
                        right=p.sidewalks?p.sidewalkWidth:0,verge=p.grassWidth,
                        markings=p.markings,dashed=true,guardrail=p.guardrails,lamps=p.streetLights,curbs=p.sidewalks
                    };
                    // The lane centre follows the actual new asymmetric cross-section, including the tile-2/3 seam.
                    DetailEnd(r,s,W(s),low,low==outbound,Side(r)*(Inset(s)+(W(s)-r.Width)*.5f),0,profile);
                }
                RakitAvenueEnd(a,true);RakitAvenueEnd(b,false);''')
 rep('''                    Ribbon(platform,stop.r,stop.lo,stop.hi,_=>-1.45f,_=>-.18f,.23f,.23f);''','''                    // Preserve the original boarding edge. Extend platform away from track to the new asphalt edge.
                    Ribbon(platform,stop.r,stop.lo,stop.hi,s=>-1.45f-Inset(s),_=>-.18f,.23f,.23f);''')
 return s

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('destination',type=Path);a=p.parse_args();a.destination.write_text(patch(a.source.read_text()))

#!/usr/bin/env python3
"""Independent cross-layer fixture and post footprints. World-space planar tests with prop heights."""
import math,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def load(p):return json.loads((R/p).read_text())
m=load('streetscape/manifest.json');wire=load('wire_manifest.json');lamp=load('lighting/manifest.json');cov=load('source/authored_coverage.json')
poles=[(s,p) for s in wire['supports'] for p in s['poles']]
def dims(o):
 k=o['kind'];x,y,z=o['stretch']
 if k=='TramPlatform': return -.425*x,.425*x,0,5*z
 if k=='Curb':return -.09*x,.09*x,0,2*z
 if k=='Shelter':return -2.25,2.25,-.85,.85
 if k=='Zebra':return -4.31*x,4.31*x,0,4*z
 if k=='TrafficLight':return -.15,.15,-.13,.13
 return -.35,.35,-.1,.1
def distbox(p,o):
 x,y,z=o['position'];l,r,a,b=dims(o);h=math.radians(o['yaw']);F=(math.sin(h),math.cos(h));R=(F[1],-F[0]);v=(p[0]-x,p[2]-z);w=v[0]*R[0]+v[1]*R[1];t=v[0]*F[0]+v[1]*F[1]
 return math.hypot(max(l-w,w-r,0),max(a-t,t-b,0))
def inside(p,poly):
 r=False;x,z=p
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>z)!=(b[1]>z) and x<a[0]+(z-a[1])*(b[0]-a[0])/(b[1]-a[1]):r=not r
 return r
def project(p,a,b):
 dx=b[0]-a[0];dz=b[2]-a[2];t=max(0,min(((p[0]-a[0])*dx+(p[2]-a[2])*dz)/max(dx*dx+dz*dz,.000001),1)); xx=a[0]+t*dx;zz=a[2]+t*dz; y=a[1]+(b[1]-a[1])*t;return math.hypot(xx-p[0],zz-p[2]),y
report={}
for items,kind in [([(None,o['position']) for o in lamp['objects']],'lamp'),(poles,'wire')]:
 pairs=sorted((distbox(p,o),s['s'] if s else -1,tuple(p),o['id'],o['kind']) for s,p in items for o in m['objects'] if math.hypot(p[0]-o['position'][0],p[2]-o['position'][2])<19 and abs(p[1]-o['position'][1])<4)
 report[kind]={'postCount':len(items),'nearFixturePairs':len(pairs),'minimumFootprintClearanceM':round(pairs[0][0],3),'belowHalfMetre':[p for p in pairs if p[0]<.5],'authoredZoneIntrusions':{z['name']:sum(inside((p[0],p[2]),z['polygon']) for _,p in items) for z in cov['zones']}}
cross=[]
for s in wire['supports']:
 a=s['poles'][0];b=s['poles'][-1] if len(s['poles'])>1 else max(s['track'],key=lambda t:math.dist(t,a));top=max(t[1] for t in s['track'])+5.7+.48
 for o in lamp['objects']:
  p=o['position'];d,y=project(p,(a[0],top,a[2]),(b[0],top,b[2]))
  if d<.3 and p[1]<=y<=p[1]+8.55:cross.append((d,s['s'],p,o['id'],y))
report['lampShaftCrossSpanCollisions']=cross
print(json.dumps(report,ensure_ascii=False,indent=2))
